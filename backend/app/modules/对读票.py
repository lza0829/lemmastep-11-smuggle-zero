# -*- coding: utf-8 -*-
"""对读栏与卡点台/导出同票。

接线后：台 / 对读 / 导出三通道始终拨到同一票次，且同一轮扫描快照驱动
门槛、对读与导出。底座曾故意把三通道世代拆成 1/2/3，使同票校验报撕裂、
异常缺口门恒红；这里改为同票，并由门槛流水线在每次评判前 ``记票``。
"""
from __future__ import annotations

from typing import Any

# 三通道共用同一票次（接线后不再故意撕裂）
_通道世代: dict[str, int] = {"卡点台": 1, "对读栏": 1, "导出": 1}
_票次: int = 1
_最近指纹: str = ""


def 通道世代() -> dict[str, int]:
    return dict(_通道世代)


def 当前世代() -> int:
    return _票次


def 拨同票(世代: int = 1) -> None:
    """把三通道拨到同一世代。"""
    global _票次
    _票次 = int(世代)
    for k in list(_通道世代):
        _通道世代[k] = _票次


def 确保同票() -> int:
    """不回退票次的同票维护：取三通道当前最大世代拨齐。"""
    拨同票(max(_通道世代.values()))
    return _票次


def 记票(scan: dict[str, Any] | None = None) -> int:
    """每轮扫描评判前调用：票次 +1，三通道同拨，并绑定该轮快照指纹。"""
    global _票次, _最近指纹
    _票次 += 1
    拨同票(_票次)
    if scan is not None:
        _最近指纹 = 快照指纹(scan)
    return _票次


def 同票校验(scan: dict[str, Any]) -> list[str]:
    gens = set(_通道世代.values())
    if len(gens) > 1:
        return [f"台对读导出世代撕裂:{_通道世代}"]
    # 已同世代时，再核对快照非空——空快照意味着扫描没有产出，不得判过
    if not (scan.get("条目") or []):
        return ["同票快照空"]
    return []


def 快照指纹(scan: dict[str, Any]) -> str:
    rows = scan.get("条目") or []
    parts = [f"{r.get('标题')}={r.get('状态')}" for r in rows]
    return "|".join(parts)
