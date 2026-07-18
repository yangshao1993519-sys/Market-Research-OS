"""填充演示数据 - 让用户能立刻看到 MVP 跑起来"""
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"
PENDING_FILE = Path(__file__).resolve().parent.parent / "data" / "pending_items.json"


DEMO_EVENTS = [
    {
        "occurred_at": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
        "published_at": datetime.now().isoformat(timespec="seconds"),
        "source": "美联储官网",
        "event_type": "央行/利率",
        "fact_summary": "美联储7月议息会议纪要显示，多数官员认为通胀风险仍偏向上行",
        "affected_assets": "美元指数、美债、黄金、成长股",
        "affected_markets": "美股/港股/A股",
        "affected_industries": "科技、新能源、医药",
        "direction": "负向",
        "time_lag": "1-5个交易日",
        "entities": "美联储、美元",
        "unknowns": "纪要措辞较温和，实际政策路径仍存分歧",
    },
    {
        "occurred_at": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"),
        "published_at": datetime.now().isoformat(timespec="seconds"),
        "source": "国家统计局",
        "event_type": "宏观数据",
        "fact_summary": "6月CPI同比+0.2%，低于市场预期+0.4%",
        "affected_assets": "国债、消费股、地产",
        "affected_markets": "A股/债券",
        "affected_industries": "必选消费、地产链",
        "direction": "正向",
        "time_lag": "1-3个交易日",
        "entities": "中国CPI",
        "unknowns": "服务价格走势仍待观察",
    },
    {
        "occurred_at": (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d"),
        "published_at": datetime.now().isoformat(timespec="seconds"),
        "source": "财新",
        "event_type": "政策监管",
        "fact_summary": "证监会就上市公司分红新规征求意见",
        "affected_assets": "高股息板块",
        "affected_markets": "A股",
        "affected_industries": "银行、公用事业、煤炭",
        "direction": "正向",
        "time_lag": "1-10个交易日",
        "entities": "证监会",
        "unknowns": "正式落地时间和具体阈值未确定",
    },
]

DEMO_PATTERNS = [
    {
        "pattern_id": "P-0001",
        "name": "中报窗口",
        "category": "财报披露",
        "time_window": "每年7-8月",
        "trigger": "中报预告和披露集中",
        "mechanism": "景气度验证与仓位再平衡",
        "markets": "A股",
        "industries": "高景气与周期行业",
        "sample_size": 0,
        "hit_rate": "",
        "applicable_regimes": "任意",
        "failure_condition": "若行业间无可复现差异则降级",
        "next_alert_date": (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d"),
        "lead_days": 15,
        "version": "v0.1",
        "status": "观察中",
    },
    {
        "pattern_id": "P-0002",
        "name": "季末流动性窗口",
        "category": "流动性",
        "time_window": "3/6/9/12月末",
        "trigger": "资金面与机构考核节点",
        "mechanism": "流动性和仓位调整影响风格",
        "markets": "A股/债券",
        "industries": "大盘/小盘风格",
        "sample_size": 0,
        "hit_rate": "",
        "applicable_regimes": "任意",
        "failure_condition": "若资金指标无明显变化则降级",
        "next_alert_date": (datetime.now() + timedelta(days=80)).strftime("%Y-%m-%d"),
        "lead_days": 10,
        "version": "v0.1",
        "status": "观察中",
    },
]


if __name__ == "__main__":
    db = Database(DB_PATH)
    db.init()

    # 1. 写入事件
    for p in DEMO_PATTERNS:
        db.insert("Pattern", p)
    print(f"✓ 写入 {len(DEMO_PATTERNS)} 条规律")

    # 2. 把演示事件放入 pending
    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(DEMO_EVENTS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ 写入 {len(DEMO_EVENTS)} 条演示事件到 {PENDING_FILE}")
    print("\n下一步：python scripts/run_daily.py")
