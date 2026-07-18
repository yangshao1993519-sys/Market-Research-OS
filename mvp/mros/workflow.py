"""
工作流引擎 - 按 daily_workflow.yaml 编排各 AI 角色
- 支持 depends_on（DAG）
- 上下文跨步骤流转
- 单步失败不中断整体（可配置）
"""
from __future__ import annotations
import logging
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

from .db import Database
from .roles.base import Context
from .roles.collector import Collector
from .roles.curator import Curator
from .roles.event_parser import EventParser
from .roles.causal_analyst import CausalAnalyst
from .roles.coordinator import ResearchCoordinator
from .roles.validator import Validator
from .roles.pattern_monitor import PatternMonitor
from .roles.red_team import RedTeam
from .roles.report_editor import ReportEditor
from .roles.html_reporter import HTMLReportEditor
from .roles.knowledge_lifecycle import KnowledgeLifecycleManager

log = logging.getLogger("mros.workflow")


# 角色注册表 - 名字 → 实例
ROLE_REGISTRY = {
    "Collector": Collector(),
    "Curator": Curator(),
    "EventParser": EventParser(),
    "CausalAnalyst": CausalAnalyst(),
    "ResearchCoordinator": ResearchCoordinator(),
    "Validator": Validator(),
    "PatternMonitor": PatternMonitor(),
    "RedTeamReviewer": RedTeam(),
    "ReportEditor": HTMLReportEditor(),
    "KnowledgeLifecycleManager": KnowledgeLifecycleManager(),
}


class WorkflowEngine:
    def __init__(self, workflow_yaml: str | Path, db: Database):
        self.workflow_yaml = Path(workflow_yaml)
        with open(self.workflow_yaml, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        self.steps = cfg["workflow"]
        self.db = db
        self._validate_dag()

    def _validate_dag(self):
        ids = {s["id"] for s in self.steps}
        for s in self.steps:
            for dep in s.get("depends_on", []):
                if dep not in ids:
                    raise ValueError(f"step {s['id']} depends on missing step {dep}")

    def run(self, run_date: str, raw_items: list[dict] | None = None) -> dict[str, Any]:
        upstream: dict[str, Any] = {"raw_items": raw_items or []}
        results: dict[str, Any] = {}

        for step in self.steps:
            step_id = step["id"]
            role_name = step["role"]
            if role_name not in ROLE_REGISTRY:
                log.warning("step %s: role %s not registered, skip", step_id, role_name)
                continue

            role = ROLE_REGISTRY[role_name]
            ctx = Context(db=self.db, run_date=run_date, upstream=upstream)
            t0 = time.time()
            try:
                out = role.run(ctx)
                results[step_id] = {"status": "ok", "output": out, "elapsed_ms": int((time.time() - t0) * 1000)}
                # 把产出合并进 upstream，key=step_id
                if isinstance(out, dict):
                    upstream.update(out)
            except Exception as e:
                log.exception("step %s failed", step_id)
                results[step_id] = {"status": "error", "error": str(e), "elapsed_ms": int((time.time() - t0) * 1000)}
                # 不中断：让后续步骤拿到部分上游
        return {"run_date": run_date, "results": results, "summary": self._summary(results)}

    def _summary(self, results: dict) -> dict:
        ok = sum(1 for r in results.values() if r["status"] == "ok")
        err = sum(1 for r in results.values() if r["status"] == "error")
        return {"total_steps": len(results), "ok": ok, "error": err}
