"""
EventParser 事件分析员
- 强制限制：必须区分事实、推断和未知
- 任务：把 normalized_items 转为结构化 Event 对象并存入数据库
"""
from __future__ import annotations
from datetime import datetime
from .base import Role, Context


class EventParser(Role):
    name = "EventParser"
    mandatory_constraint = "必须区分事实、推断和未知"

    def run(self, ctx: Context) -> dict:
        db = ctx.db
        items = ctx.get("normalized_items") or []
        events_created = []
        for item in items:
            ev = {
                "event_id": f"EVT-{item.get('_fp', self._tsid())}",
                "occurred_at": item.get("occurred_at") or ctx.run_date,
                "published_at": item.get("published_at") or datetime.now().isoformat(timespec="seconds"),
                "source": item.get("source", "未知来源"),
                "source_grade": item.get("source_grade", "C-待确认"),
                "event_type": item.get("event_type", "未分类"),
                "entities": item.get("entities", ""),
                "fact_summary": item.get("fact_summary", ""),
                "affected_assets": item.get("affected_assets", ""),
                "affected_markets": item.get("affected_markets", ""),
                "affected_industries": item.get("affected_industries", ""),
                "direction": item.get("direction", "不确定"),
                "time_lag": item.get("time_lag", "未知"),
                "unknowns": item.get("unknowns", "无明确未知项"),
            }
            db.insert("Event", ev)
            events_created.append(ev)
        return {"events": events_created, "count": len(events_created)}

    def _tsid(self) -> str:
        return datetime.now().strftime("%H%M%S%f")[:12]
