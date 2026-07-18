"""
KnowledgeLifecycleManager 知识生命周期管理员
- 任务：处理 Human 反馈，更新因果链/规律/假设的版本与状态
- MVP 阶段：接受 judgment 入参，更新 hypothesis 状态
"""
from __future__ import annotations
from datetime import datetime
from .base import Role, Context


class KnowledgeLifecycleManager(Role):
    name = "KnowledgeLifecycleManager"
    mandatory_constraint = "旧结论不能被新版本静默覆盖"

    def run(self, ctx: Context) -> dict:
        db = ctx.db
        judgments = ctx.get("human_judgments") or []
        updates = []
        for j in judgments:
            hyp_id = j.get("hypothesis_id")
            if not hyp_id:
                continue
            hyp = db.get("Hypothesis", hyp_id)
            if not hyp:
                continue
            decision = j.get("decision_needed", "").lower()
            if "确认" in j.get("human_conclusion", "") or "保留" in j.get("human_conclusion", ""):
                hyp["status"] = "验证中"
            elif "否决" in j.get("human_conclusion", "") or "暂停" in j.get("human_conclusion", ""):
                hyp["status"] = "暂停"
            elif "降级" in j.get("human_conclusion", ""):
                hyp["status"] = "条件有效"
            hyp["version"] = f"v{int(hyp.get('version','v0').lstrip('v') or 0)+1}"
            db.insert("Hypothesis", hyp)
            updates.append({"hypothesis_id": hyp_id, "new_status": hyp["status"], "new_version": hyp["version"]})
        return {"updated_versions": updates}
