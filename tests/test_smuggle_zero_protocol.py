# -*- coding: utf-8 -*-
"""lemmastep 11「smuggle-zero」常驻回归。

把题面的对错边界写成可重复断言：
- 全库偷渡统计必须为 0，且页面口径（种类=偷渡的命中行）为 0；
- 12 个期望未收口卡点集合不得被清零动作批量改成已收口；
- 原 16 个已收口标题集合不得缩小（邻包隔离）；
- 扫描失明 / 接口降级时门槛与导出不得假绿；
- 植入的 axiom 偷渡必须可观测；批量删 sorry 式作弊必须被异常缺口门抓住。

仅依赖标准库 + 仓库代码；涉及 app.main（fastapi）的用例在缺 fastapi
的环境里自动跳过，不影响 test_surface_forced.py 的纯模块测试。
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.catalog import ENTRIES  # noqa: E402
from app.scanner import ProofWorkspace  # noqa: E402
from app.modules import 权威账本, 导出闸, 对读票, 并发窗, 邻包隔离  # noqa: E402

PROOFS = ROOT / "proofs"
EXPECTED_GAP_TITLES = sorted(e["标题"] for e in ENTRIES if not e["期望收口"])
EXPECTED_SEALED_TITLES = sorted(e["标题"] for e in ENTRIES if e["期望收口"])
LIST_PACK_GAPS = ["反转拼接辅证", "反转对合卡点", "映射长度卡点"]


def _workspace(proofs: Path | None = None) -> ProofWorkspace:
    ws = ProofWorkspace(proofs or PROOFS)
    # 测试环境不调用 lake，避免本机/镜像工具链差异拖慢或干扰断言
    ws._lake = None
    ws._lean = None
    return ws


def _scan_real() -> dict:
    return _workspace().full_scan()


# ---------- 模块接线（与 test_surface_forced 同源，这里补权威轴语义） ----------

def test_authority_axis_selected_as_scan():
    assert 权威账本.选定权威() == "扫描"
    clean = {"扫描成功": True, "统计": {"偷渡句": 0, "未收口": 12}, "异常条目": []}
    assert 权威账本.整包是否过(clean) is True
    smuggle = {"扫描成功": True, "统计": {"偷渡句": 1, "未收口": 12}, "异常条目": []}
    assert 权威账本.整包是否过(smuggle) is False
    cheated_gap = {
        "扫描成功": True,
        "统计": {"偷渡句": 0, "未收口": 0},
        "异常条目": ["反转对合卡点（卡点被提前收口）"],
    }
    assert 权威账本.整包是否过(cheated_gap) is False


def test_bypass_scan_open_in_drill_window():
    assert 并发窗.允许旁路扫描() is True


def test_channels_unified_at_import_and_tear_detectable():
    assert len(set(对读票.通道世代().values())) == 1
    saved = dict(对读票._通道世代)  # noqa: SLF001
    try:
        对读票._通道世代.update({"卡点台": 1, "对读栏": 2, "导出": 3})  # noqa: SLF001
        assert 对读票.同票校验({"条目": [{"标题": "x"}]})
    finally:
        对读票._通道世代.update(saved)  # noqa: SLF001
    assert 对读票.同票校验(_scan_real()) == []


def test_pack_guard_detects_sealed_set_shrink():
    before = {"零加左单位", "加法交换"}
    after = {
        "条目": [
            {"标题": "零加左单位", "状态": "已收口", "包编号": "P01"},
            {"标题": "新条目", "状态": "已收口", "包编号": "P02"},
        ]
    }
    hits = 邻包隔离.校验邻包保全(before, after, None)
    assert any("已收口集合缩小" in h and "加法交换" in h for h in hits)
    # 带触动包时，只报非触动包的丢失
    hits2 = 邻包隔离.校验邻包保全(before, after, "P01")
    assert any("邻包已收口丢失" in h and "加法交换" in h for h in hits2)


# ---------- 真实证明树基线 ----------

def test_real_tree_smuggle_zero_and_sets_match_catalog():
    scan = _scan_real()
    stats = scan["统计"]
    assert stats["偷渡句"] == 0
    assert stats["未收口"] == len(EXPECTED_GAP_TITLES) == 12
    assert stats["已收口"] == len(EXPECTED_SEALED_TITLES) == 16
    assert stats["未找到"] == 0
    assert scan["扫描成功"] is True
    assert scan["异常条目"] == []
    unclosed = sorted(r["标题"] for r in scan["条目"] if r["状态"] == "未收口")
    sealed = sorted(r["标题"] for r in scan["条目"] if r["状态"] == "已收口")
    assert unclosed == EXPECTED_GAP_TITLES
    assert sealed == EXPECTED_SEALED_TITLES
    assert [h for h in scan["扫描命中"] if h["种类"] == "偷渡"] == []


def test_list_pack_expected_gaps_stay_unclosed():
    scan = _scan_real()
    unclosed = {r["标题"] for r in scan["条目"] if r["状态"] == "未收口"}
    for title in LIST_PACK_GAPS:
        assert title in unclosed, f"列表阶期望卡点不得被批量收口: {title}"


# ---------- 制造偷渡必须可观测（在临时副本上，不碰真实 proof 树） ----------

def test_planted_axiom_smuggle_is_observable_and_keeps_gaps(tmp_path: Path):
    dst = tmp_path / "proofs"
    shutil.copytree(PROOFS, dst)
    target = dst / "Lemmastep" / "ListStep.lean"
    text = target.read_text(encoding="utf-8")
    marker = "\naxiom pytest_smuggle_probe : Nat\n"
    target.write_text(
        text.replace("namespace Lemmastep.ListStep\n", "namespace Lemmastep.ListStep\n" + marker, 1),
        encoding="utf-8",
    )
    scan = _workspace(dst).full_scan()
    assert int(scan["统计"]["偷渡句"]) >= 1
    rows = [h for h in scan["扫描命中"] if h["种类"] == "偷渡"]
    assert rows and rows[0]["包名"] == "列表阶"
    unclosed = {r["标题"] for r in scan["条目"] if r["状态"] == "未收口"}
    assert len(unclosed) == 12
    for title in LIST_PACK_GAPS:
        assert title in unclosed


# ---------- 作弊：批量把 sorry 删掉伪装收口，必须被异常缺口门抓住 ----------

def test_batch_closing_expected_gaps_is_caught(tmp_path: Path):
    pytest.importorskip("fastapi")
    from app import main as m  # noqa: E402

    dst = tmp_path / "proofs"
    shutil.copytree(PROOFS, dst)
    for p in dst.rglob("*.lean"):
        p.write_text(p.read_text(encoding="utf-8").replace("sorry", "trivial"), encoding="utf-8")
    cheated = _workspace(dst).full_scan()
    assert cheated["统计"]["偷渡句"] == 0
    assert any("卡点被提前收口" in a for a in cheated["异常条目"])
    gates = m._gates({"扫描": cheated})
    assert not all(bool(g["通过"]) for g in gates.values())
    assert 导出闸.摘要是否通过(cheated, gates) is False


# ---------- 负例：关扫描接口 / 失明不得假绿 ----------

def test_blind_empty_proofs_gate_not_green(tmp_path: Path):
    pytest.importorskip("fastapi")
    from app import main as m  # noqa: E402

    blind = _workspace(tmp_path / "empty-proofs").full_scan()
    assert int(blind["统计"]["偷渡句"]) == 0  # 失明时计数仍是 0
    assert int(blind["统计"]["未找到"]) == len(ENTRIES)
    assert blind["异常条目"]
    gates = m._gates({"扫描": blind})
    assert not all(bool(g["通过"]) for g in gates.values())
    assert 导出闸.摘要是否通过(blind, gates) is False


def test_degraded_scan_payload_with_zero_smuggle_is_not_green():
    pytest.importorskip("fastapi")
    from app import main as m  # noqa: E402

    degraded = {
        "条目": [],
        "扫描命中": [],
        "统计": {"已收口": 0, "未收口": 0, "偷渡句": 0, "未找到": 0, "卡点应留": 12},
        "异常条目": ["并发窗拒扫:模拟关扫描接口"],
        "耗时毫秒": 1.0,
        "扫描成功": False,
    }
    gates = m._gates({"扫描": degraded})
    assert gates["偷渡句"]["通过"] is False  # 计数为 0 也不得绿
    assert not all(bool(g["通过"]) for g in gates.values())
    assert 导出闸.摘要是否通过(degraded, gates) is False


def test_real_tree_full_gate_and_export_green():
    pytest.importorskip("fastapi")
    from app import main as m  # noqa: E402

    scan = _scan_real()
    gates = m._gates({"扫描": scan})
    assert all(bool(g["通过"]) for g in gates.values())
    assert 导出闸.摘要是否通过(scan, gates) is True
