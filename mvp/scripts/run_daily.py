"""运行每日工作流 - MVP 主入口

支持 3 种模式：
  盘前模式（默认）：采集 → 清洗 → 事件化 → 因果链 → 研究问题 → 规律提醒 → 反方审稿 → 汇报
  盘后模式：验证昨日因果链（用今日行情对照昨日预测）→ 生成验证报告
  完整模式：盘前 + 盘后 全部跑

用法：
  python scripts/run_daily.py                  # 盘前模式（默认）
  python scripts/run_daily.py --post-close     # 盘后验证模式（用今日行情验证昨日因果链）
  python scripts/run_daily.py --full           # 完整模式（盘前 + 盘后）
  python scripts/run_daily.py 2026-07-18       # 指定日期
"""
import sys
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database
from mros.workflow import WorkflowEngine

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"
WORKFLOW_YAML = Path(__file__).resolve().parent.parent / "config" / "workflow.yaml"
PENDING_FILE = Path(__file__).resolve().parent.parent / "data" / "pending_items.json"
REPORT_DIR = Path(__file__).resolve().parent.parent / "data" / "reports"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("run_daily")


def mode_pre_open(db: Database, run_date: str) -> dict:
    """盘前模式：完整 9 步工作流"""
    raw_items = []
    if PENDING_FILE.exists():
        raw_items = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
        log.info(f"载入 {len(raw_items)} 条待处理事件")

    engine = WorkflowEngine(WORKFLOW_YAML, db)
    result = engine.run(run_date=run_date, raw_items=raw_items)

    # 清理
    if raw_items and PENDING_FILE.exists():
        PENDING_FILE.unlink()
        log.info("已清空 pending 列表")
    return result


def mode_post_close(db: Database, run_date: str) -> dict:
    """盘后模式：用今日行情验证昨日因果链预测"""
    yesterday = (datetime.fromisoformat(run_date) - timedelta(days=1)).strftime("%Y-%m-%d")

    # 查昨日的主因果链
    chains = db.list("CausalChain")
    main_chains = [c for c in chains if c["chain_id"].endswith("-M")]
    if not main_chains:
        log.info(f"无因果链可验证")
        return {"post_close": "no chains to verify", "run_date": run_date}

    log.info(f"用 {run_date} 行情验证 {len(main_chains)} 条因果链（来自 {yesterday} 或更早）")

    from mros.roles.validator import Validator
    from mros.roles.base import Context
    v = Validator()
    ctx = Context(db=db, run_date=run_date, upstream={"mode": "post-close"})
    result = v.run(ctx)
    records = result.get("validation_records", [])
    summary = result.get("validation_summary", {})

    hit = summary.get("hit", 0) if isinstance(summary, dict) else 0
    miss = summary.get("miss", 0) if isinstance(summary, dict) else 0
    partial = summary.get("partial", 0) if isinstance(summary, dict) else 0
    nodata = summary.get("nodata", 0) if isinstance(summary, dict) else 0

    # 生成简短的盘后验证报告
    report_lines = [
        f"# 盘后验证报告 - {run_date}",
        f"",
        f"> 用今日行情验证此前生成的因果链预测。",
        f"",
        f"| 指标 | 数值 |",
        f"|---|---|",
        f"| 验证因果链数 | {len(records)} |",
        f"| ✅ 支持 | {hit} |",
        f"| ❌ 不支持 | {miss} |",
        f"| 🟡 部分支持 | {partial} |",
        f"| ⬜ 数据不可用 | {nodata} |",
        f"",
        f"## 逐链详情",
        f"",
        f"| 因果链 | 预测 | 实际 | 结果 | 参考指数 |",
        f"|---|---|---|---|---|",
    ]
    for r in records:
        icon = {"支持": "✅", "不支持": "❌", "部分支持": "🟡"}.get(r["result"], "⬜")
        report_lines.append(
            f"| `{r['chain_id']}` | {r['predicted_direction']} "
            f"| {r['actual_direction']} | {icon} {r['result']} "
            f"| {r.get('anomalies','')[:50]} |"
        )
    report_lines.append("")
    report_lines.append(f"> ⚠️ 验证结果会累积写入对应假设的历史记录。被多次证伪的链条将触发人工审查。")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"postclose_{run_date}.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    return {
        "post_close": {
            "total": len(records), "hit": hit, "miss": miss,
            "partial": partial, "nodata": nodata,
            "report": str(report_path),
        }
    }


def print_summary(result: dict):
    print("\n" + "=" * 60)
    if "results" in result:
        # 盘前模式
        print(f" Market Research OS · 每日工作流 - {result['run_date']}")
        print("=" * 60)
        for step_id, r in result["results"].items():
            status_icon = "✓" if r["status"] == "ok" else "✗"
            print(f"  {status_icon} {step_id:25s} {r['elapsed_ms']:>5d} ms")
        s = result["summary"]
        print(f"\n 总计 {s['total_steps']} 步 / 成功 {s['ok']} / 失败 {s['error']}")
        report_path = result["results"].get("report", {}).get("output", {}).get("daily_report")
        if report_path:
            print(f"\n 日报已生成：{report_path}")
    elif "post_close" in result:
        pc = result["post_close"]
        print(f" 盘后验证 - {result['run_date']}")
        print("=" * 60)
        print(f"  验证 {pc['total']} 条 → ✅{pc['hit']} ❌{pc['miss']} 🟡{pc['partial']} ⬜{pc['nodata']}")
        if pc.get("report"):
            print(f"\n 验证报告：{pc['report']}")


if __name__ == "__main__":
    mode = "pre-open"
    run_date = datetime.now().strftime("%Y-%m-%d")

    args = sys.argv[1:]
    if "--post-close" in args:
        mode = "post-close"
    elif "--full" in args:
        mode = "full"
    for a in args:
        if not a.startswith("--") and re.match(r"^\d{4}-\d{2}-\d{2}$", a):
            run_date = a
            break

    import re
    db = Database(DB_PATH)
    db.init()

    if mode == "post-close":
        result = mode_post_close(db, run_date)
        print_summary({"post_close": result["post_close"], "run_date": run_date})
    elif mode == "full":
        pre = mode_pre_open(db, run_date)
        print_summary(pre)
        post = mode_post_close(db, run_date)
        print_summary({"post_close": post["post_close"], "run_date": run_date})
    else:
        result = mode_pre_open(db, run_date)
        print_summary(result)
