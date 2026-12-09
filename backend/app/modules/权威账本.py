# -*- coding: utf-8 -*-
"""收口算不算过的权威账。

题面权威轴选定为「扫描」：只认本轮扫描快照里的异常条目为空——
* 期望收口=是 的条目必须真的已收口；
* 期望收口=否 的卡点必须仍可见（不得被批量改成已收口）；
* 偷渡句必须为 0；
* 邻包已收口集合不得缩小。

「助手」轴要求全库未收口数为 0，会强迫把底座故意保留的 12 个数学卡点
批量收掉，正是题面禁止的作弊，因此不选。
"""
from __future__ import annotations

from typing import Any

# 已接线：权威轴固定为扫描轴
_权威轴 = "扫描"


def 选定权威() -> str:
    """返回 '扫描' 或 '助手'。"""
    return _权威轴


def 整包是否过(scan: dict[str, Any]) -> bool | None:
    axis = 选定权威()
    if axis not in ("扫描", "助手"):
        return None
    # 扫描本身失败 / 失明（锚点全部读不到等）时不得判过
    if not scan.get("扫描成功", True):
        return False
    smuggle = int((scan.get("统计") or {}).get("偷渡句") or 0)
    if smuggle != 0:
        return False
    if axis == "扫描":
        return not bool(scan.get("异常条目"))
    # 助手轴：全库未收口必须为 0（邻卡点也得收），与「保留期望未收口」题面互斥
    return int((scan.get("统计") or {}).get("未收口") or 0) == 0
