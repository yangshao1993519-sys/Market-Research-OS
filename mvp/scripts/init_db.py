"""初始化数据库 - 按 schema 创建所有表"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"

if __name__ == "__main__":
    db = Database(DB_PATH)
    db.init()
    print(f"✓ 数据库已初始化：{DB_PATH}")
    # 打印每张表的字段数
    from mros.db import load_schema, OBJECT_TABLE
    for obj, fields in load_schema().items():
        print(f"  · {OBJECT_TABLE[obj]:20s} ({len(fields)} 字段)")
