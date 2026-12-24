# A-Share Market Research OS

A股量价研究框架 + 复盘系统。量价关系是核心，技术指标只作位置参考，基本面作否决。

An A-share volume-price research framework and review system. Volume-price structure is the core signal; technical indicators are position references only; fundamentals act as a veto.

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
docs/        框架文档（量价规则、六层分析法、回测方法）
templates/   复盘模板（晨报/收盘/事件日志）
examples/    示例代码与脱敏样例数据
```

## 免责声明 / Disclaimer

本仓库是研究工具与方法记录，不构成投资建议，不推荐任何具体标的，不承诺收益。所有回测结果不代表未来表现。投资有风险，决策与后果由使用者自行承担。

This repository is a research tool and methodology log. It is not investment advice, recommends no specific securities, and promises no returns. Backtest results do not predict future performance.

## 运营节奏 / Cadence

每周更新方法与复盘框架（不发布持仓与实时判定线）。Weekly methodology updates; no positions or live signals published.

## License

MIT
