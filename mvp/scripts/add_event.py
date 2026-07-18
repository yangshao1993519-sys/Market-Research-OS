"""录入事件 - CLI 入口用于手工添加事件到 normalized_items 暂存"""
import sys
import json
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"
PENDING_FILE = Path(__file__).resolve().parent.parent / "data" / "pending_items.json"


def load_pending():
    if PENDING_FILE.exists():
        return json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    return []


def save_pending(items):
    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法：")
        print("  python add_event.py add <json_file>     批量添加事件（json 文件每行一条）")
        print("  python add_event.py list                 查看待处理事件")
        print("  python add_event.py clear                清空待处理列表")
        print("  python add_event.py interactive          交互式添加一条")
        sys.exit(0)

    cmd = sys.argv[1]
    pending = load_pending()

    if cmd == "add" and len(sys.argv) > 2:
        # 接受 json 文件（数组或 NDJSON）
        path = Path(sys.argv[2])
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = [data]
        pending.extend(data)
        save_pending(pending)
        print(f"✓ 已添加 {len(data)} 条事件，待处理总数：{len(pending)}")

    elif cmd == "list":
        print(f"待处理事件：{len(pending)} 条")
        for i, p in enumerate(pending, 1):
            print(f"  [{i}] {p.get('event_type','?')} | {p.get('fact_summary','')[:60]}")

    elif cmd == "clear":
        save_pending([])
        print("✓ 已清空")

    elif cmd == "interactive":
        def ask(q, default=""):
            v = input(f"{q} [{default}]: ").strip()
            return v or default
        item = {
            "occurred_at": ask("事件发生时间 (YYYY-MM-DD)", datetime.now().strftime("%Y-%m-%d")),
            "source": ask("来源", "财新"),
            "event_type": ask("事件类型（宏观数据/央行/政策/地缘/公司/产业/资金/市场结构/日历）", "宏观数据"),
            "fact_summary": ask("事实摘要（只写事实）", ""),
            "affected_assets": ask("影响资产", ""),
            "affected_markets": ask("影响市场", "美股/港股/A股"),
            "affected_industries": ask("影响行业", ""),
            "direction": ask("方向（正向/负向/不确定）", "不确定"),
            "time_lag": ask("时滞", "1-20个交易日"),
            "entities": ask("涉及实体（用逗号分隔）", ""),
            "unknowns": ask("未知项", "暂无"),
        }
        pending.append(item)
        save_pending(pending)
        print(f"✓ 已添加，待处理总数：{len(pending)}")
