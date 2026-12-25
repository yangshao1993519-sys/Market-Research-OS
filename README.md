# A-Share Market Research OS

A股量价研究框架 + 复盘系统。量价关系是核心，技术指标只作位置参考，基本面作否决。

An A-share volume-price research framework and review system. Volume-price structure is the core signal; technical indicators are position references only; fundamentals act as a veto.

![License MIT](https://img.shields.io/badge/license-MIT-green) ![Method](https://img.shields.io/badge/method-volume--price-red) ![Status](https://img.shields.io/badge/status-v0.1.0-blue)

## 核心内容 / Core Modules

<table>
  <tr>
    <td><a href="docs/volume-price-rules.md"><img src="assets/icon-volume-price.svg" width="280" alt="量价规则 Volume-Price Rules"></a></td>
    <td><a href="docs/six-layer-sector-analysis.md"><img src="assets/icon-six-layer.svg" width="280" alt="六层板块分析 Six-Layer Sector Analysis"></a></td>
    <td><a href="docs/backtest-method.md"><img src="assets/icon-backtest.svg" width="280" alt="回测验证 Backtesting"></a></td>
  </tr>
  <tr>
    <td><a href="templates/morning-report.md"><img src="assets/icon-templates.svg" width="280" alt="复盘模板 Review Templates"></a></td>
    <td><a href="templates/event-log.md"><img src="assets/icon-event-log.svg" width="280" alt="事件日志 Event Log"></a></td>
    <td><img src="assets/icon-simulation.svg" width="280" alt="模拟验证 Paper Validation"></td>
  </tr>
</table>

## 研究流程 / Research Pipeline

<img src="assets/architecture.svg" width="960" alt="数据→量价筛选→六层分析→判定→复盘流程图">

数据先行，量价筛选定候选，六层分析定板块与阶段，判定提前写死触发/失效/反证，复盘把结论回流到规则——证伪就改，不事后凑结论。

Data first; volume-price screening selects candidates; six-layer analysis sets sector and stage; decisions pre-commit trigger/invalidation/counter-evidence; reviews feed conclusions back into the rules.


## 快速开始 / Quick Start（60 秒）

无需安装依赖，Python 3.9+ 直接跑示例（合成数据）：

```bash
git clone https://github.com/yangshao1993519-sys/Market-Research-OS.git
cd Market-Research-OS
python3 examples/volume_price.py
# 输出 / Output:
# H1_high_volume_distribution_risk
# H1a_surge_volume_stall_risk
```

含义：60 日涨幅超 30%、当日量为 20 日均量 2.6 倍且价格滞涨，触发 H1a 收窄规则。宽口径 H1 已被 2026-12-24 事件研究否定，见 [docs/volume-price-rules.md](docs/volume-price-rules.md) 与 [假设登记表](docs/hypothesis-registry.md)。

然后按顺序读：量价规则 → 六层板块分析 → 回测方法 → 用 templates/ 做每日晨报与收盘复盘。

## 这是什么 / What this is

一套可复现的研究方法，不是荐股服务：
- **量价假设体系**：H1-H4 可证伪假设，用回测和样本外跟踪验证
- **六层板块分析法**：国际趋势→国内趋势→传导链→板块量价资金→分级与时间窗→触发/失效/反证
- **复盘模板**：晨报、收盘复盘、事件日志、情绪纪律记录
- **选股漏斗**：市值段过滤（50亿-1000亿）+ 量价筛选 + 基本面否决
- **示例代码**：量价指标计算、回测骨架（脱敏样例数据）

A reproducible research methodology, not a stock-picking service.

## 结构 / Structure

```
assets/      图标卡片与研究流程图（SVG）
docs/        框架文档（量价规则、假设登记、数据字典、六层分析法、回测协议）
templates/   复盘模板（晨报/收盘/事件日志）
examples/    示例代码与脱敏样例数据
```

## 免责声明 / Disclaimer

本仓库是研究工具与方法记录，不构成投资建议，不推荐任何具体标的，不承诺收益。所有回测结果不代表未来表现。投资有风险，决策与后果由使用者自行承担。

This repository is a research tool and methodology log. It is not investment advice, recommends no specific securities, and promises no returns. Backtest results do not predict future performance.

## 运营节奏 / Cadence

每周更新方法与复盘框架（不发布持仓与实时判定线）。Weekly methodology updates; no positions or live signals published.


## 路线图 / Roadmap

- [x] v0.1 量价规则 H1-H4、六层分析法、回测方法、复盘模板
- [x] H1-H4 首轮事件研究与假设版本化登记（2026-12-24，探索性）
- [ ] H1a/H2b/H4 样本外验证（规则冻结后滚动更新）
- [ ] 选股漏斗示例代码（市值过滤+量价筛选，合成数据）
- [ ] 事件日志与判定对账的完整脱敏案例
- [ ] 英文文档补全

## FAQ

见 [docs/faq.md](docs/faq.md)：是否荐股、为什么量价优先、数据来源、能否实盘。

## 参与贡献 / Contributing

见 [CONTRIBUTING.md](CONTRIBUTING.md)。最欢迎假设的样本外验证结果。

## 引用 / Citation

```bibtex
@misc{market_research_os,
  title = {A-Share Market Research OS},
  year = {2026},
  howpublished = {\url{https://github.com/yangshao1993519-sys/Market-Research-OS}}
}
```

## License

MIT
