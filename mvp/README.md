# Market Research OS - MVP

> 第一阶段可运行的最小闭环：把说明书里的 8 层架构和 9 步工作流，落地为一个 SQLite + YAML + 9 个 AI 角色脚本的系统。

## 目录结构

```
mvp/
├── README.md
├── requirements.txt
├── config/
│   └── workflow.yaml              # 工作流 DAG（来自原项目）
├── schema/
│   └── knowledge_objects_schema.json  # 知识对象字段（来自原项目）
├── mros/                          # 核心代码
│   ├── __init__.py
│   ├── db.py                      # SQLite 存储
│   ├── workflow.py                # 工作流引擎
│   └── roles/                     # 10 个 AI 角色
│       ├── base.py
│       ├── collector.py
│       ├── curator.py
│       ├── event_parser.py
│       ├── causal_analyst.py
│       ├── coordinator.py
│       ├── validator.py
│       ├── pattern_monitor.py
│       ├── red_team.py
│       ├── report_editor.py
│       └── knowledge_lifecycle.py
├── scripts/                       # CLI 入口
│   ├── init_db.py                 # 初始化数据库
│   ├── seed_demo.py               # 写入演示数据
│   ├── add_event.py               # 录入事件（交互式或批量）
│   ├── run_daily.py               # 跑每日工作流
│   └── dashboard.py               # 查看工作台
└── data/                          # 运行时数据（gitignore）
    ├── mros.db
    ├── pending_items.json
    └── reports/
```

## 快速开始（4 步）

```bash
# 1. 安装依赖（沙箱已预装大部分）
pip install -r requirements.txt

# 2. 初始化数据库（创建 7 张表 + 审计日志）
python scripts/init_db.py

# 3. 写入演示数据（3 条事件 + 2 条规律）
python scripts/seed_demo.py

# 4. 跑每日工作流（采集→清洗→事件化→因果链→研究问题→验证→规律提醒→反方审稿→汇报）
python scripts/run_daily.py
```

跑完后会在 `data/reports/daily_<日期>.md` 生成结构化日报。

## 手工录入一条事件

```bash
python scripts/add_event.py interactive
# 按提示输入即可
python scripts/run_daily.py    # 再次跑工作流，会处理这条新事件
```

## 查看工作台

```bash
python scripts/dashboard.py
```

## 完整流程示例

```bash
# 录入一批事件
python scripts/add_event.py add my_events.json
python scripts/run_daily.py 2026-07-18
python scripts/dashboard.py
```

## 当前覆盖的 AI 角色

| 角色 | 文件 | MVP 行为 |
|---|---|---|
| Collector | roles/collector.py | 接受手工录入或 RSS/JSON 喂入 |
| Curator | roles/curator.py | 基于 fact_summary+date 做指纹去重 + 来源评级 |
| EventParser | roles/event_parser.py | 标准化字段，写入 events 表 |
| CausalAnalyst | roles/causal_analyst.py | 模板生成主链+替代链（强制 ≥1 替代） |
| ResearchCoordinator | roles/coordinator.py | 5 维评分，保留前 3 |
| Validator | roles/validator.py | 占位记录（待数据接入） |
| PatternMonitor | roles/pattern_monitor.py | 扫规律库，30 天窗口 |
| RedTeam | roles/red_team.py | 5 种失败方式 |
| ReportEditor | roles/report_editor.py | 渲染 Markdown 日报 |
| KnowledgeLifecycleManager | roles/knowledge_lifecycle.py | 接收人工判断，更新版本 |

## 强制限制（来自说明书第 8 章）

每个角色的 `mandatory_constraint` 字段都已声明，运行时会打印到日志/报告。
代码注释中可见：「不得只给单一路径」「不得只报告有利结果」「不得把季节性当必然性」等硬约束。

## 下一步升级方向

- 接入真实数据源（RSS 抓取、行情 API）
- 用 LLM 替换固定模板（causal_analyst / coordinator / red_team）
- 增加历史样本回测（validator）
- 升级为 Postgres + 简单 Web UI
