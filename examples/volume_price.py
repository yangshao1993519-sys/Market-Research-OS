"""量价指标示例（脱敏样例数据，非投资建议）。

口径见 docs/data-dictionary.md；假设版本见 docs/hypothesis-registry.md。
"""
import statistics


def volume_ratio(volumes, window=20):
    """当日量 / 前 window 日均量（排除当日）。"""
    if len(volumes) <= window:
        return None
    base = statistics.mean(volumes[-window - 1:-1])
    return volumes[-1] / base if base else None


def range_position(closes, window=60):
    """区间归一化位置（不是历史分位数）；区间为零时返回 None。"""
    if len(closes) < window:
        return None
    lo, hi = min(closes[-window:]), max(closes[-window:])
    return (closes[-1] - lo) / (hi - lo) if hi > lo else None


def trailing_return(closes, window=60):
    """过去 window 个交易日累计涨幅，需要 window+1 个观测。"""
    if len(closes) <= window or closes[-window - 1] == 0:
        return None
    return closes[-1] / closes[-window - 1] - 1


def daily_return(closes):
    if len(closes) < 2 or closes[-2] == 0:
        return None
    return closes[-1] / closes[-2] - 1


def classify(closes, volumes):
    """v0.1 粗分类，保留兼容。H1 宽口径已被 2026-12-24 研究否定，
    新研究请用 classify_v2。"""
    vr = volume_ratio(volumes)
    pos = range_position(closes)
    if vr is None or pos is None:
        return "insufficient_data"
    if pos > 0.8 and vr > 2:
        return "H1_high_volume_distribution_risk"
    if pos < 0.2 and vr < 0.6:
        return "H2_bottom_volume_contraction_watch"
    return "neutral"


def classify_v2(closes, volumes):
    """v0.2 收窄定义：量 x 位置 x 价格响应。"""
    vr = volume_ratio(volumes)
    pos = range_position(closes)
    r60 = trailing_return(closes, 60)
    r1 = daily_return(closes)
    if vr is None or pos is None or r60 is None or r1 is None:
        return "insufficient_data"
    if r60 >= 0.30 and vr > 2 and r1 < 0.02:
        return "H1a_surge_volume_stall_risk"
    if pos < 0.2 and vr > 1.5 and r1 > 0.02:
        return "H2b_low_position_volume_breakout_watch"
    if pos < 0.2 and vr < 0.6 and closes[-1] >= min(closes[-11:-1]):
        return "H2a_bottom_volume_contraction_watch"
    return "neutral"


if __name__ == "__main__":
    closes = [10 + i * 0.06 for i in range(70)]
    volumes = [1000] * 69 + [2600]
    print(classify(closes, volumes))
    print(classify_v2(closes, volumes))
