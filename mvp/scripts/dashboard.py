"""查看工作台 - 一键打印当前系统状态"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database, OBJECT_TABLE

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"


if __name__ == "__main__":
    db = Database(DB_PATH)
    print("=" * 60)
    print(" Market Research OS · 工作台总览")
    print("=" * 60)
    for obj_type, table in OBJECT_TABLE.items():
        n = db.count(obj_type)
        print(f"  · {obj_type:18s} {n:>5d} 条")
    print()
    # 显示今日 1-3 个研究问题
    hyps = db.list("Hypothesis", where="status = ?", params=("待研究",))
    if hyps:
        print("【今日研究问题】")
        for h in hyps[:3]:
            print(f"  - {h['hypothesis_id']}: {h['question']}")
    # 显示待办判断（HumanJudgment 表没有 status 字段，全量显示）
    jugs = db.list("HumanJudgment")
    if jugs:
        print("\n【已生成的人工判断任务】")
        for j in jugs[:5]:
            print(f"  - {j['task_id']}: {j.get('ai_view','')[:50]}")
