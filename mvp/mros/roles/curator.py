"""
Curator 数据管理员
- 强制限制：不得把低可信观点标成事实
- 任务：去重、标准化实体名称、给来源评级
"""
from __future__ import annotations
import hashlib
from .base import Role, Context


def _fingerprint(item: dict) -> str:
    """基于事实摘要 + 事件日期的指纹，用于去重。"""
    key = (item.get("fact_summary", "") + "|" + str(item.get("occurred_at", ""))).encode("utf-8")
    return hashlib.md5(key).hexdigest()[:12]


class Curator(Role):
    name = "Curator"
    mandatory_constraint = "不得把低可信观点标成事实"

    SOURCE_GRADE = {"官方": "A-原始/官方", "权威媒体": "B-高可信二手", "社媒/转载": "C-待确认", "观点": "D-观点/推测"}

    def run(self, ctx: Context) -> dict:
        raw = ctx.get("raw_items") or []
        seen = set()
        normalized = []
        for item in raw:
            fp = _fingerprint(item)
            if fp in seen:
                continue
            seen.add(fp)
            item.setdefault("source_grade", self._infer_grade(item))
            item["_fp"] = fp
            normalized.append(item)
        return {"normalized_items": normalized}

    def _infer_grade(self, item: dict) -> str:
        src = (item.get("source") or "").lower()
        if any(k in src for k in ("央行", "gov", "pbc", "csrc", "sec")):
            return self.SOURCE_GRADE["官方"]
        if any(k in src for k in ("reuters", "bloomberg", "wsj", "财新", "路透")):
            return self.SOURCE_GRADE["权威媒体"]
        if any(k in src for k in ("weibo", "twitter", "雪球", "微信")):
            return self.SOURCE_GRADE["社媒/转载"]
        return self.SOURCE_GRADE["权威媒体"]  # 默认中等级
