# -*- coding: utf-8 -*-
"""导出摘要闸：导出结论与门槛同快照、同真假。

底座空桩返回 None，调用方回退成「偷渡为 0 即通过」，在异常缺口红 /
对读撕裂时仍谎绿。接线后：摘要是否通过 = 同票校验无撕裂且全部门禁通过，
与 ``/api/export/summary`` 的 ``门槛全绿`` 结构性同值。
"""
from __future__ import annotations

from typing import Any

from . import 对读票


def 摘要是否通过(scan: dict[str, Any], gates: dict[str, Any]) -> bool:
    # 导出前把台/对读/导出拨到同一票次（同票撕裂已由调用方 _gates 计入
    # 「异常缺口」门，因此这里的结论严格等于全部门禁通过，不另起快照判据）。
    对读票.确保同票()
    return all(bool(g.get("通过")) for g in (gates or {}).values())


def 备注行(scan: dict[str, Any]) -> list[str]:
    """把红态来源写进摘要正文，留痕可对读。"""
    notes: list[str] = []
    hits = scan.get("扫描命中") or []
    smuggle = [h for h in hits if h.get("种类") == "偷渡"]
    if smuggle:
        detail = "、".join(
            f"{h.get('包名')}第{h.get('行号')}行[{h.get('说明', '')}]" for h in smuggle
        )
        notes.append(f"偷渡命中（必须清零）：{detail}")
    gaps = [h for h in hits if h.get("种类") == "缺口"]
    if gaps:
        notes.append(f"未收口标记 {len(gaps)} 行（含期望卡点，不计入偷渡统计）")
    anomalies = scan.get("异常条目") or []
    if anomalies:
        notes.append("异常条目：" + "、".join(str(a) for a in anomalies))
    if not scan.get("扫描成功", True):
        notes.append("警告：本轮扫描未成功完成，统计不得作为清零依据")
    return notes
