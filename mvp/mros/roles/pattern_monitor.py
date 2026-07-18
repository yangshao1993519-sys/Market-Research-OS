"""
PatternMonitor 规律监控员
- 强制限制：不得把季节性当必然性
- 任务：扫描规律库，找出未来 30 天内需要提醒的窗口
"""
from __future__ import annotations
from datetime import datetime, timedelta
from .base import Role, Context


class PatternMonitor(Role):
    name = "PatternMonitor"
    mandatory_constraint = "不得把季节性当必然性；输出概率而非确定结果"

    def run(self, ctx: Context) -> dict:
        db = ctx.db
        today = datetime.fromisoformat(ctx.run_date)
        all_patterns = db.list("Pattern")
        alerts = []
        for p in all_patterns:
            try:
                next_alert = datetime.fromisoformat(p["next_alert_date"])
            except (ValueError, TypeError, KeyError):
                continue
            lead_days = int(p.get("lead_days") or 0)
            window_start = next_alert - timedelta(days=lead_days)
            if window_start <= today <= next_alert + timedelta(days=7):
                alerts.append({
                    "pattern_id": p["pattern_id"],
                    "name": p["name"],
                    "trigger": p["trigger"],
                    "next_alert_date": p["next_alert_date"],
                    "hit_rate": p.get("hit_rate") or "未统计",
                    "applicable_regimes": p.get("applicable_regimes") or "任意",
                    "failure_condition": p.get("failure_condition") or "未声明",
                    "lead_days": lead_days,
                })
        return {"alerts": alerts, "count": len(alerts)}
