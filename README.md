# Ribbon Filter

Streamlit multi-asset scanner combining **MA Ribbon** (`Visible chart.txt`), **Strength Meter (SM) & Breakout**, **RS vs NIFTY(50)** (from `Q-Trendfilter`), and a **Trade-Capture Confluence Engine**.

## What's Inside
- **`ribbon.py` — Calculation & Trade-Capture Engine**
  - **MA Ribbon**: Short `(3, 5, 8, 10, 12, 15)` & Long `(30, 35, 40, 45, 50, 60)` on chart timeframe
  - **Selectable MA Type**: `SMMA (RMA)` (default), `EMA`, `SMA`, `HMA`, `WMA`, `VWMA`
  - **MAR-Short / MAR-Long Position Tables**: Descending-sorted MA stack with LTP rank, `%` distance, and break detection
  - **Squeeze / Expansion Detector**: ATR(14)-normalized Short Ribbon width (`<= sqz_atr_thr`, default `0.45` or bottom 15% of 40-bar range) + release expansion detection + separation slope
  - **Strength Meter (SM)**: `RSI(MA(close, 14, EMA), 14)` + `Meter EMA(21)`, crossovers with `SM Back Days`, extreme filter (`>= 80` / `<= 20`), meter band highlight (`60–70`), HHMM time-range filter
  - **Breakout (`BO`)**: `PD` / `PW` / `PM` High/Low close breakouts with minimum candle body `%` (default `0.33%`)
  - **RS vs NIFTY**: `Close / NIFTY` vs `SMA(RS, 50)` + RS `%` spread + rising/falling slope
  - **Trade-Capture Setups & Score (0–100)**:
    - Ribbon `35` + Strength Meter (SM) `25` + Squeeze/Expansion/Slope `20` + RS vs SMA50 `15` + BO `+5` (Ext penalty `-10`)
    - `SQZ-BRK ▲/▼` — Ribbon squeeze release + SM + RS confirmation
    - `BO-ALIGN ▲/▼` — Fresh `PD`/`PW`/`PM` breakout aligned with Ribbon, SM & RS
    - `PB-M30 ▲/▼` — Pullback into `m10..m60` zone with reclaim close past `m5`
    - `EARLY ▲/▼` — SM extreme turn or fresh Ribbon flip with SM & RS confirmation
    - `TREND ▲/▼` — Clean steady multi-factor trend alignment
    - `EXT` flag — Overextension guard when `|(close - m30) / ATR| > 2.8`
    - Grades: `A+` (≥ 80), `A` (65–79), `B` (50–64), `W` (< 50)
- **`broker_api.py` & `nse_data.py`**
  - Upstox, Definedge (2-step OTP + WS LTP), and AliceBlue auth
  - Persistent disk candle cache (`data/candle_cache/`), auto-updating `NSE.json`, and CM/F&O UDiFF Bhavcopy fetcher/uploader
  - `data/token.json` is never copied from other projects
- **`app.py` & `manual.py` — Interactive Streamlit Dashboard**
  - **Spot** tab (All F&O 224 underlyings including 6 indices + 15 stock groups + 13 NSE sector indices)
  - **Options** tab (auto-scan, `Near Month`, `Split` / `CE Only` / `PE Only`, min strike `1000`, max lot `300`)
  - **HawkEye** tab (auto-loading `ATM CE · SPOT · ATM PE` live comparison with interactive hover charts)
  - **Inspector** tab (full `MAR-Short` / `MAR-Long` descending-sorted tables & level snapshot)
  - **User Manual** tab (12-section visual guide, SVG diagrams, shortcuts, scoring & stock filtering playbook)
  - **Hover SVG Charts** (Symbol column only): Candlesticks + Short (6) + Long (6) + Lower Pane 1 (Strength/Meter) + Lower Pane 2 (RS/NIFTY vs SMA50) + descending `MAR-Short` / `MAR-Long` tables + right-click TradingView shortcut

## Run Locally
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```
