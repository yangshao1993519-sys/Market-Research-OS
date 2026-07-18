"""
ReportEditor 报告编辑
- 任务：把当日产出汇总为结构化日报（Markdown）
- 专业排版：摘要区 → 事实清单表格 → 因果链详述 → 反方审稿 → 证据状态 → 规律提醒 → 人工队列
"""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
from jinja2 import Template
from .base import Role, Context

REPORT_TEMPLATE = """# Market Research OS 每日研究报告
## {{ run_date }}

<p align="right"><sub>系统版本 v0.1 · 生成时间 {{ generated_at }} · AI 辅助生成，高影响结论须人工确认</sub></p>

---

## 一、执行摘要

> **{{ summary_text }}**
>
> 本日生成 **{{ n_events }}** 条结构化事件、**{{ n_chains }}** 条因果链（含 **{{ n_alt }}** 条替代解释）、**{{ n_questions }}** 个待验证研究问题。当前有 **{{ n_alerts }}** 条规律处于提醒窗口。

| 指标 | 数值 |
|:---|---:|
| 新增事件 | {{ n_events }} |
| 主因果链 | {{ n_chains // 2 }} |
| 替代解释 | {{ n_alt }} |
| 研究问题 | {{ n_questions }} |
| 规律提醒 | {{ n_alerts }} |
| 待人工判断 | {{ n_questions }} |

---

## 二、今日关键事件

{% for e in events -%}
### {{ loop.index }}. {{ e.fact_summary[:60] }}{% if e.fact_summary|length > 60 %}…{% endif %}

<div class="event-meta">

| 属性 | 内容 |
|:---|:---|
| **事件编号** | `{{ e.event_id }}` |
| **事件类型** | {{ e.event_type }} |
| **发生时间** | {{ e.occurred_at }} |
| **信息来源** | {{ e.source }} |
| **来源评级** | {{ e.source_grade }} |
| **影响方向** | {{ e.direction }}{% if e.direction == "正向" %} ▲{% elif e.direction == "负向" %} ▼{% endif %} |
| **预期时滞** | {{ e.time_lag }} |
| **影响市场** | {{ e.affected_markets }} |
| **影响行业/资产** | {{ e.affected_industries or e.affected_assets or "—" }} |
| **事实摘要** | {{ e.fact_summary }} |
{% if e.unknowns and e.unknowns != "暂无" -%}
| **待确认** | {{ e.unknowns }} |
{%- endif %}

</div>

{% endfor -%}

---

## 三、因果链分析

{% for c in main_chains -%}
### 3.{{ loop.index }} {{ c.start_variable }}

#### 主链条 · {{ c.chain_id }}

```
{{ c.transmission_steps | replace("→", "  →  ") }}
```

| 维度 | 内容 |
|:---|:---|
| **起点变量** | {{ c.start_variable }} |
| **传导路径** | {{ c.transmission_steps }} |
| **目标市场** | {{ c.target_markets }} |
| **目标行业** | {{ c.target_industries }} |
| **预期方向** | {{ c.expected_direction }}{% if c.expected_direction == "正向" %} ▲ 看多{% elif c.expected_direction == "负向" %} ▼ 看空{% endif %} |
| **预期时滞** | {{ c.time_lag }} |
| **置信度** | {{ c.confidence }}/100 |
| **关键假设** | {{ c.key_assumptions }} |

> **证伪条件**：{{ c.falsification_conditions }}

{% endfor -%}

---

## 四、替代解释

{% for c in alt_chains -%}
### 4.{{ loop.index }} {{ c.chain_id }}

```
{{ c.transmission_steps | replace("→", "  →  ") }}
```

- **核心逻辑**：{{ c.key_assumptions }}
- **置信度**：{{ c.confidence }}/100
- **提示**：{{ c.alternative_explanations }}

{% endfor -%}

---

## 五、反方审稿

> *Red Team Review —— 对每条主结论的独立挑战*

{% for ce in counter_evidence -%}
- **{{ ce.level }} {{ ce.angle }}** `{{ ce.chain_id }}`：{{ ce.detail }}

{% endfor -%}

---

## 六、证据与验证状态

| 验证编号 | 关联假设 | 当前状态 | 方法 | 样本 | 结论 |
|:---|:---|:---|:---|:---|:---|
{% for v in validations -%}
| `{{ v.validation_id }}` | `{{ v.hypothesis_id }}` | {{ v.result }} | {{ v.limitations[:20] }}{% if v.limitations|length > 20 %}…{% endif %} | n={{ v.sample_size }} | {{ v.conclusion }} |
{% endfor -%}

---

## 七、规律提醒

{% if alerts -%}
| 规律名称 | 触发条件 | 提醒日期 | 提前天数 | 历史命中率 | 适用状态 | 失效条件 |
|:---|:---|:---|:---|:---|:---|:---|
{% for a in alerts -%}
| {{ a.name }} | {{ a.trigger }} | {{ a.next_alert_date }} | {{ a.lead_days }}天 | {{ a.hit_rate or '未统计' }} | {{ a.applicable_regimes }} | {{ a.failure_condition[:25] }}{% if a.failure_condition|length > 25 %}…{% endif %} |
{% endfor -%}

{% else -%}
> ✅ 未来 30 天内无活跃规律窗口。

{% endif -%}

---

## 八、今日研究问题

{% for q in research_queue -%}
### 问题 {{ loop.index }}：{{ q.question }}

| 维度 | 内容 |
|:---|:---|
| **假设编号** | `{{ q.hypothesis_id }}` |
| **观测周期** | {{ q.get('observation_window', '待定') }} |
| **评价指标** | {{ q.get('metrics', '胜率/赔率/超额收益/回撤') }} |
| **证伪条件** | {{ q.get('falsification_condition', '待定义') }} |
| **当前状态** | {{ q.get('status', '待研究') }} |

{% endfor -%}
> **筛选说明**：{{ selection_rationale }}

---

## 九、人工判断队列

{% for q in research_queue -%}
- **`HJ-{{ loop.index }}`**：{{ q.question }}
  - AI 初步判断：证据不足以形成明确方向，建议人工审核关键假设。
  - 需要人判断的核心：**该传导链在当前市场状态下是否具有足够的逻辑与经济合理性？**

{% endfor -%}
> ⚠️ 以上问题的最终判断须由人工完成。AI 输出仅供研究参考，不构成决策指令。

---

## 十、下一步行动

- [ ] **人工审核**今日 {{ n_questions }} 个研究问题，确认或否决关键假设
- [ ] **证据补充**为每条主因果链收集至少 2 个可验证的观测指标
- [ ] **Red Team 回应**评估反方审稿中标记为 🔴 高优先级的反驳点
- [ ] **决策记录**在 Excel 工作台「决策与复盘」中记录今日判断

---

<p align="center"><sub>— Market Research OS v0.1 —</sub></p>
<p align="center"><sub>⚠️ 本报告用于组织研究、管理证据和提升决策过程质量，不构成投资建议。历史统计和规律提醒均可能失效。</sub></p>
"""


class ReportEditor(Role):
    name = "ReportEditor"
    mandatory_constraint = "不得隐藏证据等级和不确定性"

    def run(self, ctx: Context) -> dict:
        events = ctx.get("events") or []
        chains = ctx.get("causal_chains") or []
        main_chains = [c for c in chains if c["chain_id"].endswith("-M")]
        alt_chains = [c for c in chains if not c["chain_id"].endswith("-M")]
        validations = ctx.get("validation_records") or []
        alerts = ctx.get("alerts") or []
        queue = ctx.get("research_queue") or []
        counter = ctx.get("counter_evidence") or []

        # 构建摘要
        if events:
            first_ev = events[0]
            summary_text = f"核心关注：{first_ev.get('fact_summary','无')[:80]}"
        else:
            summary_text = "今日无新增关键事件。"

        tpl = Template(REPORT_TEMPLATE, trim_blocks=True, lstrip_blocks=True)
        md = tpl.render(
            run_date=ctx.run_date,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            summary_text=summary_text,
            n_events=len(events),
            n_chains=len(chains),
            n_alt=len(alt_chains),
            n_questions=len(queue),
            n_alerts=len(alerts),
            events=events,
            main_chains=main_chains,
            alt_chains=alt_chains,
            validations=validations,
            alerts=alerts,
            research_queue=queue,
            counter_evidence=counter,
            selection_rationale=ctx.upstream.get("selection_rationale", "从候选中按影响范围、可验证性、时效性、知识增量、决策相关性五维评分筛选。"),
        )

        out_dir = Path(ctx.upstream.get("report_dir", "data/reports"))
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"daily_{ctx.run_date}.md"
        out_path.write_text(md, encoding="utf-8")
        return {"daily_report": str(out_path), "markdown": md}
