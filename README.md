# Market Research OS

> 面向全球宏观、跨市场传导、A 股研究与规律提醒的人机协同研究操作系统
>
> AI 负责采集、事件化、因果链生成、历史验证和报告撰写；人负责判断、决策和风险承担。

## 快速开始

```bash
cd mvp
python3 scripts/init_db.py
python3 scripts/seed_demo.py
python3 scripts/run_daily.py          # 盘前日报
python3 scripts/run_daily.py --post-close  # 盘后验证
python3 scripts/dashboard.py
python3 scripts/weekly_review.py      # 周复盘
```

## 核心架构

数据源层 → 数据治理层 → 事件层 → 因果推理层 → 研究验证层 → 规律层 → 知识生命周期层 → 人工决策层

## 每日工作流

采集 → 清洗 → 事件化 → 因果链(主+替代) → 研究问题(≤3) → 验证 → 规律提醒 → 反方审稿 → 汇报 → 人工决策

## 产物

- 盘前日报 (daily_*.md)：10 节结构化研究日报
- 盘后验证 (postclose_*.md)：用真实大盘数据验证因果链预测
- 周复盘报告 (weekly_*.md)：7 节复盘 + 命中率统计 + 下周建议

> 风险声明：本系统用于组织研究、管理证据和提升决策过程质量，不构成投资建议。
