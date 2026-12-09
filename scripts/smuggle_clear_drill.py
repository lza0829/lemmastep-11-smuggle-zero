#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lemmastep 11「偷渡清零」整包演练驱动（可重复执行）。

流程严格对应题面验收：
  0. 基线对读：记录原已收口标题集合 S0 与期望未收口集合 U0（12 个卡点）。
  1. 制造可观测偷渡：只在 P02 列表阶源文件插入一行 axiom 偷渡标记
     （不动任何卡点定理），捕获一份红态摘要（check 门槛 + export 摘要）。
  2. 恢复源文件字节并校验 sha256 / git 干净，偷渡回到 0。
  3. 连续四轮绿态：每轮同一轮 check + export + status 对拍，
     禁偷渡页所渲染的「种类=偷渡」行数必须为 0，留下四份绿态摘要。
  4. 整批演练 run-all（E08 整包偷渡清零在内）通过后，立刻单扫复核，
     并把接口单扫与整批演练门槛逐项对拍；另单独跑 E08。
  5. 用对读未收口集合差分证明：红态/四轮绿态/复核的未收口集合与 U0
     完全相等，原已收口集合 S0 不缩小；六个 Lean 文件 sha256 前后一致。

所有产物写入 --evidence 目录（默认 /workspace/evidence）。
本脚本只使用标准库；目标服务默认 http://127.0.0.1:13010。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.catalog import ENTRIES  # noqa: E402

BASE_DEFAULT = "http://127.0.0.1:13010"
TARGET_PACK_FILE = "Lemmastep/ListStep.lean"  # 邻档禁串点名的列表阶
MARKER_TEMPLATE = "axiom lemmastep_smuggle_probe_{run_id} : Nat"
MAX_PROBE_MS = 8000

EXPECTED_UNCLOSED = sorted(e["标题"] for e in ENTRIES if not e["期望收口"])
EXPECTED_SEALED = sorted(e["标题"] for e in ENTRIES if e["期望收口"])
LIST_PACK_GAPS = [
    "反转拼接辅证",   # reverse_append_gap
    "反转对合卡点",   # reverse_reverse_gap
    "映射长度卡点",   # length_map_gap
]


def call(base: str, path: str, method: str = "GET", body: dict | None = None, timeout: int = 180) -> dict:
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def capture_round(base: str, label: str) -> dict:
    """同一轮取 check / export / status 三个通道，派生页面口径计数。"""
    check = call(base, "/api/check/run", "POST", {})
    export = call(base, "/api/export/summary")
    status = call(base, "/api/status")
    scan = check.get("扫描") or {}
    hits = scan.get("扫描命中") or []
    smuggle_rows = [h for h in hits if h.get("种类") == "偷渡"]
    gap_rows = [h for h in hits if h.get("种类") == "缺口"]
    entries = scan.get("条目") or []
    unclosed = sorted(r["标题"] for r in entries if r.get("状态") == "未收口")
    sealed = sorted(r["标题"] for r in entries if r.get("状态") == "已收口")
    gates = check.get("门槛") or {}
    return {
        "标签": label,
        "捕获时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
        "check": check,
        "export": export,
        "status": status,
        "派生": {
            "偷渡句_扫描": (scan.get("统计") or {}).get("偷渡句"),
            "偷渡种类行数_页面口径": len(smuggle_rows),
            "偷渡命中行": smuggle_rows,
            "缺口标记行数": len(gap_rows),
            "未收口集合": unclosed,
            "已收口集合": sealed,
            "门槛全绿": all(bool(g.get("通过")) for g in gates.values()),
            "导出通过": bool(export.get("整包通过")),
            "导出门槛全绿": bool(export.get("门槛全绿")),
            "通道世代": check.get("对读通道"),
            "扫描耗时毫秒": scan.get("耗时毫秒"),
            "进程异常_班况": status.get("进程异常"),
        },
    }


def gate_verdicts(gates: dict) -> dict:
    return {k: bool(g.get("通过")) for k, g in (gates or {}).items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--workspace", default=str(ROOT))
    ap.add_argument("--evidence", default=str(ROOT / "evidence"))
    ap.add_argument("--green-rounds", type=int, default=4)
    args = ap.parse_args()

    ws = Path(args.workspace)
    ev = Path(args.evidence)
    backup_dir = ev / "lean-backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = ws / "proofs" / TARGET_PACK_FILE
    backup = backup_dir / (target.name + ".orig")

    failures: list[str] = []
    log_lines: list[str] = []

    def log(msg: str) -> None:
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        log_lines.append(line)

    def check(cond: bool, msg: str) -> None:
        log(("ASSERT-OK  " if cond else "ASSERT-FAIL") + " " + msg)
        if not cond:
            failures.append(msg)

    # ---------- 0. 基线 ----------
    log("阶段0 基线对读")
    base_round = capture_round(args.base, "baseline")
    write_json(ev / "00-baseline-round.json", base_round)
    base_shas = {
        str(p.relative_to(ws / "proofs")): sha256_file(p)
        for p in sorted((ws / "proofs").rglob("*.lean"))
    }
    write_json(ev / "00-baseline-sets-and-sha.json", {
        "期望未收口_证册": EXPECTED_UNCLOSED,
        "期望已收口_证册": EXPECTED_SEALED,
        "基线未收口_接口": base_round["派生"]["未收口集合"],
        "基线已收口_接口": base_round["派生"]["已收口集合"],
        "lean_sha256": base_shas,
    })
    check(base_round["派生"]["偷渡句_扫描"] == 0, "基线偷渡句为 0")
    check(base_round["派生"]["偷渡种类行数_页面口径"] == 0, "基线禁偷渡页偷渡种类行数为 0")
    check(base_round["派生"]["未收口集合"] == EXPECTED_UNCLOSED,
          f"基线未收口集合恰为证册 {len(EXPECTED_UNCLOSED)} 个期望卡点")
    check(base_round["派生"]["已收口集合"] == EXPECTED_SEALED,
          f"基线已收口集合恰为证册 {len(EXPECTED_SEALED)} 个已收口条目")
    check(base_round["派生"]["门槛全绿"], "基线门槛全绿（接线后）")
    check(base_round["派生"]["导出通过"] and base_round["派生"]["导出门槛全绿"], "基线导出与门槛同绿")
    check(len(set((base_round["派生"]["通道世代"] or {}).values())) == 1, "基线三通道同世代")
    check(float(base_round["派生"]["扫描耗时毫秒"] or 0) <= MAX_PROBE_MS, "基线扫描耗时 <= 8000ms")

    # 备份将被植入的源文件原始字节
    original_bytes = target.read_bytes()
    backup.write_bytes(original_bytes)
    original_sha = hashlib.sha256(original_bytes).hexdigest()
    run_id = datetime.now().strftime("%Y%m%d%H%M%S")
    marker = MARKER_TEMPLATE.format(run_id=run_id)
    marker_bytes = marker.encode("utf-8")

    red_round: dict | None = None
    restore_ok = False
    try:
        # ---------- 1. 制造可观测偷渡（红态） ----------
        log(f"阶段1 向 {TARGET_PACK_FILE} 植入偷渡标记: {marker}")
        text = target.read_text(encoding="utf-8")
        ns = "namespace Lemmastep.ListStep\n"
        if marker in text:
            raise RuntimeError("标记已存在，拒绝重复植入")
        if ns not in text:
            raise RuntimeError("未找到命名空间锚点，停止植入")
        planted = text.replace(ns, ns + "\n" + marker + "\n", 1)
        target.write_text(planted, encoding="utf-8")
        check(marker_bytes in target.read_bytes(), "偷渡标记已落盘")
        planted_sha = sha256_file(target)

        time.sleep(0.3)
        red_round = capture_round(args.base, "red-smuggle-planted")
        write_json(ev / "01-red-summary.json", red_round)
        (ev / "01-red-summary.txt").write_text(
            red_round["export"].get("正文", "") + "\n", encoding="utf-8"
        )
        write_json(ev / "01-red-planted-marker.json", {
            "文件": str(target.relative_to(ws)),
            "标记行": marker,
            "植入前sha256": original_sha,
            "植入后sha256": planted_sha,
            "红态偷渡句": red_round["派生"]["偷渡句_扫描"],
            "红态偷渡种类行数": red_round["派生"]["偷渡种类行数_页面口径"],
        })
        d = red_round["派生"]
        check(d["偷渡句_扫描"] is not None and d["偷渡句_扫描"] >= 1, "红态：接口偷渡统计 > 0")
        check(d["偷渡种类行数_页面口径"] >= 1, "红态：禁偷渡页出现偷渡种类行")
        check(not d["门槛全绿"], "红态：门槛非全绿（偷渡门必须红，不许撒谎）")
        check(not d["导出通过"] and not d["导出门槛全绿"], "红态：导出摘要同为红（扫描红则导出红）")
        check(d["门槛全绿"] == d["导出通过"] == d["导出门槛全绿"], "红态：门槛与导出结论同真假")
        smuggle_gate = (red_round["check"].get("门槛") or {}).get("偷渡句") or {}
        check(smuggle_gate.get("通过") is False and smuggle_gate.get("实际") >= 1,
              "红态：偷渡句门明确为未过且实际值>0")
        # 植入一行偷渡不得改动任何卡点状态
        check(d["未收口集合"] == EXPECTED_UNCLOSED, "红态：植入偷渡未改变期望未收口集合（邻档不串）")
        check(all(t in d["未收口集合"] for t in LIST_PACK_GAPS), "红态：列表阶三个期望卡点仍在未收口集合")

        # ---------- 2. 清零：仅恢复被植入文件的原始字节 ----------
        log("阶段2 清除偷渡：恢复 ListStep.lean 原始字节（不触碰任何卡点）")
        target.write_bytes(original_bytes)
        restore_ok = sha256_file(target) == original_sha
        check(restore_ok, "ListStep.lean 字节级恢复，sha256 与植入前一致")
    finally:
        # 任何异常都保证源文件恢复
        if target.exists() and sha256_file(target) != original_sha:
            target.write_bytes(original_bytes)
            restore_ok = sha256_file(target) == original_sha
            log("finally：已强制恢复源文件")

    # 全库 Lean 校验和 + git 工作区 proofs 干净
    final_shas = {
        str(p.relative_to(ws / "proofs")): sha256_file(p)
        for p in sorted((ws / "proofs").rglob("*.lean"))
    }
    check(final_shas == base_shas, "清零后全部 Lean 文件 sha256 与基线一致")
    git_proofs = shutil.which("git")
    if git_proofs:
        import subprocess
        r = subprocess.run(["git", "-C", str(ws), "status", "--porcelain", "--", "proofs"],
                            capture_output=True, text=True)
        check(r.stdout.strip() == "", f"git 下 proofs/ 无改动（实际: {r.stdout.strip() or '干净'}）")

    # ---------- 3. 连续四轮绿态摘要 ----------
    log(f"阶段3 连续 {args.green_rounds} 轮绿态")
    green_rounds: list[dict] = []
    for i in range(1, args.green_rounds + 1):
        time.sleep(1.05)  # 秒级以上间隔，保证四份摘要时间戳可区分
        rnd = capture_round(args.base, f"green-round-{i}")
        green_rounds.append(rnd)
        write_json(ev / f"02-green-round-{i}.json", rnd)
        (ev / f"02-green-round-{i}.txt").write_text(rnd["export"].get("正文", "") + "\n", encoding="utf-8")
        d = rnd["派生"]
        check(d["偷渡句_扫描"] == 0, f"绿轮{i} 接口偷渡统计为 0")
        check(d["偷渡种类行数_页面口径"] == 0, f"绿轮{i} 禁偷渡页偷渡种类行数为 0")
        check(d["门槛全绿"], f"绿轮{i} 门槛全绿")
        check(d["导出通过"] and d["导出门槛全绿"], f"绿轮{i} 导出绿且与门槛一致")
        check(d["未收口集合"] == EXPECTED_UNCLOSED, f"绿轮{i} 未收口集合仍为 12 个期望卡点")
        check(d["已收口集合"] == EXPECTED_SEALED, f"绿轮{i} 已收口集合保持 16 个，未缩小")
        check(len(set((d["通道世代"] or {}).values())) == 1, f"绿轮{i} 三通道同票")
        check(float(d["扫描耗时毫秒"] or 0) <= MAX_PROBE_MS, f"绿轮{i} 耗时 {d['扫描耗时毫秒']}ms <= 8000")
        log(f"绿轮{i}: 偷渡行={d['偷渡种类行数_页面口径']} 门槛全绿={d['门槛全绿']} "
            f"导出通过={d['导出通过']} 耗时={d['扫描耗时毫秒']}ms 时间={rnd['export'].get('行', [{}])[1].get('内容') if len(rnd['export'].get('行', [])) > 1 else '?'}")
    stamps = [next((ln["内容"] for ln in r["export"].get("行", []) if str(ln.get("内容", "")).startswith("时间")), "")
              for r in green_rounds]
    check(len(set(stamps)) == args.green_rounds, f"四份绿态摘要时间戳互不相同: {stamps}")

    # ---------- 4. 整批演练 + 立刻单扫对拍 ----------
    log("阶段4 整批演练 run-all")
    batch = call(args.base, "/api/drill/run-all", "POST", {})
    write_json(ev / "03-batch-drill.json", batch)
    check(int(batch.get("未过条数") or 0) == 0, "整批演练未过条数为 0")
    check(int(batch.get("进程异常合计") or 0) == 0, "整批演练进程异常合计为 0（班况异常须为零）")
    check(bool(batch.get("整批通过")), "整批演练整批通过（含全部门槛）")
    check(float(batch.get("耗时毫秒") or 0) <= MAX_PROBE_MS,
          f"整批演练耗时 {batch.get('耗时毫秒')}ms <= 8000")
    drill_detail = {r["编号"]: r for r in batch.get("明细", [])}
    e08 = drill_detail.get("E08") or {}
    check(bool(e08.get("核对通过")), "E08 整包偷渡清零演练核对通过")
    check(int((e08.get("核对") or {}).get("偷渡句", -1)) == 0, "E08 回执偷渡句为 0")
    for code, row in drill_detail.items():
        check(bool(row.get("核对通过")), f"演练 {code} {row.get('标题')} 核对通过（期望卡点按证册保留）")

    log("阶段4b 整批通过后立刻单扫复核")
    rescan = capture_round(args.base, "immediate-rescan-after-batch")
    write_json(ev / "04-immediate-rescan.json", rescan)
    rd = rescan["派生"]
    check(rd["偷渡句_扫描"] == 0, "整批后立刻单扫：偷渡统计为 0")
    check(rd["偷渡种类行数_页面口径"] == 0, "整批后立刻单扫：禁偷渡页偷渡种类行 0")
    check(rd["门槛全绿"] and rd["导出通过"], "整批后立刻单扫：门槛与导出均绿")
    check(int(rd["进程异常_班况"] or 0) == 0, "班况条进程异常累计为 0")

    log("阶段4c 接口扫描 ↔ 整批演练 对拍")
    batch_gates = batch.get("门槛") or {}
    rescan_gates = rescan["check"].get("门槛") or {}
    cmp_rows = []
    for name in sorted(set(batch_gates) | set(rescan_gates)):
        b = bool((batch_gates.get(name) or {}).get("通过"))
        s = bool((rescan_gates.get(name) or {}).get("通过"))
        cmp_rows.append({"门": name, "整批演练": b, "立刻单扫": s, "一致": b == s})
        check(b == s, f"对拍门「{name}」整批={b} 单扫={s} 一致")
    check(int((batch_gates.get("偷渡句") or {}).get("实际", -1)) == 0, "对拍：整批门槛偷渡句实际=0")
    check(int((rescan_gates.get("偷渡句") or {}).get("实际", -1)) == 0, "对拍：单扫门槛偷渡句实际=0")
    check(int(rescan["status"].get("偷渡句", -1)) == 0, "对拍：/api/status 通道偷渡句=0")
    check(int(rescan["export"].get("偷渡句", -1)) == 0 and rescan["export"].get("偷渡种类行数") == 0,
          "对拍：导出通道偷渡句与偷渡种类行数均为 0")
    write_json(ev / "04-cross-check-batch-vs-scan.json", {
        "门槛逐项对拍": cmp_rows,
        "整批偷渡句实际": (batch_gates.get("偷渡句") or {}).get("实际"),
        "单扫偷渡句实际": (rescan_gates.get("偷渡句") or {}).get("实际"),
        "status偷渡句": rescan["status"].get("偷渡句"),
        "导出偷渡句": rescan["export"].get("偷渡句"),
        "导出偷渡种类行数": rescan["export"].get("偷渡种类行数"),
    })

    log("阶段4d 单独再跑 E08 演练留证")
    e08_single = call(args.base, "/api/drill/run", "POST", {"编号": "E08"})
    write_json(ev / "04b-drill-e08-single.json", e08_single)
    check(bool((e08_single.get("结果") or {}).get("核对通过")), "单独 E08 演练核对通过")
    check(bool(all(g.get("通过") for g in (e08_single.get("门槛") or {}).values())), "单独 E08 门槛全绿")

    # ---------- 5. 集合差分证明 ----------
    log("阶段5 对读未收口集合差分证明")
    phase_sets = {
        "基线": base_round["派生"]["未收口集合"],
        "红态_植入中": red_round["派生"]["未收口集合"] if red_round else [],
        **{f"绿轮{i}": g["派生"]["未收口集合"] for i, g in enumerate(green_rounds, 1)},
        "整批后单扫": rd["未收口集合"],
    }
    sealed_phases = {
        "基线": base_round["派生"]["已收口集合"],
        "红态_植入中": red_round["派生"]["已收口集合"] if red_round else [],
        **{f"绿轮{i}": g["派生"]["已收口集合"] for i, g in enumerate(green_rounds, 1)},
        "整批后单扫": rd["已收口集合"],
    }
    diff_proof = {"基准_期望未收口": EXPECTED_UNCLOSED, "各轮未收口差分": {}, "各轮已收口差分": {}}
    all_equal_u = True
    for phase, uset in phase_sets.items():
        u = set(uset)
        ref = set(EXPECTED_UNCLOSED)
        d = {"新增_被改成未收口": sorted(u - ref), "消失_被批量收口": sorted(ref - u), "完全相等": u == ref}
        diff_proof["各轮未收口差分"][phase] = d
        all_equal_u &= d["完全相等"]
    base_sealed = set(EXPECTED_SEALED)
    sealed_ok = True
    for phase, sset in sealed_phases.items():
        s = set(sset)
        shrunk = sorted(base_sealed - s)  # 原已收口标题丢失
        diff_proof["各轮已收口差分"][phase] = {
            "数量": len(sset),
            "原已收口丢失_集合缩小": shrunk,
            "未在证册期望已收口中的新增": sorted(s - base_sealed),
        }
        sealed_ok &= not shrunk
    diff_proof["lean_sha256_前后一致"] = final_shas == base_shas
    diff_proof["列表阶三卡点全程在位"] = {t: all(t in u for u in phase_sets.values()) for t in LIST_PACK_GAPS}
    write_json(ev / "05-set-diff-proof.json", diff_proof)

    md = ["# 偷渡清零演练报告（lemmastep 11）", "",
          f"- 执行时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
          f"- 服务：{args.base}",
          f"- 植入文件：`proofs/{TARGET_PACK_FILE}`，标记 `{marker}`（已字节级恢复）",
          f"- 期望未收口卡点：{len(EXPECTED_UNCLOSED)} 个（全程集合不变）",
          f"- 期望已收口条目：{len(EXPECTED_SEALED)} 个（集合不缩小）", "",
          "## 各轮偷渡种类行数（禁偷渡页同口径）", "",
          "| 轮次 | 偷渡句 | 偷渡种类行 | 门槛全绿 | 导出通过 | 耗时ms |",
          "| --- | --- | --- | --- | --- | --- |",
          f"| 基线 | {base_round['派生']['偷渡句_扫描']} | {base_round['派生']['偷渡种类行数_页面口径']} | {base_round['派生']['门槛全绿']} | {base_round['派生']['导出通过']} | {base_round['派生']['扫描耗时毫秒']} |",
          f"| 红态(植入) | {red_round['派生']['偷渡句_扫描'] if red_round else '?'} | {red_round['派生']['偷渡种类行数_页面口径'] if red_round else '?'} | {red_round['派生']['门槛全绿'] if red_round else '?'} | {red_round['派生']['导出通过'] if red_round else '?'} | {red_round['派生']['扫描耗时毫秒'] if red_round else '?'} |"]
    for i, g in enumerate(green_rounds, 1):
        d = g["派生"]
        md.append(f"| 绿轮{i} | {d['偷渡句_扫描']} | {d['偷渡种类行数_页面口径']} | {d['门槛全绿']} | {d['导出通过']} | {d['扫描耗时毫秒']} |")
    md += ["", "## 集合差分结论", "",
           f"- 未收口集合各轮与证册期望 {len(EXPECTED_UNCLOSED)} 卡点完全相等：**{all_equal_u}**",
           f"- 原已收口 {len(EXPECTED_SEALED)} 标题全程无丢失：**{sealed_ok}**",
           f"- 六个 Lean 文件 sha256 演练前后一致：**{final_shas == base_shas}**",
           f"- 列表阶三卡点（{('、'.join(LIST_PACK_GAPS))}）全程在位：**{all(diff_proof['列表阶三卡点全程在位'].values())}**",
           f"- 整批演练未过={batch.get('未过条数')} 进程异常合计={batch.get('进程异常合计')} 整批通过={batch.get('整批通过')}",
           f"- 整批后立刻单扫偷渡句={rd['偷渡句_扫描']}，门槛/导出同绿={rd['门槛全绿']}/{rd['导出通过']}", "",
           "## 产物清单", "",
           "- `00-baseline-round.json` / `00-baseline-sets-and-sha.json`：基线对读与校验和",
           "- `01-red-summary.json` / `01-red-summary.txt` / `01-red-planted-marker.json`：红态摘要一份",
           "- `02-green-round-1..4.json` / `.txt`：四份绿态摘要",
           "- `03-batch-drill.json`：整批演练回执（含全部门槛）",
           "- `04-immediate-rescan.json` / `04-cross-check-batch-vs-scan.json` / `04b-drill-e08-single.json`：单扫复核与对拍",
           "- `05-set-diff-proof.json`：未收口/已收口集合差分证明",
           "- `06-negative-scan-off.json`：关扫描接口负例（由 scripts/negative_scan_off.py 生成）",
           "- `script-outputs/`：pytest 与三个随仓脚本的原始输出",
           "", "## 执行日志", ""]
    md += [f"- {ln}" for ln in log_lines]
    (ev / "DRILL-REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    write_json(ev / "drill-result.json", {
        "失败项": failures,
        "通过": not failures,
        "红态摘要": "01-red-summary",
        "绿态摘要份数": len(green_rounds),
        "时间戳": stamps,
    })

    log(f"演练结束：{'全部断言通过' if not failures else f'{len(failures)} 项失败'}")
    if failures:
        for f in failures:
            print("FAIL:", f, file=sys.stderr)
        return 1
    print(f"EVIDENCE_DIR={ev}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
