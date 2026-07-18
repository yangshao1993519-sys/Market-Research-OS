"""
ResearchCoordinator 研究主管
- 任务：按 5 维度评分，每项 0-2 分，挑出前 3
- P1 优化：动态评分（基于事件属性而非固定值）、去重、问题文本截断
"""
from __future__ import annotations
from .base import Role, Context


class ResearchCoordinator(Role):
    name = "ResearchCoordinator"
    mandatory_constraint = "每日最多 3 个问题进入深度研究"

    def run(self, ctx: Context) -> dict:
        db = ctx.db
        events = ctx.get("events") or []
        chains = ctx.get("causal_chains") or []

        # 收集已有所有假设的问题文本，用于去重
        existing_hyps = db.list("Hypothesis")
        existing_questions = set(h.get("question", "") for h in existing_hyps)

        candidates = []
        for c in chains:
            if not c["chain_id"].endswith("-M"):
                continue

            # ===== 五维动态评分 =====
            ev = self._matching_event(c, events)

            # 1. 影响范围：目标市场越广分越高
            markets = (c.get("target_markets") or "").lower()
            scope_score = 0
            if any(m in markets for m in ("美股", "港股", "a股")) and any(m in markets for m in ("债券", "商品", "外汇")):
                scope_score = 2
            elif any(m in markets for m in ("美股", "港股", "a股")):
                scope_score = 1

            # 2. 可验证性：有时滞 + 有明确行业 → 可验证
            lag = c.get("time_lag", "")
            industry = c.get("target_industries", "")
            verif_score = 2 if (lag and industry and "未知" not in lag) else 1

            # 3. 时效性：时滞越短越紧迫
            lag_days = self._parse_lag_days(lag)
            time_score = 2 if lag_days <= 5 else (1 if lag_days <= 20 else 0)

            # 4. 知识增量：来源评级越高 → 信息越可靠
            sg = (ev.get("source_grade", "") if ev else "") if ev else ""
            knowledge_score = 2 if "A-" in sg else (1 if "B-" in sg else 0)

            # 5. 决策相关性：方向明确 + 置信度 >= 50
            direction = c.get("expected_direction", "不确定")
            conf = int(c.get("confidence", 0))
            decision_score = 2 if (direction in ("正向", "负向") and conf >= 50) else 1

            total = scope_score + verif_score + time_score + knowledge_score + decision_score

            # 构建问题文本（截断过长内容）
            start_var = (c.get("start_variable") or "")[:40]
            industries = (c.get("target_industries") or "")[:30]
            direction = c.get("expected_direction", "不确定")

            candidates.append({
                "question_id": f"H-{c['chain_id']}",
                "based_on_chain": c["chain_id"],
                "question": f"验证：{start_var} → {industries}（{direction}）",
                "expected_direction": direction,
                "scores": {
                    "影响范围": scope_score, "可验证性": verif_score,
                    "时效性": time_score, "知识增量": knowledge_score,
                    "决策相关性": decision_score,
                },
                "total": total,
            })

        # 排序并去重后保留前 3
        candidates.sort(key=lambda x: x["total"], reverse=True)
        selected = []
        seen_q = set()
        for c in candidates:
            q_text = c["question"]
            if q_text in seen_q or q_text in existing_questions:
                continue
            seen_q.add(q_text)
            selected.append(c)
            if len(selected) >= 3:
                break
        deferred = [c for c in candidates if c not in selected]

        # 统计主动降级：与已有问题重复的
        dupes = sum(1 for c in candidates if c["question"] in existing_questions)
        dup_note = f"；{dupes} 个与已有问题重复被自动跳过" if dupes > 0 else ""

        # 写入 Hypothesis 表
        for q in selected:
            q["hypothesis_id"] = q.pop("question_id")
            q["chain_id"] = q.pop("based_on_chain")
            q["applicable_regimes"] = "任意"
            q["conditions"] = "见关联因果链"
            q["expected_result"] = q.pop("expected_direction", "不确定")
            q["observation_window"] = "1-20个交易日"
            q["metrics"] = "胜率/赔率/超额收益/回撤"
            q["falsification_condition"] = "见关联因果链的证伪条件"
            q["cumulative_hits"] = "0"
            q["cumulative_misses"] = "0"
            q["status"] = "待研究"
            q["version"] = "v0.1"
            q.pop("scores", None)
            q.pop("total", None)
            db.insert("Hypothesis", q)

        # 反馈选中问题的评分详情
        score_detail = "; ".join(
            f"{q['hypothesis_id']} = {q.get('question','')[:30]}" for q in selected
        ) if selected else "无候选问题"

        return {
            "research_queue": selected,
            "deferred_count": len(deferred),
            "selection_rationale": (
                f"从 {len(candidates)} 个候选中按五维评分选 {len(selected)} 个{dup_note}。"
                f"评分详情：{score_detail}"
            ),
        }

    @staticmethod
    def _matching_event(chain: dict, events: list[dict]) -> dict | None:
        eid = chain.get("event_ids", "")
        for e in events:
            if e.get("event_id") == eid:
                return e
        return None

    @staticmethod
    def _parse_lag_days(lag: str) -> int:
        """把 '1-5个交易日' 解析为 5"""
        import re
        m = re.search(r"(\d+)", str(lag).split("-")[-1] if "-" in str(lag) else str(lag))
        return int(m.group(1)) if m else 99
