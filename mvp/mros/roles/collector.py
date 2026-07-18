"""
Collector 采集员
- 强制限制：不得改变原始内容或补造缺失事实
- 第一阶段：接受手工录入 / RSS 抓取 / API 调用
"""
from __future__ import annotations
from datetime import datetime
from .base import Role, Context


class Collector(Role):
    name = "Collector"
    mandatory_constraint = "不得改变原始内容或补造缺失事实"

    def run(self, ctx: Context) -> dict:
        # 从 upstream 取 raw_items；如果没有则用 DB 已有事件当作种子
        raw_items = ctx.get("raw_items") or []
        if not raw_items:
            # MVP：若无原始数据则返回空 list，提示用户使用 add_event 录入
            log_warning = "未提供 raw_items；请通过 scripts/add_event.py 录入事件"
            return {"raw_items": [], "warning": log_warning}
        return {"raw_items": raw_items}
