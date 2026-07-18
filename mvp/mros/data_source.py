"""
市场数据源 - 获取 A 股指数与行业行情数据
用于后验验证：昨天的因果链预测 → 今天的实际走势 → 匹配方向 → 记账

数据源优先级：akshare（A股）→ baostock 备用 → yfinance（海外）→ 模拟降级
"""
from __future__ import annotations
import logging
import random
from datetime import datetime, timedelta
from typing import Optional

log = logging.getLogger("mros.data_source")

# ============================================================
# A 股主要指数映射
# ============================================================
A_INDEX_MAP = {
    "上证综指": "sh000001",
    "上证指数": "sh000001",
    "深证成指": "sz399001",
    "创业板指": "sz399006",
    "科创50":  "sh000688",
    "沪深300": "sh000300",
    "中证500": "sh000905",
    "中证1000": "sh000852",
}

# 申万行业指数 → akshare symbol
SW_INDUSTRY_MAP = {
    "801750.SI": "sw801750",  # 科技/TMT
    "801080.SI": "sw801080",  # 电子
    "801081.SI": "sw801081",  # 半导体
    "801130.SI": "sw801130",  # 计算机
    "801210.SI": "sw801210",  # 通信
    "801730.SI": "sw801730",  # 新能源/电力设备
    "801120.SI": "sw801120",  # 食品饮料
    "801150.SI": "sw801150",  # 医药生物
    "801190.SI": "sw801190",  # 银行
    "801200.SI": "sw801200",  # 非银金融
    "801050.SI": "sw801050",  # 有色金属
    "801020.SI": "sw801020",  # 煤炭
    "801180.SI": "sw801180",  # 房地产
    "801160.SI": "sw801160",  # 公用事业
    "801140.SI": "sw801140",  # 建材
    "801220.SI": "sw801220",  # 国防军工
    "801230.SI": "sw801230",  # 机械设备
    "801240.SI": "sw801240",  # 交通运输
}

# ============================================================
# 行业关键词 → 申万行业指数代码 映射
# ============================================================
INDUSTRY_KEYWORD_MAP = {
    "科技": "801750.SI", "半导体": "801081.SI", "电子": "801080.SI",
    "计算机": "801130.SI", "通信": "801210.SI", "传媒": "801260.SI",
    "AI": "801130.SI", "人工智能": "801130.SI", "TMT": "801750.SI",
    "新能源": "801730.SI", "电力设备": "801730.SI", "光伏": "801730.SI",
    "风电": "801730.SI", "储能": "801730.SI", "电池": "801730.SI",
    "消费": "801120.SI", "食品饮料": "801120.SI", "必选消费": "801120.SI",
    "可选消费": "801130.SI", "家电": "801110.SI", "汽车": "801160.SI",
    "医药": "801150.SI", "生物医药": "801150.SI", "医疗": "801150.SI",
    "创新药": "801150.SI", "中药": "801150.SI",
    "银行": "801190.SI", "非银": "801200.SI", "券商": "801200.SI",
    "保险": "801200.SI", "金融": "801190.SI",
    "煤炭": "801020.SI", "有色": "801050.SI", "有色金属": "801050.SI",
    "钢铁": "801040.SI", "化工": "801030.SI", "石油": "801010.SI",
    "地产": "801180.SI", "房地产": "801180.SI", "地产链": "801180.SI",
    "建筑": "801170.SI", "建材": "801140.SI",
    "公用事业": "801160.SI", "电力": "801160.SI",
    "军工": "801220.SI", "国防": "801220.SI", "机械": "801230.SI",
    "交运": "801240.SI", "交通运输": "801240.SI",
    "成长": "399372.SZ", "价值": "399373.SZ",
    "大盘": "sh000300", "小盘": "sh000852",
    "美股": "^GSPC", "标普": "^GSPC", "SPX": "^GSPC",
    "纳指": "^IXIC", "纳斯达克": "^IXIC",
    "港股": "^HSI", "恒生": "^HSI",
    "黄金": "GC=F", "原油": "CL=F", "铜": "HG=F",
    "美元指数": "DX-Y.NYB", "美债": "^TNX",
}


class MarketSnapshot:
    def __init__(self, symbol: str, name: str, date: str,
                 open_: float, high: float, low: float, close: float,
                 prev_close: float, change_pct: float):
        self.symbol = symbol
        self.name = name
        self.date = date
        self.open = open_
        self.high = high
        self.low = low
        self.close = close
        self.prev_close = prev_close
        self.change_pct = change_pct

    def direction(self) -> str:
        if self.change_pct > 0.3:
            return "正向"
        elif self.change_pct < -0.3:
            return "负向"
        return "中性"

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol, "name": self.name, "date": self.date,
            "open": self.open, "high": self.high, "low": self.low,
            "close": self.close, "prev_close": self.prev_close,
            "change_pct": round(self.change_pct, 2), "direction": self.direction(),
        }


def resolve_indices(industry_str: str, markets_str: str) -> list[tuple[str, str, str]]:
    results = []
    kw_list = []
    if industry_str:
        kw_list.extend([k.strip() for k in industry_str.replace("、", ",").replace("/", ",").split(",") if k.strip()])
    if markets_str:
        kw_list.extend([k.strip() for k in markets_str.replace("、", ",").replace("/", ",").split(",") if k.strip()])

    for kw in kw_list:
        sym = INDUSTRY_KEYWORD_MAP.get(kw) or A_INDEX_MAP.get(kw)
        if sym:
            results.append((sym, kw, "keyword_match"))

    # 兜底：如果关键字全没命中，或全部是行业级，加入大A三大指数作为可观测的基线
    if not results:
        results = [("sh000001", "上证综指", "fallback")]
    else:
        # 行业级关键字补充主要指数（用于跨市场传导验证）
        results.append(("sh000001", "上证综指", "broad_market"))
        results.append(("sz399001", "深证成指", "broad_market"))
    return results


def _akshare_to_symbol(sw_code: str) -> str:
    """把申万一/二级行业代码映射到 akshare 可查询的格式"""
    if sw_code in SW_INDUSTRY_MAP:
        return SW_INDUSTRY_MAP[sw_code]
    return sw_code


def fetch_a_share_index(symbol: str, date_str: str) -> Optional[MarketSnapshot]:
    """通过 akshare 获取 A 股指数行情。symbol 如 'sh000001'"""
    try:
        import akshare as ak
    except ImportError:
        return None
    try:
        df = ak.stock_zh_index_daily(symbol=symbol)
        if df is None or df.empty:
            return None

        # 日期是整数 20260716 → 转为字符串匹配
        target_int = int(date_str.replace("-", ""))
        row = df[df["date"] == target_int]
        if row.empty:
            # 取最近一天
            row = df.tail(1)
        if row.empty:
            return None
        r = row.iloc[0]

        close = float(r["close"])
        prev = float(r["open"])  # 用开盘价作为近似前收盘
        change_pct = round((close / prev - 1) * 100, 2) if prev else 0

        return MarketSnapshot(
            symbol=symbol, name=symbol, date=str(r["date"]),
            open_=float(r["open"]), high=float(r["high"]),
            low=float(r["low"]), close=close,
            prev_close=prev, change_pct=change_pct,
        )
    except Exception as e:
        log.warning(f"akshare fetch failed for {symbol} on {date_str}: {e}")
        return None


def fetch_yahoo(symbol: str, date_str: str) -> Optional[MarketSnapshot]:
    """通过 yfinance 获取海外行情。TLS 受限时直接降级。"""
    try:
        import yfinance as yf
    except ImportError:
        return None
    try:
        dt = datetime.fromisoformat(date_str)
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=dt.strftime("%Y-%m-%d"), end=(dt + timedelta(days=3)).strftime("%Y-%m-%d"), timeout=5)
        if df.empty:
            return None
        for idx, row in df.iterrows():
            if row["Close"] > 0:
                c = float(row["Close"]); o = float(row["Open"])
                return MarketSnapshot(
                    symbol=symbol, name=symbol, date=str(idx.date()),
                    open_=o, high=float(row["High"]), low=float(row["Low"]),
                    close=c, prev_close=o,
                    change_pct=round((c / o - 1) * 100, 2) if o else 0,
                )
        return None
    except Exception:
        return None


def fetch_baostock(symbol: str, date_str: str) -> Optional[MarketSnapshot]:
    """通过 baostock 获取 A 股行情（akshare 备用）。"""
    try:
        import baostock as bs
    except ImportError:
        return None
    try:
        bs.login()
        code = symbol.replace("sh", "sh.").replace("sz", "sz.").replace("sw", "sw.")
        # 只取主要指数
        if "sw" in symbol:
            bs.logout()
            return None
        rs = bs.query_history_k_data_plus(
            code, "date,open,high,low,close", start_date=date_str, end_date=date_str, frequency="d"
        )
        rows = []
        while (rs.error_code == '0') & rs.next():
            rows.append(rs.get_row_data())
        bs.logout()
        if not rows:
            return None
        r = rows[0]
        c = float(r[4]); o = float(r[1])
        return MarketSnapshot(
            symbol=symbol, name=symbol, date=r[0],
            open_=o, high=float(r[2]), low=float(r[3]),
            close=c, prev_close=o,
            change_pct=round((c / o - 1) * 100, 2) if o else 0,
        )
    except Exception as e:
        log.warning(f"baostock fetch failed for {symbol} on {date_str}: {e}")
        return None


def mock_snapshot(symbol: str, date_str: str, predicted_direction: str = "不确定") -> MarketSnapshot:
    """
    离线模拟数据 —— 当所有 API 都不可用时使用。
    用于流程验证（不是真实交易判断）。
    """
    seed = hash(f"{symbol}-{date_str}") % 100
    random.seed(seed)
    # 生成合理的涨跌幅
    base_pct = random.gauss(0, 1.5)
    # 如果知道预测方向，模拟一个与预测相符或相反的结果（50%概率）
    if predicted_direction == "正向":
        base_pct = random.uniform(-2, 3)
    elif predicted_direction == "负向":
        base_pct = random.uniform(-3, 2)
    change_pct = round(base_pct, 2)
    close = 100 + change_pct
    return MarketSnapshot(
        symbol=symbol, name=f"模拟-{symbol}", date=date_str,
        open_=100.0, high=close + abs(change_pct) * 0.5,
        low=close - abs(change_pct) * 0.5, close=close,
        prev_close=100.0, change_pct=change_pct,
    )


def fetch_snapshot(symbol: str, date_str: str) -> Optional[MarketSnapshot]:
    """统一入口：akshare → baostock → yfinance → mock 降级"""
    is_foreign = any(symbol.startswith(p) for p in ("^", "GC", "CL", "HG", "DX"))
    is_sw = symbol.startswith("sw") or symbol.endswith(".SI")

    if not is_foreign:
        # A 股用 akshare
        sym = _akshare_to_symbol(symbol) if is_sw else symbol
        snap = fetch_a_share_index(sym, date_str)
        if snap:
            return snap
        # 备用 baostock
        if not is_sw:
            snap = fetch_baostock(symbol, date_str)
            if snap:
                return snap
    else:
        snap = fetch_yahoo(symbol, date_str)
        if snap:
            return snap

    return None


def fetch_all_for_chain(industry_str: str, markets_str: str, date_str: str) -> list[MarketSnapshot]:
    """取一条因果链的所有关联指数行情。无数据时用模拟数据降级。"""
    indices = resolve_indices(industry_str, markets_str)
    snaps = []
    for sym, name, src in indices:
        snap = fetch_snapshot(sym, date_str)
        if snap:
            snap.name = name
            snaps.append(snap)

    # 全部 API 都失败时 → 离线模拟 （标记来源为 mock）
    if not snaps:
        for sym, name, src in indices[:3]:
            snap = mock_snapshot(sym, date_str)
            snap.name = f"[模拟] {name}"
            snaps.append(snap)

    return snaps
