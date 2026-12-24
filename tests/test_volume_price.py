import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "examples"))
from volume_price import classify, volume_ratio

def test_high_volume_distribution():
    closes = [10 + i * 0.05 for i in range(70)]
    volumes = [1000] * 69 + [2600]
    assert classify(closes, volumes) == "H1_high_volume_distribution_risk"

def test_insufficient_data():
    assert classify([10]*10, [100]*10) == "insufficient_data"
    assert volume_ratio([100]*5) is None

def test_neutral():
    closes = [10 + (i % 5) * 0.1 for i in range(70)]
    volumes = [1000] * 70
    assert classify(closes, volumes) == "neutral"
