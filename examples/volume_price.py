"""量价指标示例（脱敏样例数据，非投资建议）。"""
import statistics

def volume_ratio(volumes, window=20):
    """当日量 / 前 window 日均量。"""
    if len(volumes) <= window:
        return None
    return volumes[-1] / statistics.mean(volumes[-window-1:-1])

def classify(closes, volumes):
    """粗分类：高位放量 / 底部缩量 / 中性。位置用近60日分位近似。"""
    vr = volume_ratio(volumes)
    if vr is None or len(closes) < 60:
        return "insufficient_data"
    lo, hi = min(closes[-60:]), max(closes[-60:])
    pos = (closes[-1] - lo) / (hi - lo) if hi > lo else 0.5
    if pos > 0.8 and vr > 2:
        return "H1_high_volume_distribution_risk"
    if pos < 0.2 and vr < 0.6:
        return "H2_bottom_volume_contraction_watch"
    return "neutral"

if __name__ == "__main__":
    closes = [10 + i * 0.05 for i in range(70)]
    volumes = [1000] * 69 + [2600]
    print(classify(closes, volumes))
