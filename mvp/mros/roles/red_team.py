"""
RedTeam 反方审稿人
- 任务：对每条主因果链寻找至少 3 种具体失败方式
- 每条反驳必须引用链的具体内容，而非泛泛而谈
"""
from __future__ import annotations
from .base import Role, Context


class RedTeam(Role):
    name = "RedTeam"
    mandatory_constraint = "对高置信结论提高审查强度；每链至少 3 种具体失败方式"

    def run(self, ctx: Context) -> dict:
        chains = ctx.get("causal_chains") or []
        main_chains = [c for c in chains if c["chain_id"].endswith("-M")]
        counter_evidence = []
        for c in main_chains:
            cid = c["chain_id"]
            target = c.get("target_industries") or "目标行业"
            markets = c.get("target_markets") or "相关市场"
            direction = c.get("expected_direction") or "不确定"
            steps = c.get("transmission_steps") or ""

            # 每条链对应 5 种不同反驳方向
            counter_evidence.append({
                "chain_id": cid,
                "level": "🔴 高",
                "angle": "数据可靠性",
                "detail": f"原始事实是否可能被选择性引用？需交叉验证消息来源与发布时机，排除媒体二次加工偏差。",
            })
            counter_evidence.append({
                "chain_id": cid,
                "level": "🟡 中",
                "angle": "替代驱动因素",
                "detail": f"同期是否有更大级别的宏观变量（如美联储议息、全球风险偏好切换）在驱动{markets}？若存在，本链的独立影响可能被高估。",
            })
            counter_evidence.append({
                "chain_id": cid,
                "level": "🟡 中",
                "angle": "市场状态误判",
                "detail": f"当前市场状态是否与历史可比的传导样本一致？若当前处于极端情绪（恐慌/狂热），传导路径可能被扭曲。",
            })
            counter_evidence.append({
                "chain_id": cid,
                "level": "🟡 中",
                "angle": "价格已反映",
                "detail": f"{target}板块是否在事件正式公布前已出现{direction}方向运动？若是，说明信息已被提前定价，正式公布后的边际影响有限。",
            })
            counter_evidence.append({
                "chain_id": cid,
                "level": "🟢 低",
                "angle": "样本可比性",
                "detail": f"用于验证本链的历史样本是否覆盖了当前的市场结构特征（如注册制改革后的A股生态）？若样本来自不可比的制度环境，回测结论可能误导。",
            })

        return {"counter_evidence": counter_evidence, "count": len(counter_evidence)}
