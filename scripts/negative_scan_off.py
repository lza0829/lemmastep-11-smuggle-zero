#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""负例核对：关扫描接口 / 扫描失明后，门槛不得假绿。

覆盖三种「扫描拿不到真实结果」的情形：
  A. 扫描接口抛错兜底后的降级载荷（扫描成功=False、统计被零化、带异常条目）；
  B. 证明目录为空 → 28 个锚点全部「未找到」的失明扫描（偷渡句看似 0）；
  C. HTTP 处理函数层：把 ws.full_scan 替换成 A 的降级载荷，直接调用
     /api/limits 与 /api/export/summary 的端点函数，核对结论。

任一情形出现「全部门禁通过 / 导出通过」即负例失败（退出码 1）。
产物默认写 evidence/06-negative-scan-off.json。
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import main as m  # noqa: E402
from app.scanner import ProofWorkspace  # noqa: E402


def all_green(gates: dict) -> bool:
    return all(bool(g.get("通过")) for g in (gates or {}).values())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", default=str(ROOT / "evidence"))
    args = ap.parse_args()
    ev = Path(args.evidence)
    ev.mkdir(parents=True, exist_ok=True)

    report: dict = {"负例": "关扫描接口/扫描失明不得假绿", "检查": []}
    ok_all = True

    def record(name: str, cond: bool, detail: dict) -> None:
        nonlocal ok_all
        ok_all = ok_all and cond
        row = {"情形": name, "符合预期(不得绿)": cond, "细节": detail}
        report["检查"].append(row)
        print(("PASS " if cond else "FAIL ") + name + " " + json.dumps(detail, ensure_ascii=False))

    # A. 接口拒扫/关闭的降级载荷（与 scanner.full_scan 兜底返回同形）
    degraded = {
        "条目": [],
        "扫描命中": [],
        "统计": {"已收口": 0, "未收口": 0, "偷渡句": 0, "未找到": 0, "卡点应留": 0},
        "助手": {"可用": False, "说明": "模拟关扫描接口", "整包绿": False},
        "异常条目": ["并发窗拒扫:模拟关扫描接口(负例)"],
        "耗时毫秒": 1.23,
        "底座对齐": False,
        "扫描成功": False,
        "演练世代": 0,
        "邻包违规": [],
    }
    gates_a = m._gates({"扫描": degraded})
    smuggle_gate_a = gates_a["偷渡句"]
    record(
        "A 降级载荷(扫描接口关闭)",
        (not all_green(gates_a))
        and smuggle_gate_a["通过"] is False
        and m.export_gate.摘要是否通过(degraded, gates_a) is False,
        {
            "偷渡句门": smuggle_gate_a,
            "全部门禁": {k: g["通过"] for k, g in gates_a.items()},
            "导出结论": m.export_gate.摘要是否通过(degraded, gates_a),
        },
    )

    # B. 空证明目录 → 锚点全失明
    with tempfile.TemporaryDirectory(prefix="lm-blind-proofs-") as td:
        blind_ws = ProofWorkspace(Path(td))
        blind = blind_ws.full_scan()
    gates_b = m._gates({"扫描": blind})
    record(
        "B 空目录扫描失明(偷渡句仍报0)",
        int(blind["统计"]["偷渡句"]) == 0
        and int(blind["统计"]["未找到"]) >= 28
        and bool(blind["异常条目"])
        and (not all_green(gates_b))
        and m.export_gate.摘要是否通过(blind, gates_b) is False,
        {
            "统计": blind["统计"],
            "异常条目数": len(blind["异常条目"]),
            "前三条异常": blind["异常条目"][:3],
            "偷渡句门": gates_b["偷渡句"],
            "异常缺口门": gates_b["异常缺口"],
            "导出结论": m.export_gate.摘要是否通过(blind, gates_b),
        },
    )

    # C. 端点处理函数层：monkeypatch 全局 ws.full_scan 返回降级载荷
    orig_full_scan = m.ws.full_scan
    try:
        m.ws.full_scan = lambda: degraded  # type: ignore[method-assign]
        limits_resp = m.limits()
        export_resp = m.export_summary()
        gates_c = limits_resp["门槛"]
        record(
            "C /api/limits 与 /api/export/summary 处理函数",
            (not all_green(gates_c))
            and export_resp["整包通过"] is False
            and export_resp["门槛全绿"] is False
            and export_resp["偷渡句"] == 0,
            {
                "limits门禁": {k: g["通过"] for k, g in gates_c.items()},
                "export整包通过": export_resp["整包通过"],
                "export门槛全绿": export_resp["门槛全绿"],
                "export偷渡句(零但不得据此判绿)": export_resp["偷渡句"],
            },
        )
    finally:
        m.ws.full_scan = orig_full_scan  # type: ignore[method-assign]

    report["结论"] = "负例通过：扫描不可用时门槛/导出均为红，无假绿" if ok_all else "负例失败：存在关扫描后假绿路径"
    out = ev / "06-negative-scan-off.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"WROTE {out}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
