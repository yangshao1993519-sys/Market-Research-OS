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
import re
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


def _render_postclose_html(run_date: str, records: list, hit: int, miss: int, partial: int, nodata: int) -> str:
    valid = hit + miss + partial
    hit_pct = round(hit / max(valid, 1) * 100)
    rows = ""
    for r in records:
        icon = {"支持": "✅", "不支持": "❌", "部分支持": "🟡"}.get(r["result"], "⬜")
        color = {"支持": "color:#1a8040", "不支持": "color:#d94040", "部分支持": "color:#d97706"}.get(r["result"], "")
        rows += f'<tr><td><code>{r["chain_id"]}</code></td><td>{r["predicted_direction"]}</td><td>{r["actual_direction"]}</td><td style="{color};font-weight:600">{icon} {r["result"]}</td><td>{r.get("anomalies","")[:60]}</td></tr>\n'
    return rf"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><title>盘后验证 · {run_date}</title>
<style>*{{margin:0;padding:0;box-sizing:border-box}}body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:#f5f6f8;color:#1a1a2e;line-height:1.7}} 
.header{{background:#1a1a2e;color:#e8e9f0;padding:32px 40px}}h1{{font-size:24px;color:#c9a84c}} 
.stats{{display:grid;grid-template-columns:repeat(5,1fr);gap:0;margin-top:20px;border-top:1px solid rgba(255,255,255,.1);padding-top:18px}}
.stat{{text-align:center}}.stat-val{{font-size:28px;font-weight:700}}.stat-label{{font-size:11px;color:rgba(255,255,255,.5);margin-top:4px}}
.stat-val.hit{{color:#1a8040}}.stat-val.miss{{color:#d94040}}.stat-val.partial{{color:#d97706}}
.container{{max-width:900px;margin:32px auto;padding:0 24px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:6px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.06);margin-bottom:32px}}
thead{{background:#1a1a2e;color:#e8e9f0}}th{{padding:10px 14px;text-align:left;font-size:11px;letter-spacing:.05em}}
td{{padding:10px 14px;border-bottom:1px solid #e2e4e9;font-size:13px}}tr:hover{{background:#f9fafb}}
.footer{{text-align:center;padding:28px;font-size:12px;color:#5a5f7a;background:#1a1a2e;color:rgba(232,233,240,.5);margin-top:40px}}
</style></head><body>
<div class="header"><h1>盘后验证报告 · {run_date}</h1><p style="font-size:13px;color:rgba(255,255,255,.6)">用今日行情验证此前因果链预测方向</p>
<div class="stats"><div class="stat"><div class="stat-val">{len(records)}</div><div class="stat-label">验证总数</div></div>
<div class="stat"><div class="stat-val hit">{hit}</div><div class="stat-label">✅ 支持</div></div>
<div class="stat"><div class="stat-val miss">{miss}</div><div class="stat-label">❌ 不支持</div></div>
<div class="stat"><div class="stat-val partial">{partial}</div><div class="stat-label">🟡 部分</div></div>
<div class="stat"><div class="stat-val">{nodata}</div><div class="stat-label">⬜ 无数据</div></div></div>
<p style="margin-top:14px;font-size:14px">命中率：<strong>{hit}/{valid}</strong> = <strong>{hit_pct}%</strong></p></div>
<div class="container">
<table><thead><tr><th>因果链</th><th>预测方向</th><th>实际方向</th><th>结果</th><th>参考指数</th></tr></thead><tbody>{rows}</tbody></table>
<p style="font-size:12px;color:#5a5f7a">⚠ 验证结果已累积写入对应假设。连续 {miss} 次被证伪的链条将触发人工审查。</p></div>
<div class="footer">Market Research OS v0.1 · {run_date}<br>⚠ 本报告不构成投资建议。历史统计和规律提醒均可能失效。</div></body></html>"""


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

    # 生成盘后验证 HTML 报告
    report_html = _render_postclose_html(run_date, records, hit, miss, partial, nodata)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORT_DIR / f"postclose_{run_date}.html"
    report_path.write_text(report_html, encoding="utf-8")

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
