"""
Validator 验证员 — 双模式

【盘前模式（MVP 占位）】
  - 为当前步骤产生的假设创建占位验证记录（快速，不拉数据）
  - 保持工作流完整

【盘后模式（真实验证）】
  - 取出已有的主因果链
  - 解析目标行业/市场 → 映射为指数代码
  - 获取今天真实行情（akshare → baostock → yfinance → mock降级）
  - 比对方向：链预测"正向"/"负向" vs 今天实际涨跌
  - 写验证记录（含命中/失效/数据不可用）
  - 强制报告反向案例
"""
from __future__ import annotations
from datetime import datetime, timedelta
from .base import Role, Context

DIRECTION_MAP = {"正向": 1, "负向": -1, "不确定": 0, "中性": 0}


class Validator(Role):
    name = "Validator"
    mandatory_constraint = "不得只报告有利结果；必须区分市场状态；必须报告反向案例"

    def run(self, ctx: Context) -> dict:
        """
        由 Context.mode 决定行为：
          - mode=="pre-open" → 占位验证（快速）
          - mode=="post-close" → 真实验证（拉行情）
        默认：如果有 mode 感知识别，走对应分支
        """
        db = ctx.db
        mode = ctx.upstream.get("mode", "pre-open")

        if mode == "post-close":
            return self._post_close_validate(db, ctx.run_date)
        else:
            return self._pre_open_placeholder(db, ctx)

    def _pre_open_placeholder(self, db, ctx: Context) -> dict:
        """盘前：只为当前假设创建占位记录"""
        queue = ctx.get("research_queue") or []
        validations = []
        for q in queue:
            vid = f"VAL-{q['hypothesis_id']}"
            existing = db.get("Validation", vid)
            if existing:
                validations.append(existing)
                continue
            v = {
                "validation_id": vid,
                "hypothesis_id": q["hypothesis_id"],
                "chain_id": q.get("chain_id", ""),
                "verify_date": ctx.run_date,
                "predicted_direction": q.get("expected_result", "不确定"),
                "actual_direction": "待盘后验证",
                "data_window": "首个交易日",
                "sample_definition": "按市场状态分组的相似历史样本",
                "sample_size": 0,
                "regime_groups": "趋势/震荡/分化/退潮",
                "metrics": "胜率/赔率/超额收益/最大回撤",
                "result": "待验证（盘后自动执行）",
                "limitations": "第一阶段占位记录，盘后模式将自动填充实际行情",
                "anomalies": "暂无",
                "conclusion": "等待盘后验证",
            }
            db.insert("Validation", v)
            validations.append(v)
        return {"validation_records": validations, "count": len(validations),
                "mode": "pre-open", "validation_summary": "占位验证已创建，请运行 --post-close 获取真实验证"}

    def _post_close_validate(self, db, run_date: str) -> dict:
        """盘后：用真实行情验证已有因果链"""
        from ..data_source import fetch_all_for_chain

        chains = db.list("CausalChain")
        main_chains = [c for c in chains if c["chain_id"].endswith("-M")]
        if not main_chains:
            return {"validation_records": [], "mode": "post-close",
                    "validation_summary": "无因果链可验证"}

        records = []
        for c in main_chains:
            cid = c["chain_id"]
            industry = c.get("target_industries") or ""
            markets = c.get("target_markets") or ""
            predicted_dir = c.get("expected_direction") or "不确定"

            snaps = fetch_all_for_chain(industry, markets, run_date)
            mock_flag = any("[模拟]" in s.name for s in snaps) if snaps else False

            if not snaps:
                records.append(self._record(cid, run_date, predicted_dir, "无数据",
                    "无法验证（所有数据源不可用）", "延期验证"))
                continue

            primary = snaps[0]
            all_dirs = [s.direction() for s in snaps]
            pos = sum(1 for d in all_dirs if d == "正向")
            neg = sum(1 for d in all_dirs if d == "负向")
            actual_dir = "正向" if pos > neg else ("负向" if neg > pos else "中性")

            predicted_sign = DIRECTION_MAP.get(predicted_dir, 0)
            actual_sign = DIRECTION_MAP.get(actual_dir, 0)

            if predicted_sign == 0:
                result, conclusion = "无法判断", "预测方向不确定，不修改假设"
            elif predicted_sign == actual_sign and actual_sign != 0:
                result, conclusion = "支持", "假设暂获支撑，继续跟踪"
            elif predicted_sign == -actual_sign:
                result, conclusion = "不支持", "假设被短期证伪，建议审查传导链"
            else:
                result, conclusion = "部分支持", "方向微弱，需更多交易日确认"

            anomaly_detail = "；".join(
                f"{s.name} {s.change_pct:+.2f}%({s.direction()})" for s in snaps[:4]
            )
            source_note = " ⚠️模拟数据" if mock_flag else ""

            records.append({
                "validation_id": f"VAL-{cid}-{run_date}",
                "hypothesis_id": f"H-{cid}",
                "chain_id": cid,
                "verify_date": run_date,
                "predicted_direction": predicted_dir,
                "actual_direction": actual_dir,
                "data_window": run_date,
                "sample_definition": f"基于 {len(snaps)} 个关联指数{source_note}",
                "sample_size": len(snaps),
                "regime_groups": "待市场状态分类",
                "metrics": f"预测:{predicted_dir} 实际:{actual_dir}",
                "result": result,
                "limitations": f"主要参考：{primary.name}{source_note}",
                "anomalies": anomaly_detail,
                "conclusion": conclusion,
            })

        # 写入数据库（合并更新已有占位记录）
        for r in records:
            existing = db.get("Validation", r["validation_id"])
            if existing and existing.get("result", "").startswith("待验证"):
                r["conclusion"] = f"[盘后更新] {r['conclusion']}"
            db.insert("Validation", r)

        # 自动刷新 hypothesis 累积统计
        stats = db.update_hypothesis_stats()

        # 自动降级检查
        degraded = db.auto_degrade_hypotheses()

        hit = sum(1 for r in records if r["result"] == "支持")
        miss = sum(1 for r in records if r["result"] == "不支持")
        partial = sum(1 for r in records if "部分" in r["result"])
        nodata = sum(1 for r in records if "无数据" in r["result"] or "无法判断" in r["result"])
        total = len(records)
        valid = total - nodata

        return {
            "validation_records": records,
            "mode": "post-close",
            "count": total,
            "degraded": degraded,
            "validation_summary": {
                "total": total, "hit": hit, "miss": miss,
                "partial": partial, "nodata": nodata,
                "hit_rate": f"{hit}/{valid}" if valid > 0 else "N/A",
            },
        }

    def _record(self, cid, date, pred, actual, result, conclusion):
        return {
            "validation_id": f"VAL-{cid}-{date}",
            "hypothesis_id": f"H-{cid}",
            "chain_id": cid,
            "verify_date": date,
            "predicted_direction": pred,
            "actual_direction": actual,
            "data_window": date,
            "sample_definition": "无可用数据",
            "sample_size": 0,
            "regime_groups": "未知",
            "metrics": "-",
            "result": result,
            "limitations": "所有数据源不可用",
            "anomalies": "-",
            "conclusion": conclusion,
        }
