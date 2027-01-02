"""Ribbon Filter — MA Ribbon + Strength Meter + RS vs NIFTY + Trade-Capture Engine.

Exact Python/NumPy port of:
  - Visible chart.txt  (Guppy MA Ribbon v2.0: Short 3..15, Long 30..60, break tables)
  - JSTT-SM.txt        (JSTT Scanner v7.0: Strength Meter & BO)
  - Q-Trendfilter      (RS vs NIFTY with SMA 50 avg line)

Plus Trade-Capture Enhancements:
  - ATR-normalized Ribbon Compression / Squeeze & Expansion detector
  - Short/Long Ribbon Fan Order, Twist/Flip timestamps & Separation Slope
  - Overextension Guard (distance from M30 in ATR units)
  - Actionable Setup Tagging (SQZ-BRK, PB-M30, EARLY, BO-ALIGN, TREND)
  - Transparent Confluence Score (0-100) & Grade (A+, A, B, W)
"""

from __future__ import annotations

import math
import warnings
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

IST = timezone(timedelta(hours=5, minutes=30))

# =====================================================================
# CONSTANTS & PARAMETERS
# =====================================================================
SHORT_PERIODS: Tuple[int, ...] = (3, 5, 8, 10, 12, 15)
LONG_PERIODS: Tuple[int, ...] = (30, 35, 40, 45, 50, 60)

MA_TYPES: List[str] = ["EMA", "SMA", "HMA", "SMMA (RMA)", "WMA", "VWMA"]
SCAN_TF_OPTIONS: List[str] = ["2", "3", "5", "10", "15", "30", "60", "D"]
PERIOD_OPTIONS: List[str] = ["PD", "PW", "PM"]

# JSTT default parameters (matching JSTT-SM.txt)
JSTT_RSI_LEN = 14
JSTT_MA_TYPE = "EMA"
JSTT_METER_LEN = 21
JSTT_METER_TYPE = "EMA"

# RS Benchmark parameters (matching Q-Trend.txt)
RS_SMA_LEN = 50

# ATR normalization for squeeze / overextension
ATR_LEN = 14

SORT_OPTIONS: List[str] = [
    "Score",
    "Setup",
    "Percentage",
    "Squeeze",
    "Ribbon Time",
    "SM Time",
    "BO Time",
    "Meter Line",
    "RS vs 50%",
    "Ext ATR",
    "Price",
    "Alphabetical",
]

SETUP_PRIORITY: Dict[str, int] = {
    "SQZ-BRK ▲": 100,
    "SQZ-BRK ▼": 99,
    "BO-ALIGN ▲": 92,
    "BO-ALIGN ▼": 91,
    "PB-M30 ▲": 86,
    "PB-M30 ▼": 85,
    "EARLY ▲": 78,
    "EARLY ▼": 77,
    "TREND ▲": 66,
    "TREND ▼": 65,
    "WAIT": 10,
}

# Exact 15 stock groups from JSTT-SM.txt / Q-Trend.txt (cleaned & deduplicated)
STOCK_GROUPS: Dict[str, List[str]] = {
    "High Alpha 1": [
        "ABB", "ADANIENT", "ADANIPORTS", "ALKEM", "ANGELONE", "AUROPHARMA",
        "BAJAJFINSV", "BHARTIARTL", "BOSCHLTD", "BSE", "CAMS", "COFORGE",
        "DMART", "HAL", "HDFCAMC", "INDIGO", "M&M", "MANKIND", "MPHASIS", "NAUKRI",
    ],
    "High Alpha 2": [
        "OFSS", "PAYTM", "POLICYBZR", "POLYCAB", "SIEMENS", "TATAELXSI",
        "TIINDIA", "TRENT", "ASTRAL", "BAJAJ-AUTO", "BDL", "DIXON",
        "EICHERMOT", "HEROMOTOCO", "KEI", "MAZDOCK", "MCX", "MUTHOOTFIN",
        "SUNPHARMA", "TVSMOTOR",
    ],
    "Banks": [
        "ICICIBANK", "AXISBANK", "SBIN", "HDFCBANK", "AUBANK", "INDUSINDBK",
        "INDIANB", "KOTAKBANK", "RBLBANK", "FEDERALBNK", "BANKBARODA",
        "UNIONBANK", "CANBK", "PNB", "IDFCFIRSTB", "BANKINDIA", "BANDHANBNK",
    ],
    "IT": [
        "COFORGE", "TECHM", "HCLTECH", "INFY", "WIPRO", "OFSS", "PERSISTENT",
        "LTM", "MPHASIS", "TCS", "POLICYBZR", "CAMS", "KPITTECH",
    ],
    "Auto": [
        "BOSCHLTD", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO",
        "TVSMOTOR", "TIINDIA", "M&M", "BHARATFORG", "UNOMINDA", "SONACOMS",
        "EXIDEIND", "TMPV", "ASHOKLEY", "MOTHERSON", "FORCEMOT", "HYUNDAI",
    ],
    "Healthcare": [
        "APOLLOHOSP", "DIVISLAB", "ALKEM", "MANKIND", "LUPIN", "GLENMARK",
        "SUNPHARMA", "AUROPHARMA", "LAURUSLABS", "CIPLA", "DRREDDY",
        "ZYDUSLIFE", "TORNTPHARM", "MAXHEALTH", "FORTIS", "BIOCON",
    ],
    "Finance": [
        "CHOLAFIN", "BAJAJFINSV", "BAJFINANCE", "SBILIFE", "HDFCLIFE",
        "LICHSGFIN", "PFC", "SHRIRAMFIN", "BSE", "MUTHOOTFIN", "ICICIGI",
        "MFSL", "SBICARD", "RECLTD", "MCX", "NUVAMA", "CDSL", "LTF",
        "JIOFIN", "ABCAPITAL", "MANAPPURAM", "360ONE",
    ],
    "Realty": [
        "PHOENIXLTD", "GODREJPROP", "OBEROIRLTY", "LODHA", "PRESTIGE", "DLF",
    ],
    "Metal": [
        "APLAPOLLO", "JSWSTEEL", "JINDALSTEL", "HINDALCO", "VEDL",
        "ADANIENT", "HINDZINC", "NATIONALUM", "TATASTEEL", "SAIL",
    ],
    "Energy": [
        "POWERINDIA", "ABB", "GVT&D", "SIEMENS", "ADANIENSOL", "RELIANCE",
        "CGPOWER", "JSWENERGY", "COALINDIA", "BHEL", "ADANIGREEN", "OIL",
        "HINDPETRO", "TATAPOWER", "NTPC", "BPCL", "PETRONET", "ONGC",
        "ADANIPOWER", "GAIL", "SOLARINDS", "WAAREEENER",
    ],
    "PSE": [
        "BEL", "COALINDIA", "COCHINSHIP", "NBCC", "NHPC", "NTPC", "OIL",
        "ONGC", "POWERGRID", "HAL", "CONCOR", "BHEL", "IRFC", "RVNL",
        "IOC", "BDL", "IREDA",
    ],
    "FMCG": [
        "BRITANNIA", "COLPAL", "DABUR", "GODREJCP", "HINDUNILVR", "ITC",
        "MARICO", "NESTLEIND", "TATACONSUM", "UNITDSPR", "VBL", "RADICO",
        "PATANJALI",
    ],
    "Service": [
        "DMART", "BHARTIARTL", "ADANIPORTS", "NAUKRI", "INDIGO", "INDHOTEL",
        "ETERNAL", "SWIGGY",
    ],
    "Infra": [
        "GRASIM", "MAZDOCK", "DALBHARAT", "UPL", "ULTRACEMCO", "SHREECEM",
        "PIIND", "AMBUJACEM", "LT", "CUMMINSIND", "ADANIPORTS", "INDUSTOWER",
        "POLYCAB",
    ],
    "Consumer Durables": [
        "DIXON", "AMBER", "TITAN", "HAVELLS", "VOLTAS", "BLUESTARCO",
        "PGEL", "KALYANKJIL", "CROMPTON", "PAGEIND", "KEI", "KAYNES",
        "SUPREMEIND", "TRENT", "ASIANPAINT", "ASTRAL", "PIDILITIND", "SRF",
    ],
}

SECTOR_INDICES: List[Dict[str, Any]] = [
    {"display": "BANKNIFTY", "aliases": ["BANKNIFTY", "NIFTY BANK"]},
    {"display": "CNXIT", "aliases": ["NIFTY IT", "CNXIT"]},
    {"display": "CNXAUTO", "aliases": ["NIFTY AUTO", "CNXAUTO"]},
    {"display": "NIFTY_HEALTHCARE", "aliases": ["NIFTY HEALTHCARE", "NIFTY HEALTHCARE INDEX"]},
    {"display": "CNXFINANCE", "aliases": ["FINNIFTY", "NIFTY FIN SERVICE", "CNXFINANCE"]},
    {"display": "CNXREALTY", "aliases": ["NIFTY REALTY", "CNXREALTY"]},
    {"display": "CNXMETAL", "aliases": ["NIFTY METAL", "CNXMETAL"]},
    {"display": "CNXENERGY", "aliases": ["NIFTY ENERGY", "CNXENERGY"]},
    {"display": "CNXINFRA", "aliases": ["NIFTY INFRA", "CNXINFRA"]},
    {"display": "CNXSERVICE", "aliases": ["NIFTY SERV SECTOR", "CNXSERVICE"]},
    {"display": "NIFTY_CONSR_DURBL", "aliases": ["NIFTY CONSR DURBL", "NIFTY CONSR DURABLES"]},
    {"display": "CNXFMCG", "aliases": ["NIFTY FMCG", "CNXFMCG"]},
    {"display": "CNXPSE", "aliases": ["NIFTY PSE", "CNXPSE"]},
]

BENCHMARK_ALIASES: List[str] = ["NIFTY", "NIFTY 50", "NIFTY50"]

SYMBOL_ALIASES: Dict[str, List[str]] = {
    "BAJAJ-AUTO": ["BAJAJ-AUTO", "BAJAJ_AUTO"],
    "BAJAJ_AUTO": ["BAJAJ-AUTO", "BAJAJ_AUTO"],
    "LTM": ["LTM", "LTIM"],
    "TMPV": ["TMPV", "TATAMOTORS"],
    "ETERNAL": ["ETERNAL", "ZOMATO"],
    "GVT&D": ["GVT&D", "GET&D"],
    "M&M": ["M&M"],
}


# =====================================================================
# EXACT PINE SCRIPT v6 MOVING AVERAGE & INDICATOR MATH
# =====================================================================
def compute_sma(values: np.ndarray, length: int) -> np.ndarray:
    n = len(values)
    length = int(length)
    if n == 0 or length <= 0 or n < length:
        return np.full(n, np.nan, dtype=float)
    return pd.Series(values, dtype=float).rolling(window=length, min_periods=length).mean().to_numpy()


def compute_ema(values: np.ndarray, length: int) -> np.ndarray:
    """TradingView ta.ema (SMA-seeded exponential moving average)."""
    n = len(values)
    length = int(length)
    out = np.full(n, np.nan, dtype=float)
    if n < length or length <= 0:
        return out

    vals = values.tolist()
    isnan = math.isnan
    run = 0
    seed_idx = -1
    for i in range(n):
        if not isnan(vals[i]):
            run += 1
            if run == length:
                seed_idx = i
                break
        else:
            run = 0
    if seed_idx == -1:
        return out

    alpha = 2.0 / (float(length) + 1.0)
    one_m_a = 1.0 - alpha
    res = [math.nan] * n
    s = 0.0
    for j in range(seed_idx - length + 1, seed_idx + 1):
        s += vals[j]
    prev = s / float(length)
    res[seed_idx] = prev
    for i in range(seed_idx + 1, n):
        v = vals[i]
        if not isnan(v):
            prev = alpha * v + one_m_a * prev
        res[i] = prev
    return np.asarray(res, dtype=float)


def compute_rma(values: np.ndarray, length: int) -> np.ndarray:
    """TradingView ta.rma (Wilder's SMMA, SMA-seeded)."""
    n = len(values)
    length = int(length)
    out = np.full(n, np.nan, dtype=float)
    if n < length or length <= 0:
        return out

    vals = values.tolist()
    isnan = math.isnan
    run = 0
    seed_idx = -1
    for i in range(n):
        if not isnan(vals[i]):
            run += 1
            if run == length:
                seed_idx = i
                break
        else:
            run = 0
    if seed_idx == -1:
        return out

    alpha = 1.0 / float(length)
    one_m_a = 1.0 - alpha
    res = [math.nan] * n
    s = 0.0
    for j in range(seed_idx - length + 1, seed_idx + 1):
        s += vals[j]
    prev = s / float(length)
    res[seed_idx] = prev
    for i in range(seed_idx + 1, n):
        v = vals[i]
        if not isnan(v):
            prev = alpha * v + one_m_a * prev
        res[i] = prev
    return np.asarray(res, dtype=float)


def compute_wma(values: np.ndarray, length: int) -> np.ndarray:
    """TradingView ta.wma (linearly weighted moving average)."""
    n = len(values)
    length = int(length)
    if n < length or length <= 0:
        return np.full(n, np.nan, dtype=float)
    weights = np.arange(1, length + 1, dtype=float)
    denom = weights.sum()
    return (
        pd.Series(values, dtype=float)
        .rolling(window=length, min_periods=length)
        .apply(lambda x: float(np.dot(x, weights) / denom), raw=True)
        .to_numpy()
    )


def compute_hma(values: np.ndarray, length: int) -> np.ndarray:
    """TradingView ta.hma = WMA(2*WMA(n/2) - WMA(n), sqrt(n))."""
    length = max(1, int(length))
    half = max(1, length // 2)
    sqrt_l = max(1, int(round(math.sqrt(length))))
    w_half = compute_wma(values, half)
    w_full = compute_wma(values, length)
    return compute_wma(2.0 * w_half - w_full, sqrt_l)


def compute_vwma(values: np.ndarray, volume: np.ndarray, length: int) -> np.ndarray:
    """TradingView ta.vwma = SMA(src * vol, len) / SMA(vol, len) (falls back to SMA if no volume)."""
    length = int(length)
    vol = np.nan_to_num(volume.astype(float), nan=0.0)
    if float(np.sum(vol)) <= 0.0:
        return compute_sma(values, length)
    num = compute_sma(values * vol, length)
    den = compute_sma(vol, length)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where((~np.isnan(den)) & (den != 0.0), num / den, np.nan)
    return out


def compute_ma(values: np.ndarray, length: int, ma_type: str = "EMA", volume: Optional[np.ndarray] = None) -> np.ndarray:
    t = str(ma_type).upper().strip()
    if t == "SMA":
        return compute_sma(values, length)
    if t == "EMA":
        return compute_ema(values, length)
    if t == "HMA":
        return compute_hma(values, length)
    if t in ("SMMA (RMA)", "RMA", "SMMA"):
        return compute_rma(values, length)
    if t == "WMA":
        return compute_wma(values, length)
    if t == "VWMA":
        v = volume if volume is not None else np.zeros(len(values), dtype=float)
        return compute_vwma(values, v, length)
    return compute_ema(values, length)


def compute_atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, length: int = ATR_LEN) -> np.ndarray:
    n = len(close)
    if n == 0:
        return np.array([], dtype=float)
    tr = np.full(n, np.nan, dtype=float)
    tr[0] = high[0] - low[0]
    if n > 1:
        hl = high[1:] - low[1:]
        hc = np.abs(high[1:] - close[:-1])
        lc = np.abs(low[1:] - close[:-1])
        tr[1:] = np.maximum(hl, np.maximum(hc, lc))
    return compute_rma(tr, length)


def compute_rsi(close: np.ndarray, length: int = JSTT_RSI_LEN) -> np.ndarray:
    """TradingView ta.rsi (Wilder's RMA of gains/losses)."""
    n = len(close)
    out = np.full(n, np.nan, dtype=float)
    length = int(length)
    if n <= length or length <= 0:
        return out

    delta = np.full(n, np.nan, dtype=float)
    delta[1:] = np.diff(close)
    gain = np.where(np.isnan(delta), np.nan, np.maximum(delta, 0.0))
    loss = np.where(np.isnan(delta), np.nan, np.maximum(-delta, 0.0))

    avg_gain = compute_rma(gain, length)
    avg_loss = compute_rma(loss, length)
    for i in range(n):
        ag = avg_gain[i]
        al = avg_loss[i]
        if math.isnan(ag) or math.isnan(al):
            continue
        if al == 0.0:
            out[i] = 100.0 if ag > 0.0 else 50.0
        else:
            out[i] = 100.0 - (100.0 / (1.0 + ag / al))
    return out


# =====================================================================
# NO-ZIGZAG TIMEFRAME HELPERS (Visible chart.txt + JSTT-SM.txt)
# =====================================================================
def tf_to_seconds(tf: str) -> int:
    s = str(tf).strip().upper()
    if s in ("", "CHART"):
        return 0
    if s in ("D", "1D"):
        return 22500  # NSE cash session: 375 min = 22,500s (matches intraday bar ratio cleanly!)
    if s in ("W", "1W"):
        return 22500 * 5
    if s in ("M", "1M"):
        return 22500 * 21
    if s.isdigit():
        return int(s) * 60
    return 0


def get_higher_timeframe(tf: str) -> str:
    """Exact f_getHigherTimeframe mapping from JSTT-SM.txt."""
    s = str(tf).strip().upper()
    return {
        "1": "3",
        "2": "5",
        "3": "15",
        "5": "15",
        "10": "30",
        "15": "60",
        "30": "120",
        "60": "240",
        "120": "D",
        "180": "D",
        "240": "D",
        "D": "W",
        "1D": "W",
        "W": "M",
        "1W": "M",
    }.get(s, s)


def get_smooth_length(current_tf: str, target_tf: str, len_base: int, max_bars: int = 4500) -> int:
    """No-ZigZag proportional length scaler (Visible chart.txt)."""
    t = str(target_tf).strip().upper()
    c = str(current_tf).strip().upper()
    if t in ("", "CHART") or t == c:
        return int(len_base)
    target_s = tf_to_seconds(t)
    current_s = tf_to_seconds(c)
    if target_s <= 0 or current_s <= 0 or target_s <= current_s:
        return int(len_base)
    q = float(target_s) / float(current_s)
    scaled = int(round(q * float(len_base)))
    return max(int(len_base), min(scaled, max_bars))


# =====================================================================
# DATA NORMALIZATION, ALIGNMENT & RESAMPLING
# =====================================================================
def _normalize_candles(df_candles: pd.DataFrame) -> pd.DataFrame:
    cols = ["timestamp", "open", "high", "low", "close", "volume"]
    if df_candles is None or df_candles.empty:
        return pd.DataFrame(columns=cols)
    df = df_candles.copy()
    ts = pd.to_datetime(df["timestamp"])
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize(IST)
    else:
        ts = ts.dt.tz_convert(IST)
    df["timestamp"] = ts
    for col in ("open", "high", "low", "close"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0.0) if "volume" in df.columns else 0.0
    df = df.dropna(subset=["timestamp", "open", "high", "low", "close"])
    df = df.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)
    return df[cols]


def _ts_to_epoch_ns(ts_series: pd.Series) -> np.ndarray:
    if len(ts_series) == 0:
        return np.array([], dtype=np.int64)
    if not pd.api.types.is_datetime64_any_dtype(ts_series.dtype):
        ts_series = pd.to_datetime(ts_series)
    return ts_series.dt.as_unit("ns").astype("int64").to_numpy()


def _align_benchmark_close(ts_series: pd.Series, df_bench: Optional[pd.DataFrame]) -> np.ndarray:
    n = len(ts_series)
    if df_bench is None or df_bench.empty or n == 0:
        return np.full(n, np.nan, dtype=float)
    b_ts_ns = _ts_to_epoch_ns(df_bench["timestamp"])
    b_c = df_bench["close"].to_numpy(dtype=float)
    if len(b_ts_ns) == 0:
        return np.full(n, np.nan, dtype=float)
    if len(b_ts_ns) > 1 and np.any(b_ts_ns[1:] < b_ts_ns[:-1]):
        order = np.argsort(b_ts_ns)
        b_ts_ns = b_ts_ns[order]
        b_c = b_c[order]
    s_ts_ns = _ts_to_epoch_ns(ts_series)
    idx = np.searchsorted(b_ts_ns, s_ts_ns, side="right") - 1
    out = np.full(n, np.nan, dtype=float)
    valid = idx >= 0
    if np.any(valid):
        out[valid] = b_c[idx[valid]]
    return out


def fast_resample_ohlcv(df: pd.DataFrame, target_tf: str) -> pd.DataFrame:
    cols = ["timestamp", "open", "high", "low", "close", "volume"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    if target_tf == "D":
        ts_ns = _ts_to_epoch_ns(df["timestamp"])
        day_id = (ts_ns // 1_000_000_000 + 19800) // 86400
        _, starts = np.unique(day_id, return_index=True)
        o = df["open"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        v = df["volume"].to_numpy(dtype=float) if "volume" in df.columns else np.zeros(len(o), dtype=float)
        ends = np.r_[starts[1:], len(o)] - 1
        b_ts = pd.to_datetime((day_id[starts] * 86400 - 19800) * 1_000_000_000, utc=True).tz_convert(IST)
        return pd.DataFrame({
            "timestamp": b_ts,
            "open": o[starts],
            "high": np.maximum.reduceat(h, starts),
            "low": np.minimum.reduceat(l, starts),
            "close": c[ends],
            "volume": np.add.reduceat(np.nan_to_num(v, nan=0.0), starts),
        })

    tf_sec = int(target_tf) * 60
    ts_ns = _ts_to_epoch_ns(df["timestamp"])
    ts_sec = ts_ns // 1_000_000_000
    ist_sec = ts_sec + 19800
    sec_in_day = ist_sec % 86400
    mask = (sec_in_day >= 33300) & (sec_in_day <= 55799)
    if not np.all(mask):
        ist_sec = ist_sec[mask]
        sec_in_day = sec_in_day[mask]
        o = df["open"].to_numpy(dtype=float)[mask]
        h = df["high"].to_numpy(dtype=float)[mask]
        l = df["low"].to_numpy(dtype=float)[mask]
        c = df["close"].to_numpy(dtype=float)[mask]
        v = (df["volume"].to_numpy(dtype=float) if "volume" in df.columns else np.zeros(len(mask), dtype=float))[mask]
    else:
        o = df["open"].to_numpy(dtype=float)
        h = df["high"].to_numpy(dtype=float)
        l = df["low"].to_numpy(dtype=float)
        c = df["close"].to_numpy(dtype=float)
        v = df["volume"].to_numpy(dtype=float) if "volume" in df.columns else np.zeros(len(o), dtype=float)
    if len(o) == 0:
        return pd.DataFrame(columns=cols)

    day_id = ist_sec // 86400
    bucket_in_day = (sec_in_day - 33300) // tf_sec
    bucket_key = day_id * 1000 + bucket_in_day
    if len(bucket_key) > 1 and np.any(bucket_key[1:] < bucket_key[:-1]):
        order = np.argsort(bucket_key, kind="mergesort")
        bucket_key, day_id, bucket_in_day = bucket_key[order], day_id[order], bucket_in_day[order]
        o, h, l, c, v = o[order], h[order], l[order], c[order], v[order]

    change = np.empty(len(bucket_key), dtype=bool)
    change[0] = True
    change[1:] = bucket_key[1:] != bucket_key[:-1]
    starts = np.flatnonzero(change)
    ends = np.r_[starts[1:], len(bucket_key)] - 1
    b_ist_sec = day_id[starts] * 86400 + 33300 + bucket_in_day[starts] * tf_sec
    b_ts = pd.to_datetime((b_ist_sec - 19800) * 1_000_000_000, utc=True).tz_convert(IST)
    return pd.DataFrame({
        "timestamp": b_ts,
        "open": o[starts],
        "high": np.maximum.reduceat(h, starts),
        "low": np.minimum.reduceat(l, starts),
        "close": c[ends],
        "volume": np.add.reduceat(np.nan_to_num(v, nan=0.0), starts),
    })


# =====================================================================
# TIME HELPERS
# =====================================================================
def _period_key(dt: datetime, mode: str) -> Tuple[int, ...]:
    if mode == "PW":
        iso = dt.isocalendar()
        return (iso[0], iso[1])
    if mode == "PM":
        return (dt.year, dt.month)
    return (dt.year, dt.month, dt.day)


def _is_market_hours_ist(now_dt: datetime) -> bool:
    if now_dt.weekday() >= 5:
        return False
    hm = (now_dt.hour, now_dt.minute)
    return (9, 15) <= hm <= (15, 30)


def format_ist_time(ts_ms: int, ref_date_key: Tuple[int, int, int]) -> str:
    if not ts_ms or ts_ms <= 0:
        return ""
    dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=IST)
    d_key = (dt.year, dt.month, dt.day)
    date_prefix = "" if d_key == ref_date_key else f"{dt.day}/{dt.month} "
    return f"{date_prefix}{dt.hour}:{dt.minute:02d}"


def is_recent_timestamp(ts_ms: int, scan_tf: str, ref_ms: int) -> bool:
    if not ts_ms or ts_ms <= 0:
        return False
    elapsed_min = (ref_ms - ts_ms) / 60000.0
    if elapsed_min < 0:
        return False
    win_map = {"2": 6.0, "3": 9.0, "5": 15.0, "10": 20.0, "15": 30.0, "30": 60.0, "60": 120.0}
    win = win_map.get(str(scan_tf), 30.0)
    return elapsed_min <= win


# =====================================================================
# VISIBLE CHART: SORTED RIBBON POSITION TABLE (Short & Long)
# =====================================================================
def build_ribbon_position_table(
    ltp: float,
    periods: Tuple[int, ...],
    values: List[float],
) -> Tuple[List[Dict[str, Any]], int, int, int]:
    """Port of Visible chart.txt descending-sorted MA table + break detection.

    Returns:
      (rows, bull_breaks, bear_breaks, ltp_rank)
      - bull_breaks: count of pairs where faster MA < slower MA (0 = perfect bull fan)
      - bear_breaks: count of pairs where faster MA > slower MA (0 = perfect bear fan)
      - ltp_rank: 1 (above all MAs) .. 7 (below all MAs)
    """
    bull_breaks_flags: List[bool] = []
    bear_breaks_flags: List[bool] = []
    bull_breaks = 0
    bear_breaks = 0
    for i in range(len(values) - 1):
        v1, v2 = values[i], values[i + 1]
        if math.isnan(v1) or math.isnan(v2):
            bull_breaks_flags.append(False)
            bear_breaks_flags.append(False)
        else:
            b_brk = v1 < v2
            s_brk = v1 > v2
            bull_breaks_flags.append(b_brk)
            bear_breaks_flags.append(s_brk)
            if b_brk:
                bull_breaks += 1
            if s_brk:
                bear_breaks += 1
    bull_breaks_flags.append(False)
    bear_breaks_flags.append(False)

    items: List[Dict[str, Any]] = []
    for idx, (p, v) in enumerate(zip(periods, values)):
        if math.isnan(v):
            continue
        pct = ((ltp - v) / ltp * 100.0) if ltp != 0 else 0.0
        items.append({
            "period": int(p),
            "label": f"{p}-ma",
            "val": round(float(v), 2),
            "pct": round(float(pct), 2),
            "broken": bool(bull_breaks_flags[idx]),
            "bear_broken": bool(bear_breaks_flags[idx]),
            "is_ltp": False,
        })
    items.append({
        "period": 0,
        "label": "LTP",
        "val": round(float(ltp), 2),
        "pct": 0.0,
        "broken": False,
        "bear_broken": False,
        "is_ltp": True,
    })

    items.sort(key=lambda r: r["val"], reverse=True)
    ltp_rank = 1
    for r_i, row in enumerate(items):
        if row["is_ltp"]:
            ltp_rank = r_i + 1
            break
    return items, bull_breaks, bear_breaks, ltp_rank


# =====================================================================
# CORE RIBBON + JSTT + RS + TRADE-CAPTURE ANALYZER
# =====================================================================
def compute_ribbon_arrays(
    close: np.ndarray,
    volume: np.ndarray,
    ma_type: str = "SMMA (RMA)",
) -> Tuple[Dict[int, np.ndarray], Dict[int, np.ndarray], Dict[int, int], Dict[int, int]]:
    """Compute pure Short (3..15) and Long (30..60) Guppy MA Ribbon arrays."""
    short_mas: Dict[int, np.ndarray] = {}
    long_mas: Dict[int, np.ndarray] = {}
    short_lens: Dict[int, int] = {p: int(p) for p in SHORT_PERIODS}
    long_lens: Dict[int, int] = {p: int(p) for p in LONG_PERIODS}

    for p in SHORT_PERIODS:
        short_mas[p] = compute_ma(close, p, ma_type, volume)
    for p in LONG_PERIODS:
        long_mas[p] = compute_ma(close, p, ma_type, volume)
    return short_mas, long_mas, short_lens, long_lens


def _score_and_classify_setup(
    *,
    c: float,
    short_bull_breaks: int,
    short_bear_breaks: int,
    long_bull_breaks: int,
    long_bear_breaks: int,
    short_avg: float,
    long_avg: float,
    is_squeeze: bool,
    was_squeeze_recent: bool,
    is_expanding: bool,
    gap_expanding: bool,
    gap_dir: int,
    ext_atr: float,
    pullback_bull: bool,
    pullback_bear: bool,
    ribbon_flip_dir: int,
    ribbon_recent: bool,
    sm_state: int,
    sm_dir: int,
    sm_recent: bool,
    sm_extreme_turn_dir: int,
    jstt_strength: float,
    jstt_meter: float,
    rs_bull: bool,
    rs_bear: bool,
    rs_rising: bool,
    bo_dir: int,
    bo_recent: bool,
) -> Tuple[int, str, str, int, List[str]]:
    """Compute directional Confluence Score (0-100), Grade, Setup Tag, Bias (+1/-1/0), and reasons."""
    bull_pts = 0
    bear_pts = 0
    bull_reasons: List[str] = []
    bear_reasons: List[str] = []

    # 1) Ribbon Stack Quality (35 pts)
    short_bull_q = max(0, 5 - short_bull_breaks) / 5.0  # 1.0 = perfect 3>5>8>10>12>15
    short_bear_q = max(0, 5 - short_bear_breaks) / 5.0
    long_bull_q = max(0, 5 - long_bull_breaks) / 5.0
    long_bear_q = max(0, 5 - long_bear_breaks) / 5.0

    bull_pts += int(round(short_bull_q * 14 + long_bull_q * 14))
    bear_pts += int(round(short_bear_q * 14 + long_bear_q * 14))
    if not math.isnan(short_avg) and not math.isnan(long_avg):
        if short_avg > long_avg:
            bull_pts += 7
            if short_bull_breaks == 0 and long_bull_breaks == 0:
                bull_reasons.append("Perfect Bull Fan")
            elif short_bull_breaks <= 1:
                bull_reasons.append("Short Bull Stack")
        elif short_avg < long_avg:
            bear_pts += 7
            if short_bear_breaks == 0 and long_bear_breaks == 0:
                bear_reasons.append("Perfect Bear Fan")
            elif short_bear_breaks <= 1:
                bear_reasons.append("Short Bear Stack")

    # 2) Compression / Expansion / Slope (20 pts)
    if (is_expanding or was_squeeze_recent) and gap_dir == 1:
        bull_pts += 14
        bull_reasons.append("Squeeze Exp ▲")
    elif gap_expanding and gap_dir == 1:
        bull_pts += 10
        bull_reasons.append("Fan Widening")
    elif is_squeeze:
        bull_pts += 5
        bear_pts += 5

    if (is_expanding or was_squeeze_recent) and gap_dir == -1:
        bear_pts += 14
        bear_reasons.append("Squeeze Exp ▼")
    elif gap_expanding and gap_dir == -1:
        bear_pts += 10
        bear_reasons.append("Fan Widening")

    if ribbon_flip_dir == 1 and ribbon_recent:
        bull_pts += 6
        bull_reasons.append("Fresh Ribbon Flip")
    elif ribbon_flip_dir == -1 and ribbon_recent:
        bear_pts += 6
        bear_reasons.append("Fresh Ribbon Flip")

    # 3) Strength Meter (SM) (25 pts)
    if sm_state == 1:
        bull_pts += 14
        if not math.isnan(jstt_meter) and jstt_meter >= 50:
            bull_pts += 5
            bull_reasons.append(f"SM Bull ({jstt_meter:.0f})")
    elif sm_state == -1:
        bear_pts += 14
        if not math.isnan(jstt_meter) and jstt_meter <= 50:
            bear_pts += 5
            bear_reasons.append(f"SM Bear ({jstt_meter:.0f})")

    if sm_recent and sm_dir == 1:
        bull_pts += 6
        bull_reasons.append("Fresh SM Cross ▲")
    elif sm_recent and sm_dir == -1:
        bear_pts += 6
        bear_reasons.append("Fresh SM Cross ▼")

    if sm_extreme_turn_dir == 1:
        bull_pts += 6
        bull_reasons.append("SM Extreme Turn ▲")
    elif sm_extreme_turn_dir == -1:
        bear_pts += 6
        bear_reasons.append("SM Extreme Turn ▼")

    # 4) RS vs NIFTY SMA(50) (15 pts)
    if rs_bull:
        bull_pts += 12
        bull_reasons.append("RS>50")
        if rs_rising:
            bull_pts += 3
            bull_reasons.append("RS Rising")
    elif rs_bear:
        bear_pts += 12
        bear_reasons.append("RS<50")
        if not rs_rising:
            bear_pts += 3
            bear_reasons.append("RS Falling")

    # 6) BO Confirmation Bonus (+5 pts)
    if bo_dir == 1 and bo_recent:
        bull_pts += 5
        bull_reasons.append("Fresh BO ▲")
    elif bo_dir == -1 and bo_recent:
        bear_pts += 5
        bear_reasons.append("Fresh BO ▼")

    # 7) Overextension Penalty (guard against chasing climaxes)
    if not math.isnan(ext_atr):
        if ext_atr > 3.0:
            bull_pts -= 10
            bull_reasons.append(f"EXT +{ext_atr:.1f} ATR")
        elif ext_atr < -3.0:
            bear_pts -= 10
            bear_reasons.append(f"EXT {ext_atr:.1f} ATR")

    bull_pts = max(0, min(100, bull_pts))
    bear_pts = max(0, min(100, bear_pts))

    if bull_pts >= bear_pts:
        score = bull_pts
        bias = 1 if bull_pts >= 45 else 0
        reasons = bull_reasons
        # Setup Tag (most actionable first)
        if (is_expanding or was_squeeze_recent) and gap_dir == 1 and sm_state == 1 and rs_bull:
            setup = "SQZ-BRK ▲"
        elif bo_dir == 1 and bo_recent and short_bull_breaks <= 1 and sm_state == 1 and rs_bull:
            setup = "BO-ALIGN ▲"
        elif pullback_bull and long_bull_breaks <= 2 and sm_state == 1:
            setup = "PB-M30 ▲"
        elif (sm_extreme_turn_dir == 1 or (ribbon_flip_dir == 1 and ribbon_recent)) and (sm_state == 1 or rs_bull):
            setup = "EARLY ▲"
        elif bull_pts >= 65 and short_bull_breaks <= 1 and long_bull_breaks <= 2 and sm_state == 1:
            setup = "TREND ▲"
        else:
            setup = "WAIT"
    else:
        score = bear_pts
        bias = -1 if bear_pts >= 45 else 0
        reasons = bear_reasons
        if (is_expanding or was_squeeze_recent) and gap_dir == -1 and sm_state == -1 and rs_bear:
            setup = "SQZ-BRK ▼"
        elif bo_dir == -1 and bo_recent and short_bear_breaks <= 1 and sm_state == -1 and rs_bear:
            setup = "BO-ALIGN ▼"
        elif pullback_bear and long_bear_breaks <= 2 and sm_state == -1:
            setup = "PB-M30 ▼"
        elif (sm_extreme_turn_dir == -1 or (ribbon_flip_dir == -1 and ribbon_recent)) and (sm_state == -1 or rs_bear):
            setup = "EARLY ▼"
        elif bear_pts >= 65 and short_bear_breaks <= 1 and long_bear_breaks <= 2 and sm_state == -1:
            setup = "TREND ▼"
        else:
            setup = "WAIT"

    if score >= 80:
        grade = "A+"
    elif score >= 65:
        grade = "A"
    elif score >= 50:
        grade = "B"
    else:
        grade = "W"

    return score, grade, setup, bias, reasons


def analyze_symbol_from_candles(
    symbol: str,
    df_candles: pd.DataFrame,
    df_bench: Optional[pd.DataFrame] = None,
    scan_tf: str = "15",
    ma_type: str = "SMMA (RMA)",
    bo_period: str = "PD",
    bo_candle_size: float = 0.33,
    sm_back_days: int = 0,
    sm_extreme_high: float = 80.0,
    sm_extreme_low: float = 20.0,
    filter_extremes: bool = False,
    sqz_atr_thr: float = 0.45,
    live_ltp: Optional[float] = None,
) -> Dict[str, Any]:
    """Run complete Ribbon Filter analysis across OHLCV candles."""
    df = _normalize_candles(df_candles)
    if df.empty or len(df) < 15:
        return {"Symbol": symbol, "HasData": False}

    n = len(df)
    ts_list = [t.to_pydatetime() for t in df["timestamp"]]
    o_arr = df["open"].to_numpy(dtype=float).copy()
    h_arr = df["high"].to_numpy(dtype=float).copy()
    l_arr = df["low"].to_numpy(dtype=float).copy()
    c_arr = df["close"].to_numpy(dtype=float).copy()
    v_arr = df["volume"].to_numpy(dtype=float).copy()

    now_ist = datetime.now(IST)
    now_ms = int(now_ist.timestamp() * 1000)
    is_live_session = bool(live_ltp is not None and live_ltp > 0 and _is_market_hours_ist(now_ist))

    if is_live_session and ts_list[-1].date() == now_ist.date():
        lp = float(live_ltp)
        c_arr[-1] = lp
        if lp > h_arr[-1]:
            h_arr[-1] = lp
        if lp < l_arr[-1]:
            l_arr[-1] = lp

    # 1) Guppy MA Ribbon
    short_mas, long_mas, short_lens, long_lens = compute_ribbon_arrays(c_arr, v_arr, ma_type)
    short_mat = np.vstack([short_mas[p] for p in SHORT_PERIODS])  # (6, n)
    long_mat = np.vstack([long_mas[p] for p in LONG_PERIODS])    # (6, n)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        short_max = np.nanmax(short_mat, axis=0)
        short_min = np.nanmin(short_mat, axis=0)
        short_avg = np.nanmean(short_mat, axis=0)
        long_max = np.nanmax(long_mat, axis=0)
        long_min = np.nanmin(long_mat, axis=0)
        long_avg = np.nanmean(long_mat, axis=0)

    atr_arr = compute_atr(h_arr, l_arr, c_arr, ATR_LEN)
    with np.errstate(divide="ignore", invalid="ignore"):
        short_width_pct = np.where(c_arr != 0, (short_max - short_min) / c_arr * 100.0, np.nan)
        short_width_atr = np.where((~np.isnan(atr_arr)) & (atr_arr > 0), (short_max - short_min) / atr_arr, np.nan)
        long_width_atr = np.where((~np.isnan(atr_arr)) & (atr_arr > 0), (long_max - long_min) / atr_arr, np.nan)
        gap_atr = np.where((~np.isnan(atr_arr)) & (atr_arr > 0), (short_avg - long_avg) / atr_arr, np.nan)
        gap_pct = np.where(c_arr != 0, (short_avg - long_avg) / c_arr * 100.0, np.nan)
        ext_atr_arr = np.where((~np.isnan(atr_arr)) & (atr_arr > 0), (c_arr - long_mas[30]) / atr_arr, np.nan)

    # Dynamic squeeze threshold: ATR-width <= thr OR bottom 15% of recent 40-bar short ribbon width
    sw_ser = pd.Series(short_width_atr)
    sw_q15 = sw_ser.rolling(window=40, min_periods=15).quantile(0.15).to_numpy()
    sqz_arr = np.where(
        ~np.isnan(short_width_atr),
        (short_width_atr <= float(sqz_atr_thr)) | ((~np.isnan(sw_q15)) & (short_width_atr <= sw_q15)),
        False,
    )

    # 2) Strength Meter (SM)
    ma_price = compute_ma(c_arr, JSTT_RSI_LEN, JSTT_MA_TYPE, v_arr)
    jstt_str = compute_rsi(ma_price, JSTT_RSI_LEN)
    jstt_mtr = compute_ma(jstt_str, JSTT_METER_LEN, JSTT_METER_TYPE, v_arr)

    # 3) RS vs NIFTY with SMA(50)
    b_close = _align_benchmark_close(df["timestamp"], df_bench)
    has_bench = bool(np.any(~np.isnan(b_close) & (b_close != 0)))
    rs_arr = np.where((~np.isnan(b_close)) & (b_close != 0), c_arr / b_close, np.nan)
    rs_sma_arr = compute_sma(rs_arr, RS_SMA_LEN)

    # History tracking (up to 10 trading days matching JSTT-SM.txt)
    max_hist = 10
    day_keys: List[Tuple[int, int, int]] = []
    hist_sm_t: List[int] = [0]
    hist_sm_dir: List[int] = [0]
    hist_sm_state: List[int] = [0]
    hist_rib_t: List[int] = [0]
    hist_rib_dir: List[int] = [0]

    prev_day_close = np.nan
    last_day_key: Optional[Tuple[int, int, int]] = None

    # BO period tracking
    pd_h = np.nan
    pd_l = np.nan
    cur_h = np.nan
    cur_l = np.nan
    last_bo_key: Optional[Tuple[int, ...]] = None
    bo_time_ms = 0
    bo_dir = 0

    prev_close = np.nan
    last_ts_ms = 0
    last_sqz_idx = -999
    last_sm_ext_turn_dir = 0
    last_sm_ext_turn_idx = -999

    for i in range(n):
        dt = ts_list[i]
        ts_ms = int(dt.timestamp() * 1000)
        o, h, l, c = o_arr[i], h_arr[i], l_arr[i], c_arr[i]

        d_key = (dt.year, dt.month, dt.day)
        if last_day_key is None:
            day_keys.append(d_key)
        elif d_key != last_day_key:
            prev_day_close = prev_close
            day_keys.insert(0, d_key)
            hist_sm_t.insert(0, 0)
            hist_sm_dir.insert(0, 0)
            hist_sm_state.insert(0, 0)
            hist_rib_t.insert(0, 0)
            hist_rib_dir.insert(0, 0)
            if len(day_keys) > max_hist:
                day_keys.pop()
                hist_sm_t.pop()
                hist_sm_dir.pop()
                hist_sm_state.pop()
                hist_rib_t.pop()
                hist_rib_dir.pop()
        last_day_key = d_key

        # BO period tracking (PD / PW / PM)
        b_key = _period_key(dt, bo_period)
        if last_bo_key is not None and b_key != last_bo_key:
            pd_h, pd_l = cur_h, cur_l
            cur_h, cur_l = h, l
            bo_time_ms, bo_dir = 0, 0
        else:
            cur_h = h if math.isnan(cur_h) else max(cur_h, h)
            cur_l = l if math.isnan(cur_l) else min(cur_l, l)
        last_bo_key = b_key

        c_size_pct = (abs(c - o) / o) * 100.0 if o != 0 else 0.0
        if i > 0 and not math.isnan(prev_close) and not math.isnan(pd_h) and not math.isnan(pd_l):
            if c > pd_h and prev_close <= pd_h and c_size_pct >= bo_candle_size:
                bo_time_ms, bo_dir = ts_ms, 1
            elif c < pd_l and prev_close >= pd_l and c_size_pct >= bo_candle_size:
                bo_time_ms, bo_dir = ts_ms, -1

        # Squeeze memory
        if sqz_arr[i]:
            last_sqz_idx = i

        # SM crossover
        if i > 0 and not (math.isnan(jstt_str[i]) or math.isnan(jstt_mtr[i]) or math.isnan(jstt_str[i - 1]) or math.isnan(jstt_mtr[i - 1])):
            cu = jstt_str[i] > jstt_mtr[i] and jstt_str[i - 1] <= jstt_mtr[i - 1]
            cd = jstt_str[i] < jstt_mtr[i] and jstt_str[i - 1] >= jstt_mtr[i - 1]
            if cu or cd:
                is_ext = (jstt_str[i] >= sm_extreme_high) or (jstt_str[i] <= sm_extreme_low)
                if cu and jstt_str[i] <= (sm_extreme_low + 10.0):
                    last_sm_ext_turn_dir, last_sm_ext_turn_idx = 1, i
                elif cd and jstt_str[i] >= (sm_extreme_high - 10.0):
                    last_sm_ext_turn_dir, last_sm_ext_turn_idx = -1, i
                if (not filter_extremes) or is_ext:
                    hist_sm_t[0] = ts_ms
                    hist_sm_dir[0] = 1 if cu else -1
            if jstt_str[i] > jstt_mtr[i]:
                hist_sm_state[0] = 1
            elif jstt_str[i] < jstt_mtr[i]:
                hist_sm_state[0] = -1
            else:
                hist_sm_state[0] = 1 if jstt_str[i] >= 50.0 else -1

        # Ribbon Short-avg crossing Long-avg (R-Time / Ribbon Flip)
        if i > 0 and not (math.isnan(short_avg[i]) or math.isnan(long_avg[i]) or math.isnan(short_avg[i - 1]) or math.isnan(long_avg[i - 1])):
            rcu = short_avg[i] > long_avg[i] and short_avg[i - 1] <= long_avg[i - 1]
            rcd = short_avg[i] < long_avg[i] and short_avg[i - 1] >= long_avg[i - 1]
            if rcu or rcd:
                hist_rib_t[0] = ts_ms
                hist_rib_dir[0] = 1 if rcu else -1

        prev_close = c
        last_ts_ms = ts_ms

    # Final snapshot values
    last_c = float(c_arr[-1])
    if live_ltp is not None and live_ltp > 0:
        last_c = float(live_ltp)
    pct_chg = (
        (last_c - prev_day_close) / prev_day_close * 100.0
        if (not math.isnan(prev_day_close) and prev_day_close != 0)
        else 0.0
    )

    short_vals_last = [float(short_mas[p][-1]) for p in SHORT_PERIODS]
    long_vals_last = [float(long_mas[p][-1]) for p in LONG_PERIODS]
    mar_short, s_bull_brk, s_bear_brk, s_ltp_rank = build_ribbon_position_table(last_c, SHORT_PERIODS, short_vals_last)
    mar_long, l_bull_brk, l_bear_brk, l_ltp_rank = build_ribbon_position_table(last_c, LONG_PERIODS, long_vals_last)

    s_avg_l = float(short_avg[-1]) if not math.isnan(short_avg[-1]) else np.nan
    l_avg_l = float(long_avg[-1]) if not math.isnan(long_avg[-1]) else np.nan
    gap_dir = 1 if (not math.isnan(s_avg_l) and not math.isnan(l_avg_l) and s_avg_l >= l_avg_l) else (-1 if (not math.isnan(s_avg_l) and not math.isnan(l_avg_l)) else 0)

    # Gap expanding over last 3 bars
    gap_expanding = False
    if n >= 4 and not math.isnan(gap_atr[-1]) and not math.isnan(gap_atr[-4]):
        gap_expanding = abs(gap_atr[-1]) > abs(gap_atr[-4]) * 1.05

    is_squeeze = bool(sqz_arr[-1])
    was_squeeze_recent = bool((not is_squeeze) and (n - 1 - last_sqz_idx <= 4) and gap_expanding)
    is_expanding = bool(
        n >= 3
        and not math.isnan(short_width_atr[-1])
        and not math.isnan(short_width_atr[-3])
        and short_width_atr[-1] > short_width_atr[-3] * 1.20
    )

    # Ribbon state label
    if is_squeeze:
        rib_state = "SQUEEZE"
    elif s_bull_brk == 0 and l_bull_brk == 0 and gap_dir == 1:
        rib_state = "BULL FAN"
    elif s_bear_brk == 0 and l_bear_brk == 0 and gap_dir == -1:
        rib_state = "BEAR FAN"
    elif s_bull_brk <= 1 and gap_dir == 1:
        rib_state = "BULL ↑"
    elif s_bear_brk <= 1 and gap_dir == -1:
        rib_state = "BEAR ↓"
    elif s_bull_brk <= 1 and gap_dir == -1:
        rib_state = "TWIST ▲"
    elif s_bear_brk <= 1 and gap_dir == 1:
        rib_state = "TWIST ▼"
    else:
        rib_state = "MIXED"

    # Pullback-reclaim detection (PB-M30): dipped into m10..m60 zone in last 3 bars, closed back above/below m5
    m5_l = float(short_mas[5][-1]) if not math.isnan(short_mas[5][-1]) else np.nan
    m10_l = float(short_mas[10][-1]) if not math.isnan(short_mas[10][-1]) else np.nan
    m30_l = float(long_mas[30][-1]) if not math.isnan(long_mas[30][-1]) else np.nan
    pb_bull = False
    pb_bear = False
    if n >= 3 and not math.isnan(m5_l) and not math.isnan(m30_l) and not math.isnan(m10_l):
        recent_low = float(np.nanmin(l_arr[-3:]))
        recent_high = float(np.nanmax(h_arr[-3:]))
        l_max_l = float(long_max[-1]) if not math.isnan(long_max[-1]) else m30_l
        l_min_l = float(long_min[-1]) if not math.isnan(long_min[-1]) else m30_l
        if gap_dir == 1 and recent_low <= max(m10_l, l_max_l) and recent_low >= l_min_l * 0.992 and last_c > m5_l and last_c > o_arr[-1]:
            pb_bull = True
        if gap_dir == -1 and recent_high >= min(m10_l, l_min_l) and recent_high <= l_max_l * 1.008 and last_c < m5_l and last_c < o_arr[-1]:
            pb_bear = True

    # RS metrics
    rs_l = float(rs_arr[-1]) if not math.isnan(rs_arr[-1]) else np.nan
    rs50_l = float(rs_sma_arr[-1]) if not math.isnan(rs_sma_arr[-1]) else np.nan
    rs_bull = bool(has_bench and not math.isnan(rs_l) and not math.isnan(rs50_l) and rs_l > rs50_l)
    rs_bear = bool(has_bench and not math.isnan(rs_l) and not math.isnan(rs50_l) and rs_l < rs50_l)
    rs_vs_50_pct = ((rs_l - rs50_l) / rs50_l * 100.0) if (has_bench and not math.isnan(rs_l) and not math.isnan(rs50_l) and rs50_l != 0) else np.nan
    rs_rising = bool(n >= 4 and has_bench and not math.isnan(rs_arr[-1]) and not math.isnan(rs_arr[-4]) and rs_arr[-1] > rs_arr[-4])

    # Back-day indexing
    safe_sm_bd = max(0, min(int(sm_back_days), len(hist_sm_t) - 1))
    ref_date_key = day_keys[0] if day_keys else (now_ist.year, now_ist.month, now_ist.day)
    ref_ms = max(last_ts_ms, now_ms) if is_live_session else last_ts_ms

    ret_sm_t = hist_sm_t[safe_sm_bd]
    ret_sm_dir = hist_sm_dir[safe_sm_bd]
    ret_sm_state = hist_sm_state[safe_sm_bd]
    ret_rib_t = hist_rib_t[0]
    ret_rib_dir = hist_rib_dir[0]

    sm_time_str = format_ist_time(ret_sm_t, ref_date_key)
    rib_time_str = format_ist_time(ret_rib_t, ref_date_key)
    bo_time_str = format_ist_time(bo_time_ms, ref_date_key) if bo_dir != 0 else ""

    sm_recent = is_recent_timestamp(ret_sm_t, scan_tf, ref_ms) if (safe_sm_bd == 0 and sm_time_str) else False
    rib_recent = is_recent_timestamp(ret_rib_t, scan_tf, ref_ms) if rib_time_str else False
    bo_recent = is_recent_timestamp(bo_time_ms, scan_tf, ref_ms) if bo_time_str else False

    sm_ext_turn_dir = last_sm_ext_turn_dir if (n - 1 - last_sm_ext_turn_idx <= 4) else 0
    jstt_str_l = float(jstt_str[-1]) if not math.isnan(jstt_str[-1]) else np.nan
    jstt_mtr_l = float(jstt_mtr[-1]) if not math.isnan(jstt_mtr[-1]) else np.nan
    ext_atr_l = float(ext_atr_arr[-1]) if not math.isnan(ext_atr_arr[-1]) else np.nan
    sw_atr_l = float(short_width_atr[-1]) if not math.isnan(short_width_atr[-1]) else np.nan
    sw_pct_l = float(short_width_pct[-1]) if not math.isnan(short_width_pct[-1]) else np.nan
    gap_pct_l = float(gap_pct[-1]) if not math.isnan(gap_pct[-1]) else np.nan

    score, grade, setup, bias, reasons = _score_and_classify_setup(
        c=last_c,
        short_bull_breaks=s_bull_brk,
        short_bear_breaks=s_bear_brk,
        long_bull_breaks=l_bull_brk,
        long_bear_breaks=l_bear_brk,
        short_avg=s_avg_l,
        long_avg=l_avg_l,
        is_squeeze=is_squeeze,
        was_squeeze_recent=was_squeeze_recent,
        is_expanding=is_expanding,
        gap_expanding=gap_expanding,
        gap_dir=gap_dir,
        ext_atr=ext_atr_l,
        pullback_bull=pb_bull,
        pullback_bear=pb_bear,
        ribbon_flip_dir=ret_rib_dir,
        ribbon_recent=rib_recent,
        sm_state=ret_sm_state,
        sm_dir=ret_sm_dir,
        sm_recent=sm_recent,
        sm_extreme_turn_dir=sm_ext_turn_dir,
        jstt_strength=jstt_str_l,
        jstt_meter=jstt_mtr_l,
        rs_bull=rs_bull,
        rs_bear=rs_bear,
        rs_rising=rs_rising,
        bo_dir=bo_dir,
        bo_recent=bo_recent,
    )

    return {
        "Symbol": symbol,
        "HasData": True,
        "has_candles": True,
        "LTP": round(last_c, 2),
        "% CHG": round(float(pct_chg), 2),
        # Score & Trade Capture
        "Score": int(score),
        "Grade": grade,
        "Setup": setup,
        "Bias": int(bias),
        "Reasons": " · ".join(reasons[:5]),
        # Guppy Ribbon
        "Ribbon": rib_state,
        "S-Brk": int(s_bull_brk if gap_dir >= 0 else s_bear_brk),
        "L-Brk": int(l_bull_brk if gap_dir >= 0 else l_bear_brk),
        "S-Rank": int(s_ltp_rank),
        "L-Rank": int(l_ltp_rank),
        "S-Width%": round(sw_pct_l, 2) if not math.isnan(sw_pct_l) else np.nan,
        "Squeeze": round(sw_atr_l, 2) if not math.isnan(sw_atr_l) else np.nan,
        "is_squeeze": is_squeeze,
        "is_expanding": is_expanding or was_squeeze_recent,
        "gap_dir": int(gap_dir),
        "gap_pct": round(gap_pct_l, 2) if not math.isnan(gap_pct_l) else np.nan,
        "gap_expanding": gap_expanding,
        "Ext ATR": round(ext_atr_l, 2) if not math.isnan(ext_atr_l) else np.nan,
        "Ribbon Time": rib_time_str,
        "rib_time_ms": int(ret_rib_t) if rib_time_str else 0,
        "rib_dir": int(ret_rib_dir),
        "rib_recent": rib_recent,
        # Strength Meter (SM)
        "Meter Line": round(jstt_mtr_l, 1) if not math.isnan(jstt_mtr_l) else np.nan,
        "SM Str": round(jstt_str_l, 1) if not math.isnan(jstt_str_l) else np.nan,
        "SM Time": sm_time_str,
        "sm_time_ms": int(ret_sm_t) if sm_time_str else 0,
        "sm_dir": int(ret_sm_dir),
        "sm_state": int(ret_sm_state),
        "sm_recent": sm_recent,
        # BO (PD/PW/PM)
        "BO Time": bo_time_str,
        "bo_time_ms": int(bo_time_ms) if bo_time_str else 0,
        "bo_dir": int(bo_dir),
        "bo_recent": bo_recent,
        "BO High": round(float(pd_h), 2) if not math.isnan(pd_h) else np.nan,
        "BO Low": round(float(pd_l), 2) if not math.isnan(pd_l) else np.nan,
        # RS vs NIFTY SMA(50)
        "RS": round(rs_l, 4) if (has_bench and not math.isnan(rs_l)) else np.nan,
        "RS50": round(rs50_l, 4) if (has_bench and not math.isnan(rs50_l)) else np.nan,
        "RS vs 50%": round(rs_vs_50_pct, 2) if not math.isnan(rs_vs_50_pct) else np.nan,
        "rs_bull": rs_bull,
        "rs_rising": rs_rising,
        "has_bench": has_bench,
        # Visible Chart position tables (for Hover & Detail)
        "mar_short": mar_short,
        "mar_long": mar_long,
        "m5_above": bool(not math.isnan(m5_l) and last_c > m5_l),
        "m30_val": round(m30_l, 2) if not math.isnan(m30_l) else np.nan,
        "short_lens": short_lens,
        "long_lens": long_lens,
    }


def analyze_symbol_from_ohlc(
    symbol: str,
    ltp: float,
    prev_day_close: Optional[float] = None,
    bo_prev_h: Optional[float] = None,
    bo_prev_l: Optional[float] = None,
) -> Dict[str, Any]:
    """Bhavcopy EOD fallback when intraday candle history is unavailable."""
    price = float(ltp) if (ltp is not None and not pd.isna(ltp) and ltp > 0) else 0.0
    if price <= 0:
        return {"Symbol": symbol, "HasData": False}
    pdc = float(prev_day_close) if (prev_day_close is not None and not pd.isna(prev_day_close) and prev_day_close > 0) else price
    pct_chg = (price - pdc) / pdc * 100.0 if pdc != 0 else 0.0
    return {
        "Symbol": symbol,
        "HasData": True,
        "has_candles": False,
        "LTP": round(price, 2),
        "% CHG": round(pct_chg, 2),
        "Score": 0,
        "Grade": "—",
        "Setup": "—",
        "Bias": 0,
        "Reasons": "",
        "Ribbon": "—",
        "S-Brk": np.nan,
        "L-Brk": np.nan,
        "S-Rank": np.nan,
        "L-Rank": np.nan,
        "S-Width%": np.nan,
        "Squeeze": np.nan,
        "is_squeeze": False,
        "is_expanding": False,
        "gap_dir": 0,
        "gap_pct": np.nan,
        "gap_expanding": False,
        "Ext ATR": np.nan,
        "Ribbon Time": "",
        "rib_time_ms": 0,
        "rib_dir": 0,
        "rib_recent": False,
        "Meter Line": np.nan,
        "SM Str": np.nan,
        "SM Time": "",
        "sm_time_ms": 0,
        "sm_dir": 0,
        "sm_state": 0,
        "sm_recent": False,
        "BO Time": "",
        "bo_time_ms": 0,
        "bo_dir": 0,
        "bo_recent": False,
        "BO High": round(float(bo_prev_h), 2) if (bo_prev_h is not None and not pd.isna(bo_prev_h)) else np.nan,
        "BO Low": round(float(bo_prev_l), 2) if (bo_prev_l is not None and not pd.isna(bo_prev_l)) else np.nan,
        "RS": np.nan,
        "RS50": np.nan,
        "RS vs 50%": np.nan,
        "rs_bull": False,
        "rs_rising": False,
        "has_bench": False,
        "mar_short": [],
        "mar_long": [],
        "m5_above": False,
        "m30_val": np.nan,
    }


def sort_scanner_df(df: pd.DataFrame, sort_sel: str) -> pd.DataFrame:
    if df.empty:
        return df
    if sort_sel == "Alphabetical":
        return df.sort_values(by=["Symbol"], ascending=[True]).reset_index(drop=True)
    if sort_sel == "Price":
        return df.sort_values(by=["LTP", "Symbol"], ascending=[False, True]).reset_index(drop=True)
    if sort_sel == "Percentage":
        return df.sort_values(by=["% CHG", "Symbol"], ascending=[False, True]).reset_index(drop=True)
    if sort_sel == "Score":
        return df.sort_values(by=["Score", "% CHG", "Symbol"], ascending=[False, False, True]).reset_index(drop=True)
    if sort_sel == "Setup":
        tmp = df.copy()
        tmp["_sp"] = tmp["Setup"].map(SETUP_PRIORITY).fillna(0)
        tmp = tmp.sort_values(by=["_sp", "Score", "Symbol"], ascending=[False, False, True])
        return tmp.drop(columns=["_sp"]).reset_index(drop=True)
    if sort_sel == "Squeeze":
        return df.sort_values(by=["Squeeze", "Score", "Symbol"], ascending=[True, False, True], na_position="last").reset_index(drop=True)
    if sort_sel == "Meter Line":
        return df.sort_values(by=["Meter Line", "Symbol"], ascending=[False, True], na_position="last").reset_index(drop=True)
    if sort_sel == "RS vs 50%":
        return df.sort_values(by=["RS vs 50%", "Symbol"], ascending=[False, True], na_position="last").reset_index(drop=True)
    if sort_sel == "Ext ATR":
        tmp = df.copy()
        tmp["_aext"] = tmp["Ext ATR"].abs()
        tmp = tmp.sort_values(by=["_aext", "Symbol"], ascending=[True, True], na_position="last")
        return tmp.drop(columns=["_aext"]).reset_index(drop=True)
    if sort_sel in ("Ribbon Time", "SM Time", "BO Time"):
        ms_col = {
            "Ribbon Time": "rib_time_ms",
            "SM Time": "sm_time_ms",
            "BO Time": "bo_time_ms",
        }[sort_sel]
        tmp = df.copy()
        tmp["_has_ts"] = (tmp[ms_col] > 0).astype(int)
        tmp = tmp.sort_values(by=["_has_ts", ms_col, "Score", "Symbol"], ascending=[False, False, False, True])
        return tmp.drop(columns=["_has_ts"]).reset_index(drop=True)
    return df.sort_values(by=["Score", "% CHG", "Symbol"], ascending=[False, False, True]).reset_index(drop=True)


# =====================================================================
# INTERACTIVE SVG HOVER CHART PAYLOAD
# =====================================================================
def compute_msh_msl(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> Dict[str, Any]:
    """Exact MomentumDesk MSH/MSL pivot & negation tracking for chart overlays."""
    n = len(close)
    active: List[Dict[str, Any]] = []
    if n < 3:
        return {"active": active, "nearest_msh": None, "nearest_msl": None}

    def _ph(i: int, lr: int) -> bool:
        if i - lr < 0 or i + lr >= n:
            return False
        v = high[i]
        return all(high[j] < v for j in range(i - lr, i + lr + 1) if j != i)

    def _pl(i: int, lr: int) -> bool:
        if i - lr < 0 or i + lr >= n:
            return False
        v = low[i]
        return all(low[j] > v for j in range(i - lr, i + lr + 1) if j != i)

    seen = set()
    for i in range(1, n):
        allow_h = low[i] < low[i - 1]
        allow_l = high[i] > high[i - 1]
        for lr in (1, 2):
            idx = i - lr
            if idx >= lr:
                if allow_h and _ph(idx, lr) and (idx, 1) not in seen:
                    seen.add((idx, 1))
                    active.append({"bar": idx, "level": float(high[idx]), "typ": 1})
                if allow_l and _pl(idx, lr) and (idx, -1) not in seen:
                    seen.add((idx, -1))
                    active.append({"bar": idx, "level": float(low[idx]), "typ": -1})
        ci = close[i]
        active = [
            s for s in active
            if not ((s["typ"] == 1 and ci > s["level"]) or (s["typ"] == -1 and ci < s["level"]))
        ]

    last_c = float(close[-1]) if n > 0 else 0.0
    msh_above = sorted([s["level"] for s in active if s["typ"] == 1 and s["level"] >= last_c * 0.999])
    msl_below = sorted([s["level"] for s in active if s["typ"] == -1 and s["level"] <= last_c * 1.001], reverse=True)
    return {
        "active": active,
        "nearest_msh": msh_above[0] if msh_above else None,
        "nearest_msl": msl_below[0] if msl_below else None,
    }


def build_hover_chart_data(
    df_in: Optional[pd.DataFrame],
    bench_ts_ns: Optional[np.ndarray],
    bench_close: Optional[np.ndarray],
    tf_label: str = "15",
    ma_type: str = "SMMA (RMA)",
    max_bars: int = 65,
    live_ltp: Optional[float] = None,
    now_ist: Optional[datetime] = None,
) -> Optional[Dict[str, Any]]:
    """Compact OHLC + Guppy Short(6) & Long(6) + SM + RS(50) payload."""
    if df_in is None or df_in.empty or len(df_in) < 5:
        return None

    c_full = df_in["close"].to_numpy(dtype=float).copy()
    o_full = df_in["open"].to_numpy(dtype=float)
    h_full = df_in["high"].to_numpy(dtype=float).copy()
    l_full = df_in["low"].to_numpy(dtype=float).copy()
    v_full = df_in["volume"].to_numpy(dtype=float) if "volume" in df_in.columns else np.zeros(len(c_full), dtype=float)
    ts_ser = df_in["timestamp"]

    if now_ist is None:
        now_ist = datetime.now(IST)
    last_dt = ts_ser.iloc[-1]
    if (
        live_ltp is not None
        and live_ltp > 0
        and _is_market_hours_ist(now_ist)
        and hasattr(last_dt, "date")
        and last_dt.date() == now_ist.date()
    ):
        lp = float(live_ltp)
        c_full[-1] = lp
        if lp > h_full[-1]:
            h_full[-1] = lp
        if lp < l_full[-1]:
            l_full[-1] = lp

    # Compute on full history for exact MA/EMA/RMA parity
    short_mas, long_mas, _, _ = compute_ribbon_arrays(c_full, v_full, ma_type)
    ma_price = compute_ma(c_full, JSTT_RSI_LEN, JSTT_MA_TYPE, v_full)
    jstt_str = compute_rsi(ma_price, JSTT_RSI_LEN)
    jstt_mtr = compute_ma(jstt_str, JSTT_METER_LEN, JSTT_METER_TYPE, v_full)
    st_info = compute_msh_msl(h_full, l_full, c_full)

    if bench_ts_ns is not None and bench_close is not None and len(bench_ts_ns) > 0:
        s_ts_ns = _ts_to_epoch_ns(ts_ser)
        idx = np.searchsorted(bench_ts_ns, s_ts_ns, side="right") - 1
        b_c = np.full(len(c_full), np.nan, dtype=float)
        valid = idx >= 0
        if np.any(valid):
            b_c[valid] = bench_close[idx[valid]]
        rs_arr = np.where((~np.isnan(b_c)) & (b_c != 0), c_full / b_c, np.nan)
    else:
        rs_arr = np.full(len(c_full), np.nan, dtype=float)
    rs_sma_arr = compute_sma(rs_arr, RS_SMA_LEN)

    n = len(c_full)
    start = max(0, n - int(max_bars))
    ts_slice = ts_ser.iloc[start:].tolist()
    prev_day = None
    if start > 0:
        p_dt = ts_ser.iloc[start - 1]
        prev_day = (p_dt.year, p_dt.month, p_dt.day)

    def _r(v: float, nd: int = 2):
        return None if (v is None or math.isnan(v)) else round(float(v), nd)

    is_daily = str(tf_label) == "D"
    import calendar as _cal
    bars: List[list] = []
    times: List[int] = []
    prev_ep = 0
    for k, dt in enumerate(ts_slice):
        i = start + k
        yr, mo, dy = dt.year, dt.month, dt.day
        d_key = (yr, mo, dy)
        is_new_day = prev_day is not None and d_key != prev_day
        prev_day = d_key
        if is_daily:
            t_lbl = dt.strftime("%d %b")
            day_lbl = dt.strftime("%b") if (k > 0 and dy <= 7 and ts_slice[k - 1].month != mo) else ""
            ep = int(_cal.timegm((yr, mo, dy, 0, 0, 0)))
        else:
            t_lbl = f"{dt.hour:02d}:{dt.minute:02d}"
            day_lbl = str(dy) if is_new_day else ""
            ep = int(_cal.timegm((yr, mo, dy, dt.hour, dt.minute, 0)))
        if k > 0 and ep <= prev_ep:
            ep = prev_ep + 1
        prev_ep = ep
        times.append(ep)

        s_vals = [_r(short_mas[p][i]) for p in SHORT_PERIODS]
        l_vals = [_r(long_mas[p][i]) for p in LONG_PERIODS]
        bars.append([
            t_lbl, day_lbl,
            round(float(o_full[i]), 2),
            round(float(h_full[i]), 2),
            round(float(l_full[i]), 2),
            round(float(c_full[i]), 2),
            s_vals,              # [6] 6 short MAs
            l_vals,              # [7] 6 long MAs
            None,                # [8] reserved
            None,                # [9] reserved
            None,                # [10] reserved (HTFSMA removed)
            _r(jstt_str[i], 1),  # [11] Strength
            _r(jstt_mtr[i], 1),  # [12] Meter
            _r(rs_arr[i], 4),    # [13] RS / NIFTY
            _r(rs_sma_arr[i], 4),# [14] RS SMA(50)
        ])

    pins = [
        [int(s["bar"] - start), round(float(s["level"]), 2), int(s["typ"])]
        for s in st_info["active"]
        if s["bar"] >= start
    ]

    return {
        "tf": str(tf_label),
        "ma": str(ma_type),
        "str": _r(jstt_str[-1], 1),
        "mtr": _r(jstt_mtr[-1], 1),
        "rs": _r(rs_arr[-1], 4),
        "rs50": _r(rs_sma_arr[-1], 4),
        "msh": _r(st_info["nearest_msh"], 2) if st_info["nearest_msh"] is not None else None,
        "msl": _r(st_info["nearest_msl"], 2) if st_info["nearest_msl"] is not None else None,
        "pins": pins,
        "times": times,
        "bars": bars,
    }
