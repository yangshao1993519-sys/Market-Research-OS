# Contributing / 参与贡献

欢迎 issue 与 PR，尤其欢迎：假设的样本外验证结果（注明样本区间与口径）、模板改进、文档纠错、示例代码。

Welcome issues and PRs, especially out-of-sample validation of the hypotheses (state sample period and definitions), template improvements, doc fixes, and examples.

## 红线 / Ground rules
- 不提交持仓、实时判定线、账户信息、API 密钥。No positions, live signals, account info, or API keys.
- 不荐股、不承诺收益；回测须注明样本、成本与局限。No stock tips or return promises; backtests must state sample, costs, and limits.
- 假设改动须附证据：什么数据证伪了旧规则。Rule changes need evidence: what data falsified the old rule.

## 流程 / Process
1. 先开 issue 说明问题或证据。Open an issue first.
2. PR 附测试：`pytest -q` 通过。PRs must pass `pytest -q`.
