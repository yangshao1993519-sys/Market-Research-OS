"""
SQLite 存储层 - 把 knowledge_objects_schema.json 落地为可查询的关系表
- 每张表对应一种知识对象
- 字段由 schema JSON 动态生成（也可手写以增加约束/索引）
- 通用 CRUD：insert / list / get / update
"""
from __future__ import annotations
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Optional

# 知识对象 → 表名 映射（与 Excel 工作表保持一致）
OBJECT_TABLE = {
    "Event": "events",
    "CausalChain": "causal_chains",
    "Hypothesis": "hypotheses",
    "Validation": "validations",
    "Pattern": "patterns",
    "HumanJudgment": "judgments",
    "Decision": "decisions",
}

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "schema" / "knowledge_objects_schema.json"


def load_schema() -> dict[str, list[str]]:
    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["objects"]


def _field_to_sql_type(field: str) -> str:
    """根据字段名粗略推断 SQLite 类型。MVP 阶段够用。"""
    f = field.lower()
    if f.endswith("_id") or f == "id":
        return "TEXT"
    if any(k in f for k in ("at", "date", "time", "_on")):
        return "TIMESTAMP"
    if any(k in f for k in ("rate", "size", "days", "confidence", "score")):
        return "REAL"
    return "TEXT"


class Database:
    """轻量 SQLite 封装。MVP 不使用 ORM，便于直接看到 SQL。"""

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._ensure_dir()

    def _ensure_dir(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---------- Schema 初始化 ----------
    def init(self):
        """按 schema JSON 创建表（若不存在）。"""
        objects = load_schema()
        with self.connect() as conn:
            for obj_name, fields in objects.items():
                table = OBJECT_TABLE[obj_name]
                cols = ",\n  ".join(
                    f"{f} {_field_to_sql_type(f)}" for f in fields
                )
                # id 字段单独做主键
                pk = f"{fields[0]} TEXT PRIMARY KEY"
                cols_def = pk + ",\n  " + ",\n  ".join(
                    f"{f} {_field_to_sql_type(f)}" for f in fields[1:]
                )
                conn.execute(f"CREATE TABLE IF NOT EXISTS {table} (\n  {cols_def}\n)")
            # 通用审计表
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    actor TEXT,
                    action TEXT,
                    object_type TEXT,
                    object_id TEXT,
                    payload TEXT
                )
                """
            )

    # ---------- 通用 CRUD ----------
    def insert(self, obj_type: str, record: dict[str, Any]) -> None:
        table = OBJECT_TABLE[obj_type]
        fields = list(record.keys())
        placeholders = ",".join(["?"] * len(fields))
        values = [_serialize(record[f]) for f in fields]
        sql = f"INSERT OR REPLACE INTO {table} ({','.join(fields)}) VALUES ({placeholders})"
        with self.connect() as conn:
            conn.execute(sql, values)
            self._audit(conn, "insert", obj_type, record.get(fields[0]), record)

    def list(self, obj_type: str, where: str = "", params: Iterable = ()) -> list[dict]:
        table = OBJECT_TABLE[obj_type]
        sql = f"SELECT * FROM {table}"
        if where:
            sql += f" WHERE {where}"
        with self.connect() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(r) for r in rows]

    def get(self, obj_type: str, obj_id: str) -> Optional[dict]:
        table = OBJECT_TABLE[obj_type]
        pk_field = list(load_schema()[obj_type])[0]
        with self.connect() as conn:
            row = conn.execute(
                f"SELECT * FROM {table} WHERE {pk_field} = ?", (obj_id,)
            ).fetchone()
        return dict(row) if row else None

    def count(self, obj_type: str) -> int:
        table = OBJECT_TABLE[obj_type]
        with self.connect() as conn:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

    def _audit(self, conn, action: str, obj_type: str, obj_id: Any, payload: dict):
        conn.execute(
            "INSERT INTO audit_log(actor, action, object_type, object_id, payload) VALUES (?,?,?,?,?)",
            ("system", action, obj_type, str(obj_id) if obj_id is not None else None, json.dumps(payload, ensure_ascii=False, default=str)),
        )


def _serialize(v: Any) -> Any:
    """把 dict/list 序列化为 JSON 字符串，便于 SQLite 存储。"""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, default=str)
    return v
