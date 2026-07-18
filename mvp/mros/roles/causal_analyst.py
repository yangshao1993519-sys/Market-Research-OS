"""
CausalAnalyst 因果分析员
- 强制限制：不得只给单一路径和绝对结论
- 任务：为重要事件生成主链条 + 至少 1 条替代解释 + 证伪条件
- 每条链的传导路径必须根据事件类型、方向、影响行业做差异化
"""
from __future__ import annotations
from datetime import datetime
from .base import Role, Context


# 事件类型 → 不同传导路径（按市场微观结构区分）
TRANSMISSION_PATHS = {
    "央行/利率": [
        (
            "利率预期变化 → 国债收益率曲线移动 → 成长股/价值股相对定价变化 → 资金在板块间再配置",
            "全球利差变化 → 跨境资本流动 → 汇率波动 → 输入性通胀/通缩压力 → 央行政策响应 → A股风险偏好",
        ),
    ],
    "宏观数据": [
        (
            "数据超/低预期 → 市场对政策路径重新定价 → 利率敏感板块率先反应 → 扩散至全市场",
            "数据修正经济周期判断 → 企业盈利预期上/下修 → 分析师一致预期变化 → 板块轮动",
        ),
        (
            "单一数据扰动 → 不改变趋势判断 → 市场短暂反应后回归原有主线",
        ),
    ],
    "政策监管": [
        (
            "政策信号 → 行业供需格局预期变化 → 机构调仓 → 行业内个股分化 → 扩散至上下游",
            "政策力度与市场预期差 → 政策受益/受损标的重新定价 → 短期波动 → 中期趋势取决于执行",
        ),
    ],
    "地缘冲突": [
        (
            "地缘事件 → 风险溢价跳升 → 避险资产受追捧 → 风险资产承压 → 事件平息后风险偏好修复",
            "供应链扰动预期 → 商品价格波动 → 相关行业成本端变化 → 利润预期修正",
        ),
    ],
    "国际贸易": [
        (
            "贸易政策变化 → 进出口成本重估 → 相关企业利润预期修正 → 行业指数调整 → 汇率二次传导",
            "产业链转移预期 → 中期资本开支方向变化 → 行业竞争格局重塑",
        ),
    ],
    "产业技术": [
        (
            "技术突破 → 行业成本曲线下移 → 先发企业估值重估 → 产业链上下游联动",
            "技术路径分歧 → 不确定性上升 → 资金观望 → 等待催化剂确认方向",
        ),
    ],
    "公司事件": [
        (
            "公司事件 → 个股估值重估 → 同行业可比公司联动 → 行业内资金再配置",
            "事件被市场提前消化 → 靴子落地 → 短期反向波动",
        ),
    ],
}

FALSIFICATION_TEMPLATES = [
    "若 {window} 个交易日内 {entity} 的同向涨跌幅低于 {threshold} 且成交量未放大，则传导链失效",
    "若同期其他 {market} 板块出现与预测方向相反的更显著波动，则因果被更强因素覆盖",
    "若事件发生后 {window} 日内相关行业分析师一致预期未发生 {direction} 修正，则影响有限",
    "若同类型历史事件的胜率低于 40% 则链条降级为'弱相关'",
]

ASSUMPTIONS_POOL = [
    "核心假设：当前市场对该事件定价不足，存在预期差",
    "核心假设：流动性环境不发生方向性变化",
    "核心假设：该事件不被更大级别的宏观变量（如美联储转向）对冲",
    "核心假设：行业基本面趋势与该事件方向一致，不发生背离",
]


class CausalAnalyst(Role):
    name = "CausalAnalyst"
    mandatory_constraint = "不得只给单一路径和绝对结论；禁止使用'必然''确定'等绝对词"

    def run(self, ctx: Context) -> dict:
        db = ctx.db
        events = ctx.get("events") or []
        chains = []
        for i, ev in enumerate(events):
            ev_id = ev["event_id"]
            et = ev.get("event_type", "")

            # 按事件类型取不同传导路径
            paths = TRANSMISSION_PATHS.get(et, TRANSMISSION_PATHS.get("宏观数据"))
            main_path, alt_path = paths[0] if len(paths) >= 2 else (paths[0][0], paths[0][0])

            # 主链条
            main_chain = {
                "chain_id": f"CHAIN-{ev_id}-M",
                "event_ids": ev_id,
                "start_variable": self._start_var(ev),
                "transmission_steps": main_path,
                "target_markets": ev.get("affected_markets") or "未指定",
                "target_industries": ev.get("affected_industries") or "未指定",
                "expected_direction": ev.get("direction") or "不确定",
                "time_lag": ev.get("time_lag") or "1-20个交易日",
                "key_assumptions": ASSUMPTIONS_POOL[i % len(ASSUMPTIONS_POOL)],
                "alternative_explanations": self._alt_reason(ev, i),
                "falsification_conditions": self._falsify(ev, i),
                "evidence": "（待收集历史样本，需按市场状态分组回测）",
                "confidence": 50,
                "version": "v0.1",
                "status": "验证中",
            }
            # 替代链
            alt_path_text = alt_path if alt_path != main_path else paths[0][-1] if len(paths[0]) > 1 else "事件已提前被市场消化 → 短期反应有限 → 回归原有主线"
            alt_chain = {
                **main_chain,
                "chain_id": f"CHAIN-{ev_id}-A1",
                "transmission_steps": alt_path_text,
                "key_assumptions": ASSUMPTIONS_POOL[(i + 2) % len(ASSUMPTIONS_POOL)],
                "alternative_explanations": "（本条为替代解释，对主链条构成竞争）",
                "confidence": 30,
            }
            db.insert("CausalChain", main_chain)
            db.insert("CausalChain", alt_chain)
            chains.extend([main_chain, alt_chain])
        return {"causal_chains": chains, "count": len(chains)}

    def _start_var(self, ev: dict) -> str:
        et = ev.get("event_type", "")
        mapping = {
            "宏观数据": "宏观经济预期差",
            "央行/利率": "货币政策与流动性",
            "政策监管": "监管政策不确定性",
            "国际贸易": "贸易条件与汇率",
            "地缘冲突": "地缘风险溢价",
            "产业技术": "产业技术变革",
            "公司事件": "公司基本面事件",
            "资金流动": "资金流向与配置",
            "市场结构": "市场微观结构",
            "周期日历": "日历效应与季节性",
        }
        base = mapping.get(et, "")
        fact = ev.get("fact_summary", "")
        if base and fact:
            return f"{base}：{fact[:25]}"
        return base or fact[:30]

    def _alt_reason(self, ev: dict, idx: int) -> str:
        reasons = [
            f"市场已提前消化该信息——如果未来{ev.get('time_lag','N个交易日')}内相关资产价格无明显反应，则此条解释成立",
            "事件影响被更大级别的宏观变量（如全球风险偏好、美联储政策路径）所覆盖",
            "该事件短期虽有方向性影响，但中期可能因政策对冲而反转",
            "数据可能是一次性的，不改变市场对趋势的判断",
        ]
        return reasons[idx % len(reasons)]

    def _falsify(self, ev: dict, idx: int) -> str:
        direction = {"正向": "上调", "负向": "下调", "不确定": "调整"}.get(
            ev.get("direction", ""), "调整"
        )
        templ = FALSIFICATION_TEMPLATES[idx % len(FALSIFICATION_TEMPLATES)]
        return templ.format(
            window=ev.get("time_lag", "5").split("-")[0] if "-" in str(ev.get("time_lag", "")) else "3",
            entity=ev.get("affected_industries") or ev.get("affected_assets") or "目标",
            threshold="1.5%",
            market=ev.get("affected_markets") or "全市场",
            direction=direction,
        )
