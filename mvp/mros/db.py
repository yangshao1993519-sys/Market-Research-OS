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
        """按 schema JSON 创建表（若不存在）并建立关键索引。"""
        objects = load_schema()
        with self.connect() as conn:
            for obj_name, fields in objects.items():
                table = OBJECT_TABLE[obj_name]
                cols = ",\n  ".join(
                    f"{f} {_field_to_sql_type(f)}" for f in fields
                )
                pk = f"{fields[0]} TEXT PRIMARY KEY"
                cols_def = pk + ",\n  " + ",\n  ".join(
                    f"{f} {_field_to_sql_type(f)}" for f in fields[1:]
                )
                conn.execute(f"CREATE TABLE IF NOT EXISTS {table} (\n  {cols_def}\n)")

            # 审计表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    actor TEXT,
                    action TEXT,
                    object_type TEXT,
                    object_id TEXT,
                    payload TEXT
                )
            """)

            # ----- 关键索引 -----
            idx_specs = [
                ("idx_events_date", "events", "occurred_at"),
                ("idx_events_type", "events", "event_type"),
                ("idx_chains_status", "causal_chains", "status"),
                ("idx_chains_event", "causal_chains", "event_ids"),
                ("idx_hyps_status", "hypotheses", "status"),
                ("idx_hyps_chain", "hypotheses", "chain_id"),
                ("idx_vals_hyp", "validations", "hypothesis_id"),
                ("idx_vals_chain", "validations", "chain_id"),
                ("idx_vals_date", "validations", "verify_date"),
                ("idx_vals_result", "validations", "result"),
                ("idx_patterns_alert", "patterns", "next_alert_date"),
                ("idx_patterns_status", "patterns", "status"),
                ("idx_audit_ts", "audit_log", "ts"),
            ]
            for idx_name, tbl, col in idx_specs:
                try:
                    conn.execute(f"CREATE INDEX IF NOT EXISTS {idx_name} ON {tbl}({col})")
                except Exception:
                    pass  # 已存在则忽略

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

    # ---------- 累积统计 ----------
    def update_hypothesis_stats(self) -> dict[str, int]:
        """从 validations 表汇总每条 hypothesis 的 hit/miss，更新 hypothesis 表的 cumulative_hits/cumulative_misses。"""
        with self.connect() as conn:
            rows = conn.execute("""
                SELECT hypothesis_id,
                       SUM(CASE WHEN result='支持' THEN 1 ELSE 0 END) as hits,
                       SUM(CASE WHEN result='不支持' THEN 1 ELSE 0 END) as misses
                FROM validations
                WHERE result IN ('支持','不支持')
                GROUP BY hypothesis_id
            """).fetchall()
            updated = 0
            for row in rows:
                hid = row["hypothesis_id"]
                hits = row["hits"]
                misses = row["misses"]
                conn.execute(
                    "UPDATE hypotheses SET cumulative_hits=?, cumulative_misses=? WHERE hypothesis_id=?",
                    (str(hits), str(misses), hid)
                )
                updated += conn.total_changes
            return {"updated_hypotheses": updated, "total_checked": len(rows)}

    # ---------- 自动降级 ----------
    def auto_degrade_hypotheses(self) -> list[dict]:
        """
        检查每条 hypothesis 的累积验证记录。
        规则：
          - 连续证伪 >= 3 次（最近 3 条结果全为'不支持'）→ 自动标记为"失效"
          - 累计证伪 >= 5 次 → 标记为"失效"
          - 命中率 < 30% 且总样本 >= 5 → 标记为"条件有效"（降一级）
        返回：被降级的 hypothesis 列表（供生成 HumanJudgment）
        """
        degraded = []
        with self.connect() as conn:
            # 读取所有验证记录，按 hypothesis 分组按日期排序
            hyps = conn.execute("""
                SELECT hypothesis_id, cumulative_hits, cumulative_misses, status
                FROM hypotheses WHERE status NOT IN ('失效','暂停')
            """).fetchall()

            for h in hyps:
                hid = h["hypothesis_id"]
                misses_str = h["cumulative_misses"] or "0"
                hits_str = h["cumulative_hits"] or "0"
                misses = int(misses_str)
                hits = int(hits_str)
                total = hits + misses

                # 获取最近 5 条验证记录（按日期倒序）
                recent = conn.execute("""
                    SELECT result, verify_date FROM validations
                    WHERE hypothesis_id=? AND result IN ('支持','不支持')
                    ORDER BY verify_date DESC LIMIT 5
                """, (hid,)).fetchall()

                degraded_reason = None
                new_status = None

                # 规则1：最近3条全是"不支持"
                if len(recent) >= 3 and all(r["result"] == "不支持" for r in recent[:3]):
                    degraded_reason = f"近 3 次验证全部证伪（最近日期：{recent[0]['verify_date']}）"
                    new_status = "失效"

                # 规则2：累计证伪 >= 5
                elif misses >= 5:
                    degraded_reason = f"累计证伪 {misses} 次（命中 {hits} 次），触发降级阈值"
                    new_status = "失效"

                # 规则3：命中率 < 30% 且样本 >= 5
                elif total >= 5 and hits / total < 0.30:
                    degraded_reason = f"命中率 {hits}/{total} = {round(hits/total*100)}%，低于 30% 阈值"
                    new_status = "条件有效"

                if new_status:
                    conn.execute(
                        "UPDATE hypotheses SET status=?, version='v' || CAST(CAST(SUBSTR(version,2) AS INTEGER)+1 AS TEXT) WHERE hypothesis_id=?",
                        (new_status, hid)
                    )
                    auto_jid = f"HJ-AUTO-{hid}"
                    conn.execute(
                        "INSERT OR REPLACE INTO judgments(task_id, question, ai_view, supporting_evidence, counter_evidence, decision_needed, human_conclusion, reason, follow_up) VALUES (?,?,?,?,?,?,?,?,?)",
                        (
                            auto_jid,
                            f"自动降级审查：{hid}",
                            f"系统自动标记为「{new_status}」",
                            f"命中 {hits} 次 / 证伪 {misses} 次",
                            degraded_reason,
                            f"确认是否降级为「{new_status}」",
                            "",
                            "",
                            "人工确认后可恢复或正式废弃",
                        )
                    )
                    self._audit(conn, "auto_degrade", "Hypothesis", hid,
                                {"old_status": h["status"], "new_status": new_status, "reason": degraded_reason})
                    degraded.append({
                        "hypothesis_id": hid,
                        "old_status": h["status"],
                        "new_status": new_status,
                        "reason": degraded_reason,
                        "judgment_id": auto_jid,
                    })

        return degraded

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
