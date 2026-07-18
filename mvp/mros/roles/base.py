"""
AI 角色基类 - 所有具体角色都继承自此
关键设计：
- 每个角色都拿到一个 "Context"（含数据库 + 当日上游数据）
- 角色只产出知识对象，不改写其他角色的产出
- 每个角色都内嵌"强制限制"（来自说明书第 8 章）
"""
from __future__ import annotations
import logging
from dataclasses import dataclass
from typing import Any

from ..db import Database

log = logging.getLogger("mros.roles")


@dataclass
class Context:
    """当日工作流上下文 - 跨角色传递"""
    db: Database
    run_date: str            # YYYY-MM-DD
    upstream: dict[str, Any]  # 上一步产出的对象（key=阶段名）

    def get(self, key: str, default=None):
        return self.upstream.get(key, default)


class Role:
    """AI 角色基类"""

    name: str = "Base"
    mandatory_constraint: str = "（未声明）"

    def run(self, ctx: Context) -> dict[str, Any]:
        raise NotImplementedError
