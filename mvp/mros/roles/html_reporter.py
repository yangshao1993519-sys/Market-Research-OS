"""
HTML 专业财经新闻风格日报生成器
风格参考：Bloomberg Terminal + 财新 + 华尔街见闻
- 自适应新闻卡片
- 财务级数据表
- 因果链可视化
- 风险等级色标
"""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
from jinja2 import Template
from .base import Role, Context

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Market Research OS 每日研究报告 · {{ run_date }}</title>
<style>
  :root {
    --bg: #f5f6f8;
    --card: #ffffff;
    --text: #1a1a2e;
    --text-secondary: #5a5f7a;
    --accent: #c9a84c;
    --accent-dark: #8b7332;
    --red: #d94040;
    --green: #1a8040;
    --blue: #2563eb;
    --border: #e2e4e9;
    --header-bg: #1a1a2e;
    --header-text: #e8e9f0;
    --risk-high: #d94040;
    --risk-mid: #d97706;
    --risk-low: #059669;
    --shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
    --shadow-lg: 0 4px 16px rgba(0,0,0,0.08);
  }
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Helvetica Neue", Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.7;
    font-size: 15px;
  }

  /* ============ HEADER ============ */
  .header {
    background: var(--header-bg);
    color: var(--header-text);
    padding: 28px 40px 24px;
  }
  .header-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 20px;
  }
  .header-brand {
    font-size: 13px;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 4px;
  }
  .header h1 {
    font-size: 28px;
    font-weight: 700;
    letter-spacing: 0.02em;
  }
  .header-meta {
    text-align: right;
    font-size: 12px;
    color: rgba(232,233,240,0.6);
    line-height: 1.8;
  }
  .header-stats {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 0;
    border-top: 1px solid rgba(255,255,255,0.1);
    padding-top: 18px;
  }
  .stat-item {
    text-align: center;
    border-right: 1px solid rgba(255,255,255,0.08);
  }
  .stat-item:last-child { border-right: none; }
  .stat-value {
    font-size: 26px;
    font-weight: 700;
    line-height: 1.2;
  }
  .stat-label {
    font-size: 11px;
    color: rgba(232,233,240,0.5);
    margin-top: 4px;
    letter-spacing: 0.05em;
  }
  .stat-value.up { color: var(--green); }
  .stat-value.down { color: var(--red); }

  /* ============ MAIN CONTENT ============ */
  .container {
    max-width: 1100px;
    margin: 0 auto;
    padding: 32px 24px;
  }

  /* ============ SECTION HEADERS ============ */
  .section {
    margin-bottom: 40px;
  }
  .section-title {
    font-size: 18px;
    font-weight: 700;
    color: var(--text);
    padding-bottom: 10px;
    border-bottom: 2px solid var(--text);
    margin-bottom: 20px;
    letter-spacing: 0.03em;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .section-title .num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    background: var(--text);
    color: #fff;
    border-radius: 4px;
    font-size: 13px;
    font-weight: 700;
  }

  /* ============ SUMMARY BANNER ============ */
  .summary-banner {
    background: var(--card);
    border-left: 4px solid var(--accent);
    padding: 20px 24px;
    margin-bottom: 32px;
    border-radius: 4px;
    box-shadow: var(--shadow);
  }
  .summary-banner .lead {
    font-size: 17px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 6px;
  }
  .summary-banner .sub {
    font-size: 13px;
    color: var(--text-secondary);
  }

  /* ============ EVENT CARD ============ */
  .event-card {
    background: var(--card);
    border-radius: 6px;
    padding: 24px 28px;
    margin-bottom: 18px;
    box-shadow: var(--shadow);
    border-top: 3px solid var(--accent);
    transition: box-shadow 0.2s;
  }
  .event-card:hover { box-shadow: var(--shadow-lg); }
  .event-card.macro { border-top-color: #2563eb; }
  .event-card.central-bank { border-top-color: #7c3aed; }
  .event-card.policy { border-top-color: #059669; }
  .event-card.geopolitics { border-top-color: #d94040; }
  .event-card.trade { border-top-color: #d97706; }
  .event-card.company { border-top-color: #6b7280; }
  .event-card .event-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 16px;
  }
  .event-card .event-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--text);
    flex: 1;
  }
  .event-card .event-badges {
    display: flex;
    gap: 8px;
    flex-shrink: 0;
  }
  .badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 3px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .badge.direction-up { background: #e6f4ec; color: var(--green); }
  .badge.direction-down { background: #fde8e8; color: var(--red); }
  .badge.direction-neutral { background: #f3f4f6; color: #6b7280; }
  .badge.source-A { background: #dbeafe; color: #1e40af; }
  .badge.source-B { background: #f3f4f6; color: #4b5563; }
  .event-meta-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  .event-meta-table td {
    padding: 5px 12px 5px 0;
    vertical-align: top;
  }
  .event-meta-table td:first-child {
    color: var(--text-secondary);
    white-space: nowrap;
    font-weight: 500;
    width: 90px;
  }
  .event-fact {
    background: #f9fafb;
    padding: 12px 16px;
    border-radius: 4px;
    margin-top: 12px;
    font-size: 13px;
    color: var(--text);
    border-left: 3px solid var(--accent);
  }
  .event-fact .label {
    font-weight: 600;
    color: var(--accent-dark);
    font-size: 11px;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }

  /* ============ CAUSAL CHAIN ============ */
  .chain-card {
    background: var(--card);
    border-radius: 6px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: var(--shadow);
  }
  .chain-title {
    font-size: 15px;
    font-weight: 700;
    color: var(--blue);
    margin-bottom: 14px;
    font-family: "SF Mono", "Fira Code", "Courier New", monospace;
  }
  .chain-flow {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 4px;
    margin-bottom: 18px;
    font-size: 13px;
    font-weight: 500;
  }
  .chain-step {
    background: #eff6ff;
    color: #1e40af;
    padding: 4px 12px;
    border-radius: 4px;
    white-space: nowrap;
  }
  .chain-arrow {
    color: #93c5fd;
    font-weight: 700;
    font-size: 16px;
  }
  .chain-meta {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
    font-size: 13px;
  }
  .chain-meta .meta-item {
    display: flex;
    gap: 8px;
  }
  .chain-meta .meta-key {
    color: var(--text-secondary);
    font-weight: 500;
    min-width: 80px;
  }
  .chain-meta .meta-val { color: var(--text); }
  .chain-confidence {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 3px;
    font-weight: 700;
    font-size: 12px;
  }
  .confidence-50 { background: #fef3c7; color: #92400e; }
  .confidence-30 { background: #fee2e2; color: #991b1b; }
  .falsify-box {
    background: #fef2f2;
    border: 1px solid #fecaca;
    border-radius: 4px;
    padding: 12px 16px;
    margin-top: 12px;
    font-size: 13px;
    color: #991b1b;
  }
  .falsify-box::before {
    content: "⚠ 证伪条件 ";
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.05em;
    display: block;
    margin-bottom: 4px;
  }

  /* ============ ALTERNATIVE / RED TEAM ============ */
  .alt-card {
    background: #fafbfc;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 18px 22px;
    margin-bottom: 12px;
  }
  .alt-card .alt-label {
    font-size: 11px;
    font-weight: 700;
    color: var(--text-secondary);
    letter-spacing: 0.06em;
    margin-bottom: 6px;
  }
  .red-team-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 10px;
  }
  .red-item {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 12px 16px;
    font-size: 13px;
    display: flex;
    gap: 10px;
    align-items: flex-start;
  }
  .red-item .level {
    flex-shrink: 0;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-top: 6px;
  }
  .level-high { background: var(--risk-high); }
  .level-mid { background: var(--risk-mid); }
  .level-low { background: var(--risk-low); }

  /* ============ TABLES (Validation & Pattern) ============ */
  .data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    background: var(--card);
    border-radius: 6px;
    overflow: hidden;
    box-shadow: var(--shadow);
  }
  .data-table thead {
    background: #1a1a2e;
    color: #e8e9f0;
  }
  .data-table th {
    padding: 10px 14px;
    text-align: left;
    font-weight: 600;
    font-size: 11px;
    letter-spacing: 0.05em;
  }
  .data-table td {
    padding: 10px 14px;
    border-bottom: 1px solid var(--border);
  }
  .data-table tbody tr:hover { background: #f9fafb; }
  .data-table .status-support { color: var(--green); font-weight: 600; }
  .data-table .status-reject { color: var(--red); font-weight: 600; }
  .data-table .status-partial { color: var(--risk-mid); font-weight: 600; }

  /* ============ RESEARCH QUESTIONS ============ */
  .question-card {
    background: var(--card);
    border-radius: 6px;
    padding: 20px 24px;
    margin-bottom: 14px;
    box-shadow: var(--shadow);
    border-left: 3px solid var(--blue);
  }
  .question-card .q-num {
    font-size: 11px;
    font-weight: 700;
    color: var(--blue);
    letter-spacing: 0.06em;
    margin-bottom: 4px;
  }
  .question-card .q-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--text);
    margin-bottom: 12px;
  }
  .question-meta {
    display: flex;
    gap: 24px;
    font-size: 12px;
    color: var(--text-secondary);
  }

  /* ============ JUDGMENT QUEUE ============ */
  .judgment-item {
    background: #fffbeb;
    border: 1px solid #fde68a;
    border-radius: 6px;
    padding: 16px 20px;
    margin-bottom: 10px;
    font-size: 14px;
  }
  .judgment-item .hj-label {
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.06em;
    color: #92400e;
    margin-bottom: 6px;
  }
  .judgment-item .ai-note {
    font-size: 12px;
    color: var(--text-secondary);
    margin-top: 8px;
    font-style: italic;
  }

  /* ============ ACTION ITEMS ============ */
  .action-list {
    list-style: none;
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }
  .action-list li {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 16px 20px;
    font-size: 14px;
    display: flex;
    align-items: center;
    gap: 12px;
    box-shadow: var(--shadow);
  }
  .action-list li .checkbox {
    width: 20px;
    height: 20px;
    border: 2px solid #cbd5e1;
    border-radius: 3px;
    flex-shrink: 0;
  }

  /* ============ FOOTER ============ */
  .footer {
    background: var(--header-bg);
    color: rgba(232,233,240,0.5);
    text-align: center;
    padding: 28px 24px;
    font-size: 12px;
    line-height: 1.8;
    margin-top: 40px;
  }
  .footer strong { color: var(--accent); }

  /* ============ RESPONSIVE ============ */
  @media (max-width: 768px) {
    .header-stats { grid-template-columns: repeat(3, 1fr); gap: 12px; }
    .action-list { grid-template-columns: 1fr; }
    .header { padding: 20px; }
    .header h1 { font-size: 22px; }
  }
</style>
</head>
<body>

<!-- ============ HEADER ============ -->
<div class="header">
  <div class="header-top">
    <div>
      <div class="header-brand">Market Research OS</div>
      <h1>每日研究报告</h1>
    </div>
    <div class="header-meta">
      {{ run_date }}<br>
      生成时间 {{ generated_at }}<br>
      系统版本 v0.1
    </div>
  </div>
  <div class="header-stats">
    <div class="stat-item">
      <div class="stat-value">{{ n_events }}</div>
      <div class="stat-label">新增事件</div>
    </div>
    <div class="stat-item">
      <div class="stat-value">{{ n_main_chains }}</div>
      <div class="stat-label">主因果链</div>
    </div>
    <div class="stat-item">
      <div class="stat-value">{{ n_alt_chains }}</div>
      <div class="stat-label">替代解释</div>
    </div>
    <div class="stat-item">
      <div class="stat-value">{{ n_questions }}</div>
      <div class="stat-label">研究问题</div>
    </div>
    <div class="stat-item">
      <div class="stat-value">{{ n_alerts }}</div>
      <div class="stat-label">规律提醒</div>
    </div>
    <div class="stat-item">
      <div class="stat-value">{{ n_questions }}</div>
      <div class="stat-label">待人工判断</div>
    </div>
  </div>
</div>

<div class="container">

<!-- ============ 一、执行摘要 ============ -->
<div class="summary-banner">
  <div class="lead">{{ summary_text }}</div>
  <div class="sub">本日系统完成 {{ n_events }} 条事件结构化处理，生成 {{ n_main_chains }} 条因果链及同等数量的替代解释，筛选出 {{ n_questions }} 个待验证研究问题。当前 {{ n_alerts }} 条规律处于提醒窗口。</div>
</div>

<!-- ============ 二、今日关键事件 ============ -->
<div class="section">
  <div class="section-title"><span class="num">一</span> 今日关键事件</div>
  {% for e in events %}
  <div class="event-card {{ e.event_type_class }}">
    <div class="event-header">
      <div class="event-title">{{ e.fact_summary }}</div>
      <div class="event-badges">
        <span class="badge direction-{{ e.direction_class }}">{{ e.direction_icon }} {{ e.direction }}</span>
        <span class="badge source-{{ e.source_grade_class }}">{{ e.source_grade }}</span>
      </div>
    </div>
    <table class="event-meta-table">
      <tr><td>事件编号</td><td><code>{{ e.event_id }}</code></td><td>事件类型</td><td>{{ e.event_type }}</td></tr>
      <tr><td>发生时间</td><td>{{ e.occurred_at }}</td><td>信息来源</td><td>{{ e.source }}</td></tr>
      <tr><td>影响市场</td><td>{{ e.affected_markets }}</td><td>影响行业</td><td>{{ e.affected_industries or e.affected_assets or "—" }}</td></tr>
      <tr><td>预期时滞</td><td>{{ e.time_lag }}</td><td>待确认</td><td>{{ e.unknowns or "暂无" }}</td></tr>
    </table>
    <div class="event-fact">
      <span class="label">事实摘要</span><br>
      {{ e.fact_summary }}
    </div>
  </div>
  {% endfor %}
</div>

<!-- ============ 三、因果链分析 ============ -->
<div class="section">
  <div class="section-title"><span class="num">二</span> 因果链分析</div>
  {% for c in main_chains %}
  <div class="chain-card">
    <div class="chain-title">{{ c.chain_id }}  ·  {{ c.start_variable }}</div>
    <div class="chain-flow">
      {% for step in c.transmission_steps_list -%}
      {% if not loop.first %}<span class="chain-arrow">→</span>{% endif %}
      <span class="chain-step">{{ step }}</span>
      {%- endfor %}
    </div>
    <div class="chain-meta">
      <div class="meta-item"><span class="meta-key">目标市场</span><span class="meta-val">{{ c.target_markets }}</span></div>
      <div class="meta-item"><span class="meta-key">目标行业</span><span class="meta-val">{{ c.target_industries }}</span></div>
      <div class="meta-item"><span class="meta-key">预期方向</span><span class="meta-val">{{ c.direction_icon }} {{ c.expected_direction }}</span></div>
      <div class="meta-item"><span class="meta-key">预期时滞</span><span class="meta-val">{{ c.time_lag }}</span></div>
      <div class="meta-item"><span class="meta-key">置信度</span><span class="meta-val"><span class="chain-confidence confidence-{{ c.confidence }}">{{ c.confidence }}/100</span></span></div>
      <div class="meta-item"><span class="meta-key">关键假设</span><span class="meta-val">{{ c.key_assumptions }}</span></div>
    </div>
    <div class="falsify-box">{{ c.falsification_conditions }}</div>
  </div>
  {% endfor %}
</div>

<!-- ============ 四、替代解释 ============ -->
<div class="section">
  <div class="section-title"><span class="num">三</span> 替代解释</div>
  {% for c in alt_chains %}
  <div class="alt-card">
    <div class="alt-label">{{ c.chain_id }} · 置信度 {{ c.confidence }}/100</div>
    <div class="chain-flow" style="margin-bottom:8px;">
      {% for step in c.transmission_steps_list -%}
      {% if not loop.first %}<span class="chain-arrow">→</span>{% endif %}
      <span class="chain-step" style="background:#fef3c7;color:#92400e;">{{ step }}</span>
      {%- endfor %}
    </div>
    <div style="font-size:13px;color:var(--text-secondary);">{{ c.alternative_explanations }}</div>
  </div>
  {% endfor %}
</div>

<!-- ============ 五、反方审稿 ============ -->
<div class="section">
  <div class="section-title"><span class="num">四</span> 反方审稿 <span style="font-size:13px;font-weight:400;color:var(--text-secondary);">Red Team Review</span></div>
  <div class="red-team-grid">
    {% for ce in counter_evidence %}
    <div class="red-item">
      <div class="level level-{{ ce.level_class }}"></div>
      <div>
        <strong>{{ ce.angle }}</strong>
        <span style="font-size:11px;color:var(--text-secondary);"> {{ ce.chain_id }}</span>
        <div style="margin-top:4px;color:var(--text-secondary);">{{ ce.detail }}</div>
      </div>
    </div>
    {% endfor %}
  </div>
</div>

<!-- ============ 六、证据与验证状态 ============ -->
<div class="section">
  <div class="section-title"><span class="num">五</span> 证据与验证状态</div>
  <table class="data-table">
    <thead>
      <tr><th>验证编号</th><th>关联假设</th><th>状态</th><th>方法</th><th>样本</th><th>结论</th></tr>
    </thead>
    <tbody>
      {% for v in validations %}
      <tr>
        <td><code>{{ v.validation_id }}</code></td>
        <td><code>{{ v.hypothesis_id }}</code></td>
        <td class="status-{{ v.result_class }}">{{ v.result }}</td>
        <td>{{ v.limitations[:30] }}{% if v.limitations|length > 30 %}…{% endif %}</td>
        <td>n = {{ v.sample_size }}</td>
        <td>{{ v.conclusion }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>

<!-- ============ 七、规律提醒 ============ -->
<div class="section">
  <div class="section-title"><span class="num">六</span> 规律提醒 <span style="font-size:13px;font-weight:400;color:var(--text-secondary);">未来 30 天</span></div>
  {% if alerts %}
  <table class="data-table">
    <thead>
      <tr><th>规律名称</th><th>触发条件</th><th>提醒日期</th><th>提前</th><th>历史命中率</th><th>适用状态</th><th>失效条件</th></tr>
    </thead>
    <tbody>
      {% for a in alerts %}
      <tr>
        <td><strong>{{ a.name }}</strong></td>
        <td>{{ a.trigger }}</td>
        <td>{{ a.next_alert_date }}</td>
        <td>{{ a.lead_days }}天</td>
        <td>{{ a.hit_rate or "未统计" }}</td>
        <td>{{ a.applicable_regimes }}</td>
        <td>{{ a.failure_condition[:30] }}{% if a.failure_condition|length > 30 %}…{% endif %}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="color:var(--text-secondary);">未来 30 天内无活跃规律窗口。</p>
  {% endif %}
</div>

<!-- ============ 八、今日研究问题 ============ -->
<div class="section">
  <div class="section-title"><span class="num">七</span> 今日研究问题 <span style="font-size:13px;font-weight:400;color:var(--text-secondary);">&le; 3 个</span></div>
  {% for q in research_queue %}
  <div class="question-card">
    <div class="q-num">研究问题 {{ loop.index }}</div>
    <div class="q-title">{{ q.question }}</div>
    <div class="question-meta">
      <span>假设编号 <code>{{ q.hypothesis_id }}</code></span>
      <span>观测周期 {{ q.observation_window }}</span>
      <span>评价指标 {{ q.metrics }}</span>
      <span>状态 {{ q.status }}</span>
    </div>
    <div class="falsify-box" style="margin-top:12px;">{{ q.falsification_condition }}</div>
  </div>
  {% endfor %}
  <p style="font-size:12px;color:var(--text-secondary);margin-top:8px;">筛选说明：{{ selection_rationale }}</p>
</div>

<!-- ============ 九、人工判断队列 ============ -->
<div class="section">
  <div class="section-title"><span class="num">八</span> 人工判断队列 <span style="font-size:12px;color:var(--red);font-weight:600;">需要确认</span></div>
  {% for q in research_queue %}
  <div class="judgment-item">
    <div class="hj-label">{{ q.hypothesis_id }}</div>
    <strong>{{ q.question }}</strong>
    <div class="ai-note">AI 初步判断：证据不足以形成明确方向，建议人工审核关键假设。需要人判断的核心：该传导链在当前市场状态下是否具有足够的逻辑与经济合理性？</div>
  </div>
  {% endfor %}
</div>

<!-- ============ 十、下一步行动 ============ -->
<div class="section">
  <div class="section-title"><span class="num">九</span> 下一步行动</div>
  <ul class="action-list">
    <li><div class="checkbox"></div> <strong>人工审核</strong>今日 {{ n_questions }} 个研究问题，确认或否决关键假设</li>
    <li><div class="checkbox"></div> <strong>证据补充</strong>为每条主因果链收集至少 2 个可验证的观测指标</li>
    <li><div class="checkbox"></div> <strong>Red Team 回应</strong>评估反方审稿中标记的高优先级反驳点</li>
    <li><div class="checkbox"></div> <strong>决策记录</strong>在 Excel 工作台「决策与复盘」中记录今日判断</li>
  </ul>
</div>

</div><!-- .container -->

<!-- ============ FOOTER ============ -->
<div class="footer">
  <strong>Market Research OS</strong> v0.1 &nbsp;·&nbsp; {{ run_date }}<br>
  ⚠ 本报告用于组织研究、管理证据和提升决策过程质量。<br>
  不构成投资建议。历史统计和规律提醒均可能失效。
</div>

</body>
</html>"""


class HTMLReportEditor(Role):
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

        # 数据预处理
        events_data = [self._enrich_event(e) for e in events]
        main_data = [self._enrich_chain(c) for c in main_chains]
        alt_data = [self._enrich_chain(c) for c in alt_chains]
        validation_data = [self._enrich_validation(v) for v in validations]
        ce_data = [self._enrich_counter(ce) for ce in counter]

        if events:
            summary = f"核心关注：{events[0].get('fact_summary', '')[:80]}"
        else:
            summary = "今日无新增关键事件。"

        tpl = Template(HTML_TEMPLATE, trim_blocks=True, lstrip_blocks=True)
        html = tpl.render(
            run_date=ctx.run_date,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            summary_text=summary,
            n_events=len(events), n_main_chains=len(main_chains),
            n_alt_chains=len(alt_chains), n_questions=len(queue),
            n_alerts=len(alerts),
            events=events_data,
            main_chains=main_data,
            alt_chains=alt_data,
            validations=validation_data,
            alerts=alerts,
            research_queue=queue,
            counter_evidence=ce_data,
            selection_rationale=ctx.upstream.get("selection_rationale",
                "从候选中按影响范围、可验证性、时效性、知识增量、决策相关性五维评分筛选。"),
        )

        out_dir = Path(ctx.upstream.get("report_dir", str(Path(__file__).resolve().parent.parent.parent / "data" / "reports")))
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"daily_{ctx.run_date}.html"
        out_path.write_text(html, encoding="utf-8")
        return {"daily_report": str(out_path), "html": html}

    # ========== Enrichment helpers ==========
    @staticmethod
    def _enrich_event(e: dict) -> dict:
        et = e.get("event_type", "")
        type_class = {
            "宏观数据": "macro", "央行/利率": "central-bank",
            "政策监管": "policy", "地缘冲突": "geopolitics",
            "国际贸易": "trade", "公司事件": "company",
        }.get(et, "macro")
        d = e.get("direction", "不确定")
        dir_class = {"正向": "up", "负向": "down"}.get(d, "neutral")
        dir_icon = {"正向": "▲", "负向": "▼"}.get(d, "—")
        sg = e.get("source_grade", "")[0:1] if e.get("source_grade") else "B"
        return {**e, "event_type_class": type_class, "direction_class": dir_class,
                "direction_icon": dir_icon, "source_grade_class": sg}

    @staticmethod
    def _enrich_chain(c: dict) -> dict:
        steps = [s.strip() for s in c.get("transmission_steps", "").replace("  →  ", "→").split("→")]
        d = c.get("expected_direction", "不确定")
        dir_icon = {"正向": "▲", "负向": "▼"}.get(d, "—")
        return {**c, "transmission_steps_list": steps, "direction_icon": dir_icon}

    @staticmethod
    def _enrich_validation(v: dict) -> dict:
        r = v.get("result", "")
        rc = {"支持": "support", "不支持": "reject", "部分支持": "partial"}.get(r, "partial")
        return {**v, "result_class": rc}

    @staticmethod
    def _enrich_counter(ce: dict) -> dict:
        level = ce.get("level", "🟡 中")
        lc = "high" if "高" in level else ("low" if "低" in level else "mid")
        return {**ce, "level_class": lc}
