"""事件研究最小工具（合成数据演示，非投资建议）。

协议见 docs/backtest-method.md：描述性收益与可执行收益分开、
重复事件去重、报告中位数与均值、样本外切分。
"""
import statistics


def forward_return(closes, idx, horizon):
    """描述性前瞻收益 C[idx+h]/C[idx]-1；窗口不足返回 None。"""
    if idx < 0 or idx + horizon >= len(closes) or closes[idx] == 0:
        return None
    return closes[idx + horizon] / closes[idx] - 1


def executable_return(closes, opens, idx, horizon):
    """次日开盘可执行收益 C[idx+h]/O[idx+1]-1。"""
    if idx + 1 >= len(opens) or idx + horizon >= len(closes) or opens[idx + 1] == 0:
        return None
    return closes[idx + horizon] / opens[idx + 1] - 1


def dedupe_events(event_indices, horizon):
    """同一股票前瞻窗口内重复触发只保留首次。"""
    kept, last = [], None
    for idx in sorted(event_indices):
        if last is None or idx - last > horizon:
            kept.append(idx)
            last = idx
    return kept


def summarize(returns):
    """returns: 非 None 的收益列表。返回样本量/均值/中位数/胜率/分位。"""
    vals = sorted(r for r in returns if r is not None)
    if not vals:
        return {"n": 0}
    def pct(q):
        k = (len(vals) - 1) * q
        f = int(k)
        return vals[f] if f + 1 >= len(vals) else vals[f] + (vals[f + 1] - vals[f]) * (k - f)
    return {
        "n": len(vals),
        "mean": statistics.mean(vals),
        "median": statistics.median(vals),
        "win_rate": sum(1 for v in vals if v > 0) / len(vals),
        "p25": pct(0.25),
        "p75": pct(0.75),
    }


def apply_costs(returns, round_trip_cost=0.002):
    """粗略扣除双边成本（默认 0.2%），零成本结果不等于净收益。"""
    return [r - round_trip_cost for r in returns if r is not None]


def split_in_out(event_indices, split_idx):
    """按时间切分样本内/样本外，样本外不得回头调参。"""
    return ([i for i in event_indices if i < split_idx],
            [i for i in event_indices if i >= split_idx])


if __name__ == "__main__":
    closes = [10 * (1.001 ** i) for i in range(200)]
    events = dedupe_events([50, 55, 90, 150], horizon=20)
    rets = [forward_return(closes, i, 20) for i in events]
    print("events", events)
    print("gross", summarize(rets))
    print("net", summarize(apply_costs(rets)))
