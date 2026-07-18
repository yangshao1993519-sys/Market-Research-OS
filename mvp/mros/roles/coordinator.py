"""
ResearchCoordinator 研究主管
- 任务：按 5 维度评分（影响范围/可验证性/时效性/知识增量/决策相关性），每项 0-2 分
- 强制限制：每日最多 3 个问题进入深度研究
"""
from __future__ import annotations
from .base import Role, Context


class ResearchCoordinator(Role):
    name = "ResearchCoordinator"
    mandatory_constraint = "每日最多 3 个问题进入深度研究"

    DIMENSIONS = ["影响范围", "可验证性", "时效性", "知识增量", "决策相关性"]

    def run(self, ctx: Context) -> dict:
        events = ctx.get("events") or []
        chains = ctx.get("causal_chains") or []

        # 候选问题：每个主因果链生成一个候选研究问题
        candidates = []
        for c in chains:
            if not c["chain_id"].endswith("-M"):
                continue
            # MVP 阶段使用固定打分；真实场景由 LLM 评分
            scores = {
                "影响范围": 2 if c.get("target_markets") and c["target_markets"] != "未指定" else 1,
                "可验证性": 2,
                "时效性": 1,
                "知识增量": 1,
                "决策相关性": 1,
            }
            total = sum(scores.values())
            candidates.append({
                "question_id": f"H-{c['chain_id']}",
                "based_on_chain": c["chain_id"],
                "question": f"是否验证：{c['start_variable']} → {c['target_industries']}（{c['expected_direction']}）",
                "expected_direction": c.get("expected_direction", "不确定"),
                "scores": scores,
                "total": total,
            })

        # 排序并只保留前 3
        candidates.sort(key=lambda x: x["total"], reverse=True)
        selected = candidates[:3]
        deferred = candidates[3:]

        # 落入 Hypothesis 表
        for q in selected:
            q["hypothesis_id"] = q.pop("question_id")
            q["chain_id"] = q.pop("based_on_chain")
            q["question"] = q.pop("question")
            q["applicable_regimes"] = "任意"
            q["conditions"] = "见关联因果链的 key_assumptions"
            q["expected_result"] = q.pop("expected_direction", "不确定")
            q["observation_window"] = "1-20个交易日"
            q["metrics"] = "胜率/赔率/超额收益/回撤"
            q["falsification_condition"] = "见关联因果链的 falsification_conditions"
            q["cumulative_hits"] = "0"
            q["cumulative_misses"] = "0"
            q["status"] = "待研究"
            q["version"] = "v0.1"
            q.pop("scores")
            q.pop("total")
            ctx.db.insert("Hypothesis", q)

        return {
            "research_queue": selected,
            "deferred": deferred,
            "selection_rationale": f"从 {len(candidates)} 个候选中选取得分最高的 {len(selected)} 个",
        }
