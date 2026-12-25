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

from volume_price import classify_v2, range_position, trailing_return
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "examples"))
from event_study import dedupe_events, forward_return, summarize, split_in_out

def test_v2_surge_volume_stall():
    closes = [10 * (1.008 ** i) for i in range(70)]  # 60日涨幅>30%
    closes[-1] = closes[-2] * 1.005  # 当日滞涨
    volumes = [1000] * 69 + [2600]
    assert classify_v2(closes, volumes) == "H1a_surge_volume_stall_risk"

def test_v2_low_position_breakout():
    closes = [20 - i * 0.1 for i in range(69)] + [13.5]
    closes[-1] = closes[-2] * 1.03
    volumes = [1000] * 69 + [2000]
    assert classify_v2(closes, volumes) == "H2b_low_position_volume_breakout_watch"

def test_range_position_flat_is_none():
    assert range_position([10] * 70) is None
    assert trailing_return([10] * 30) is None

def test_event_study_basics():
    closes = [10, 11, 12, 13, 14]
    assert abs(forward_return(closes, 0, 2) - 0.2) < 1e-9
    assert forward_return(closes, 3, 2) is None
    assert dedupe_events([10, 15, 40], 20) == [10, 40]
    s = summarize([0.1, -0.05, 0.02, None])
    assert s["n"] == 3 and abs(s["median"] - 0.02) < 1e-9
    assert split_in_out([1, 5, 9], 5) == ([1], [5, 9])
