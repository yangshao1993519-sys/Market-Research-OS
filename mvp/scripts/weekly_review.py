"""周复盘脚本 — 每周五/周末汇总一周证据，统计因果链命中率，生成周报"""
import sys
import json
import re
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mros.db import Database

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "mros.db"
REPORT_DIR = Path(__file__).resolve().parent.parent / "data" / "reports"

WEEKLY_TEMPLATE = """# Market Research OS 周度复盘报告
## {week_start} → {week_end}

<p align="right"><sub>系统版本 v0.1 · 生成时间 {generated_at} · 仅供研究参考</sub></p>

---

## 一、本周统计摘要

| 指标 | 数值 |
|:---|---:|
| 周内交易日 | {trading_days} |
| 累计主因果链 | {total_chains} |
| 支持假设 | {hit} ({hit_pct}) |
| 不支持假设 | {miss} ({miss_pct}) |
| 部分支持 | {partial} ({partial_pct}) |
| 数据不可用 | {nodata} |
| 本周命中率 | {hit_rate} |
| 新规律提醒 | {alert_count} |
| 待人工判断 | {judgment_count} |

---

## 二、本周因果链逐日验证

{chain_details}

---

## 三、本周规律表现

{pattern_perf}

---

## 四、被证伪/削弱的结论

{refuted}

---

## 五、本周知识变化

{knowledge_changes}

---

## 六、下周研究重点建议

{next_week_focus}

---

## 七、系统质量自检

- [ ] 本周是否有结论被修改、降级或证伪？（证明系统不是只会确认自己）
- [ ] AI 置信度与实际正确率是否一致？（防过度自信）
- [ ] 是否有反向案例被隐藏或忽略？
- [ ] 规律提醒结果是否符合历史概率？

---

<p align="center"><sub>— Market Research OS v0.1 · 周复盘 {week_start} —</sub></p>
<p align="center"><sub>⚠️ 历史统计和规律提醒均可能失效。本报告不构成投资建议。</sub></p>
"""


def get_week_dates(run_date: str = None) -> tuple[str, str, str]:
    """返回 (week_start, week_end, today)"""
    if run_date:
        today = datetime.fromisoformat(run_date)
    else:
        today = datetime.now()
    # 本周一
    monday = today - timedelta(days=today.weekday())
    # 本周日
    sunday = monday + timedelta(days=6)
    return monday.strftime("%Y-%m-%d"), sunday.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")


def parse_validation_records(db: Database, week_start: str, week_end: str) -> dict:
    """从数据库拉取本周的验证记录"""
    all_validations = db.list("Validation")
    week_vals = []
    for v in all_validations:
        vd = v.get("verify_date", "")
        if not vd:
            continue
        # 过滤占位记录（盘前模式生成的待验证记录）
        result = v.get("result", "")
        if "待验证" in result or "占位" in result:
            continue
        if week_start <= vd <= week_end:
            week_vals.append(v)

    # 统计
    hit = sum(1 for v in week_vals if v.get("result") == "支持")
    miss = sum(1 for v in week_vals if v.get("result") == "不支持")
    partial = sum(1 for v in week_vals if "部分" in str(v.get("result", "")))
    nodata = sum(1 for v in week_vals if "无数据" in str(v.get("result", ""))
                 or "无法判断" in str(v.get("result", ""))
                 or "无法验证" in str(v.get("result", "")))
    total = len(week_vals)

    # 按日期分组
    by_date = defaultdict(list)
    for v in week_vals:
        by_date[v.get("verify_date", "未知")].append(v)

    valid = total - nodata
    hit_rate = f"{hit}/{valid} = {round(hit / valid * 100, 1)}%" if valid > 0 else "N/A"
    return {
        "week_vals": week_vals,
        "by_date": dict(by_date),
        "total": total, "hit": hit, "miss": miss,
        "partial": partial, "nodata": nodata,
        "hit_rate": hit_rate,
    }


def render_chain_details(by_date: dict) -> str:
    lines = []
    for date_str in sorted(by_date.keys()):
        vals = by_date[date_str]
        lines.append(f"### {date_str}\n")
        lines.append("| 因果链 | 预测方向 | 实际方向 | 结果 | 详情 |")
        lines.append("|:---|:---|:---|:---|:---|")
        for v in vals:
            rid = v.get("result", "")
            icon = {"支持": "✅", "不支持": "❌", "部分支持": "🟡"}.get(rid, "⬜")
            lines.append(
                f"| `{v.get('chain_id','?')}` | {v.get('predicted_direction','?')} "
                f"| {v.get('actual_direction','?')} | {icon} {rid} "
                f"| {v.get('anomalies','')[:60]} |"
            )
        lines.append("")
    return "\n".join(lines)


def render_refuted(week_vals: list) -> str:
    refuted = [v for v in week_vals if v.get("result") == "不支持"]
    if not refuted:
        return "> ✅ 本周所有主因果链未被明显证伪。\n"
    lines = ["以下结论被本周市场实际走势削弱：\n"]
    for v in refuted:
        lines.append(f"- **{v['chain_id']}**：预测 {v.get('predicted_direction')}，实际 {v.get('actual_direction')}。{v.get('conclusion','')}")
    return "\n".join(lines)


def render_pattern_perf(db: Database) -> str:
    patterns = db.list("Pattern")
    lines = []
    for p in patterns:
        lines.append(f"- **{p.get('name','?')}**：{p.get('trigger','')}，当前状态 {p.get('status','?')}，下次提醒 {p.get('next_alert_date','?')}")
    return "\n".join(lines) if lines else "（暂无活跃规律）"


def render_knowledge_changes(db: Database) -> str:
    chains = db.list("CausalChain")
    updated = [c for c in chains if c.get("version") and c["version"] != "v0.1"]
    if not updated:
        return "> 本周无知识对象版本变更。\n"
    lines = ["本周版本变更：\n"]
    for c in updated:
        lines.append(f"- `{c['chain_id']}` → {c.get('version','?')}（状态：{c.get('status','?')}）")
    return "\n".join(lines)


def render_next_week_focus(week_vals: list) -> str:
    refuted_chains = [v["chain_id"] for v in week_vals if v.get("result") == "不支持"]
    supported_chains = [v["chain_id"] for v in week_vals if v.get("result") == "支持"]

    lines = []
    if refuted_chains:
        lines.append(f"1. **审查被证伪的链条**：{', '.join(refuted_chains[:3])}，检查是数据错误、替代因果还是市场状态变化导致。")
    if supported_chains:
        lines.append(f"2. **积累支持证据**：{', '.join(supported_chains[:3])} 方向正确，继续跟踪前瞻指标。")
    lines.append("3. **更新市场状态分类**：确认当前处于何种 regime，不同 regime 下的传导链可能有不同表现。")
    lines.append("4. **清理低价值问题**：删除本周未产生任何新证据的研究问题。")
    if not lines:
        lines.append("（待验证记录积累后自动生成）")
    return "\n".join(lines)


def main(run_date: str = None):
    db = Database(DB_PATH)
    week_start, week_end, today = get_week_dates(run_date)
    stats = parse_validation_records(db, week_start, week_end)

    valid = stats["total"] - stats["nodata"]
    report = WEEKLY_TEMPLATE.format(
        week_start=week_start,
        week_end=week_end,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        trading_days=len(stats["by_date"]),
        total_chains=stats["total"],
        hit=stats["hit"],
        hit_pct=f"{round(stats['hit']/max(stats['total'],1)*100)}%",
        miss=stats["miss"],
        miss_pct=f"{round(stats['miss']/max(stats['total'],1)*100)}%",
        partial=stats["partial"],
        partial_pct=f"{round(stats['partial']/max(stats['total'],1)*100)}%",
        nodata=stats["nodata"],
        hit_rate=stats["hit_rate"],
        alert_count=db.count("Pattern"),
        judgment_count=db.count("HumanJudgment"),
        chain_details=render_chain_details(stats["by_date"]),
        pattern_perf=render_pattern_perf(db),
        refuted=render_refuted(stats["week_vals"]),
        knowledge_changes=render_knowledge_changes(db),
        next_week_focus=render_next_week_focus(stats["week_vals"]),
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORT_DIR / f"weekly_{week_start}.md"
    out_path.write_text(report, encoding="utf-8")
    print(f"✓ 周复盘报告已生成：{out_path}")
    print(f"  周期：{week_start} → {week_end}")
    print(f"  验证记录：{stats['total']} 条 / 命中 {stats['hit']} / 证伪 {stats['miss']} / 部分 {stats['partial']}")
    return str(out_path)


if __name__ == "__main__":
    date_arg = sys.argv[1] if len(sys.argv) > 1 else None
    main(run_date=date_arg)
