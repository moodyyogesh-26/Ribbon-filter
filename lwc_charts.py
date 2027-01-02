"""Interactive TradingView Lightweight Charts, Draggable/Resizable Hover Portal,
3-Chart HawkEye LWC Popup, MSH/MSL Pivot Overlay & Scroll-Zoom Radar.

Matches MomentumDesk's latest chart, navigation & responsive architecture for Ribbon Filter:
- 3 synced panes: Candles + MA Ribbon (Short 3–15 & Long 30–60), Strength Meter (SM), RS/NIFTY SMA(50)
- Authentic 60fps Canvas MSH / MSL rounded speech-bubble pivot overlay (toggleable)
- Thin 1px indicator lines, dark live price line, light >=15m day separator lines
- Auto-fit to latest 6 trading dates with clean date-only axis labels until zoomed in
- Mouse-wheel zoom on Right Price Scale (all panes) + double-click axis to auto-fit
- Hover popup: draggable header, 8-way resize with full-screen drag shield, saved size in localStorage,
  rock-solid stay-open, toggleable MAR & MSH/MSL, plus touch (tap / double-tap / long-press)
- HawkEye 3-chart interactive Lightweight Charts overview (ATM CE · SPOT · ATM PE) with identical settings
- Double-click Symbol / Radar bubble -> Inspector tab; double-click Inspector chart/name -> TradingView
"""

from __future__ import annotations

import html as html_lib
import json
import os
from typing import Any, Dict, Optional

import pandas as pd
import streamlit as st


@st.cache_data(show_spinner=False)
def load_lwc_js() -> str:
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "lightweight-charts.standalone.production.js")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def publish_lwc_runtime_html() -> str:
    """Publish LightweightCharts ONCE into window.parent so every tab iframe reuses it."""
    lwc_js = load_lwc_js()
    if not lwc_js:
        return ""
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body style='margin:0;'>"
        f"<script>{lwc_js}</script>"
        f"<script>try{{const pw=window.parent&&window.parent!==window?window.parent:window;"
        f"if(window.LightweightCharts)pw.LightweightCharts=window.LightweightCharts;}}catch(e){{}}</script>"
        f"</body></html>"
    )


# Shared 60fps MSH / MSL Canvas overlay helper (authentic TradingView rounded pills, zero arrows!)
_DRAW_PINS_JS = r"""
function drawMshMslPins(ctx2, cv, el, chart, candleS, times, pins, plotW) {
  const w = el.clientWidth, h = el.clientHeight;
  if (!w || !h) return;
  const dpr = (typeof pWin !== "undefined" ? pWin.devicePixelRatio : window.devicePixelRatio) || 1;
  if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    cv.style.width = w + "px"; cv.style.height = h + "px";
  }
  ctx2.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx2.clearRect(0, 0, w, h);
  if (!Array.isArray(pins) || !pins.length || !times.length) return;
  ctx2.save(); ctx2.beginPath(); ctx2.rect(0, 0, Math.max(0, plotW), h); ctx2.clip();
  const rrect = (x, y, bw, bh, r) => {
    ctx2.beginPath();
    ctx2.moveTo(x + r, y); ctx2.lineTo(x + bw - r, y);
    ctx2.quadraticCurveTo(x + bw, y, x + bw, y + r);
    ctx2.lineTo(x + bw, y + bh - r);
    ctx2.quadraticCurveTo(x + bw, y + bh, x + bw - r, y + bh);
    ctx2.lineTo(x + r, y + bh);
    ctx2.quadraticCurveTo(x, y + bh, x, y + bh - r);
    ctx2.lineTo(x, y + r);
    ctx2.quadraticCurveTo(x, y, x + r, y);
    ctx2.closePath();
  };
  ctx2.font = "800 8px -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif";
  ctx2.textAlign = "center"; ctx2.textBaseline = "middle";
  const bw = 26, bh = 13, tri = 3.2;
  const placedT = [], placedB = [];
  for (const pin of pins) {
    const bi = pin[0], lvl = pin[1], typ = pin[2];
    if (bi < 0 || bi >= times.length || lvl === null || lvl === undefined) continue;
    const x = chart.timeScale().timeToCoordinate(times[bi]);
    const y = candleS.priceToCoordinate(lvl);
    if (x === null || y === null || x < -20 || x > plotW + 20) continue;
    if (typ === 1) {
      let by = Math.max(2, y - bh - tri - 3);
      for (const q of placedT) if (Math.abs(x - q[0]) < bw + 2 && Math.abs(by - q[1]) < bh + 2.5) by = Math.max(2, q[1] - bh - 3);
      placedT.push([x, by]);
      ctx2.fillStyle = "#fde2e2"; rrect(x - bw / 2, by, bw, bh, 3); ctx2.fill();
      ctx2.beginPath(); ctx2.moveTo(x - tri, by + bh); ctx2.lineTo(x + tri, by + bh); ctx2.lineTo(x, by + bh + tri); ctx2.closePath(); ctx2.fill();
      ctx2.fillStyle = "#b91c1c"; ctx2.fillText("MSH", x, by + bh / 2 + 0.5);
    } else {
      let by = Math.min(h - bh - 2, y + tri + 3);
      for (const q of placedB) if (Math.abs(x - q[0]) < bw + 2 && Math.abs(by - q[1]) < bh + 2.5) by = Math.min(h - bh - 2, q[1] + bh + 3);
      placedB.push([x, by]);
      ctx2.fillStyle = "#dcfce7"; rrect(x - bw / 2, by, bw, bh, 3); ctx2.fill();
      ctx2.beginPath(); ctx2.moveTo(x - tri, by); ctx2.lineTo(x + tri, by); ctx2.lineTo(x, by - tri); ctx2.closePath(); ctx2.fill();
      ctx2.fillStyle = "#15803d"; ctx2.fillText("MSL", x, by + bh / 2 + 0.5);
    }
  }
  ctx2.restore();
}
"""


def normalize_chart_cfg(chart_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Normalize chart display settings shared across Inspector, Hover, Radar & HawkEye."""
    c = chart_cfg or {}
    return {
        "showStruct": bool(c.get("chart_show_struct", True)),
        "showMar": bool(c.get("chart_show_mar", True)),
        "showSm": bool(c.get("chart_show_sm", True)),
        "showRs": bool(c.get("chart_show_rs", True)),
        "priceLine": bool(c.get("chart_show_price_line", True)),
        "shortRib": bool(c.get("chart_show_short_rib", True)),
        "longRib": bool(c.get("chart_show_long_rib", True)),
        "daySep": bool(c.get("chart_day_sep", True)),
        "fitDays": max(2, min(15, int(c.get("chart_fit_days", 6) or 6))),
        "bars": max(60, min(320, int(c.get("chart_bars", 160) or 160))),
        "popupWidth": max(480, min(1040, int(c.get("chart_popup_width", 750) or 750))),
    }


def build_chart_cfg_js(chart_cfg: Optional[Dict[str, Any]] = None) -> str:
    """Return JS const declaration synced across every iframe sharing the portal."""
    return f"const CHART_CFG = {json.dumps(normalize_chart_cfg(chart_cfg))};"


def build_inspector_lwc_html(
    sym: str,
    payload: Optional[Dict[str, Any]],
    tv_url: str,
    t: Dict[str, str],
    chart_cfg: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Full-width interactive 3-pane TradingView Lightweight Charts for Inspector tab with MSH/MSL."""
    lwc_js = load_lwc_js()
    if not lwc_js or not payload or not payload.get("bars") or len(payload["bars"]) < 4:
        return None
    cc = normalize_chart_cfg(chart_cfg)
    show_sm = cc["showSm"]
    show_rs = cc["showRs"]
    h1 = 316 + (0 if show_sm else 48) + (0 if show_rs else 54)
    h2 = 96 if show_sm else 0
    h3 = 106 if show_rs else 0
    bottom_pane = "p3" if show_rs else ("p2" if show_sm else "p1")
    data_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    cc_json = json.dumps(cc)
    msh_cls = " on" if cc["showStruct"] else ""
    p1_last = " last" if bottom_pane == "p1" else ""
    p2_last = " last" if bottom_pane == "p2" else ""
    p2_style = f"height:{h2}px;" if show_sm else "display:none;height:0;"
    p3_style = f"height:{h3}px;" if show_rs else "display:none;height:0;"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}}
body{{margin:0;padding:0 0 4px;background:transparent;color:{t['text']};}}
.tv-shell{{position:relative;background:#fff;border:1px solid {t['border']};border-radius:11px;overflow:hidden;box-shadow:0 3px 12px rgba(15,23,42,0.05);}}
#tv-vxhair{{position:absolute;top:0;bottom:24px;width:0;border-left:1px dashed #64748b;z-index:12;pointer-events:none;display:none;}}
#tv-time-pill{{position:absolute;bottom:2px;transform:translateX(-50%);background:#0f172a;color:#ffffff;font-size:10px;font-weight:700;padding:2px 8px;border-radius:3px;white-space:nowrap;z-index:14;pointer-events:none;display:none;font-variant-numeric:tabular-nums;}}
.pane{{position:relative;width:100%;border-bottom:1px solid #e6edf5;}}
.pane.last{{border-bottom:none;}}
.pane .tv-lightweight-charts table td:last-child,
.pane .tv-lightweight-charts table td:last-child canvas,
#p3 .tv-lightweight-charts table tr:last-child td,
#p3 .tv-lightweight-charts table tr:last-child canvas{{touch-action:none !important;}}
.ov-cv{{position:absolute;inset:0;z-index:6;pointer-events:none;}}
.leg{{position:absolute;top:5px;left:8px;max-width:calc(100% - 208px);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;z-index:10;pointer-events:none;background:rgba(255,255,255,0.88);backdrop-filter:blur(2px);padding:2px 6px;border-radius:4px;font-size:10.3px;font-weight:700;color:#475569;display:flex;align-items:center;gap:6px;font-variant-numeric:tabular-nums;}}
.tf-chip{{background:#f1f5f9;border:1px solid #cbd5e1;color:#0f172a;padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;flex-shrink:0;}}
.ctrl-chip{{position:absolute;top:5px;right:78px;z-index:10;display:flex;align-items:center;gap:5px;}}
.fit-btn{{border:1px solid #cbd5e1;background:#ffffff;color:#334155;border-radius:5px;padding:2px 7px;font-size:10px;font-weight:800;cursor:pointer;line-height:1.3;}}
.fit-btn:hover{{background:#eff6ff;color:#1d4ed8;border-color:#93c5fd;}}
.fit-btn.on{{background:#eff6ff;color:#1d4ed8;border-color:#93c5fd;}}
.tv-tip{{display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-top:6px;padding:0 3px;font-size:11.2px;color:#64748b;user-select:none;}}
.tv-tip .lnk{{color:#475569;cursor:pointer;font-weight:600;}}
.tv-tip .lnk b{{color:#2563eb;}}
@media (max-width:680px){{
  .leg{{font-size:9.2px;max-width:calc(100% - 176px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex-wrap:nowrap;gap:4px;}}
  .ctrl-chip{{right:64px;gap:3px;}}
  .fit-btn{{padding:2px 5px;font-size:9.2px;}}
  .tv-tip{{font-size:10px;}}
}}
</style></head><body>
<div class="tv-shell" id="tv-shell">
  <div class="pane{p1_last}" id="p1" style="height:{h1}px;">
    <canvas class="ov-cv" id="ov-cv"></canvas>
    <div class="leg" id="leg1"></div>
    <div class="ctrl-chip">
      <button type="button" class="fit-btn{msh_cls}" id="msh-btn" title="Toggle MSH/MSL pivot badges">MSH/MSL</button>
      <button type="button" class="fit-btn" id="fit-btn" title="Fit latest {cc['fitDays']} trading dates & reset price scales">↺ Fit</button>
    </div>
  </div>
  <div class="pane{p2_last}" id="p2" style="{p2_style}">
    <div class="leg" id="leg2"></div>
  </div>
  <div class="pane last" id="p3" style="{p3_style}">
    <div class="leg" id="leg3"></div>
  </div>
  <div id="tv-vxhair"></div>
  <div id="tv-time-pill"></div>
</div>
<div class="tv-tip">
  <span>Drag to pan · Drag or wheel right price scale to zoom · Double-click axis to auto-fit</span>
  <span class="lnk" id="wb-note">Double-click chart or name to open <b>{html_lib.escape(sym)}</b> in TradingView ↗</span>
</div>
<script>{lwc_js}</script>
<script>
{_DRAW_PINS_JS}
const P = {data_json};
const CC = {cc_json};
const URL_TV = {json.dumps(tv_url)};
const bars = P.bars || [];
const rawTimes = P.times || [];
const pins = P.pins || [];
const tfStr = String(P.tf || "").trim();
const isDaily = tfStr.toUpperCase() === "D";
const isGe15m = CC.daySep && !isDaily && /^\\d+$/.test(tfStr) && Number(tfStr) >= 15;
const tfLbl = isDaily ? "1D" : (/^\\d+$/.test(tfStr) ? tfStr + "m" : tfStr);
const SHOW_SM = !!CC.showSm;
const SHOW_RS = !!CC.showRs;
const FIT_DAYS = Math.max(2, Number(CC.fitDays) || 6);
const BOTTOM_IDX = SHOW_RS ? 2 : (SHOW_SM ? 1 : 0);
let showStruct = !!CC.showStruct;

const times = [];
let prevT = 0;
for (let i = 0; i < bars.length; i++) {{
  let tm = (rawTimes[i] !== undefined && rawTimes[i] !== null) ? Number(rawTimes[i]) : (1735600000 + i * 900);
  if (i > 0 && tm <= prevT) tm = prevT + 1;
  prevT = tm;
  times.push(tm);
}}
const tIdx = new Map();
times.forEach((tm, i) => tIdx.set(tm, i));

const p1 = document.getElementById("p1"), p2 = document.getElementById("p2"), p3 = document.getElementById("p3");
const cv = document.getElementById("ov-cv"), ctx2 = cv.getContext("2d");
const baseOpts = (el, showTime) => ({{
  width: Math.max(220, el.clientWidth || 720),
  height: Math.max(1, el.clientHeight || 100),
  layout: {{ background: {{ type: "solid", color: "#ffffff" }}, textColor: "#475569", fontSize: 10.5, attributionLogo: showTime }},
  grid: {{ vertLines: {{ color: isGe15m ? "#f4f6fa" : "#f1f5f9", style: isGe15m ? 2 : 0 }}, horzLines: {{ color: "#f1f5f9" }} }},
  crosshair: {{
    mode: LightweightCharts.CrosshairMode.Normal,
    vertLine: {{ visible: false, labelVisible: false }},
    horzLine: {{ color: "#64748b", width: 1, style: 2, labelBackgroundColor: "#0f172a" }},
  }},
  rightPriceScale: {{
    borderColor: "#dce3ec",
    minimumWidth: (el.clientWidth || window.innerWidth) <= 560 ? 54 : 68,
    scaleMargins: {{ top: 0.14, bottom: 0.10 }},
    entireTextOnly: false,
  }},
  timeScale: {{
    borderColor: "#dce3ec", visible: showTime, timeVisible: !isDaily, secondsVisible: false,
    rightOffset: 3, barSpacing: 7.5, minBarSpacing: 0.5, fixLeftEdge: false,
    tickMarkFormatter: (time, tickMarkType) => {{
      const d = new Date(time * 1000);
      if (tickMarkType === 2) return String(d.getUTCDate());
      if (tickMarkType === 1) return ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][d.getUTCMonth()];
      if (tickMarkType === 0) return String(d.getUTCFullYear());
      try {{
        const refCh = allCharts[BOTTOM_IDX];
        const rng = refCh ? refCh.timeScale().getVisibleLogicalRange() : null;
        if (!isDaily && rng && (rng.to - rng.from) <= 45) {{
          return String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0");
        }}
      }} catch (e) {{}}
      return "";
    }},
  }},
  handleScroll: {{ mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true }},
  handleScale: {{ axisPressedMouseMove: {{ time: true, price: true }}, mouseWheel: true, pinch: true }},
}});

const c1 = LightweightCharts.createChart(p1, baseOpts(p1, BOTTOM_IDX === 0));
const c2 = LightweightCharts.createChart(p2, baseOpts(p2, BOTTOM_IDX === 1));
const c3 = LightweightCharts.createChart(p3, baseOpts(p3, BOTTOM_IDX === 2));
const allCharts = [c1, c2, c3];
const visiblePairs = [[c1, p1]];
if (SHOW_SM) visiblePairs.push([c2, p2]);
if (SHOW_RS) visiblePairs.push([c3, p3]);
const visibleCharts = visiblePairs.map(pr => pr[0]);

const candleS = c1.addCandlestickSeries({{
  upColor: "#ffffff", downColor: "#1e293b",
  borderUpColor: "#1e293b", borderDownColor: "#1e293b",
  wickUpColor: "#334155", wickDownColor: "#1e293b",
  priceLineVisible: !!CC.priceLine, lastValueVisible: true,
  priceLineColor: "#0f172a", priceLineWidth: 1, priceLineStyle: 2,
}});
const mkLine = (ch, col, lv=false, fmt=null) => {{
  const o = {{ color: col, lineWidth: 1, lineStyle: 0, priceLineVisible: false, lastValueVisible: lv, crosshairMarkerVisible: false }};
  if (fmt) o.priceFormat = fmt;
  return ch.addLineSeries(o);
}};
const shortS = ["#93c5fd","#60a5fa","#3b82f6","#2563eb","#1d4ed8","#1e40af"].map(c => mkLine(c1, c));
const longS  = ["#cbd5e1","#94a3b8","#64748b","#475569","#334155","#1e293b"].map(c => mkLine(c1, c));
const sSm  = mkLine(c2, "#8b5cf6", true);
const sMtr = mkLine(c2, "#f59e0b", true);
[[80, "#e11d48"], [50, "#94a3b8"], [20, "#059669"]].forEach(([p, col]) => sSm.createPriceLine({{ price: p, color: col, lineWidth: 1, lineStyle: 2, axisLabelVisible: false }}));
c2.priceScale("right").applyOptions({{ scaleMargins: {{ top: 0.16, bottom: 0.14 }} }});
const rsFmt = {{ type: "price", precision: 3, minMove: 0.001 }};
const sRs   = mkLine(c3, "#10b981", true, rsFmt);
const sRs50 = mkLine(c3, "#ef4444", true, rsFmt);
c3.priceScale("right").applyOptions({{ scaleMargins: {{ top: 0.20, bottom: 0.18 }} }});

const cD = [], sArr = Array.from({{length:6}}, () => []), lArr = Array.from({{length:6}}, () => []);
const smD = [], mtrD = [], rsD = [], rs50D = [];
for (let i = 0; i < bars.length; i++) {{
  const r = bars[i], tm = times[i];
  if (r[2] !== null && r[5] !== null) cD.push({{ time: tm, open: r[2], high: r[3], low: r[4], close: r[5] }});
  for (let k = 0; k < 6; k++) {{
    if (CC.shortRib && r[6] && r[6][k] !== null) sArr[k].push({{ time: tm, value: r[6][k] }});
    if (CC.longRib && r[7] && r[7][k] !== null) lArr[k].push({{ time: tm, value: r[7][k] }});
  }}
  if (r[11] !== null) smD.push({{ time: tm, value: r[11] }});
  if (r[12] !== null) mtrD.push({{ time: tm, value: r[12] }});
  if (r[13] !== null) rsD.push({{ time: tm, value: r[13] }});
  if (r[14] !== null) rs50D.push({{ time: tm, value: r[14] }});
}}
candleS.setData(cD);
for (let k = 0; k < 6; k++) {{ shortS[k].setData(sArr[k]); longS[k].setData(lArr[k]); }}
sSm.setData(smD); sMtr.setData(mtrD);
sRs.setData(rsD); sRs50.setData(rs50D);

const drawOv = () => {{
  const plotW = p1.clientWidth - (c1.priceScale("right").width() || 68);
  drawMshMslPins(ctx2, cv, p1, c1, candleS, times, showStruct ? pins : [], plotW);
}};

const leg1 = document.getElementById("leg1"), leg2 = document.getElementById("leg2"), leg3 = document.getElementById("leg3");
const fp = v => (v === null || v === undefined ? "—" : (Math.abs(v) >= 1000 ? Number(v).toLocaleString("en-IN", {{minimumFractionDigits:1, maximumFractionDigits:1}}) : Number(v).toFixed(2)));
const renderLegends = (idx) => {{
  const r = bars[idx] || bars[bars.length - 1];
  if (!r) return;
  const chg = (r[5] !== null && r[2] !== null) ? (r[5] - r[2]) : 0;
  const pct = r[2] ? (chg / r[2] * 100) : 0;
  const dc = chg >= 0 ? "#059669" : "#e11d48";
  const ribParts = [];
  if (CC.shortRib) ribParts.push('<span style="color:#2563eb">■ Short(3–15)</span>');
  if (CC.longRib) ribParts.push('<span style="color:#64748b">■ Long(30–60)</span>');
  leg1.innerHTML = '<span class="tf-chip">' + tfLbl + ' · ' + (P.ma || 'SMMA') + '</span>'
    + '<span>O <b>' + fp(r[2]) + '</b> H <b>' + fp(r[3]) + '</b> L <b>' + fp(r[4]) + '</b> C <b style="color:' + dc + '">' + fp(r[5]) + '</b> (' + (pct>=0?'+':'') + pct.toFixed(2) + '%)</span>'
    + (ribParts.length ? ' ' + ribParts.join(' ') : '');
  leg2.innerHTML = 'Strength Meter (SM) <b style="color:#8b5cf6">' + (r[11]??'—') + '</b> · Meter <b style="color:#f59e0b">' + (r[12]??'—') + '</b>';
  leg3.innerHTML = 'RS / NIFTY <b style="color:#10b981">' + (r[13]??'—') + '</b> · SMA(50) <b style="color:#ef4444">' + (r[14]??'—') + '</b>';
}};
renderLegends(bars.length - 1);

let syncingRange = false;
visibleCharts.forEach((ch, ci) => {{
  ch.timeScale().subscribeVisibleLogicalRangeChange(rng => {{
    if (!rng || syncingRange) return;
    syncingRange = true;
    visibleCharts.forEach((o, oi) => {{ if (oi !== ci) o.timeScale().setVisibleLogicalRange(rng); }});
    syncingRange = false;
    requestAnimationFrame(drawOv);
  }});
}});
p1.addEventListener("pointermove", () => requestAnimationFrame(drawOv));
p1.addEventListener("touchmove", () => requestAnimationFrame(drawOv), {{ passive: true }});
p1.addEventListener("wheel", () => requestAnimationFrame(drawOv), {{ passive: true }});

const vxh = document.getElementById("tv-vxhair"), tPill = document.getElementById("tv-time-pill");
const DAYS = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"], MOS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const fmtIst = (ep) => {{
  const d = new Date(ep * 1000);
  const dd = String(d.getUTCDate()).padStart(2, "0"), yy = String(d.getUTCFullYear()).slice(-2);
  const hh = String(d.getUTCHours()).padStart(2, "0"), mm = String(d.getUTCMinutes()).padStart(2, "0");
  return isDaily ? (DAYS[d.getUTCDay()] + " " + dd + " " + MOS[d.getUTCMonth()] + " '" + yy) : (DAYS[d.getUTCDay()] + " " + dd + " " + MOS[d.getUTCMonth()] + " '" + yy + "  " + hh + ":" + mm);
}};
let activePane = -1, syncingXh = false;
[p1, p2, p3].forEach((el, idx) => el.addEventListener("pointerenter", () => {{ activePane = idx; }}));
document.getElementById("tv-shell").addEventListener("pointerleave", () => {{
  vxh.style.display = "none"; tPill.style.display = "none";
  allCharts.forEach(o => o.clearCrosshairPosition());
  renderLegends(bars.length - 1);
}});
allCharts.forEach((ch, ci) => {{
  ch.subscribeCrosshairMove(param => {{
    if (syncingXh || (activePane !== -1 && activePane !== ci)) return;
    syncingXh = true;
    allCharts.forEach((o, oi) => {{ if (oi !== ci) o.clearCrosshairPosition(); }});
    const plotW = p1.clientWidth - (c1.priceScale("right").width() || 68);
    if (!param || !param.time || !param.point || param.point.x < 0 || param.point.x > plotW) {{
      vxh.style.display = "none"; tPill.style.display = "none"; renderLegends(bars.length - 1);
    }} else {{
      const idx = tIdx.get(param.time); if (idx !== undefined) renderLegends(idx);
      const xc = ch.timeScale().timeToCoordinate(param.time);
      if (xc !== null && xc >= 0 && xc <= plotW) {{
        vxh.style.left = xc.toFixed(1) + "px"; vxh.style.display = "block";
        tPill.style.left = Math.max(54, Math.min(plotW - 54, xc)).toFixed(1) + "px";
        tPill.textContent = fmtIst(param.time); tPill.style.display = "block";
      }} else {{ vxh.style.display = "none"; tPill.style.display = "none"; }}
    }}
    syncingXh = false;
  }});
}});

const getFitStart = () => {{
  if (isDaily || !times.length) return Math.max(0, times.length - Math.min(180, Math.max(40, FIT_DAYS * 18)));
  const seen = new Set();
  for (let i = times.length - 1; i >= 0; i--) {{
    const d = new Date(times[i] * 1000);
    const dk = d.getUTCFullYear() + "-" + d.getUTCMonth() + "-" + d.getUTCDate();
    if (!seen.has(dk)) {{
      if (seen.size === FIT_DAYS) return i + 1;
      seen.add(dk);
    }}
  }}
  return 0;
}};

const bindPSWheel = (chart, el, seriesList, defaultMargins, onRedraw) => {{
  let pr = null;
  const applyPr = (next) => {{
    pr = next;
    const fn = pr ? (() => ({{ priceRange: pr }})) : ((base) => base());
    seriesList.forEach(s => {{ if (s) s.applyOptions({{ autoscaleInfoProvider: fn }}); }});
    chart.priceScale("right").applyOptions({{ autoScale: true, scaleMargins: pr ? {{ top: 0, bottom: 0 }} : defaultMargins }});
    if (onRedraw) requestAnimationFrame(onRedraw);
  }};
  el.addEventListener("wheel", (e) => {{
    const r = el.getBoundingClientRect();
    const axisW = chart.priceScale("right").width() || 68;
    if ((e.clientX - r.left) < (r.width - axisW)) return;
    e.preventDefault(); e.stopPropagation();
    const refS = seriesList.find(Boolean); if (!refS) return;
    const h = el.clientHeight || 100;
    const pT = refS.coordinateToPrice(0), pB = refS.coordinateToPrice(h);
    if (pT === null || pB === null || !isFinite(pT) || !isFinite(pB)) return;
    const cMn = Math.min(pT, pB), cMx = Math.max(pT, pB), span = cMx - cMn;
    if (!(span > 0)) return;
    const yRel = Math.max(0, Math.min(1, (e.clientY - r.top) / h));
    const anchor = cMx - yRel * span;
    const fac = e.deltaY > 0 ? 1.14 : 0.87;
    const nMn = anchor - (anchor - cMn) * fac, nMx = anchor + (cMx - anchor) * fac;
    if (isFinite(nMn) && isFinite(nMx) && (nMx - nMn) > 1e-6) applyPr({{ minValue: nMn, maxValue: nMx }});
  }}, {{ capture: true, passive: false }});
  el.addEventListener("pointerdown", (e) => {{
    if (e.pointerType === "mouse" && e.button !== 0) return;
    if (e.target && e.target.closest && e.target.closest("button")) return;
    if (pr !== null) {{
      chart.priceScale("right").applyOptions({{ autoScale: false }});
      seriesList.forEach(s => {{ if (s) s.applyOptions({{ autoscaleInfoProvider: (base) => base() }}); }});
      pr = null;
    }} else {{
      const r = el.getBoundingClientRect();
      const axisW = chart.priceScale("right").width() || 68;
      if ((e.clientX - r.left) < (r.width - axisW)) {{
        chart.priceScale("right").applyOptions({{ autoScale: false }});
      }}
    }}
  }}, {{ capture: true }});
  el.addEventListener("dblclick", (e) => {{
    const r = el.getBoundingClientRect();
    const axisW = chart.priceScale("right").width() || 68;
    if ((e.clientX - r.left) >= (r.width - axisW)) applyPr(null);
  }}, {{ capture: true }});
  return () => {{ if (pr !== null) applyPr(null); else chart.priceScale("right").applyOptions({{ autoScale: true, scaleMargins: defaultMargins }}); }};
}};
const resetPS = [
  bindPSWheel(c1, p1, [candleS, ...shortS, ...longS], {{ top: 0.14, bottom: 0.10 }}, drawOv),
  bindPSWheel(c2, p2, [sSm, sMtr], {{ top: 0.16, bottom: 0.14 }}, null),
  bindPSWheel(c3, p3, [sRs, sRs50], {{ top: 0.20, bottom: 0.18 }}, null),
];

const fitDefault = () => {{
  syncingRange = true;
  const sIdx = getFitStart();
  const rng = {{ from: sIdx - 0.5, to: bars.length + 2.0 }};
  resetPS.forEach(fn => fn());
  visibleCharts.forEach(ch => ch.timeScale().setVisibleLogicalRange(rng));
  syncingRange = false;
  requestAnimationFrame(drawOv);
}};
fitDefault();
document.getElementById("fit-btn").onclick = (e) => {{ e.stopPropagation(); fitDefault(); }};
const mshBtn = document.getElementById("msh-btn");
mshBtn.onclick = (e) => {{
  e.stopPropagation();
  showStruct = !showStruct;
  mshBtn.classList.toggle("on", showStruct);
  requestAnimationFrame(drawOv);
}};

const openTV = () => {{
  const w = (() => {{ try {{ return window.parent || window; }} catch (e) {{ return window; }} }})();
  w.open(URL_TV, "_blank", "noopener");
}};
document.getElementById("wb-note").addEventListener("dblclick", e => {{ e.preventDefault(); openTV(); }});
let nlt = 0;
document.getElementById("wb-note").addEventListener("touchend", e => {{ const now = Date.now(); if (now - nlt < 380) {{ e.preventDefault(); openTV(); nlt = 0; }} else {{ nlt = now; }} }});
[p1, p2, p3].forEach((el, idx) => {{
  const inAxis = (cx, cy) => {{
    const r = el.getBoundingClientRect();
    const minW = (el.clientWidth || window.innerWidth) <= 560 ? 54 : 68;
    return ((cx - r.left) > (r.width - minW)) || ((idx === BOTTOM_IDX) && ((cy - r.top) > (r.height - 25)));
  }};
  el.addEventListener("dblclick", e => {{
    if (e.target && e.target.closest && e.target.closest("button")) return;
    if (inAxis(e.clientX, e.clientY)) return;
    openTV();
  }});
  let tX = 0, tY = 0, tMoved = false, tLast = 0, tMulti = false;
  el.addEventListener("touchstart", e => {{
    if (e.touches.length !== 1) {{ tMulti = true; return; }}
    tMulti = false; tMoved = false;
    tX = e.touches[0].clientX; tY = e.touches[0].clientY;
  }}, {{ passive: true }});
  el.addEventListener("touchmove", e => {{
    if (e.touches.length !== 1) {{ tMulti = true; return; }}
    if (Math.abs(e.touches[0].clientX - tX) > 10 || Math.abs(e.touches[0].clientY - tY) > 10) tMoved = true;
  }}, {{ passive: true }});
  el.addEventListener("touchend", e => {{
    if (tMulti || tMoved || (e.target && e.target.closest && e.target.closest("button"))) {{ tLast = 0; return; }}
    const ct = e.changedTouches && e.changedTouches[0];
    if (!ct || inAxis(ct.clientX, ct.clientY)) {{ tLast = 0; return; }}
    const now = Date.now();
    if (now - tLast < 360) {{ tLast = 0; openTV(); }} else {{ tLast = now; }}
  }}, {{ passive: true }});
}});

let _hadWidth = (p1.clientWidth || 0) > 100;
const resizeAll = () => {{
  const minW = (p1.clientWidth || window.innerWidth) <= 560 ? 54 : 68;
  visiblePairs.forEach(([ch, el]) => {{
    ch.applyOptions({{ width: Math.max(220, el.clientWidth), height: Math.max(1, el.clientHeight), rightPriceScale: {{ minimumWidth: minW }} }});
  }});
  requestAnimationFrame(drawOv);
}};
const fitFrame = () => {{
  try {{
    const fe = window.frameElement;
    if (!fe) return;
    const h = Math.ceil(document.body.getBoundingClientRect().height) + 6;
    if (h > 200) fe.style.height = h + "px";
  }} catch (e) {{}}
}};
window.addEventListener("resize", () => {{ resizeAll(); fitFrame(); }});
if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => {{
  const nowW = p1.clientWidth || 0;
  resizeAll();
  if (!_hadWidth && nowW > 100) {{ _hadWidth = true; fitDefault(); }}
  fitFrame();
}}).observe(document.getElementById("tv-shell"));
setTimeout(() => {{ resizeAll(); fitDefault(); fitFrame(); }}, 90);
setTimeout(() => {{ resizeAll(); fitDefault(); fitFrame(); }}, 320);
</script></body></html>"""


def get_portal_css(t: Dict[str, str]) -> str:
    """Shared CSS for the draggable, 8-way resizable, mobile/tablet responsive hover portal."""
    return f"""
#rf-global-pop, #rf-global-pop *, #rf-global-ctx, #rf-global-ctx *, #rf-global-toast {{
  box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}}
#rf-global-pop {{
  display: none; position: fixed; z-index: 2147483000; pointer-events: auto;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 13px;
  box-shadow: 0 24px 56px rgba(15,23,42,0.26); padding: 9px 11px; color: {t['text']};
  max-width: calc(100vw - 14px); max-height: calc(100vh - 14px); overflow: visible; line-height: 1.35;
}}
#rf-global-pop .rz {{ position: absolute; z-index: 45; touch-action: none; background: transparent; }}
#rf-global-pop .rz-n {{ top: -6px; left: 14px; right: 14px; height: 12px; cursor: ns-resize; }}
#rf-global-pop .rz-s {{ bottom: -6px; left: 14px; right: 14px; height: 12px; cursor: ns-resize; }}
#rf-global-pop .rz-e {{ right: -6px; top: 14px; bottom: 14px; width: 12px; cursor: ew-resize; }}
#rf-global-pop .rz-w {{ left: -6px; top: 14px; bottom: 14px; width: 12px; cursor: ew-resize; }}
#rf-global-pop .rz-nw {{ top: -7px; left: -7px; width: 19px; height: 19px; cursor: nwse-resize; }}
#rf-global-pop .rz-ne {{ top: -7px; right: -7px; width: 19px; height: 19px; cursor: nesw-resize; }}
#rf-global-pop .rz-sw {{ bottom: -7px; left: -7px; width: 19px; height: 19px; cursor: nesw-resize; }}
#rf-global-pop .rz-se {{ bottom: -7px; right: -7px; width: 20px; height: 20px; cursor: nwse-resize; }}
#rf-global-pop .rz-se::after {{
  content: ""; position: absolute; right: 6px; bottom: 6px; width: 9px; height: 9px;
  border-right: 2px solid #94a3b8; border-bottom: 2px solid #94a3b8; border-bottom-right-radius: 3px;
  opacity: 0.8; pointer-events: none;
}}
#rf-global-pop .rz-se:hover::after {{ border-color: #2563eb; opacity: 1; }}
#rf-rz-shield {{
  position: fixed; inset: 0; z-index: 2147483500; background: transparent;
  touch-action: none; user-select: none;
}}
#rf-global-pop .pop-hdr {{
  display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
  padding-bottom: 5px; margin-bottom: 6px; border-bottom: 1px solid {t['border']};
  cursor: grab; user-select: none; touch-action: none;
}}
#rf-global-pop .pop-hdr:active {{ cursor: grabbing; }}
#rf-global-pop .pop-title {{ font-weight: 800; font-size: 13px; color: {t['text']}; }}
#rf-global-pop .pop-sub {{ font-size: 10.6px; color: {t['muted']}; font-weight: 600; }}
#rf-global-pop .pop-hdr-r {{ display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }}
#rf-global-pop .pbtn {{
  border: 1px solid #cbd5e1; background: #f8fafc; color: #334155; border-radius: 6px;
  padding: 2px 7px; font-size: 10px; font-weight: 800; cursor: pointer; line-height: 1.4;
}}
#rf-global-pop .pbtn:hover, #rf-global-pop .pbtn.on {{ background: #eff6ff; color: #1d4ed8; border-color: #93c5fd; }}
#rf-global-pop .xbtn {{
  border: 1px solid #e2e8f0; background: #f8fafc; color: #475569; border-radius: 6px;
  width: 22px; height: 22px; line-height: 18px; font-size: 12px; font-weight: 800; cursor: pointer; padding: 0;
}}
#rf-global-pop .xbtn:hover {{ background: #fee2e2; color: #b91c1c; border-color: #fecaca; }}
#rf-global-pop .pop-body {{ display: flex; gap: 9px; align-items: flex-start; overflow: hidden; }}
#rf-global-pop .lwc-stage {{ flex: 1 1 auto; min-width: 240px; }}
#rf-global-pop .lwc-shell {{ position: relative; background: #fff; border: 1px solid #d5dce6; border-radius: 8px; overflow: hidden; }}
#rf-global-pop .lwc-pane {{ position: relative; width: 100%; border-bottom: 1px solid #e6edf5; }}
#rf-global-pop .lwc-pane.last {{ border-bottom: none; }}
#rf-global-pop .lwc-pane .tv-lightweight-charts table td:last-child,
#rf-global-pop .lwc-pane .tv-lightweight-charts table td:last-child canvas,
#rf-global-pop .lwc-pane.last .tv-lightweight-charts table tr:last-child td,
#rf-global-pop .lwc-pane.last .tv-lightweight-charts table tr:last-child canvas {{ touch-action: none !important; }}
#rf-global-pop .ov-cv {{ position: absolute; inset: 0; z-index: 6; pointer-events: none; }}
#rf-global-pop .lwc-leg {{
  position: absolute; top: 3px; left: 6px; z-index: 10; pointer-events: none;
  background: rgba(255,255,255,0.88); padding: 1px 5px; border-radius: 3px;
  font-size: 9.4px; font-weight: 700; color: #475569; font-variant-numeric: tabular-nums;
}}
#rf-global-pop .lwc-vxh {{ position: absolute; top: 0; bottom: 22px; width: 0; border-left: 1px dashed #64748b; z-index: 12; pointer-events: none; display: none; }}
#rf-global-pop .lwc-tp {{
  position: absolute; bottom: 2px; transform: translateX(-50%); background: #0f172a; color: #fff;
  font-size: 9.2px; font-weight: 700; padding: 1.5px 6px; border-radius: 3px; white-space: nowrap;
  z-index: 14; pointer-events: none; display: none; font-variant-numeric: tabular-nums;
}}
#rf-global-pop .pop-tbls {{ display: flex; flex-direction: column; gap: 6px; width: 174px; flex-shrink: 0; align-self: stretch; justify-content: flex-start; }}
#rf-global-pop table.mar {{ border-collapse: separate; border-spacing: 0; font-size: 9.8px; border: 1px solid {t['border']}; border-top: 2.5px solid #60a5fa; border-radius: 8px; overflow: hidden; width: 100%; margin: 0; background: #ffffff; box-shadow: 0 1px 3px rgba(15,23,42,0.04); }}
#rf-global-pop table.mar.mar-long {{ border-top-color: #94a3b8; }}
#rf-global-pop table.mar th {{ background: #f8fafc; color: #334155; padding: 3.5px 7px; font-weight: 800; white-space: nowrap; text-align: left; font-size: 9.6px; border: none; border-bottom: 1px solid #e6edf5; }}
#rf-global-pop table.mar td {{ padding: 2.5px 6px; border: none; border-bottom: 1px solid #f1f5f9; white-space: nowrap; font-variant-numeric: tabular-nums; line-height: 1.25; background: transparent; }}
#rf-global-pop table.mar tbody tr:last-child td {{ border-bottom: none; }}
#rf-global-pop table.mar tr.is-ltp td {{ background: rgba(37,99,235,0.09); color: #1d4ed8; font-weight: 800; border-top: 1px solid rgba(37,99,235,0.16); }}
#rf-global-pop table.mar tr.is-brk td {{ background: rgba(245,158,11,0.10); }}
#rf-global-pop table.mar tr.is-m5 td {{ background: rgba(16,185,129,0.08); }}
#rf-global-pop table.mar tr.is-m5-dn td {{ background: rgba(239,68,68,0.06); }}
#rf-global-pop .mar-bar-wrap {{ width: 32px; height: 4.5px; border-radius: 999px; background: rgba(148,163,184,0.20); overflow: hidden; display: inline-block; vertical-align: middle; margin: 0 3px; }}
#rf-global-pop .mar-bar {{ height: 100%; border-radius: 999px; }}
#rf-global-pop .mar-tag {{ float: right; font-size: 8.4px; font-weight: 800; padding: 1px 5px; border-radius: 999px; margin-left: 4px; vertical-align: middle; }}
#rf-global-pop .mar-lbl {{ text-align: left; font-weight: 700; color: {t['text']}; }}
#rf-global-pop .mar-val {{ text-align: right; font-weight: 700; }}
#rf-global-pop .pop-foot {{ font-size: 10.2px; color: {t['muted']}; margin-top: 5px; display: flex; justify-content: space-between; gap: 10px; flex-wrap: wrap; align-items: center; }}
#rf-global-pop .acts {{ display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; width: 100%; }}
#rf-global-pop .abtn {{
  flex: 1 1 auto; min-width: 82px; border: 1px solid #cbd5e1; background: #f8fafc; color: #0f172a;
  border-radius: 8px; padding: 6px 8px; font-size: 11px; font-weight: 800; cursor: pointer; text-align: center;
}}
#rf-global-pop .abtn.p {{ background: #2563eb; border-color: #2563eb; color: #ffffff; }}
#rf-global-pop .tri-grid {{ display: flex; gap: 7px; align-items: stretch; width: 100%; overflow-x: auto; }}
#rf-global-pop .tri-col {{ flex: 1 1 0; min-width: 240px; border: 1px solid {t['border']}; border-radius: 9px; padding: 5px; background: {t['chart_bg']}; display: flex; flex-direction: column; }}
#rf-global-pop .leg-hdr {{ display: flex; justify-content: space-between; align-items: baseline; gap: 6px; margin-bottom: 3px; font-size: 10.5px; }}
#rf-global-pop .leg-title {{ font-weight: 800; color: {t['text']}; }}
#rf-global-pop .leg-sub {{ font-size: 9.6px; color: {t['muted']}; font-weight: 600; }}
#rf-global-ctx {{
  display: none; position: fixed; z-index: 2147483100;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 10px;
  box-shadow: 0 14px 34px rgba(15,23,42,0.24); padding: 4px; min-width: 212px;
}}
#rf-global-ctx a, #rf-global-ctx button {{
  display: block; width: 100%; text-align: left; background: transparent; border: none;
  padding: 7px 10px; font-size: 12px; font-weight: 600; color: {t['text']}; text-decoration: none; cursor: pointer; border-radius: 6px;
}}
#rf-global-ctx a:hover, #rf-global-ctx button:hover {{ background: #eff6ff; color: #1d4ed8; }}
#rf-global-ctx .ctx-hdr {{ font-size: 10.6px; font-weight: 800; color: {t['text']}; padding: 5px 10px 4px; border-bottom: 1px solid {t['border']}; margin-bottom: 2px; display: flex; justify-content: space-between; gap: 8px; }}
#rf-global-ctx .ctx-sep {{ height: 1px; background: {t['border']}; margin: 3px 6px; }}
#rf-global-toast {{
  position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); z-index: 2147483200; display: none;
  background: #0f172a; color: #ffffff; font-size: 11.8px; font-weight: 700; padding: 7px 15px; border-radius: 999px;
  box-shadow: 0 10px 26px rgba(15,23,42,0.28); pointer-events: none;
}}
@media (pointer: coarse) {{
  #rf-global-pop .rz-n, #rf-global-pop .rz-s {{ height: 15px; }}
  #rf-global-pop .rz-e, #rf-global-pop .rz-w {{ width: 15px; }}
  #rf-global-pop .rz-nw, #rf-global-pop .rz-ne, #rf-global-pop .rz-sw, #rf-global-pop .rz-se {{ width: 26px; height: 26px; }}
  #rf-global-pop .xbtn {{ width: 29px; height: 29px; font-size: 14px; }}
  #rf-global-pop .pbtn {{ padding: 4px 9px; font-size: 10.5px; }}
  #rf-global-pop .abtn {{ padding: 8px 9px; font-size: 11.5px; }}
}}
@media (max-width: 720px) {{
  #rf-global-pop {{ padding: 7px 8px; border-radius: 11px; }}
  #rf-global-pop .tri-grid {{ flex-direction: column; }}
  #rf-global-pop .tri-col {{ min-width: 100%; }}
  #rf-global-pop .pop-tbls {{ display: none !important; }}
  #rf-global-pop .pop-title {{ font-size: 11.8px; }}
  #rf-global-pop .pop-sub {{ font-size: 9.8px; }}
}}
"""


HOVER_PORTAL_JS = _DRAW_PINS_JS + r"""
function cancelHidePop() {
  if (pWin.__rfPopHideT) { pWin.clearTimeout(pWin.__rfPopHideT); pWin.__rfPopHideT = null; }
}
function isPointerInsidePop() {
  try {
    if (pop.matches && pop.matches(":hover")) return true;
    const lx = pWin.__rfLastPX, ly = pWin.__rfLastPY;
    if (typeof lx === "number" && typeof ly === "number" && pop.style.display === "block") {
      const r = pop.getBoundingClientRect();
      return lx >= r.left - 4 && lx <= r.right + 4 && ly >= r.top - 4 && ly <= r.bottom + 4;
    }
  } catch (e) {}
  return false;
}
function scheduleHidePop(ms) {
  if (pWin.__rfPopPinned || pWin.__rfResizing || pWin.__rfInteracting) return;
  cancelHidePop();
  pWin.__rfPopHideT = pWin.setTimeout(() => {
    if (pWin.__rfPopPinned || pWin.__rfResizing || pWin.__rfInteracting || pWin.__rfOverTrigger) return;
    if (pWin.__rfOverPop || isPointerInsidePop()) return;
    pop.style.display = "none";
  }, ms || 420);
}
function hideOwnPop(force) {
  if (force) {
    cancelHidePop();
    pWin.__rfPopPinned = false;
    pWin.__rfOverPop = false;
    pop.style.display = "none";
    return;
  }
  if (pop.dataset.owner === OWNER_ID) scheduleHidePop(420);
}
function rfChartCfg() {
  const def = { showStruct: true, showMar: true, showSm: true, showRs: true, priceLine: true, shortRib: true, longRib: true, daySep: true, fitDays: 6, bars: 160, popupWidth: 750 };
  return Object.assign(def, pWin.__rfChartCfg || {});
}
function syncChartCfgFromHost() {
  if (typeof CHART_CFG === "undefined" || !CHART_CFG) return;
  const sig = JSON.stringify(CHART_CFG);
  if (pWin.__rfChartCfgSig !== sig) {
    const prevPw = pWin.__rfChartCfg && pWin.__rfChartCfg.popupWidth;
    pWin.__rfChartCfg = Object.assign({}, CHART_CFG);
    pWin.__rfChartCfgSig = sig;
    pWin.__rfShowStruct = !!CHART_CFG.showStruct;
    pWin.__rfShowMar = !!CHART_CFG.showMar && (pWin.innerWidth || 1280) >= 720;
    if (prevPw && Number(prevPw) !== Number(CHART_CFG.popupWidth)) {
      pWin.__rfPopSize = null;
      try { if (pWin.localStorage) pWin.localStorage.removeItem("rfPopSize"); } catch (e) {}
    }
  }
}
syncChartCfgFromHost();
if (pWin.__rfPopBindVer !== 6) {
  pWin.__rfPopBindVer = 6;
  pWin.__rfOverPop = false;
  pWin.__rfOverTrigger = false;
  pWin.__rfInteracting = false;
  pWin.__rfResizing = false;
  pWin.__rfPopPinned = false;
  if (typeof pWin.__rfShowMar !== "boolean") pWin.__rfShowMar = (pWin.innerWidth || 1280) >= 880;
  if (typeof pWin.__rfShowStruct !== "boolean") pWin.__rfShowStruct = true;
  const _cancel = () => { if (pWin.__rfPopHideT) { pWin.clearTimeout(pWin.__rfPopHideT); pWin.__rfPopHideT = null; } };
  const _markOver = ev => {
    if (ev && typeof ev.clientX === "number") { pWin.__rfLastPX = ev.clientX; pWin.__rfLastPY = ev.clientY; }
    pWin.__rfOverPop = true; _cancel();
  };
  const _sched = ms => {
    if (pWin.__rfPopPinned || pWin.__rfResizing || pWin.__rfInteracting) return;
    _cancel();
    pWin.__rfPopHideT = pWin.setTimeout(() => {
      if (pWin.__rfPopPinned || pWin.__rfResizing || pWin.__rfInteracting || pWin.__rfOverTrigger) return;
      if (pWin.__rfOverPop) return;
      try { if (pop.matches && pop.matches(":hover")) return; } catch (e) {}
      pop.style.display = "none";
    }, ms || 420);
  };
  pDoc.addEventListener("pointermove", ev => {
    pWin.__rfLastPX = ev.clientX; pWin.__rfLastPY = ev.clientY;
    if (pop.style.display === "block") {
      const r = pop.getBoundingClientRect();
      const inside = ev.clientX >= r.left - 4 && ev.clientX <= r.right + 4 && ev.clientY >= r.top - 4 && ev.clientY <= r.bottom + 4;
      pWin.__rfOverPop = inside;
      if (inside) _cancel();
    }
  }, { capture: true, passive: true });
  pDoc.addEventListener("mousedown", ev => {
    const _c = pDoc.getElementById("rf-global-ctx");
    if (_c && !_c.contains(ev.target)) _c.style.display = "none";
    if (pWin.__rfPopPinned && !pop.contains(ev.target)) hideOwnPop(true);
  });
  pDoc.addEventListener("touchstart", ev => {
    const _c = pDoc.getElementById("rf-global-ctx");
    if (_c && !_c.contains(ev.target)) _c.style.display = "none";
    if (pWin.__rfPopPinned && !pop.contains(ev.target)) hideOwnPop(true);
  }, { capture: true, passive: true });
  pDoc.addEventListener("keydown", ev => {
    if (ev.key === "Escape") {
      const _c = pDoc.getElementById("rf-global-ctx");
      if (_c) _c.style.display = "none";
      pWin.__rfOverPop = false; pWin.__rfOverTrigger = false; pWin.__rfInteracting = false; pWin.__rfResizing = false;
      pWin.__rfPopPinned = false; pop.style.display = "none";
    }
  }, true);
  pWin.addEventListener("resize", () => {
    if (pop.style.display === "block") {
      const r = pop.getBoundingClientRect();
      const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
      const cl = Math.max(6, Math.min(vw - Math.min(r.width, vw - 12) - 6, r.left));
      const ct = Math.max(6, Math.min(vh - Math.min(r.height, 80) - 6, r.top));
      pop.style.left = Math.round(cl) + "px"; pop.style.top = Math.round(ct) + "px";
      if (r.width > vw - 12 || r.height > vh - 12) applyPopDimensions(r.width, r.height);
    }
  });
  pop.addEventListener("pointerenter", _markOver);
  pop.addEventListener("mouseenter", _markOver);
  pop.addEventListener("pointermove", _markOver);
  pop.addEventListener("mousemove", _markOver);
  pop.addEventListener("pointerdown", ev => { _markOver(ev); pWin.__rfInteracting = true; });
  pWin.addEventListener("pointerup", () => { pWin.__rfInteracting = false; });
  pWin.addEventListener("pointercancel", () => { pWin.__rfInteracting = false; });
  pWin.addEventListener("blur", () => { pWin.__rfInteracting = false; });
  pop.addEventListener("pointerleave", () => { pWin.__rfOverPop = false; if (!pWin.__rfResizing && !pWin.__rfInteracting) _sched(320); });
  pop.addEventListener("mouseleave", () => { pWin.__rfOverPop = false; if (!pWin.__rfResizing && !pWin.__rfInteracting) _sched(320); });
}
function showPopToast(msg) {
  let toast = pDoc.getElementById("rf-global-toast");
  if (!toast) { toast = pDoc.createElement("div"); toast.id = "rf-global-toast"; pDoc.body.appendChild(toast); }
  toast.textContent = msg; toast.style.display = "block";
  if (pWin.__rfToastT) pWin.clearTimeout(pWin.__rfToastT);
  pWin.__rfToastT = pWin.setTimeout(() => { toast.style.display = "none"; }, 1350);
}
function copyPopText(txt) {
  try {
    const clip = (pWin.navigator && pWin.navigator.clipboard) || navigator.clipboard;
    if (clip && clip.writeText) { clip.writeText(txt).then(() => showPopToast("Copied " + txt)).catch(() => {}); return; }
  } catch (e) {}
  const ta = pDoc.createElement("textarea"); ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
  pDoc.body.appendChild(ta); ta.select();
  try { pDoc.execCommand("copy"); showPopToast("Copied " + txt); } catch (e) {}
  ta.remove();
}
function openInInspector(sym) {
  hideOwnPop(true);
  const _c = pDoc.getElementById("rf-global-ctx");
  if (_c) _c.style.display = "none";
  if (!sym) return;
  const target = String(sym).trim().toUpperCase();
  if (pWin.__rfInspTimer) { pWin.clearTimeout(pWin.__rfInspTimer); pWin.__rfInspTimer = null; }
  const findTab = () => {
    const cands = Array.from(pDoc.querySelectorAll('button[role="tab"], [data-baseweb="tab"], [data-testid="stTab"]'));
    return cands.find(b => (b.textContent || "").includes("Inspector")) || null;
  };
  const isTabActive = el => {
    if (!el) return false;
    if (el.getAttribute("aria-selected") === "true") return true;
    const par = el.closest('[role="tab"]');
    return !!(par && par.getAttribute("aria-selected") === "true");
  };
  const clickTab = () => {
    const tb = findTab();
    if (!tb) return false;
    if (!isTabActive(tb)) {
      const btn = tb.matches("button") ? tb : (tb.querySelector("button") || tb);
      try { btn.focus(); } catch (e) {}
      try { btn.dispatchEvent(new pWin.PointerEvent("pointerdown", { bubbles: true, cancelable: true, view: pWin })); } catch (e) {}
      btn.dispatchEvent(new pWin.MouseEvent("mousedown", { bubbles: true, cancelable: true, view: pWin }));
      btn.dispatchEvent(new pWin.MouseEvent("mouseup", { bubbles: true, cancelable: true, view: pWin }));
      btn.click();
    }
    return isTabActive(findTab());
  };
  const findBox = () => {
    const boxes = Array.from(pDoc.querySelectorAll('[data-testid="stSelectbox"]'));
    return boxes.find(el => (el.textContent || "").includes("Inspect Symbol")) || null;
  };
  const readSym = box => {
    if (!box) return "";
    const vn = box.querySelector('[data-baseweb="select"] [aria-selected="true"]') || box.querySelector('[data-baseweb="select"] div > div');
    if (vn && vn.textContent) return vn.textContent.trim().toUpperCase();
    const inp = box.querySelector("input");
    return inp && inp.value ? inp.value.trim().toUpperCase() : "";
  };
  let stage = "tab", tries = 0;
  const tick = () => {
    tries++;
    const active = clickTab();
    if (stage === "tab") {
      if (!active && tries < 22) { pWin.__rfInspTimer = pWin.setTimeout(tick, 80); return; }
      stage = "select"; tries = 0;
    }
    const box = findBox();
    if (!box) {
      if (tries < 30) pWin.__rfInspTimer = pWin.setTimeout(tick, 75);
      return;
    }
    if (readSym(box) === target) return;
    const inp = box.querySelector('input[role="combobox"]') || box.querySelector('input');
    const selRoot = box.querySelector('[data-baseweb="select"]') || box;
    try { selRoot.dispatchEvent(new pWin.MouseEvent("mousedown", { bubbles: true, cancelable: true, view: pWin })); } catch (e) {}
    try { selRoot.click(); } catch (e) {}
    if (inp) {
      try { inp.focus(); } catch (e) {}
      try { inp.dispatchEvent(new pWin.MouseEvent("mousedown", { bubbles: true, cancelable: true, view: pWin })); } catch (e) {}
      try { inp.click(); } catch (e) {}
      try {
        const setter = Object.getOwnPropertyDescriptor(pWin.HTMLInputElement.prototype, "value").set;
        setter.call(inp, target);
      } catch (e) { inp.value = target; }
      inp.dispatchEvent(new pWin.Event("input", { bubbles: true }));
      inp.dispatchEvent(new pWin.Event("change", { bubbles: true }));
    }
    let optTries = 0;
    const clickOpt = () => {
      optTries++;
      const opts = Array.from(pDoc.querySelectorAll('[role="option"], li[data-baseweb="menu-item"]'));
      const hit = opts.find(o => (o.textContent || "").trim().toUpperCase() === target)
        || opts.find(o => (o.textContent || "").trim().toUpperCase().startsWith(target));
      if (hit) {
        try { hit.scrollIntoView({ block: "nearest" }); } catch (e) {}
        try { hit.dispatchEvent(new pWin.MouseEvent("mousedown", { bubbles: true, cancelable: true, view: pWin })); } catch (e) {}
        hit.click();
        pWin.setTimeout(() => clickTab(), 220);
        return;
      }
      if (inp && optTries === 4) {
        inp.dispatchEvent(new pWin.KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
        inp.dispatchEvent(new pWin.KeyboardEvent("keyup", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
        pWin.setTimeout(() => clickTab(), 220);
        return;
      }
      if (optTries < 18) pWin.__rfInspTimer = pWin.setTimeout(clickOpt, 70);
    };
    pWin.__rfInspTimer = pWin.setTimeout(clickOpt, 95);
  };
  pWin.__rfInspTimer = pWin.setTimeout(tick, 25);
}
function showRfCtx(tvRaw, symRaw, ltpTxt, x, y, extraSelCount, onCopySel) {
  const ctxEl = pDoc.getElementById("rf-global-ctx");
  if (!ctxEl) return;
  const cleanTv = String(tvRaw || ("NSE:" + symRaw)).replace(/,+$/, "").trim();
  const baseSym = String(symRaw || cleanTv.replace(/^NSE:/i, "")).trim().toUpperCase();
  const tfRaw = typeof SCAN_TF !== "undefined" ? String(SCAN_TF) : "15";
  const tvUrl = "https://in.tradingview.com/chart/?symbol=" + encodeURIComponent(cleanTv) + "&interval=" + encodeURIComponent(tfRaw);
  hideOwnPop(true);
  let html =
    '<div class="ctx-hdr"><b>' + esc(baseSym) + '</b><span>' + esc(ltpTxt || "") + '</span></div>' +
    '<button type="button" data-act="insp">🧭 Open in Inspector</button>' +
    '<a href="' + tvUrl + '" target="_blank" rel="noopener noreferrer" data-act="tv">📈 Open in TradingView (' + esc(tfRaw) + ')</a>' +
    '<div class="ctx-sep"></div>' +
    '<button type="button" data-act="cp">📋 Copy ' + esc(cleanTv) + '</button>';
  if (extraSelCount && extraSelCount > 1) {
    html += '<button type="button" data-act="cpsel">📑 Copy Selected (' + extraSelCount + ' cells)</button>';
  }
  ctxEl.innerHTML = html;
  const bI = ctxEl.querySelector('[data-act="insp"]');
  if (bI) bI.onclick = () => openInInspector(baseSym);
  const bT = ctxEl.querySelector('[data-act="tv"]');
  if (bT) bT.onclick = () => pWin.setTimeout(() => { ctxEl.style.display = "none"; }, 30);
  const bC = ctxEl.querySelector('[data-act="cp"]');
  if (bC) bC.onclick = () => { copyPopText(cleanTv); ctxEl.style.display = "none"; };
  const bS = ctxEl.querySelector('[data-act="cpsel"]');
  if (bS && onCopySel) bS.onclick = () => { onCopySel(); ctxEl.style.display = "none"; };
  ctxEl.style.display = "block";
  const pt = toParentPt(x, y), vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
  const cw = ctxEl.offsetWidth || 218, ch = ctxEl.offsetHeight || 148;
  ctxEl.style.left = Math.max(8, Math.min(pt.x + 3, vw - cw - 8)) + "px";
  ctxEl.style.top = Math.max(8, Math.min(pt.y + 3, vh - ch - 8)) + "px";
}
function loadSavedPopSize() {
  if (pWin.__rfPopSize && pWin.__rfPopSize.w && pWin.__rfPopSize.h) return pWin.__rfPopSize;
  try {
    const raw = pWin.localStorage && pWin.localStorage.getItem("rfPopSize");
    if (raw) {
      const s = JSON.parse(raw);
      if (s && s.w >= 460 && s.h >= 340) { pWin.__rfPopSize = s; return s; }
    }
  } catch (e) {}
  return null;
}
function computePaneHeights(stageH, cc) {
  const showSm = !!cc.showSm, showRs = !!cc.showRs;
  if (showSm && showRs) {
    const h1 = Math.round(stageH * 0.54), h2 = Math.round(stageH * 0.22);
    return [h1, h2, Math.max(66, stageH - h1 - h2)];
  }
  if (showSm) {
    const h1 = Math.round(stageH * 0.72);
    return [h1, Math.max(66, stageH - h1), 0];
  }
  if (showRs) {
    const h1 = Math.round(stageH * 0.70);
    return [h1, 0, Math.max(66, stageH - h1)];
  }
  return [Math.max(180, stageH), 0, 0];
}
function applyPaneLayout(st, width, stageH, cc) {
  if (!st || !st.shell) return;
  const showSm = !!cc.showSm, showRs = !!cc.showRs;
  const bottomIdx = showRs ? 2 : (showSm ? 1 : 0);
  const hs = computePaneHeights(stageH, cc);
  const minW = (pWin.innerWidth || window.innerWidth) <= 560 ? 52 : 60;
  st.shell.style.width = width + "px";
  [st.p1, st.p2, st.p3].forEach((el, i) => {
    const vis = (i === 0) || (i === 1 && showSm) || (i === 2 && showRs);
    el.style.display = vis ? "block" : "none";
    el.style.height = hs[i] + "px";
    el.classList.toggle("last", i === bottomIdx);
    if (vis) {
      st.all[i].applyOptions({
        width: Math.max(190, width),
        height: Math.max(40, hs[i]),
        rightPriceScale: { minimumWidth: minW },
        timeScale: { visible: i === bottomIdx },
        layout: { attributionLogo: !!(i === bottomIdx && st.showLogo) },
      });
    }
  });
  st.bottomIdx = bottomIdx;
  pWin.requestAnimationFrame(st.drawOv);
}
function applyPopDimensions(w, h) {
  const cc = rfChartCfg();
  const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
  const fw = Math.max(Math.min(460, vw - 14), Math.min(vw - 12, Math.round(w)));
  const fh = Math.max(Math.min(340, vh - 14), Math.min(vh - 12, Math.round(h)));
  pop.style.width = fw + "px";
  pop.style.height = fh + "px";
  const mode = pop.dataset.mode || "single";
  const hdr = pop.querySelector("#rf-pop-hdr"), ftr = pop.querySelector("#rf-pop-ftr");
  const chromeH = (hdr ? hdr.offsetHeight : 32) + (ftr ? ftr.offsetHeight : 20) + 32;
  const stageH = Math.max(210, fh - chromeH);
  if (mode === "tri" && pWin.__rfTriLwc) {
    const cards = pWin.__rfTriLwc.cards || [];
    const perW = vw < 720 ? Math.max(230, fw - 38) : Math.max(190, Math.floor((fw - 42) / 3));
    const triH = Math.max(180, stageH - 36);
    cards.forEach(st => { if (st) applyPaneLayout(st, perW, triH, cc); });
    return { w: fw, h: fh };
  }
  const marEl = pop.querySelector("#rf-pop-mar");
  const marVisible = marEl && marEl.style.display !== "none" && marEl.innerHTML.trim() !== "";
  const marW = marVisible ? (marEl.offsetWidth + 10) : 0;
  const chartW = Math.max(240, fw - 26 - marW);
  const st = pWin.__rfPopLwc;
  if (st && st.shell && pop.contains(st.shell)) applyPaneLayout(st, chartW, stageH, cc);
  return { w: fw, h: fh };
}
function ensurePopResizers() {
  if (pop.querySelector(".rz") && pWin.__rfRzVer === 1) return;
  pop.querySelectorAll(".rz").forEach(el => el.remove());
  pWin.__rfRzVer = 1;
  const curMap = { n:"ns-resize", s:"ns-resize", e:"ew-resize", w:"ew-resize", nw:"nwse-resize", se:"nwse-resize", ne:"nesw-resize", sw:"nesw-resize" };
  ["n","s","e","w","nw","ne","sw","se"].forEach(d => {
    const h = pDoc.createElement("div"); h.className = "rz rz-" + d; pop.appendChild(h);
    h.addEventListener("pointerdown", e => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      e.preventDefault(); e.stopPropagation(); cancelHidePop();
      pWin.__rfResizing = true; pWin.__rfInteracting = true; pWin.__rfOverPop = true;
      const sx = e.clientX, sy = e.clientY, r = pop.getBoundingClientRect();
      const sL = r.left, sT = r.top, sW = r.width, sH = r.height;
      const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
      const minW = Math.min(460, vw - 14), minH = Math.min(340, vh - 14);
      const prevSel = pDoc.body.style.userSelect; pDoc.body.style.userSelect = "none";
      const oldSh = pDoc.getElementById("rf-rz-shield"); if (oldSh) oldSh.remove();
      const sh = pDoc.createElement("div"); sh.id = "rf-rz-shield"; sh.style.cursor = curMap[d] || "default";
      pDoc.body.appendChild(sh);
      const onMove = mv => {
        mv.preventDefault();
        const dx = mv.clientX - sx, dy = mv.clientY - sy;
        let nL = sL, nT = sT, nW = sW, nH = sH;
        if (d.includes("e")) nW = Math.max(minW, Math.min(vw - sL - 6, sW + dx));
        if (d.includes("w")) { nW = Math.max(minW, Math.min(sL + sW - 6, sW - dx)); nL = sL + (sW - nW); }
        if (d.includes("s")) nH = Math.max(minH, Math.min(vh - sT - 6, sH + dy));
        if (d.includes("n")) { nH = Math.max(minH, Math.min(sT + sH - 6, sH - dy)); nT = sT + (sH - nH); }
        pop.style.left = Math.max(6, Math.round(nL)) + "px";
        pop.style.top = Math.max(6, Math.round(nT)) + "px";
        const sz = applyPopDimensions(nW, nH);
        if ((pop.dataset.mode || "single") === "single") pWin.__rfPopSize = sz;
        pWin.__rfPopPos = { l: Math.max(6, Math.round(nL)), t: Math.max(6, Math.round(nT)) };
      };
      const onUp = () => {
        pWin.__rfResizing = false; pWin.__rfInteracting = false;
        pDoc.body.style.userSelect = prevSel; sh.remove();
        pWin.removeEventListener("pointermove", onMove, true);
        pWin.removeEventListener("pointerup", onUp, true);
        pWin.removeEventListener("pointercancel", onUp, true);
        pWin.removeEventListener("blur", onUp);
        try { if (pWin.__rfPopSize && pWin.localStorage) pWin.localStorage.setItem("rfPopSize", JSON.stringify(pWin.__rfPopSize)); } catch (err) {}
      };
      pWin.addEventListener("pointermove", onMove, true);
      pWin.addEventListener("pointerup", onUp, true);
      pWin.addEventListener("pointercancel", onUp, true);
      pWin.addEventListener("blur", onUp);
    });
  });
}
function ensurePopDraggable(hdr) {
  if (!hdr || hdr.dataset.dragBound === "1") return;
  hdr.dataset.dragBound = "1";
  hdr.addEventListener("pointerdown", e => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    if (e.target && e.target.closest && e.target.closest("button, a, input")) return;
    e.preventDefault(); e.stopPropagation(); cancelHidePop();
    pWin.__rfResizing = true; pWin.__rfInteracting = true; pWin.__rfOverPop = true;
    const sx = e.clientX, sy = e.clientY, r = pop.getBoundingClientRect();
    const sL = r.left, sT = r.top;
    const prevSel = pDoc.body.style.userSelect; pDoc.body.style.userSelect = "none";
    const oldSh = pDoc.getElementById("rf-rz-shield"); if (oldSh) oldSh.remove();
    const sh = pDoc.createElement("div"); sh.id = "rf-rz-shield"; sh.style.cursor = "grabbing";
    pDoc.body.appendChild(sh);
    const onMove = mv => {
      mv.preventDefault();
      const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
      const pw = pop.offsetWidth || r.width, ph = pop.offsetHeight || r.height;
      const nL = Math.max(6, Math.min(vw - pw - 6, Math.round(sL + (mv.clientX - sx))));
      const nT = Math.max(6, Math.min(vh - Math.min(ph, 80) - 6, Math.round(sT + (mv.clientY - sy))));
      pop.style.left = nL + "px"; pop.style.top = nT + "px";
      pWin.__rfPopPos = { l: nL, t: nT };
    };
    const onUp = () => {
      pWin.__rfResizing = false; pWin.__rfInteracting = false;
      pDoc.body.style.userSelect = prevSel; sh.remove();
      pWin.removeEventListener("pointermove", onMove, true);
      pWin.removeEventListener("pointerup", onUp, true);
      pWin.removeEventListener("pointercancel", onUp, true);
      pWin.removeEventListener("blur", onUp);
    };
    pWin.addEventListener("pointermove", onMove, true);
    pWin.addEventListener("pointerup", onUp, true);
    pWin.addEventListener("pointercancel", onUp, true);
    pWin.addEventListener("blur", onUp);
  });
}
function create3PaneLwcInstance(container, initW, h1, h2, h3, showLogo) {
  const LWC = pWin.LightweightCharts;
  if (!LWC) return null;
  const shell = pDoc.createElement("div");
  shell.className = "lwc-shell";
  shell.innerHTML =
    '<div class="lwc-pane" data-p="1" style="height:' + h1 + 'px;"><canvas class="ov-cv"></canvas><div class="lwc-leg" data-l="1"></div></div>' +
    '<div class="lwc-pane" data-p="2" style="height:' + h2 + 'px;"><div class="lwc-leg" data-l="2"></div></div>' +
    '<div class="lwc-pane last" data-p="3" style="height:' + h3 + 'px;"><div class="lwc-leg" data-l="3"></div></div>' +
    '<div class="lwc-vxh"></div><div class="lwc-tp"></div>';
  container.innerHTML = "";
  container.appendChild(shell);
  const p1 = shell.querySelector('[data-p="1"]'), p2 = shell.querySelector('[data-p="2"]'), p3 = shell.querySelector('[data-p="3"]');
  const cv = shell.querySelector(".ov-cv"), ctx2 = cv.getContext("2d");
  const leg1 = shell.querySelector('[data-l="1"]'), leg2 = shell.querySelector('[data-l="2"]'), leg3 = shell.querySelector('[data-l="3"]');
  const vxh = shell.querySelector(".lwc-vxh"), tp = shell.querySelector(".lwc-tp");
  const mkOpts = (el, showT) => ({
    width: Math.max(190, initW || el.clientWidth || 320), height: el.clientHeight || 80,
    layout: { background: { type: "solid", color: "#ffffff" }, textColor: "#475569", fontSize: 9.5, attributionLogo: !!(showT && showLogo) },
    grid: { vertLines: { color: "#f1f5f9" }, horzLines: { color: "#f1f5f9" } },
    crosshair: { mode: LWC.CrosshairMode.Normal, vertLine: { visible: false, labelVisible: false }, horzLine: { color: "#64748b", width: 1, style: 2, labelBackgroundColor: "#0f172a" } },
    rightPriceScale: { borderColor: "#dce3ec", minimumWidth: (pWin.innerWidth || window.innerWidth) <= 560 ? 52 : 60, scaleMargins: { top: 0.14, bottom: 0.10 }, entireTextOnly: false },
    timeScale: { borderColor: "#dce3ec", visible: showT, timeVisible: true, secondsVisible: false, rightOffset: 3, barSpacing: 6.5, minBarSpacing: 0.5, fixLeftEdge: false },
    handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true },
    handleScale: { axisPressedMouseMove: { time: true, price: true }, mouseWheel: true, pinch: true },
  });
  const c1 = LWC.createChart(p1, mkOpts(p1, false));
  const c2 = LWC.createChart(p2, mkOpts(p2, false));
  const c3 = LWC.createChart(p3, mkOpts(p3, true));
  const all = [c1, c2, c3];
  const candleS = c1.addCandlestickSeries({
    upColor: "#ffffff", downColor: "#1e293b", borderUpColor: "#1e293b", borderDownColor: "#1e293b",
    wickUpColor: "#334155", wickDownColor: "#1e293b",
    priceLineVisible: true, lastValueVisible: true, priceLineColor: "#0f172a", priceLineWidth: 1, priceLineStyle: 2,
  });
  const mkL = (ch, col, lv=false, fmt=null) => {
    const o = { color: col, lineWidth: 1, lineStyle: 0, priceLineVisible: false, lastValueVisible: lv, crosshairMarkerVisible: false };
    if (fmt) o.priceFormat = fmt;
    return ch.addLineSeries(o);
  };
  const shortS = ["#93c5fd","#60a5fa","#3b82f6","#2563eb","#1d4ed8","#1e40af"].map(c => mkL(c1, c));
  const longS  = ["#cbd5e1","#94a3b8","#64748b","#475569","#334155","#1e293b"].map(c => mkL(c1, c));
  const sSm = mkL(c2, "#8b5cf6", true), sMtr = mkL(c2, "#f59e0b", true);
  [[80, "#e11d48"], [50, "#94a3b8"], [20, "#059669"]].forEach(([p, col]) => sSm.createPriceLine({ price: p, color: col, lineWidth: 1, lineStyle: 2, axisLabelVisible: false }));
  c2.priceScale("right").applyOptions({ scaleMargins: { top: 0.16, bottom: 0.14 } });
  const rsFmt = { type: "price", precision: 3, minMove: 0.001 };
  const sRs = mkL(c3, "#10b981", true, rsFmt), sRs50 = mkL(c3, "#ef4444", true, rsFmt);
  c3.priceScale("right").applyOptions({ scaleMargins: { top: 0.20, bottom: 0.18 } });

  const state = { shell, p1, p2, p3, cv, ctx2, all, c1, c2, c3, candleS, shortS, longS, sSm, sMtr, sRs, sRs50, leg1, leg2, leg3, vxh, tp, bars: [], times: [], pins: [], tIdx: new Map(), isDaily: false, syncingR: false, syncingX: false, activePane: -1, showLogo: !!showLogo, bottomIdx: 2 };
  const fp = v => (v === null || v === undefined ? "—" : (Math.abs(v) >= 1000 ? Number(v).toLocaleString("en-IN", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) : Number(v).toFixed(2)));
  const DAYS = ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"], MOS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const fmtT = ep => { const d = new Date(ep * 1000); const dd = String(d.getUTCDate()).padStart(2, "0"), yy = String(d.getUTCFullYear()).slice(-2), hh = String(d.getUTCHours()).padStart(2, "0"), mm = String(d.getUTCMinutes()).padStart(2, "0"); return state.isDaily ? (DAYS[d.getUTCDay()] + " " + dd + " " + MOS[d.getUTCMonth()] + " '" + yy) : (DAYS[d.getUTCDay()] + " " + dd + " " + MOS[d.getUTCMonth()] + " '" + yy + "  " + hh + ":" + mm); };
  state.drawOv = () => {
    const plotW = p1.clientWidth - (c1.priceScale("right").width() || 56);
    drawMshMslPins(ctx2, cv, p1, c1, candleS, state.times, pWin.__rfShowStruct ? state.pins : [], plotW);
  };
  state.renderLeg = idx => {
    const r = state.bars[idx] || state.bars[state.bars.length - 1]; if (!r) return;
    const chg = (r[5] !== null && r[2] !== null) ? (r[5] - r[2]) : 0, pct = r[2] ? (chg / r[2] * 100) : 0, dc = chg >= 0 ? "#059669" : "#e11d48";
    leg1.innerHTML = 'O <b>'+fp(r[2])+'</b> H <b>'+fp(r[3])+'</b> L <b>'+fp(r[4])+'</b> C <b style="color:'+dc+'">'+fp(r[5])+'</b>';
    leg2.innerHTML = 'SM <b style="color:#8b5cf6">'+(r[11]??'—')+'</b>/<b style="color:#f59e0b">'+(r[12]??'—')+'</b>';
    leg3.innerHTML = 'RS50 <b style="color:#10b981">'+(r[13]??'—')+'</b>';
  };
  all.forEach((ch, ci) => {
    ch.timeScale().subscribeVisibleLogicalRangeChange(rng => {
      if (!rng || state.syncingR) return;
      state.syncingR = true;
      all.forEach((o, oi) => { if (oi !== ci) o.timeScale().setVisibleLogicalRange(rng); });
      state.syncingR = false;
      pWin.requestAnimationFrame(state.drawOv);
    });
  });
  p1.addEventListener("pointermove", () => pWin.requestAnimationFrame(state.drawOv));
  p1.addEventListener("touchmove", () => pWin.requestAnimationFrame(state.drawOv), { passive: true });
  p1.addEventListener("wheel", () => pWin.requestAnimationFrame(state.drawOv), { passive: true });
  [p1, p2, p3].forEach((el, i) => el.addEventListener("pointerenter", () => { state.activePane = i; }));
  shell.addEventListener("pointerleave", () => { vxh.style.display = "none"; tp.style.display = "none"; all.forEach(o => o.clearCrosshairPosition()); state.renderLeg(state.bars.length - 1); });
  all.forEach((ch, ci) => {
    ch.subscribeCrosshairMove(param => {
      if (state.syncingX || (state.activePane !== -1 && state.activePane !== ci)) return;
      state.syncingX = true;
      all.forEach((o, oi) => { if (oi !== ci) o.clearCrosshairPosition(); });
      const plotW = p1.clientWidth - (c1.priceScale("right").width() || 56);
      if (!param || !param.time || !param.point || param.point.x < 0 || param.point.x > plotW) {
        vxh.style.display = "none"; tp.style.display = "none"; state.renderLeg(state.bars.length - 1);
      } else {
        const idx = state.tIdx.get(param.time); if (idx !== undefined) state.renderLeg(idx);
        const xc = ch.timeScale().timeToCoordinate(param.time);
        if (xc !== null && xc >= 0 && xc <= plotW) {
          vxh.style.left = xc.toFixed(1) + "px"; vxh.style.display = "block";
          tp.style.left = Math.max(46, Math.min(plotW - 46, xc)).toFixed(1) + "px"; tp.textContent = fmtT(param.time); tp.style.display = "block";
        } else { vxh.style.display = "none"; tp.style.display = "none"; }
      }
      state.syncingX = false;
    });
  });
  const bindPopPSWheel = (chart, el, seriesList, defaultMargins, onRedraw) => {
    let pr = null;
    const applyPr = next => {
      pr = next;
      const fn = pr ? (() => ({ priceRange: pr })) : ((base) => base());
      seriesList.forEach(s => { if (s) s.applyOptions({ autoscaleInfoProvider: fn }); });
      chart.priceScale("right").applyOptions({ autoScale: true, scaleMargins: pr ? { top: 0, bottom: 0 } : defaultMargins });
      if (onRedraw) pWin.requestAnimationFrame(onRedraw);
    };
    el.addEventListener("wheel", e => {
      const r = el.getBoundingClientRect(), axisW = chart.priceScale("right").width() || 56;
      if ((e.clientX - r.left) < (r.width - axisW)) return;
      e.preventDefault(); e.stopPropagation(); cancelHidePop();
      const refS = seriesList.find(Boolean); if (!refS) return;
      const h = el.clientHeight || 80;
      const pT = refS.coordinateToPrice(0), pB = refS.coordinateToPrice(h);
      if (pT === null || pB === null || !isFinite(pT) || !isFinite(pB)) return;
      const cMn = Math.min(pT, pB), cMx = Math.max(pT, pB), span = cMx - cMn; if (!(span > 0)) return;
      const yRel = Math.max(0, Math.min(1, (e.clientY - r.top) / h));
      const anchor = cMx - yRel * span, fac = e.deltaY > 0 ? 1.14 : 0.87;
      const nMn = anchor - (anchor - cMn) * fac, nMx = anchor + (cMx - anchor) * fac;
      if (isFinite(nMn) && isFinite(nMx) && (nMx - nMn) > 1e-6) applyPr({ minValue: nMn, maxValue: nMx });
    }, { capture: true, passive: false });
    el.addEventListener("pointerdown", e => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      if (e.target && e.target.closest && e.target.closest("button")) return;
      if (pr !== null) {
        chart.priceScale("right").applyOptions({ autoScale: false });
        seriesList.forEach(s => { if (s) s.applyOptions({ autoscaleInfoProvider: (base) => base() }); });
        pr = null;
      } else {
        const r = el.getBoundingClientRect(), axisW = chart.priceScale("right").width() || 56;
        if ((e.clientX - r.left) < (r.width - axisW)) {
          chart.priceScale("right").applyOptions({ autoScale: false });
        }
      }
    }, { capture: true });
    el.addEventListener("dblclick", e => {
      const r = el.getBoundingClientRect(), axisW = chart.priceScale("right").width() || 56;
      if ((e.clientX - r.left) >= (r.width - axisW)) applyPr(null);
    }, { capture: true });
    return () => { if (pr !== null) applyPr(null); else chart.priceScale("right").applyOptions({ autoScale: true, scaleMargins: defaultMargins }); };
  };
  state.resetPS = [
    bindPopPSWheel(c1, p1, [candleS, ...shortS, ...longS], { top: 0.14, bottom: 0.10 }, state.drawOv),
    bindPopPSWheel(c2, p2, [sSm, sMtr], { top: 0.16, bottom: 0.14 }, null),
    bindPopPSWheel(c3, p3, [sRs, sRs50], { top: 0.20, bottom: 0.18 }, null),
  ];
  state.getFitStart = () => {
    const fd = Math.max(2, Number(rfChartCfg().fitDays) || 6);
    if (state.isDaily || !state.times.length) return Math.max(0, state.times.length - Math.min(180, Math.max(40, fd * 18)));
    const seen = new Set();
    for (let i = state.times.length - 1; i >= 0; i--) {
      const d = new Date(state.times[i] * 1000);
      const dk = d.getUTCFullYear() + "-" + d.getUTCMonth() + "-" + d.getUTCDate();
      if (!seen.has(dk)) { if (seen.size === fd) return i + 1; seen.add(dk); }
    }
    return 0;
  };
  state.fit = () => {
    const cc = rfChartCfg();
    const minW = (pWin.innerWidth || window.innerWidth) <= 560 ? 52 : 60;
    all.forEach((ch, i) => {
      const el = [p1, p2, p3][i];
      if (el.style.display === "none") return;
      ch.applyOptions({ width: Math.max(190, el.clientWidth), height: Math.max(40, el.clientHeight), rightPriceScale: { minimumWidth: minW } });
    });
    state.syncingR = true;
    const rng = { from: state.getFitStart() - 0.5, to: state.bars.length + 2.5 };
    state.resetPS.forEach(fn => fn());
    all.forEach((ch, i) => {
      if ((i === 1 && !cc.showSm) || (i === 2 && !cc.showRs)) return;
      ch.timeScale().setVisibleLogicalRange(rng);
    });
    state.syncingR = false;
    pWin.requestAnimationFrame(state.drawOv);
  };
  state.freePan = true;
  return state;
}
function ensurePopLwc(stageEl) {
  if (pWin.__rfPopLwc && pWin.__rfPopLwc.freePan && pWin.__rfPopLwc.shell && stageEl.contains(pWin.__rfPopLwc.shell)) return pWin.__rfPopLwc;
  if (pWin.__rfPopLwc && pWin.__rfPopLwc.freePan && pWin.__rfPopLwc.shell) { stageEl.innerHTML = ""; stageEl.appendChild(pWin.__rfPopLwc.shell); return pWin.__rfPopLwc; }
  const st = create3PaneLwcInstance(stageEl, stageEl.clientWidth || 540, 224, 78, 86, true);
  if (st) pWin.__rfPopLwc = st;
  return st;
}
function updatePopLwc(state, ch) {
  if (!state) return;
  const cc = rfChartCfg();
  const b = (ch && ch.bars) ? ch.bars : [];
  const rawT = (ch && ch.times) ? ch.times : [];
  const times = []; let prev = 0;
  for (let i = 0; i < b.length; i++) {
    let tm = (rawT[i] !== undefined && rawT[i] !== null) ? Number(rawT[i]) : (1735600000 + i * 900);
    if (i > 0 && tm <= prev) tm = prev + 1; prev = tm; times.push(tm);
  }
  state.bars = b; state.times = times; state.pins = (ch && ch.pins) ? ch.pins : [];
  state.tIdx = new Map(); times.forEach((tm, i) => state.tIdx.set(tm, i));
  const tfStr = String((ch && ch.tf) || "").trim();
  state.isDaily = tfStr.toUpperCase() === "D";
  const isGe15m = !!cc.daySep && !state.isDaily && /^\d+$/.test(tfStr) && Number(tfStr) >= 15;
  const vGrid = { color: isGe15m ? "#f4f6fa" : "#f1f5f9", style: isGe15m ? 2 : 0 };
  state.all.forEach(c => c.applyOptions({ grid: { vertLines: vGrid } }));
  state.candleS.applyOptions({ priceLineVisible: !!cc.priceLine });
  const refTCh = state.all[state.bottomIdx || 0] || state.c3;
  state.all.forEach((c, i) => {
    const isBot = i === (state.bottomIdx || 0);
    c.timeScale().applyOptions({
      visible: isBot,
      timeVisible: !state.isDaily,
      tickMarkFormatter: (time, tickMarkType) => {
        const d = new Date(time * 1000);
        if (tickMarkType === 2) return String(d.getUTCDate());
        if (tickMarkType === 1) return ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][d.getUTCMonth()];
        if (tickMarkType === 0) return String(d.getUTCFullYear());
        try {
          const rng = refTCh.timeScale().getVisibleLogicalRange();
          if (!state.isDaily && rng && (rng.to - rng.from) <= 45) {
            return String(d.getUTCHours()).padStart(2, "0") + ":" + String(d.getUTCMinutes()).padStart(2, "0");
          }
        } catch (e) {}
        return "";
      },
    });
  });
  const cD = [], sArr = [[],[],[],[],[],[]], lArr = [[],[],[],[],[],[]];
  const smD = [], mtrD = [], rsD = [], rs50D = [];
  for (let i = 0; i < b.length; i++) {
    const r = b[i], tm = times[i];
    if (r[2] !== null && r[5] !== null) cD.push({ time: tm, open: r[2], high: r[3], low: r[4], close: r[5] });
    for (let k = 0; k < 6; k++) {
      if (cc.shortRib && r[6] && r[6][k] !== null) sArr[k].push({ time: tm, value: r[6][k] });
      if (cc.longRib && r[7] && r[7][k] !== null) lArr[k].push({ time: tm, value: r[7][k] });
    }
    if (r[11] !== null) smD.push({ time: tm, value: r[11] });
    if (r[12] !== null) mtrD.push({ time: tm, value: r[12] });
    if (r[13] !== null) rsD.push({ time: tm, value: r[13] });
    if (r[14] !== null) rs50D.push({ time: tm, value: r[14] });
  }
  state.candleS.setData(cD);
  for (let k = 0; k < 6; k++) { state.shortS[k].setData(sArr[k]); state.longS[k].setData(lArr[k]); }
  state.sSm.setData(smD); state.sMtr.setData(mtrD);
  state.sRs.setData(rsD); state.sRs50.setData(rs50D);
  state.vxh.style.display = "none"; state.tp.style.display = "none";
  state.renderLeg(b.length - 1);
  pWin.setTimeout(state.fit, 25);
}
function positionPopAt(x, y, forceCenter) {
  const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
  const pw = pop.offsetWidth || Math.min(820, vw - 20), ph = pop.offsetHeight || 470;
  if (forceCenter) {
    pop.style.left = Math.max(8, Math.round((vw - pw) / 2)) + "px";
    pop.style.top = Math.max(8, Math.round((vh - ph) / 2)) + "px";
    return;
  }
  if (pWin.__rfPopPos) {
    pop.style.left = Math.max(6, Math.min(vw - pw - 6, pWin.__rfPopPos.l)) + "px";
    pop.style.top = Math.max(6, Math.min(vh - Math.min(ph, 80) - 6, pWin.__rfPopPos.t)) + "px";
    return;
  }
  const pt = toParentPt(x, y);
  let l = pt.x + 14; if (l + pw > vw - 10) l = Math.max(8, pt.x - pw - 14);
  let top = pt.y - ph * 0.42; if (top + ph > vh - 10) top = vh - ph - 10; if (top < 8) top = 8;
  pop.style.left = l + "px"; pop.style.top = top + "px";
}
function showLwcPop(info, ch, tvSym, x, y, pinned) {
  if (!info) return;
  cancelHidePop();
  pWin.__rfPopPinned = !!pinned;
  pop.dataset.owner = OWNER_ID;
  pop.dataset.mode = "single";
  const baseSym = String(info.sym || info.name || "").split(" ")[0].trim().toUpperCase();
  const cleanTv = String(tvSym || info.tv || ("NSE:" + baseSym)).replace(/,+$/, "").trim();
  const tfRaw = (ch && ch.tf) ? String(ch.tf).trim() : (typeof SCAN_TF !== "undefined" ? String(SCAN_TF) : "15");
  const tvUrl = "https://in.tradingview.com/chart/?symbol=" + encodeURIComponent(cleanTv) + "&interval=" + encodeURIComponent(tfRaw);
  const tfBadge = tfRaw.toUpperCase() === "D" ? "1D" : (/^\d+$/.test(tfRaw) ? tfRaw + "m" : tfRaw);
  const marHtml = (info.marShort && info.marShort.length) ? (renderMar(info.marShort, "MAR-Short") + renderMar(info.marLong, "MAR-Long")) : "";
  const showMarNow = !!pWin.__rfShowMar && !!marHtml && (pWin.innerWidth || 1280) >= 720;

  if (!pop.querySelector("#rf-pop-stage") || pop.dataset.built !== "single") {
    pop.dataset.built = "single";
    pop.innerHTML =
      '<div class="pop-hdr" id="rf-pop-hdr"></div>' +
      '<div class="pop-body" id="rf-pop-body"><div class="lwc-stage" id="rf-pop-stage"></div><div class="pop-tbls" id="rf-pop-mar"></div></div>' +
      '<div class="pop-foot" id="rf-pop-ftr"></div>';
  }
  ensurePopResizers();
  const hdr = pop.querySelector("#rf-pop-hdr");
  const stage = pop.querySelector("#rf-pop-stage");
  const marEl = pop.querySelector("#rf-pop-mar");
  const ftr = pop.querySelector("#rf-pop-ftr");
  ensurePopDraggable(hdr);

  hdr.innerHTML =
    '<div><span class="pop-title">' + esc(info.title || info.name) + '</span> ' +
    '<span style="background:#eff6ff;color:#1d4ed8;border:1px solid #dbeafe;padding:1px 6px;border-radius:4px;font-size:9.8px;font-weight:800;">' + esc(tfBadge) + '</span> ' +
    '<span class="pop-sub">' + esc(info.grade) + ' · ' + (info.score ?? "") + ' · ' + esc(info.setup) + ' · ' + esc(info.ribbon) + ' · ' +
    esc(info.ltp) + ' <span style="color:' + (info.pctColor || "#64748b") + ';font-weight:800;">' + esc(info.pct) + '</span></span></div>' +
    '<span class="pop-hdr-r">' +
    '<button type="button" class="pbtn ' + (pWin.__rfShowStruct ? 'on' : '') + '" data-act="msh" title="Toggle MSH/MSL pivot badges">MSH</button>' +
    (marHtml ? '<button type="button" class="pbtn ' + (showMarNow ? 'on' : '') + '" data-act="mar" title="Toggle MAR-Short/Long tables">MAR</button>' : '') +
    '<button type="button" class="pbtn" data-act="fit" title="Fit latest 6 trading dates">↺ Fit</button>' +
    '<button type="button" class="pbtn" data-act="insp" title="Open in Inspector">🧭</button>' +
    '<button type="button" class="pbtn" data-act="tv" title="Open in TradingView">TV ↗</button>' +
    '<button type="button" class="pbtn" data-act="cp" title="Copy ticker">Copy</button>' +
    '<button type="button" class="xbtn" data-act="close" title="Close">✕</button></span>';
  marEl.innerHTML = marHtml;
  marEl.style.display = showMarNow ? "flex" : "none";
  ftr.innerHTML = pinned
    ? '<div class="acts">' +
      '<button type="button" class="abtn p" data-act="insp">🧭 Inspector</button>' +
      '<button type="button" class="abtn" data-act="tv">📈 TradingView</button>' +
      '<button type="button" class="abtn" data-act="cp">📋 Copy</button></div>'
    : '<span>' + (info.reasons ? ('⚡ ' + esc(info.reasons)) : 'Move onto chart to pan/zoom · Drag header to move · Drag edges to resize') + '</span>' +
      '<span style="color:#94a3b8;font-weight:600;">Dbl-click: Inspector</span>';

  pop.style.display = "block";
  const lwcState = ensurePopLwc(stage);
  const savedSz = loadSavedPopSize();
  const cfgW = Math.max(480, Number(rfChartCfg().popupWidth) || 750);
  const defW = Math.min((pWin.innerWidth || 1280) - 24, showMarNow ? cfgW : Math.max(460, cfgW - 140));
  const defH = Math.min((pWin.innerHeight || 800) - 24, pinned ? 495 : 468);
  if (savedSz && !pinned) applyPopDimensions(savedSz.w, savedSz.h);
  else applyPopDimensions(defW, defH);

  if (lwcState && ch && ch.bars && ch.bars.length >= 4) {
    updatePopLwc(lwcState, ch);
  } else if (typeof renderSvg === "function") {
    stage.innerHTML = renderSvg(ch, 470, 282);
  }
  positionPopAt(x, y, !!pinned);

  const bMsh = hdr.querySelector('[data-act="msh"]');
  if (bMsh) bMsh.onclick = ev => { ev.stopPropagation(); pWin.__rfShowStruct = !pWin.__rfShowStruct; bMsh.classList.toggle("on", pWin.__rfShowStruct); if (lwcState) pWin.requestAnimationFrame(lwcState.drawOv); };
  const bFit = hdr.querySelector('[data-act="fit"]');
  if (bFit) bFit.onclick = ev => { ev.stopPropagation(); if (lwcState) lwcState.fit(); };
  const bMar = hdr.querySelector('[data-act="mar"]');
  if (bMar) bMar.onclick = ev => {
    ev.stopPropagation(); pWin.__rfShowMar = !pWin.__rfShowMar;
    marEl.style.display = pWin.__rfShowMar ? "flex" : "none";
    bMar.classList.toggle("on", pWin.__rfShowMar);
    const r = pop.getBoundingClientRect(); applyPopDimensions(r.width, r.height);
    if (lwcState) pWin.setTimeout(lwcState.fit, 20);
  };
  pop.querySelectorAll('[data-act="insp"]').forEach(b => b.onclick = ev => { ev.stopPropagation(); openInInspector(baseSym); });
  pop.querySelectorAll('[data-act="tv"]').forEach(b => b.onclick = ev => { ev.stopPropagation(); pWin.open(tvUrl, "_blank", "noopener"); });
  pop.querySelectorAll('[data-act="cp"]').forEach(b => b.onclick = ev => { ev.stopPropagation(); copyPopText(cleanTv); });
  const bX = hdr.querySelector('[data-act="close"]');
  if (bX) bX.onclick = ev => { ev.stopPropagation(); hideOwnPop(true); };
}

function showTriLwcPop(sym, d, chMap, x, y, pinned) {
  if (!d) return;
  cancelHidePop();
  pWin.__rfPopPinned = !!pinned;
  pop.dataset.owner = OWNER_ID;
  pop.dataset.mode = "tri";
  const vw = pWin.innerWidth || window.innerWidth, vh = pWin.innerHeight || window.innerHeight;
  const fw = Math.min(vw - 18, 1140);
  const fh = Math.min(vh - 20, vw < 720 ? vh - 20 : 475);
  const perW = vw < 720 ? Math.max(240, fw - 38) : Math.max(220, Math.floor((fw - 54) / 3));
  const h1 = vw < 720 ? 150 : 210, h2 = 64, h3 = 72;

  if (pop.dataset.built !== "tri" || !pWin.__rfTriLwc) {
    pop.dataset.built = "tri";
    pop.innerHTML =
      '<div class="pop-hdr" id="rf-pop-hdr"></div>' +
      '<div class="tri-grid" id="rf-tri-grid">' +
      '<div class="tri-col" style="border-top:3px solid #10b981;"><div class="leg-hdr" id="rf-tri-h0"></div><div id="rf-tri-c0"></div></div>' +
      '<div class="tri-col" style="border-top:3px solid #2563eb;"><div class="leg-hdr" id="rf-tri-h1"></div><div id="rf-tri-c1"></div></div>' +
      '<div class="tri-col" style="border-top:3px solid #ef4444;"><div class="leg-hdr" id="rf-tri-h2"></div><div id="rf-tri-c2"></div></div>' +
      '</div><div class="pop-foot" id="rf-pop-ftr"></div>';
    pWin.__rfTriLwc = {
      cards: [
        create3PaneLwcInstance(pop.querySelector("#rf-tri-c0"), perW, h1, h2, h3, false),
        create3PaneLwcInstance(pop.querySelector("#rf-tri-c1"), perW, h1, h2, h3, false),
        create3PaneLwcInstance(pop.querySelector("#rf-tri-c2"), perW, h1, h2, h3, true),
      ],
    };
  }
  ensurePopResizers();
  const hdr = pop.querySelector("#rf-pop-hdr"), ftr = pop.querySelector("#rf-pop-ftr");
  ensurePopDraggable(hdr);
  const tvSym = (d.sp && d.sp.tv) || ("NSE:" + sym);
  const tfRaw = (chMap && chMap.sp && chMap.sp.tf) || (typeof SCAN_TF !== "undefined" ? String(SCAN_TF) : "15");
  const tvUrl = "https://in.tradingview.com/chart/?symbol=" + encodeURIComponent(tvSym) + "&interval=" + encodeURIComponent(tfRaw);
  hdr.innerHTML =
    '<div><span class="pop-title">' + esc(sym) + '</span> <span class="pop-sub">3-Chart Live View · ATM CE · SPOT · ATM PE</span></div>' +
    '<span class="pop-hdr-r">' +
    '<button type="button" class="pbtn ' + (pWin.__rfShowStruct ? 'on' : '') + '" data-act="msh">MSH</button>' +
    '<button type="button" class="pbtn" data-act="fit">↺ Fit</button>' +
    '<button type="button" class="pbtn" data-act="insp" title="Open Spot in Inspector">🧭</button>' +
    '<button type="button" class="pbtn" data-act="tv">TV ↗</button>' +
    '<button type="button" class="xbtn" data-act="close">✕</button></span>';
  ftr.innerHTML = '<span>Same interactive settings: thin 1px ribbons · MSH/MSL · 6-day fit · wheel right price scale to zoom · drag header/edges</span><span>Dbl-click: Inspector</span>';
  const legs = [d.ce, d.sp, d.pe], chs = [chMap && chMap.ce, chMap && chMap.sp, chMap && chMap.pe];
  legs.forEach((info, i) => {
    const hEl = pop.querySelector("#rf-tri-h" + i);
    if (hEl && info) {
      hEl.innerHTML = '<span class="leg-title">' + esc(info.title) + '</span>' +
        '<span class="leg-sub">' + esc(info.grade) + '·' + (info.score ?? "") + ' ' + esc(info.ltp) +
        ' <b style="color:' + (info.pctColor || "#64748b") + ';">' + esc(info.pct) + '</b></span>';
    }
  });
  pop.style.display = "block";
  applyPopDimensions(fw, fh);
  pWin.__rfTriLwc.cards.forEach((st, i) => { if (st) updatePopLwc(st, chs[i]); });
  positionPopAt(x, y, true);

  const bMsh = hdr.querySelector('[data-act="msh"]');
  if (bMsh) bMsh.onclick = ev => {
    ev.stopPropagation(); pWin.__rfShowStruct = !pWin.__rfShowStruct; bMsh.classList.toggle("on", pWin.__rfShowStruct);
    pWin.__rfTriLwc.cards.forEach(st => { if (st) pWin.requestAnimationFrame(st.drawOv); });
  };
  const bFit = hdr.querySelector('[data-act="fit"]');
  if (bFit) bFit.onclick = ev => { ev.stopPropagation(); pWin.__rfTriLwc.cards.forEach(st => { if (st) st.fit(); }); };
  const bInsp = hdr.querySelector('[data-act="insp"]');
  if (bInsp) bInsp.onclick = ev => { ev.stopPropagation(); openInInspector(sym); };
  const bTv = hdr.querySelector('[data-act="tv"]');
  if (bTv) bTv.onclick = ev => { ev.stopPropagation(); pWin.open(tvUrl, "_blank", "noopener"); };
  const bX = hdr.querySelector('[data-act="close"]');
  if (bX) bX.onclick = ev => { ev.stopPropagation(); hideOwnPop(true); };
}
"""


def build_ribbon_radar_html(
    df: pd.DataFrame,
    t: Dict[str, str],
    scan_tf: str,
    svg_inner: str,
    pop_data: Dict[str, Any],
    chart_data: Dict[str, Any],
    chart_cfg: Optional[Dict[str, Any]] = None,
) -> str:
    """Interactive scroll-zoom, +/- button & click-drag pan Ribbon Radar with LWC hover & dblclick->Inspector!"""
    portal_css = get_portal_css(t)
    pop_js = HOVER_PORTAL_JS
    cc_js = build_chart_cfg_js(chart_cfg)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}}
body{{margin:0;padding:0;background:transparent;color:{t['text']};}}
.rcard{{background:{t['surface']};border:1px solid {t['border']};border-radius:12px;padding:9px 12px 10px;box-shadow:0 1px 4px rgba(15,23,42,0.05);}}
.rtop{{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:6px;font-size:11.6px;font-weight:700;}}
.rctrls{{display:flex;align-items:center;gap:5px;flex-wrap:wrap;}}
.rz-badge{{background:#eff6ff;color:#1d4ed8;border:1px solid #dbeafe;border-radius:999px;padding:1.5px 8px;font-size:10.5px;font-weight:800;font-variant-numeric:tabular-nums;}}
.rbtn{{border:1px solid #cbd5e1;background:#ffffff;color:#334155;border-radius:6px;padding:2px 8px;font-size:10.5px;font-weight:800;cursor:pointer;}}
.rbtn:hover{{background:#eff6ff;color:#1d4ed8;border-color:#93c5fd;}}
.radar-wrap{{overflow:hidden;border-radius:8px;}}
.radar-wrap svg{{cursor:grab;user-select:none;display:block;}}
.radar-wrap svg.panning{{cursor:grabbing;}}
.rnode{{cursor:pointer;}}
@media (max-width:640px){{.rhint{{display:none;}}}}
</style></head><body>
<div class="rcard">
  <div class="rtop">
    <span>Bubble Size = Score · <span style="color:#10b981;">● Bull</span> <span style="color:#8b5cf6;">● Squeeze</span> <span style="color:#ef4444;">● Bear</span></span>
    <span class="rctrls">
      <span class="rhint" style="color:{t['muted']};font-weight:600;font-size:10.4px;">Hover: Chart · Dbl-click: Inspector · Drag to pan</span>
      <button type="button" class="rbtn" id="rz-out" title="Zoom out">−</button>
      <span class="rz-badge" id="rz-lbl">1.0×</span>
      <button type="button" class="rbtn" id="rz-in" title="Zoom in">+</button>
      <button type="button" class="rbtn" id="rz-reset">↺ Reset</button>
    </span>
  </div>
  <div class="radar-wrap">{svg_inner}</div>
</div>
<script>
const OWNER_ID = "radar";
const SCAN_TF = {json.dumps(str(scan_tf))};
{cc_js}
const DATA = {json.dumps(pop_data, separators=(",", ":"))};
const CHARTS = {json.dumps(chart_data, separators=(",", ":"))};
const pWin = (() => {{ try {{ if (window.parent && window.parent !== window && window.parent.document && window.parent.document.body) return window.parent; }} catch (e) {{}} return window; }})();
const pDoc = pWin.document;
let pStyle = pDoc.getElementById("rf-global-portal-css");
if (!pStyle) {{ pStyle = pDoc.createElement("style"); pStyle.id = "rf-global-portal-css"; pDoc.head.appendChild(pStyle); }}
pStyle.textContent = {json.dumps(portal_css)};
let pop = pDoc.getElementById("rf-global-pop");
if (!pop) {{ pop = pDoc.createElement("div"); pop.id = "rf-global-pop"; pDoc.body.appendChild(pop); }}
let ctx = pDoc.getElementById("rf-global-ctx");
if (!ctx) {{ ctx = pDoc.createElement("div"); ctx.id = "rf-global-ctx"; pDoc.body.appendChild(ctx); }}
function toParentPt(x, y) {{
  if (pWin === window) return {{ x, y }};
  try {{ const fe = window.frameElement; if (fe) {{ const r = fe.getBoundingClientRect(); return {{ x: r.left + x, y: r.top + y }}; }} }} catch (e) {{}}
  return {{ x, y }};
}}
function esc(s) {{ return String(s ?? "").replace(/[&<>"']/g, m => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m])); }}
function renderMar(rows, title) {{
  if (!rows || !rows.length) return "";
  const maRows = rows.filter(r => !r.is_ltp);
  const maxAbs = Math.max(0.25, ...maRows.map(r => Math.abs(Number(r.pct) || 0)));
  const bullBrks = maRows.filter(r => r.broken).length, bearBrks = maRows.filter(r => r.bear_broken).length;
  const isBearDom = bearBrks < bullBrks, isClean = bullBrks === 0 || bearBrks === 0;
  const ordTxt = bullBrks === 0 ? "BULL ▲" : (bearBrks === 0 ? "BEAR ▼" : "MIX");
  const ordBg = bullBrks === 0 ? "rgba(16,185,129,0.10)" : (bearBrks === 0 ? "rgba(239,68,68,0.10)" : "rgba(245,158,11,0.11)");
  const ordCol = bullBrks === 0 ? "#059669" : (bearBrks === 0 ? "#dc2626" : "#b45309");
  const ltpRank = rows.findIndex(r => r.is_ltp) + 1;
  let h = '<table class="mar ' + (title.indexOf("Long") >= 0 ? "mar-long" : "mar-short") + '"><thead><tr><th colspan="3">' + esc(title) + '<span class="mar-tag" style="background:' + ordBg + ';color:' + ordCol + ';">' + ordTxt + '</span></th></tr></thead><tbody>';
  for (const r of rows) {{
    if (r.is_ltp) {{ h += '<tr class="is-ltp"><td class="mar-lbl">LTP</td><td style="text-align:center;font-size:8.6px;color:#1d4ed8;">#' + ltpRank + '/' + rows.length + '</td><td class="mar-val">' + Number(r.val).toFixed(1) + '</td></tr>'; continue; }}
    const p = Number(r.pct) || 0, isBrk = !isClean && (isBearDom ? r.bear_broken : r.broken);
    const cls = isBrk ? "is-brk" : (r.period === 5 ? (p >= 0 ? "is-m5" : "is-m5-dn") : "");
    const barW = Math.min(100, Math.round(Math.abs(p) / maxAbs * 100));
    const barCol = p >= 0 ? "#10b981" : "#ef4444", pctCol = p >= 0 ? "#059669" : "#dc2626";
    const dot = r.period === 5 ? ' <span style="color:' + barCol + ';font-size:8px;">●</span>' : (isBrk ? ' <span style="color:#d97706;font-size:8px;">!</span>' : '');
    h += '<tr class="' + cls + '"><td class="mar-lbl">' + esc(r.label) + dot + '</td><td><span class="mar-bar-wrap"><span class="mar-bar" style="display:block;width:' + barW + '%;background:' + barCol + ';"></span></span></td><td class="mar-val" style="color:' + pctCol + ';">' + (p >= 0 ? "+" : "") + p.toFixed(2) + '%</td></tr>';
  }}
  return h + '</tbody></table>';
}}
{pop_js}
document.querySelectorAll(".rnode").forEach(g => {{
  const sym = g.getAttribute("data-sym");
  let lastTap = 0;
  g.addEventListener("mouseenter", e => {{
    if (!DATA[sym] || pWin.__rfResizing || pWin.__rfInteracting) return;
    pWin.__rfOverTrigger = true; cancelHidePop();
    showLwcPop(DATA[sym], CHARTS[sym], DATA[sym].tv, e.clientX, e.clientY, false);
  }});
  g.addEventListener("mouseleave", () => {{ pWin.__rfOverTrigger = false; scheduleHidePop(420); }});
  g.addEventListener("dblclick", e => {{ e.preventDefault(); e.stopPropagation(); openInInspector(sym); }});
  g.addEventListener("contextmenu", e => {{
    e.preventDefault(); e.stopPropagation();
    const d = DATA[sym] || {{}};
    showRfCtx(d.tv || ("NSE:" + sym), sym, d.ltp || "", e.clientX, e.clientY, 0, null);
  }});
  g.addEventListener("touchend", e => {{
    e.preventDefault();
    const now = Date.now();
    if (now - lastTap < 380) {{ lastTap = 0; openInInspector(sym); return; }}
    lastTap = now;
    const t0 = (e.changedTouches && e.changedTouches[0]) || {{ clientX: 200, clientY: 200 }};
    if (DATA[sym]) showLwcPop(DATA[sym], CHARTS[sym], DATA[sym].tv, t0.clientX, t0.clientY, true);
  }});
}});
(function() {{
  const svg = document.querySelector(".radar-wrap svg");
  const badge = document.getElementById("rz-lbl"), rst = document.getElementById("rz-reset");
  if (!svg) return;
  const W0 = 980, H0 = 245;
  let vx = 0, vy = 0, vw = W0, vh = H0;
  const nodes = Array.from(svg.querySelectorAll(".rnode")).map(g => ({{
    c: g.querySelector("circle"),
    r0: parseFloat((g.querySelector("circle") && g.querySelector("circle").getAttribute("r")) || "6"),
  }}));
  const labels = Array.from(svg.querySelectorAll(".rlabel")).map(tx => ({{
    tx, fs0: parseFloat(tx.getAttribute("font-size") || "8.6"),
  }}));
  const applyVB = () => {{
    const s = W0 / vw;
    if (vw >= W0 - 0.5) {{ vx = 0; vy = 0; vw = W0; vh = H0; }}
    else {{ vx = Math.max(-24, Math.min(W0 - vw + 24, vx)); vy = Math.max(-20, Math.min(H0 - vh + 20, vy)); }}
    svg.setAttribute("viewBox", vx.toFixed(2) + " " + vy.toFixed(2) + " " + vw.toFixed(2) + " " + vh.toFixed(2));
    if (badge) badge.textContent = s.toFixed(1) + "×";
    const rScale = Math.pow(s, 0.50), tScale = Math.pow(s, 0.62);
    nodes.forEach(nd => {{ if (nd.c) nd.c.setAttribute("r", (nd.r0 / rScale).toFixed(2)); }});
    labels.forEach(lb => {{ if (lb.tx) lb.tx.setAttribute("font-size", (lb.fs0 / tScale).toFixed(2)); }});
  }};
  svg.addEventListener("wheel", e => {{
    e.preventDefault();
    const rect = svg.getBoundingClientRect();
    const rx = (e.clientX - rect.left) / rect.width, ry = (e.clientY - rect.top) / rect.height;
    const nvw = Math.max(W0 / 8, Math.min(W0, vw * (e.deltaY < 0 ? 0.80 : 1.25)));
    const nvh = nvw * (H0 / W0);
    vx += (vw - nvw) * rx; vy += (vh - nvh) * ry; vw = nvw; vh = nvh;
    applyVB();
  }}, {{ passive: false }});
  let dragging = false, sx = 0, sy = 0, svx = 0, svy = 0;
  svg.addEventListener("mousedown", e => {{
    if (e.button !== 0 || vw >= W0 - 0.5) return;
    if (e.target && e.target.closest && e.target.closest(".rnode")) return;
    dragging = true; sx = e.clientX; sy = e.clientY; svx = vx; svy = vy;
    svg.classList.add("panning");
  }});
  window.addEventListener("mousemove", e => {{
    if (!dragging) return;
    const rect = svg.getBoundingClientRect();
    vx = svx - (e.clientX - sx) * (vw / rect.width);
    vy = svy - (e.clientY - sy) * (vh / rect.height);
    applyVB();
  }});
  window.addEventListener("mouseup", () => {{ if (dragging) {{ dragging = false; svg.classList.remove("panning"); }} }});
  // Mobile & Tablet touch support: 1-finger pan (when zoomed) + 2-finger pinch-zoom!
  let tMode = "", tDist0 = 0, tVw0 = W0, tVx0 = 0, tVy0 = 0, tSx = 0, tSy = 0;
  const tDist = (a, b) => Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
  svg.addEventListener("touchstart", e => {{
    if (e.touches.length === 2) {{
      tMode = "pinch"; tDist0 = Math.max(10, tDist(e.touches[0], e.touches[1]));
      tVw0 = vw; tVx0 = vx; tVy0 = vy;
    }} else if (e.touches.length === 1 && vw < W0 - 0.5 && !(e.target && e.target.closest && e.target.closest(".rnode"))) {{
      tMode = "pan"; tSx = e.touches[0].clientX; tSy = e.touches[0].clientY; tVx0 = vx; tVy0 = vy;
    }} else {{ tMode = ""; }}
  }}, {{ passive: true }});
  svg.addEventListener("touchmove", e => {{
    if (tMode === "pinch" && e.touches.length === 2) {{
      e.preventDefault();
      const rect = svg.getBoundingClientRect();
      const d = Math.max(10, tDist(e.touches[0], e.touches[1]));
      const mx = (e.touches[0].clientX + e.touches[1].clientX) / 2, my = (e.touches[0].clientY + e.touches[1].clientY) / 2;
      const rx = (mx - rect.left) / rect.width, ry = (my - rect.top) / rect.height;
      const nvw = Math.max(W0 / 8, Math.min(W0, tVw0 * (tDist0 / d))), nvh = nvw * (H0 / W0);
      vx = tVx0 + (tVw0 - nvw) * rx; vy = tVy0 + (tVw0 * (H0 / W0) - nvh) * ry; vw = nvw; vh = nvh;
      applyVB();
    }} else if (tMode === "pan" && e.touches.length === 1) {{
      e.preventDefault();
      const rect = svg.getBoundingClientRect();
      vx = tVx0 - (e.touches[0].clientX - tSx) * (vw / rect.width);
      vy = tVy0 - (e.touches[0].clientY - tSy) * (vh / rect.height);
      applyVB();
    }}
  }}, {{ passive: false }});
  svg.addEventListener("touchend", e => {{ if (e.touches.length < 2 && tMode === "pinch") tMode = ""; if (e.touches.length === 0) tMode = ""; }}, {{ passive: true }});
  const reset = () => {{ vx = 0; vy = 0; vw = W0; vh = H0; applyVB(); }};
  const zoomCenter = factor => {{
    const nvw = Math.max(W0 / 8, Math.min(W0, vw * factor));
    const nvh = nvw * (H0 / W0);
    vx += (vw - nvw) * 0.5; vy += (vh - nvh) * 0.5; vw = nvw; vh = nvh;
    applyVB();
  }};
  const zIn = document.getElementById("rz-in"), zOut = document.getElementById("rz-out");
  if (zIn) zIn.onclick = () => zoomCenter(0.75);
  if (zOut) zOut.onclick = () => zoomCenter(1.33);
  if (rst) rst.onclick = reset;
  svg.addEventListener("dblclick", e => {{ if (!(e.target && e.target.closest && e.target.closest(".rnode"))) reset(); }});
}})();
</script></body></html>"""
