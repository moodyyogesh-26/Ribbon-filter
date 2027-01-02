"""Ribbon Filter — Multi-Asset MA Ribbon + Strength Meter + RS vs NIFTY Scanner.

Designed to match Q-Trend Filter's clean, fast, trader-friendly layout:
  - Docked collapsible Right Filter Sidebar (tables & KPIs stay above the fold)
  - Left sidebar: Broker Auth (Upstox / Definedge / AliceBlue), Bhavcopy & NSE.json
  - One-click Quick Setup Chips above the table (All / Actionable / Squeeze / Bull / Bear / A+)
  - Full-width TradingView-style SVG Hover Charts (Short/Long ribbons, SM pane,
    RS/NIFTY vs SMA50 pane) + Visible Chart MAR-Short / MAR-Long tables
  - Built-in Demo Preview mode to explore the full UI anytime before logging in
"""

from __future__ import annotations

import html as html_lib
import json
import math
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from broker_api import (
    fetch_candles_batch,
    fetch_intraday_update_batch,
    fetch_ltp,
    get_aliceblue_login_url,
    login_aliceblue_get_session,
    login_definedge_step1,
    login_definedge_step2,
)
from lwc_charts import (
    HOVER_PORTAL_JS,
    build_chart_cfg_js,
    build_inspector_lwc_html,
    build_ribbon_radar_html,
    get_portal_css,
    publish_lwc_runtime_html,
)
from manual import render_user_manual
from nse_data import (
    FILES,
    download_nse_json,
    ensure_fresh_nse_json,
    extract_cm_ohlc_from_bhavcopy,
    fetch_nse_bhavcopy_range,
    fetch_single_nse_bhavcopy,
    get_ist_now,
    load_api_creds,
    load_ltp_cache,
    load_meta,
    load_nse_instruments,
    process_fo_bhavcopy,
    process_uploaded_files,
    resolve_benchmark_instrument,
    resolve_index_instruments,
    resolve_stock_instruments,
    save_api_creds,
    save_ltp_cache,
    save_meta,
)
from ribbon import (
    IST,
    MA_TYPES,
    PERIOD_OPTIONS,
    SCAN_TF_OPTIONS,
    SORT_OPTIONS,
    STOCK_GROUPS,
    _ts_to_epoch_ns,
    analyze_symbol_from_candles,
    analyze_symbol_from_ohlc,
    build_hover_chart_data,
    sort_scanner_df,
)

RIBBON_FAVICON_SVG = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E"
    "%3Cpath d='M3 25 C11 22 17 8 36 6' fill='none' stroke='%230284c7' stroke-width='3.2' stroke-linecap='round'/%3E"
    "%3Cpath d='M3 29 C12 26 19 13 36 11' fill='none' stroke='%232563eb' stroke-width='2.6' stroke-linecap='round'/%3E"
    "%3Cpath d='M3 32.5 C13 30 20 18.5 36 17' fill='none' stroke='%237c3aed' stroke-width='2.2' stroke-linecap='round'/%3E"
    "%3Cpath d='M3 35.5 C14 34 21 24 36 22.5' fill='none' stroke='%2310b981' stroke-width='1.9' stroke-linecap='round'/%3E"
    "%3Ccircle cx='36' cy='6' r='2.8' fill='%2310b981'/%3E"
    "%3C/svg%3E"
)

def _ribbon_logo_svg(size: int = 38) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40" '
        f'style="flex-shrink:0;display:block;">'
        '<path d="M3 25 C11 22 17 8 36 6" fill="none" stroke="#0284c7" stroke-width="3.2" stroke-linecap="round"/>'
        '<path d="M3 29 C12 26 19 13 36 11" fill="none" stroke="#2563eb" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="M3 32.5 C13 30 20 18.5 36 17" fill="none" stroke="#7c3aed" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M3 35.5 C14 34 21 24 36 22.5" fill="none" stroke="#10b981" stroke-width="1.9" stroke-linecap="round"/>'
        '<circle cx="36" cy="6" r="2.8" fill="#10b981"/>'
        '</svg>'
    )


st.set_page_config(
    page_title="Ribbon Filter",
    page_icon=RIBBON_FAVICON_SVG,
    layout="wide",
)


# =====================================================================
# THEME SYSTEM (Matches Q-Trend Filter Light / Dark palette)
# =====================================================================
THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#f8fafc",
        "sidebar_bg": "#f0f2f6",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "border": "#e2e8f0",
        "text": "#0f172a",
        "muted": "#64748b",
        "topbar_grad": "linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%)",
        "pill_bg": "#ffffff",
        "pill_text": "#334155",
        "live_bg": "#ecfdf5",
        "live_border": "#a7f3d0",
        "live_text": "#065f46",
        "cached_bg": "#fffbeb",
        "cached_border": "#fde68a",
        "cached_text": "#92400e",
        "mode_bg": "#eff6ff",
        "mode_border": "#bfdbfe",
        "mode_text": "#1e40af",
        "green_bg": "rgba(16, 185, 129, 0.07)",
        "green_txt": "#047857",
        "red_bg": "rgba(239, 68, 68, 0.07)",
        "red_txt": "#b91c1c",
        "amber_bg": "rgba(245, 158, 11, 0.08)",
        "amber_txt": "#b45309",
        "violet_bg": "rgba(139, 92, 246, 0.08)",
        "violet_txt": "#6d28d9",
        "yellow_bg": "rgba(250, 204, 21, 0.15)",
        "purple_bg": "rgba(168, 85, 247, 0.11)",
        "ext_bg": "rgba(244, 63, 94, 0.09)",
        "tbl_head": "#f8fafc",
        "tbl_head_txt": "#475569",
        "row_hover": "rgba(59, 130, 246, 0.04)",
        "chart_bg": "#ffffff",
        "chart_grid": "#e2e8f0",
        "chart_axis": "#64748b",
        "kpi_green": "#059669",
        "kpi_red": "#dc2626",
        "kpi_blue": "#0284c7",
        "kpi_purple": "#7e22ce",
    },
    "dark": {
        "bg": "#0e1117",
        "sidebar_bg": "#1e222b",
        "surface": "#111827",
        "surface_alt": "#1e293b",
        "border": "#263143",
        "text": "#f1f5f9",
        "muted": "#94a3b8",
        "topbar_grad": "linear-gradient(135deg, #111827 0%, #0f172a 100%)",
        "pill_bg": "#1e293b",
        "pill_text": "#e2e8f0",
        "live_bg": "#064e3b",
        "live_border": "#065f46",
        "live_text": "#6ee7b7",
        "cached_bg": "#451a03",
        "cached_border": "#92400e",
        "cached_text": "#fcd34d",
        "mode_bg": "#172554",
        "mode_border": "#1e40af",
        "mode_text": "#93c5fd",
        "green_bg": "rgba(16, 185, 129, 0.20)",
        "green_txt": "#6ee7b7",
        "red_bg": "rgba(239, 68, 68, 0.20)",
        "red_txt": "#fca5a5",
        "amber_bg": "rgba(245, 158, 11, 0.22)",
        "amber_txt": "#fcd34d",
        "violet_bg": "rgba(139, 92, 246, 0.24)",
        "violet_txt": "#c4b5fd",
        "yellow_bg": "rgba(250, 204, 21, 0.28)",
        "purple_bg": "rgba(168, 85, 247, 0.32)",
        "ext_bg": "rgba(244, 63, 94, 0.26)",
        "tbl_head": "#1e293b",
        "tbl_head_txt": "#cbd5e1",
        "row_hover": "rgba(59, 130, 246, 0.14)",
        "chart_bg": "#0f172a",
        "chart_grid": "#1e293b",
        "chart_axis": "#94a3b8",
        "kpi_green": "#34d399",
        "kpi_red": "#f87171",
        "kpi_blue": "#38bdf8",
        "kpi_purple": "#c084fc",
    },
}

DEFAULT_FILTERS: Dict[str, Any] = {
    "search": "",
    "use_stock_group": False,
    "group_sel": "High Alpha 1",
    "scan_tf": "15",
    "ma_type": "SMMA (RMA)",
    "sort_by": "Score",
    "bo_period": "PD",
    "bo_candle_size": 0.33,
    "sm_back_days": 0,
    "sqz_atr_thr": 0.45,
    "setup_filter": "All",
    "bias_filter": "All",
    "min_score": 0,
    "rs_filter": "All",
    "filter_ltp_on": True,
    "filter_ltp_val": 1500.0,
    "min_strike": 1000.0,
    "max_lot": 300.0,
    "show_idx_tb": True,
    "show_meter_band": True,
    "meter_lower": 60.0,
    "meter_upper": 70.0,
    "filter_extremes": False,
    "sm_ext_high": 80.0,
    "sm_ext_low": 20.0,
    "color_all_sm": True,
    "show_time_hl": False,
    "time_hl_lower": 915,
    "time_hl_upper": 1530,
    "chart_show_struct": True,
    "chart_show_mar": True,
    "chart_show_sm": True,
    "chart_show_rs": True,
    "chart_show_price_line": True,
    "chart_show_short_rib": True,
    "chart_show_long_rib": True,
    "chart_day_sep": True,
    "chart_fit_days": 6,
    "chart_bars": 160,
    "chart_popup_width": 750,
    "cols": {
        "score": True,
        "setup": True,
        "ribbon": True,
        "breaks": True,
        "squeeze": True,
        "rib_time": True,
        "meter": True,
        "sm": True,
        "bo": True,
        "rs": True,
        "ext": True,
        "tv_scrip": True,
        "tp_scrip": True,
        "broker_scrip": False,
    },
}


def get_active_theme_mode() -> str:
    return "light"


def inject_theme_css(t: Dict[str, str]) -> None:
    st.markdown(
        f"""
<style>
    hr {{ margin-top: 0.45em !important; margin-bottom: 0.45em !important; }}
    .block-container {{
        padding-top: 2.0rem !important;
        padding-bottom: 1.2rem !important;
        max-width: 100% !important;
    }}
    header[data-testid="stHeader"] {{
        background-color: transparent !important;
        z-index: 99 !important;
    }}
    div[data-testid="stButton"] > button,
    div[data-testid="stDownloadButton"] > button {{
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    button[data-baseweb="tab"] {{
        white-space: nowrap !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }}
    /* Tiny Refresh button aligned cleanly on the right edge of the tab bar */
    .st-key-rf_tabs_refresh_bar {{
        position: relative !important;
        display: block !important;
        width: 100% !important;
        min-width: 100% !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: visible !important;
        z-index: 30 !important;
    }}
    .st-key-rf_tabs_refresh_bar > div,
    .st-key-rf_tabs_refresh_bar [data-testid="stElementContainer"],
    .st-key-rf_tabs_refresh_bar [data-testid="stButton"] {{
        position: static !important;
        width: 100% !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    .st-key-rf_tabs_refresh_bar button {{
        position: absolute !important;
        right: 0 !important;
        top: 22px !important;
        min-height: 1.8rem !important;
        height: 1.8rem !important;
        width: 2.0rem !important;
        padding: 0 !important;
        font-size: 0.85rem !important;
        line-height: 1 !important;
        margin: 0 !important;
        border-radius: 7px !important;
    }}

    /* Docked Right Filter Sidebar — sleek, aligned & compact */
    .st-key-right_filter_sidebar {{
        position: fixed !important;
        top: 0 !important;
        right: 0 !important;
        width: 312px !important;
        height: 100vh !important;
        overflow-y: auto !important;
        z-index: 998 !important;
        background-color: {t['sidebar_bg']} !important;
        border-left: 1px solid {t['border']} !important;
        padding: 3.1rem 0.85rem 1.8rem 0.85rem !important;
        box-shadow: -4px 0 18px rgba(15, 23, 42, 0.08) !important;
        transition: transform 0.2s ease, opacity 0.2s ease !important;
    }}
    .st-key-right_filter_sidebar [data-testid="stVerticalBlock"] {{
        gap: 0.42rem !important;
    }}
    .st-key-right_filter_sidebar [data-testid="stElementContainer"] {{
        margin-bottom: 0 !important;
    }}
    .st-key-right_filter_sidebar label p {{
        font-size: 0.78rem !important;
        font-weight: 600 !important;
    }}
    .st-key-right_filter_sidebar [data-testid="stExpander"] {{
        border: 1px solid {t['border']} !important;
        border-radius: 10px !important;
        background: {t['surface']} !important;
        overflow: hidden !important;
    }}
    .st-key-right_filter_sidebar [data-testid="stExpander"] summary {{
        padding: 0.45rem 0.65rem !important;
        font-size: 0.80rem !important;
        font-weight: 700 !important;
    }}
    .st-key-right_filter_sidebar [data-testid="stExpanderDetails"] {{
        padding: 0.35rem 0.65rem 0.6rem 0.65rem !important;
    }}
    .st-key-right_filter_sidebar hr {{
        margin: 0.25rem 0 !important;
        border-color: {t['border']} !important;
    }}
    .rf-flt-card-lbl {{
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: {t['muted']};
        margin: 0.2rem 0 0 0;
    }}
    body:has(#rf-filter-toggle-cb:checked) .st-key-right_filter_sidebar {{
        transform: translateX(100%) !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }}
    @media (min-width: 760px) {{
        body:not(:has(#rf-filter-toggle-cb:checked)):has(.st-key-right_filter_sidebar) .block-container {{
            padding-right: 330px !important;
        }}
        body:has(#rf-filter-toggle-cb:checked):has(.st-key-right_filter_sidebar) .block-container {{
            padding-right: 3.2rem !important;
        }}
    }}
    .rf-sidebar-arrow-btn {{
        background: transparent;
        border: none;
        border-radius: 0.5rem;
        padding: 0.2rem;
        width: 2.15rem;
        height: 2.15rem;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        color: {t['muted']};
        cursor: pointer;
    }}
    .rf-sidebar-arrow-btn:hover {{
        background: rgba(148, 163, 184, 0.2);
        color: {t['text']};
    }}
    .rf-material-icon {{
        font-family: "Material Symbols Rounded";
        font-weight: 400;
        font-size: 1.45rem;
        line-height: 1;
        user-select: none;
    }}
    .rf-filter-expand-btn {{
        position: fixed !important;
        top: 3.25rem !important;
        right: 0.7rem !important;
        z-index: 998 !important;
        background: {t['surface']} !important;
        border: 1px solid {t['border']} !important;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.12) !important;
    }}
    body:not(:has(#rf-filter-toggle-cb:checked)) .rf-filter-expand-btn {{ display: none !important; }}
    body:has(#rf-filter-toggle-cb:checked) .rf-filter-expand-btn {{ display: inline-flex !important; }}

    /* Top Header Card with flowing Ribbon wave accent */
    .rf-topbar {{
        position: relative;
        overflow: hidden;
        background: {t['topbar_grad']};
        border: 1px solid {t['border']};
        border-radius: 16px;
        padding: 15px 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        box-shadow: 0 4px 18px rgba(37, 99, 235, 0.08);
        margin-bottom: 0.65rem;
    }}
    .rf-hero-wave {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        opacity: 0.22;
    }}
    .rf-topbar > div {{ position: relative; z-index: 1; }}
    .rf-ok-badge {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 15px;
        height: 15px;
        border-radius: 999px;
        background: linear-gradient(135deg, #34d399 0%, #059669 100%);
        box-shadow: 0 2px 6px rgba(16, 185, 129, 0.36);
        vertical-align: middle;
        margin-left: 5px;
    }}
    .rf-ok-badge svg {{ width: 9.5px; height: 9.5px; display: block; }}
    .rf-data-row {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 0.78rem;
        color: {t['muted']};
        padding: 2px 0;
    }}
    .rf-data-row b {{ color: {t['text']}; font-weight: 700; }}
    .rf-chk-ok label p {{
        display: inline-flex !important;
        align-items: center !important;
        gap: 6px !important;
        font-weight: 600 !important;
    }}
    .rf-chk-ok label p::after {{
        content: "";
        display: inline-block;
        width: 16px;
        height: 16px;
        border-radius: 999px;
        background:
            url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12'%3E%3Cpath d='M2.4 6.2L4.9 8.7L9.6 3.5' fill='none' stroke='%23ffffff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/10px 10px no-repeat,
            linear-gradient(135deg, #34d399 0%, #059669 100%);
        box-shadow: 0 2px 6px rgba(16, 185, 129, 0.38);
        flex-shrink: 0;
    }}
    .rf-breadth-bar {{
        width: 100%;
        height: 7px;
        border-radius: 999px;
        overflow: hidden;
        display: flex;
        background: {t['surface_alt']};
        border: 1px solid {t['border']};
        margin: 0.15rem 0 0.55rem 0;
    }}
    .rf-breadth-seg {{ height: 100%; transition: width 0.35s ease; }}
    .rf-radar-card {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 12px;
        padding: 10px 14px 8px 14px;
        margin-bottom: 0.6rem;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
    }}
    .rf-radar-title {{
        font-size: 0.80rem;
        font-weight: 800;
        color: {t['text']};
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 4px;
    }}
    .rf-playbook {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 8px;
        margin-top: 10px;
    }}
    .rf-pb-card {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 9px;
        padding: 8px 11px;
        font-size: 0.76rem;
    }}
    .rf-pb-card b {{ display: block; font-size: 0.79rem; margin-bottom: 2px; color: {t['text']}; }}
    .rf-pb-card span {{ color: {t['muted']}; line-height: 1.35; }}
    /* Mobile & Tablet responsive adjustments (matching MomentumDesk) */
    [data-baseweb="tab-list"] {{
        overflow-x: auto !important;
        overflow-y: hidden !important;
        flex-wrap: nowrap !important;
        -webkit-overflow-scrolling: touch !important;
        scrollbar-width: none !important;
    }}
    [data-baseweb="tab-list"]::-webkit-scrollbar {{ display: none !important; }}
    @media (max-width: 900px) {{
        .block-container {{ padding: 2.8rem 0.75rem 1.4rem 0.75rem !important; }}
        .rf-kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; }}
        button[data-baseweb="tab"] {{ padding: 0.44rem 0.70rem !important; font-size: 0.78rem !important; }}
    }}
    @media (max-width: 600px) {{
        .block-container {{ padding: 2.6rem 0.45rem 1.2rem 0.45rem !important; }}
        .rf-title {{ font-size: 1.08rem !important; }}
        .rf-subtitle {{ font-size: 0.67rem !important; }}
        .rf-pill {{ padding: 2.5px 7px !important; font-size: 0.66rem !important; }}
        .rf-kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 6px !important; }}
        .rf-kpi-value {{ font-size: 1.05rem !important; }}
        button[data-baseweb="tab"] {{ padding: 0.42rem 0.56rem !important; font-size: 0.74rem !important; }}
    }}
    .rf-title {{
        margin: 0;
        color: {t['text']};
        font-size: 1.44rem;
        font-weight: 800;
        line-height: 1.2;
        letter-spacing: -0.02em;
    }}
    .rf-subtitle {{
        color: {t['muted']};
        font-size: 0.79rem;
        font-weight: 500;
        margin-top: 2px;
    }}
    .rf-badges {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 7px;
        margin-left: auto;
    }}
    .rf-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.79rem;
        font-weight: 600;
        border: 1px solid {t['border']};
        background: {t['pill_bg']};
        color: {t['pill_text']};
        white-space: nowrap;
    }}
    .rf-pill-live {{ background: {t['live_bg']}; border-color: {t['live_border']}; color: {t['live_text']}; }}
    .rf-pill-cached {{ background: {t['cached_bg']}; border-color: {t['cached_border']}; color: {t['cached_text']}; }}
    .rf-pill-mode {{ background: {t['mode_bg']}; border-color: {t['mode_border']}; color: {t['mode_text']}; }}
    .rf-dot {{ width: 8px; height: 8px; border-radius: 50%; display: inline-block; }}
    .rf-dot-live {{ background: #10b981; animation: rfPulse 2s infinite; }}
    .rf-dot-cached {{ background: #f59e0b; }}
    @keyframes rfPulse {{
        0% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }}
        70% {{ box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }}
    }}

    /* Active Filter Chips */
    .rf-chip-bar {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        margin: 0.1rem 0 0.55rem 0;
    }}
    .rf-chip {{
        display: inline-flex;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 600;
        background: {t['surface_alt']};
        border: 1px solid {t['border']};
        color: {t['pill_text']};
    }}

    /* 5-Card KPI Strip */
    .rf-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(5, minmax(0, 1fr));
        gap: 10px;
        margin: 0.2rem 0 0.65rem 0;
    }}
    @media (max-width: 1180px) {{
        .rf-kpi-grid {{ grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); }}
    }}
    .rf-kpi-card {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 10px 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
    }}
    .rf-kpi-label {{
        font-size: 0.69rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {t['muted']};
        margin-bottom: 3px;
    }}
    .rf-kpi-value {{
        font-size: 1.24rem;
        font-weight: 800;
        color: {t['text']};
        line-height: 1.25;
    }}
    .rf-kpi-sub {{
        font-size: 0.74rem;
        color: {t['muted']};
        margin-top: 2px;
        font-weight: 500;
    }}

    /* Section Header Bar */
    .rf-sec-hdr {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-left: 4px solid #2563eb;
        border-radius: 9px;
        padding: 7px 13px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 0.87rem;
        font-weight: 700;
        color: {t['text']};
        margin: 0.35rem 0 0.35rem 0;
    }}
    .rf-sec-hdr-idx {{ border-left-color: #8b5cf6; }}
    .rf-sec-hdr-opt {{ border-left-color: #059669; }}
    .rf-count {{
        font-size: 0.74rem;
        font-weight: 700;
        color: {t['pill_text']};
        background: {t['surface_alt']};
        border: 1px solid {t['border']};
        padding: 2px 9px;
        border-radius: 999px;
    }}

    /* Offline Onboarding Card */
    .rf-onboard {{
        background: {t['topbar_grad']};
        border: 1px dashed {t['border']};
        border-radius: 14px;
        padding: 28px 26px;
        text-align: center;
        margin: 0.6rem 0;
    }}
    .rf-onboard-title {{
        font-size: 1.18rem;
        font-weight: 800;
        color: {t['text']};
        margin-bottom: 6px;
    }}
    .rf-onboard-sub {{
        font-size: 0.88rem;
        color: {t['muted']};
        max-width: 620px;
        margin: 0 auto 16px auto;
        line-height: 1.5;
    }}
    .rf-steps {{
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 12px;
        margin-top: 8px;
    }}
    .rf-step {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 10px 14px;
        min-width: 175px;
        text-align: left;
    }}
    .rf-step b {{ color: {t['text']}; font-size: 0.82rem; }}
    .rf-step span {{ display: block; color: {t['muted']}; font-size: 0.75rem; margin-top: 2px; }}

    /* Clean Ribbon Position Table (Inspector) */
    table.rf-pos-tbl {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.84rem;
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        overflow: hidden;
    }}
    table.rf-pos-tbl th {{
        background: {t['tbl_head']};
        color: {t['tbl_head_txt']};
        padding: 7px 10px;
        font-weight: 700;
        text-align: right;
        border-bottom: 1px solid {t['border']};
    }}
    table.rf-pos-tbl th:first-child, table.rf-pos-tbl td:first-child {{ text-align: left; }}
    table.rf-pos-tbl td {{
        padding: 6px 10px;
        border-bottom: 1px solid {t['border']};
        text-align: right;
        font-variant-numeric: tabular-nums;
        font-weight: 600;
        color: {t['text']};
    }}
</style>
        """,
        unsafe_allow_html=True,
    )


# =====================================================================
# DEMO / PREVIEW DATASET (Explore the full UI immediately!)
# =====================================================================
@st.cache_data(show_spinner=False)
def _build_demo_dataset(scan_tf: str = "15", ma_type: str = "SMMA (RMA)"):
    """Deterministic realistic NSE sample candles across 12 stocks + NIFTY benchmark."""
    rng = np.random.default_rng(42)
    base = pd.Timestamp("2026-12-22 09:15:00", tz=IST)
    ts_list: List[pd.Timestamp] = []
    for d in range(8):
        day = base + pd.Timedelta(days=d)
        if day.weekday() >= 5:
            continue
        for b in range(25):
            ts_list.append(day + pd.Timedelta(minutes=15 * b))
    n = len(ts_list)

    def _mk(closes: np.ndarray, spread_frac: float = 0.0025, vol_base: float = 45000.0) -> pd.DataFrame:
        c = np.asarray(closes, dtype=float)
        o = np.r_[c[0], c[:-1]]
        sp = c * spread_frac * (0.7 + rng.random(len(c)) * 0.8)
        h = np.maximum(o, c) + sp
        l = np.minimum(o, c) - sp
        v = vol_base * (0.6 + rng.random(len(c)) * 1.1)
        return pd.DataFrame({"timestamp": ts_list, "open": o, "high": h, "low": l, "close": c, "volume": v})

    bench_c = 24100 + np.cumsum(rng.normal(1.2, 18.0, n))
    df_bench = _mk(bench_c, spread_frac=0.0012, vol_base=0.0)

    specs = [
        ("DIXON",      14200, "sqz_brk_up"),
        ("HAL",         4380, "pb_bull"),
        ("TRENT",       6850, "trend_bull"),
        ("COFORGE",     8120, "bo_bull"),
        ("BHARTIARTL",  1640, "trend_bull"),
        ("BAJAJ-AUTO",  9320, "squeeze"),
        ("INDIGO",      4520, "early_up"),
        ("SIEMENS",     7150, "squeeze"),
        ("ADANIENT",    2540, "pb_bear"),
        ("INFY",        1885, "trend_bear"),
        ("HDFCBANK",    1730, "choppy"),
        ("ICICIBANK",   1285, "early_dn"),
    ]
    candles: Dict[str, pd.DataFrame] = {}
    rows: List[Dict[str, Any]] = []
    for sym, start, kind in specs:
        t = np.linspace(0, 1, n)
        if kind == "sqz_brk_up":
            drift = np.r_[np.linspace(0, 0.015, n - 26), np.full(22, 0.015) + rng.normal(0, 0.0005, 22), np.linspace(0.016, 0.055, 4)]
            c = start * (1 + drift)
        elif kind == "pb_bull":
            drift = np.linspace(0, 0.055, n) + np.sin(t * 14) * 0.004
            drift[-6:-2] -= np.array([0.006, 0.010, 0.011, 0.007])
            drift[-2:] += np.array([0.002, 0.008])
            c = start * (1 + drift)
        elif kind == "trend_bull":
            c = start * (1 + np.linspace(0, 0.068, n) + np.sin(t * 10) * 0.002 + rng.normal(0, 0.001, n))
        elif kind == "bo_bull":
            drift = np.linspace(0, 0.032, n)
            drift[-4:] += np.array([0.004, 0.009, 0.014, 0.022])
            c = start * (1 + drift + rng.normal(0, 0.0008, n))
        elif kind == "squeeze":
            c = start * (1 + np.r_[np.linspace(0, 0.02, n - 32), np.full(32, 0.02) + np.sin(np.arange(32) * 0.6) * 0.0006])
        elif kind == "early_up":
            drift = np.r_[np.linspace(0, -0.045, n - 18), np.linspace(-0.045, 0.006, 18)]
            c = start * (1 + drift + rng.normal(0, 0.0012, n))
        elif kind == "trend_bear":
            c = start * (1 + np.linspace(0, -0.062, n) + np.sin(t * 11) * 0.002 + rng.normal(0, 0.001, n))
        elif kind == "pb_bear":
            drift = np.linspace(0, -0.052, n)
            drift[-6:-2] += np.array([0.005, 0.009, 0.010, 0.006])
            drift[-2:] -= np.array([0.002, 0.007])
            c = start * (1 + drift)
        elif kind == "early_dn":
            drift = np.r_[np.linspace(0, 0.042, n - 18), np.linspace(0.042, -0.008, 18)]
            c = start * (1 + drift + rng.normal(0, 0.0012, n))
        else:
            c = start * (1 + np.sin(t * 22) * 0.008 + rng.normal(0, 0.002, n))

        df_c = _mk(c, spread_frac=0.0024 if kind != "squeeze" else 0.0012)
        candles[sym] = df_c
        rec = analyze_symbol_from_candles(
            sym, df_c, df_bench=df_bench, scan_tf=scan_tf, ma_type=ma_type
        )
        rec["Tradingview Scrip"] = f"NSE:{sym},"
        rec["Trade Point Scrip"] = f"{sym}-EQ"
        rec["Broker Scrip"] = f"{sym} EQ"
        rows.append(rec)

    return pd.DataFrame(rows), candles, df_bench


# =====================================================================
# AUTH & SESSION HELPERS
# =====================================================================
def _key_field(provider: str) -> str:
    if provider == "Upstox":
        return "upstox_key"
    if provider == "AliceBlue":
        return "aliceblue_key"
    return "definedge_key"


def _get_group_symbols(group_sel: str) -> List[str]:
    if group_sel == "All Groups":
        seen: List[str] = []
        for syms in STOCK_GROUPS.values():
            for s in syms:
                if s not in seen:
                    seen.append(s)
        return seen
    return list(STOCK_GROUPS.get(group_sel, STOCK_GROUPS["High Alpha 1"]))


def _get_all_fo_stock_symbols(fo_df: pd.DataFrame) -> List[str]:
    """Exact Q-Trendfilter universe: all F&O underlyings (218 stocks + 6 indices = 224)."""
    if fo_df.empty or "underlying_symbol" not in fo_df.columns:
        return []
    syms = fo_df["underlying_symbol"].dropna().astype(str).str.upper().str.strip().unique().tolist()
    return sorted(syms)


def _get_auth_state():
    creds = load_api_creds()
    provider = st.session_state.get("api_provider") or creds.get("provider") or "Upstox"
    st.session_state["api_provider"] = provider
    access_token = ""
    ws_creds = None
    if provider == "Upstox":
        access_token = st.session_state.get("upstox_token") or creds.get("upstox_token", "")
    elif provider == "AliceBlue":
        access_token = st.session_state.get("aliceblue_session") or creds.get("aliceblue_session", "")
    else:
        access_token = st.session_state.get("definedge_session") or creds.get("definedge_session", "")
        ws_creds = st.session_state.get("definedge_ws_creds") or creds.get("definedge_ws_creds")
    return provider, access_token, ws_creds, creds


def _handle_aliceblue_oauth_redirect() -> None:
    qp = st.query_params
    auth_code = qp.get("authCode") or qp.get("auth_code") or qp.get("code")
    if not auth_code:
        return
    if isinstance(auth_code, list):
        auth_code = auth_code[0]
    creds = load_api_creds()
    uid = st.session_state.get("ab_user_id") or creds.get("ab_user_id", "")
    sec = st.session_state.get("ab_api_secret") or creds.get("ab_api_secret", "")
    if uid and sec:
        res, _ = login_aliceblue_get_session(uid, auth_code, sec)
        if res and res.get("user_session"):
            st.session_state["aliceblue_session"] = res["user_session"]
            st.session_state["api_provider"] = "AliceBlue"
            creds.update({"provider": "AliceBlue", "aliceblue_session": res["user_session"], "ab_user_id": uid, "ab_api_secret": sec})
            save_api_creds(creds)
            st.toast("AliceBlue connected!", icon="✅")
            try:
                st.query_params.clear()
            except Exception:
                pass


# =====================================================================
# SCAN RUNNERS
# =====================================================================
def _load_benchmark_df(idx_df, scan_tf, bo_period, max_back, provider, access_token, force_refresh=False):
    cache_key = f"{provider}_{scan_tf}_{bo_period}"
    if not force_refresh and st.session_state.get("_bench_key") == cache_key:
        df_b = st.session_state.get("_bench_df")
        if df_b is not None and not df_b.empty:
            return df_b
    bench_inst = resolve_benchmark_instrument(idx_df)
    if not bench_inst or not access_token:
        return None
    b_map = fetch_candles_batch(
        [bench_inst], access_token, provider=provider,
        scan_tf=scan_tf, bo_mode=bo_period, max_back_days=max_back,
    )
    df_b = b_map.get("NIFTY")
    if df_b is not None and not df_b.empty:
        st.session_state["_bench_key"] = cache_key
        st.session_state["_bench_df"] = df_b
        return df_b
    return None


def _run_spot_or_index_scan(instruments, cfg, provider, access_token, ws_creds, cm_ohlc_map, df_bench, cache_label="stocks", fetch_live=False):
    if not instruments:
        return pd.DataFrame()
    key_col = _key_field(provider)
    c_key = f"_candles_{cache_label}"
    c_meta_key = f"_candles_meta_{cache_label}"
    meta_sig = (provider, cfg["scan_tf"], cfg["bo_period"])
    candle_map: Dict[str, pd.DataFrame] = st.session_state.get(c_key, {})
    if st.session_state.get(c_meta_key) != meta_sig:
        candle_map = {}

    ltp_cache = load_ltp_cache()
    if fetch_live and access_token:
        keys = [i[key_col] for i in instruments if i.get(key_col)]
        live_map = fetch_ltp(keys, access_token, provider=provider, ws_creds=ws_creds)
        if live_map:
            ltp_cache.update(live_map)
            save_ltp_cache(live_map)
        missing = [i for i in instruments if i["symbol"] not in candle_map]
        if missing:
            max_bd = int(cfg["sm_back_days"])
            with st.spinner(f"Loading {len(missing)} {cache_label} candles..."):
                fetched = fetch_candles_batch(
                    missing, access_token, provider=provider,
                    scan_tf=cfg["scan_tf"], bo_mode=cfg["bo_period"], max_back_days=max_bd,
                )
            candle_map.update(fetched)
        else:
            candle_map = fetch_intraday_update_batch(instruments, candle_map, access_token, provider=provider, scan_tf=cfg["scan_tf"])
        st.session_state[c_key] = candle_map
        st.session_state[c_meta_key] = meta_sig
    elif access_token and not candle_map:
        max_bd = int(cfg["sm_back_days"])
        with st.spinner(f"Fetching {len(instruments)} {cache_label} candles..."):
            fetched = fetch_candles_batch(
                instruments, access_token, provider=provider,
                scan_tf=cfg["scan_tf"], bo_mode=cfg["bo_period"], max_back_days=max_bd,
            )
        candle_map.update(fetched)
        st.session_state[c_key] = candle_map
        st.session_state[c_meta_key] = meta_sig

    rows: List[Dict[str, Any]] = []
    for inst in instruments:
        sym = inst["symbol"]
        k = inst.get(key_col, "")
        live_p = ltp_cache.get(k) or ltp_cache.get(k.upper())
        df_c = candle_map.get(sym)
        if df_c is not None and not df_c.empty:
            rec = analyze_symbol_from_candles(
                sym, df_c, df_bench=df_bench,
                scan_tf=cfg["scan_tf"], ma_type=cfg["ma_type"],
                bo_period=cfg["bo_period"], bo_candle_size=cfg["bo_candle_size"],
                sm_back_days=cfg["sm_back_days"],
                sm_extreme_high=cfg["sm_ext_high"], sm_extreme_low=cfg["sm_ext_low"],
                filter_extremes=cfg["filter_extremes"], sqz_atr_thr=cfg["sqz_atr_thr"],
                live_ltp=live_p,
            )
        else:
            ohlc = cm_ohlc_map.get(sym, {})
            lp = live_p or ohlc.get("last_price") or ohlc.get("cur_close") or 0.0
            rec = analyze_symbol_from_ohlc(
                sym, lp, prev_day_close=ohlc.get("prev_day_close"),
                bo_prev_h=ohlc.get("bo_prev_h"), bo_prev_l=ohlc.get("bo_prev_l"),
            )
        if rec.get("HasData"):
            rec["nse_symbol"] = inst.get("nse_symbol", sym)
            rec["upstox_key"] = inst.get("upstox_key", "")
            rec["definedge_key"] = inst.get("definedge_key", "")
            rec["aliceblue_key"] = inst.get("aliceblue_key", "")
            is_idx_row = (
                cache_label == "indices"
                or str(inst.get("upstox_key", "")).startswith("NSE_INDEX|")
                or sym.upper() in {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYFPI", "NIFTYNXT50"}
            )
            tv_base = inst.get("nse_symbol", sym).replace(" ", "_")
            rec["Tradingview Scrip"] = f"NSE:{tv_base},"
            rec["Trade Point Scrip"] = sym if is_idx_row else f"{sym}-EQ"
            rec["Broker Scrip"] = sym if is_idx_row else f"{sym} EQ"
            rows.append(rec)
    return pd.DataFrame(rows) if rows else pd.DataFrame()


def _run_fo_scan(df_fo, cfg, provider, access_token, ws_creds, df_bench, fetch_live=False, auto_fetch=True):
    if df_fo.empty:
        return pd.DataFrame()
    key_col = _key_field(provider)
    fo_meta = (provider, cfg["scan_tf"], cfg["bo_period"])
    fo_candles: Dict[str, pd.DataFrame] = st.session_state.get("_fo_candles", {})
    if st.session_state.get("_fo_candles_meta") != fo_meta:
        fo_candles = {}

    ltp_cache = load_ltp_cache()
    inst_list = [
        {"symbol": str(r[key_col]), "upstox_key": str(r.get("upstox_key", "")), "definedge_key": str(r.get("definedge_key", "")), "aliceblue_key": str(r.get("aliceblue_key", ""))}
        for r in df_fo.to_dict("records") if r.get(key_col)
    ]
    missing = [i for i in inst_list if i["symbol"] not in fo_candles]
    if access_token and (fetch_live or (auto_fetch and missing)):
        keys = [i["symbol"] for i in inst_list]
        if fetch_live or any(k not in ltp_cache for k in keys):
            live_map = fetch_ltp(keys, access_token, provider=provider, ws_creds=ws_creds)
            if live_map:
                ltp_cache.update(live_map)
                save_ltp_cache(live_map)
        if missing:
            max_bd = int(cfg["sm_back_days"])
            with st.spinner(f"Auto-loading {len(missing)} option candles..."):
                fetched = fetch_candles_batch(missing, access_token, provider=provider, scan_tf=cfg["scan_tf"], bo_mode=cfg["bo_period"], max_back_days=max_bd)
            fo_candles.update(fetched)
        elif fetch_live:
            fo_candles = fetch_intraday_update_batch(inst_list, fo_candles, access_token, provider=provider, scan_tf=cfg["scan_tf"])
        st.session_state["_fo_candles"] = fo_candles
        st.session_state["_fo_candles_meta"] = fo_meta

    rows: List[Dict[str, Any]] = []
    for r in df_fo.to_dict("records"):
        k = str(r.get(key_col, ""))
        live_p = ltp_cache.get(k) or ltp_cache.get(k.upper())
        df_c = fo_candles.get(k)
        if df_c is not None and not df_c.empty:
            rec = analyze_symbol_from_candles(
                str(r["Symbol"]), df_c, df_bench=df_bench,
                scan_tf=cfg["scan_tf"], ma_type=cfg["ma_type"],
                bo_period=cfg["bo_period"], bo_candle_size=cfg["bo_candle_size"],
                sm_back_days=cfg["sm_back_days"],
                sm_extreme_high=cfg["sm_ext_high"], sm_extreme_low=cfg["sm_ext_low"],
                filter_extremes=cfg["filter_extremes"], sqz_atr_thr=cfg["sqz_atr_thr"], live_ltp=live_p,
            )
        else:
            lp = live_p or r.get("LastPrice") or r.get("CurClose") or 0.0
            rec = analyze_symbol_from_ohlc(
                str(r["Symbol"]), lp, prev_day_close=r.get("PrevDayClose"),
                bo_prev_h=r.get("BO_PrevHigh"), bo_prev_l=r.get("BO_PrevLow"),
            )
        if rec.get("HasData"):
            for col in ("OptionType", "StrikePrice", "ExpiryDate", "Lot Size", "Tradingview Scrip", "Trade Point Scrip", "Broker Scrip", "upstox_key", "definedge_key", "aliceblue_key"):
                if col in r:
                    rec[col] = r[col]
            rows.append(rec)
    return pd.DataFrame(rows) if rows else pd.DataFrame()


# =====================================================================
# FILTERING
# =====================================================================
def _filter_fo_by_strike_lot(df_fo: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    if df_fo is None or df_fo.empty:
        return pd.DataFrame() if df_fo is None else df_fo
    out = df_fo.copy()
    min_strk = float(cfg.get("min_strike", 0.0) or 0.0)
    max_lot = float(cfg.get("max_lot", 0.0) or 0.0)
    if min_strk > 0 and "StrikePrice" in out.columns:
        out = out[pd.to_numeric(out["StrikePrice"], errors="coerce") >= min_strk]
    if max_lot > 0 and "Lot Size" in out.columns:
        out = out[pd.to_numeric(out["Lot Size"], errors="coerce") <= max_lot]
    return out


def _apply_filters(df: pd.DataFrame, cfg: Dict[str, Any], quick_chip: str = "All", is_option: bool = False) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    q = str(cfg.get("search", "")).strip().upper()
    if q:
        out = out[out["Symbol"].astype(str).str.upper().str.contains(q, na=False)]
    if cfg.get("filter_ltp_on") and not is_option and "LTP" in out.columns:
        ltp_num = pd.to_numeric(out["LTP"], errors="coerce")
        out = out[ltp_num >= float(cfg.get("filter_ltp_val", 0.0) or 0.0)]
    if cfg["min_score"] > 0 and "Score" in out.columns:
        out = out[out["Score"] >= int(cfg["min_score"])]
    if cfg["bias_filter"] == "Bullish ▲":
        out = out[out["Bias"] == 1]
    elif cfg["bias_filter"] == "Bearish ▼":
        out = out[out["Bias"] == -1]
    if cfg["rs_filter"] == "RS > SMA50":
        out = out[out["rs_bull"] == True]  # noqa: E712
    elif cfg["rs_filter"] == "RS < SMA50":
        out = out[(out["has_bench"] == True) & (out["rs_bull"] == False)]  # noqa: E712

    sf = cfg["setup_filter"]
    if sf == "Actionable Only":
        out = out[out["Setup"] != "WAIT"]
    elif sf == "SQUEEZE":
        out = out[out["is_squeeze"] == True]  # noqa: E712
    elif sf != "All":
        out = out[out["Setup"].astype(str).str.startswith(sf)]

    # Quick one-click chip filter above table
    if quick_chip == "🔥 Actionable":
        out = out[out["Setup"] != "WAIT"]
    elif quick_chip == "🏆 A+ / A":
        out = out[out["Grade"].isin(["A+", "A"])]
    elif quick_chip == "💥 Squeeze":
        out = out[(out["is_squeeze"] == True) | (out["is_expanding"] == True)]  # noqa: E712
    elif quick_chip == "📈 Bullish":
        out = out[out["Bias"] == 1]
    elif quick_chip == "📉 Bearish":
        out = out[out["Bias"] == -1]
    elif quick_chip == "💪 RS > 50":
        out = out[out["rs_bull"] == True]  # noqa: E712

    if cfg["filter_extremes"]:
        out = out[out["sm_time_ms"] > 0]
    if cfg["show_time_hl"]:
        lo, hi = int(cfg["time_hl_lower"]), int(cfg["time_hl_upper"])
        out = out[out["sm_time_ms"].apply(lambda ms: bool(ms and ms > 0 and lo <= (datetime.fromtimestamp(ms / 1000.0, tz=IST).hour * 100 + datetime.fromtimestamp(ms / 1000.0, tz=IST).minute) <= hi))]

    return sort_scanner_df(out, cfg["sort_by"])


# =====================================================================
# SHARED SVG CHART RENDERER (Used in both Hover Popups & Inspector!)
# =====================================================================
def _build_full_svg_chart(ch: Optional[Dict[str, Any]], t: Dict[str, str], width: int = 640, height: int = 380) -> str:
    if not ch or not ch.get("bars") or len(ch["bars"]) < 3:
        return f"<div style='padding:24px;color:{t['muted']};text-align:center;'>No candle history loaded for chart preview.</div>"
    bars = ch["bars"]
    n = len(bars)
    l_pad, r_pad = 10, 58
    pw = width - l_pad - r_pad
    p_top, p_h = 26, int(height * 0.50)
    sm_top = p_top + p_h + 16
    sm_h = int(height * 0.17)
    rs_top = sm_top + sm_h + 14
    rs_h = height - rs_top - 22
    step = pw / n
    cx = lambda i: l_pad + (i + 0.5) * step

    lo, hi = math.inf, -math.inf
    for b in bars:
        hi = max(hi, b[3])
        lo = min(lo, b[4])
        for v in (b[6] or []):
            if v is not None:
                hi, lo = max(hi, v), min(lo, v)
        for v in (b[7] or []):
            if v is not None:
                hi, lo = max(hi, v), min(lo, v)
        if b[10] is not None:
            hi, lo = max(hi, b[10]), min(lo, b[10])
    if not math.isfinite(lo) or hi <= lo:
        return ""
    pad = (hi - lo) * 0.07
    lo -= pad
    hi += pad
    yp = lambda v: p_top + (hi - v) / (hi - lo) * p_h

    short_cols = ["#93c5fd", "#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8", "#1e40af"]
    long_cols = ["#cbd5e1", "#94a3b8", "#64748b", "#475569", "#334155", "#1e293b"]

    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" style="background:{t["chart_bg"]};border:1px solid {t["border"]};border-radius:10px;display:block;">']
    # Legend top strip
    parts.append(
        f'<text x="{l_pad}" y="16" font-size="10.5" font-weight="700" fill="{t["chart_axis"]}">'
        f'Guppy {html_lib.escape(str(ch.get("ma","EMA")))} · TF {html_lib.escape(str(ch.get("tf","15")))} '
        f'<tspan fill="#3b82f6">■ Short (3–15)</tspan> '
        f'<tspan fill="#64748b">■ Long (30–60)</tspan>'
        f'</text>'
    )
    # Horizontal grid + price axis
    for g in range(5):
        y = p_top + (p_h / 4) * g
        val = hi - (hi - lo) / 4 * g
        parts.append(f'<line x1="{l_pad}" y1="{y:.1f}" x2="{width-r_pad}" y2="{y:.1f}" stroke="{t["chart_grid"]}" stroke-width="0.8"/>')
        parts.append(f'<text x="{width-r_pad+5}" y="{y+3.5:.1f}" font-size="9.5" fill="{t["chart_axis"]}">{val:,.1f}</text>')

    # Vertical day separators & bottom time ticks
    for i, b in enumerate(bars):
        if b[1]:
            x = cx(i)
            parts.append(f'<line x1="{x:.1f}" y1="{p_top}" x2="{x:.1f}" y2="{height-20}" stroke="{t["chart_grid"]}" stroke-dasharray="3,3" stroke-width="0.8"/>')
            parts.append(f'<text x="{x+2:.1f}" y="{height-7}" font-size="9" font-weight="700" fill="{t["chart_axis"]}">{html_lib.escape(b[1])}</text>')
        elif i % max(1, n // 8) == 0:
            parts.append(f'<text x="{cx(i):.1f}" y="{height-7}" font-size="8.5" text-anchor="middle" fill="{t["chart_axis"]}">{html_lib.escape(b[0])}</text>')

    # Long ribbon
    for k in range(6):
        d = ""
        for i, b in enumerate(bars):
            v = b[7][k] if b[7] else None
            if v is not None:
                d += ("L" if d else "M") + f"{cx(i):.1f},{yp(v):.1f}"
        if d:
            parts.append(f'<path d="{d}" fill="none" stroke="{long_cols[k]}" stroke-opacity="0.72" stroke-width="1.05"/>')
    # Short ribbon
    for k in range(6):
        d = ""
        for i, b in enumerate(bars):
            v = b[6][k] if b[6] else None
            if v is not None:
                d += ("L" if d else "M") + f"{cx(i):.1f},{yp(v):.1f}"
        if d:
            parts.append(f'<path d="{d}" fill="none" stroke="{short_cols[k]}" stroke-opacity="0.88" stroke-width="1.1"/>')
    # Candles
    cw = max(2.0, step * 0.56)
    for i, b in enumerate(bars):
        _, _, o, h, l, c = b[:6]
        col = "#10b981" if c >= o else "#ef4444"
        x = cx(i)
        parts.append(f'<line x1="{x:.1f}" y1="{yp(h):.1f}" x2="{x:.1f}" y2="{yp(l):.1f}" stroke="{col}" stroke-width="1.0"/>')
        y1, y2 = yp(max(o, c)), yp(min(o, c))
        parts.append(f'<rect x="{x-cw/2:.1f}" y="{y1:.1f}" width="{cw:.1f}" height="{max(1.2, y2-y1):.1f}" fill="{col}"/>')

    # Last price pill
    last_c = bars[-1][5]
    lc_col = "#10b981" if last_c >= bars[-1][2] else "#ef4444"
    ly = yp(last_c)
    parts.append(f'<rect x="{width-r_pad+2}" y="{ly-7:.1f}" width="{r_pad-5}" height="14" rx="3" fill="{lc_col}"/>')
    parts.append(f'<text x="{width-r_pad/2}" y="{ly+3:.1f}" font-size="9" font-weight="700" text-anchor="middle" fill="#fff">{last_c:,.1f}</text>')

    # Lower Pane 1: Strength & Meter (SM)
    parts.append(f'<line x1="{l_pad}" y1="{sm_top-6}" x2="{width-r_pad}" y2="{sm_top-6}" stroke="{t["chart_grid"]}" stroke-width="1"/>')
    ys = lambda v: sm_top + (100 - v) / 100 * sm_h
    for lvl in (20, 50, 80):
        parts.append(f'<line x1="{l_pad}" y1="{ys(lvl):.1f}" x2="{width-r_pad}" y2="{ys(lvl):.1f}" stroke="{t["chart_grid"]}" stroke-dasharray="2,2" stroke-width="0.7"/>')
    d_s, d_m = "", ""
    for i, b in enumerate(bars):
        if b[11] is not None:
            d_s += ("L" if d_s else "M") + f"{cx(i):.1f},{ys(b[11]):.1f}"
        if b[12] is not None:
            d_m += ("L" if d_m else "M") + f"{cx(i):.1f},{ys(b[12]):.1f}"
    if d_m:
        parts.append(f'<path d="{d_m}" fill="none" stroke="#f59e0b" stroke-width="1.4"/>')
    if d_s:
        parts.append(f'<path d="{d_s}" fill="none" stroke="#8b5cf6" stroke-width="1.4"/>')
    parts.append(f'<text x="{l_pad+3}" y="{sm_top+8}" font-size="9.5" font-weight="700" fill="{t["chart_axis"]}">Strength <tspan fill="#8b5cf6">{ch.get("str")}</tspan> · Meter <tspan fill="#f59e0b">{ch.get("mtr")}</tspan></text>')

    # Lower Pane 2: RS / NIFTY SMA(50)
    parts.append(f'<line x1="{l_pad}" y1="{rs_top-5}" x2="{width-r_pad}" y2="{rs_top-5}" stroke="{t["chart_grid"]}" stroke-width="1"/>')
    r_vals = [b[13] for b in bars if b[13] is not None] + [b[14] for b in bars if b[14] is not None]
    if r_vals and max(r_vals) > min(r_vals):
        rmn, rmx = min(r_vals), max(r_vals)
        rp = (rmx - rmn) * 0.1
        rmn, rmx = rmn - rp, rmx + rp
        yr = lambda v: rs_top + (rmx - v) / (rmx - rmn) * rs_h
        d_r, d_r5 = "", ""
        for i, b in enumerate(bars):
            if b[13] is not None:
                d_r += ("L" if d_r else "M") + f"{cx(i):.1f},{yr(b[13]):.1f}"
            if b[14] is not None:
                d_r5 += ("L" if d_r5 else "M") + f"{cx(i):.1f},{yr(b[14]):.1f}"
        if d_r5:
            parts.append(f'<path d="{d_r5}" fill="none" stroke="#ef4444" stroke-width="1.35"/>')
        if d_r:
            parts.append(f'<path d="{d_r}" fill="none" stroke="#10b981" stroke-width="1.35"/>')
        parts.append(f'<text x="{l_pad+3}" y="{rs_top+8}" font-size="9.5" font-weight="700" fill="{t["chart_axis"]}">RS / NIFTY <tspan fill="#10b981">{ch.get("rs")}</tspan> · SMA50 <tspan fill="#ef4444">{ch.get("rs50")}</tspan></text>')
    else:
        parts.append(f'<text x="{l_pad+3}" y="{rs_top+18}" font-size="9.5" fill="{t["chart_axis"]}">RS / NIFTY unavailable</text>')

    parts.append("</svg>")
    return "".join(parts)


def _build_ribbon_radar_svg(df: pd.DataFrame, t: Dict[str, str]) -> str:
    """2D Trade-Capture Quadrant Radar with dynamic zoom & label collision avoidance."""
    if df.empty or "Ext ATR" not in df.columns or "RS vs 50%" not in df.columns:
        return ""
    pts = df.dropna(subset=["Ext ATR", "RS vs 50%"])
    if pts.empty:
        return ""
    W, H = 980, 245
    lp, rp, tp, bp = 52, 24, 28, 30
    pw, ph = W - lp - rp, H - tp - bp

    raw_x = pts["Ext ATR"].astype(float).clip(-4.5, 4.5)
    raw_y = pts["RS vs 50%"].astype(float).clip(-6.0, 6.0)
    x_span = max(2.2, float(raw_x.max() - raw_x.min()))
    y_span = max(1.6, float(raw_y.max() - raw_y.min()))
    x_min = min(-0.6, float(raw_x.min()) - x_span * 0.14)
    x_max = max(0.8, float(raw_x.max()) + x_span * 0.14)
    y_min = min(-0.5, float(raw_y.min()) - y_span * 0.18)
    y_max = max(0.5, float(raw_y.max()) + y_span * 0.22)

    sx = lambda v: lp + (max(x_min, min(x_max, v)) - x_min) / (x_max - x_min) * pw
    sy = lambda v: tp + (y_max - max(y_min, min(y_max, v))) / (y_max - y_min) * ph
    zx, zy = sx(0.0), sy(0.0)
    ext_line_x = sx(min(x_max, 1.6))

    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" height="{H}" style="display:block;border-radius:8px;background:{t["chart_bg"]};border:1px solid {t["border"]};">']
    out.append(f'<rect x="{lp}" y="{tp}" width="{max(0, ext_line_x-lp):.1f}" height="{max(0, zy-tp):.1f}" fill="rgba(16,185,129,0.08)"/>')
    out.append(f'<rect x="{ext_line_x:.1f}" y="{tp}" width="{max(0, W-rp-ext_line_x):.1f}" height="{max(0, zy-tp):.1f}" fill="rgba(245,158,11,0.07)"/>')
    out.append(f'<rect x="{lp}" y="{zy:.1f}" width="{max(0, W-rp-lp):.1f}" height="{max(0, H-bp-zy):.1f}" fill="rgba(239,68,68,0.05)"/>')

    out.append(f'<text x="{lp+8}" y="{tp+14}" font-size="9.5" font-weight="800" fill="{t["kpi_green"]}">★ LAUNCHPAD · Outperforming + Fresh Entry Zone</text>')
    out.append(f'<text x="{W-rp-8}" y="{tp+14}" font-size="9.5" font-weight="700" text-anchor="end" fill="{t["amber_txt"]}">⚠ LEADERS · Extended (Trail / Don\'t Chase)</text>')
    out.append(f'<text x="{lp+8}" y="{H-bp-7}" font-size="9.2" font-weight="700" fill="{t["muted"]}">↺ OVERSOLD WATCH · Reversal Candidates</text>')
    out.append(f'<text x="{W-rp-8}" y="{H-bp-7}" font-size="9.2" font-weight="700" text-anchor="end" fill="{t["kpi_red"]}">▼ WEAK / SHORT ZONE</text>')

    out.append(f'<line x1="{zx:.1f}" y1="{tp}" x2="{zx:.1f}" y2="{H-bp}" stroke="{t["chart_grid"]}" stroke-dasharray="4,3" stroke-width="1.2"/>')
    out.append(f'<line x1="{lp}" y1="{zy:.1f}" x2="{W-rp}" y2="{zy:.1f}" stroke="{t["chart_grid"]}" stroke-dasharray="4,3" stroke-width="1.2"/>')

    out.append(f'<text x="{lp+pw/2:.1f}" y="{H-8}" font-size="9.5" font-weight="700" text-anchor="middle" fill="{t["chart_axis"]}">← Below M30 · Stretch from M30 (Ext ATR) · Above M30 →</text>')
    out.append(f'<text x="15" y="{tp+ph/2:.1f}" font-size="9.5" font-weight="700" text-anchor="middle" fill="{t["chart_axis"]}" transform="rotate(-90 15 {tp+ph/2:.1f})">RS vs SMA50 %</text>')

    # Sort highest Score first so top setups get prime label positions
    placed_boxes: List[tuple] = []
    ordered = pts.sort_values("Score", ascending=False).to_dict("records")
    circles_svg: List[str] = []
    labels_svg: List[str] = []

    for r in ordered:
        ex = float(r["Ext ATR"])
        rv = float(r["RS vs 50%"])
        sc = int(r.get("Score", 50))
        bx, by = sx(ex), sy(rv)
        rad = 5.5 + (sc / 100.0) * 8.5
        if r.get("is_squeeze"):
            col = "#8b5cf6"
        elif int(r.get("Bias", 0)) == 1:
            col = "#10b981"
        elif int(r.get("Bias", 0)) == -1:
            col = "#ef4444"
        else:
            col = "#64748b"
        sym_raw = str(r.get("Symbol", ""))
        sym = html_lib.escape(sym_raw)
        su = html_lib.escape(str(r.get("Setup", "")))
        tip = f'{sym} · Score {sc} ({r.get("Grade","")}) · {su} · RS {rv:+.2f}% · Ext {ex:+.2f} ATR'
        circles_svg.append(
            f'<g class="rnode" data-sym="{sym}"><title>{tip}</title>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{rad:.1f}" fill="{col}" fill-opacity="0.76" stroke="#ffffff" stroke-width="1.3"/></g>'
        )

        # Smart label placement (try above, below, right, left without colliding!)
        lw = max(34.0, len(sym_raw) * 5.6)
        lh = 11.0
        candidates = [
            (bx, by - rad - 3.5, "middle"),
            (bx, by + rad + 10.5, "middle"),
            (bx + rad + 4, by + 3.5, "start"),
            (bx - rad - 4, by + 3.5, "end"),
            (bx, by - rad - 15.0, "middle"),
            (bx, by + rad + 22.0, "middle"),
        ]
        chosen = None
        for lx, ly, anc in candidates:
            x1 = lx - lw / 2 if anc == "middle" else (lx if anc == "start" else lx - lw)
            x2 = x1 + lw
            y1, y2 = ly - lh, ly + 2
            if x1 < lp + 2 or x2 > W - rp - 2 or y1 < tp + 16 or y2 > H - bp - 12:
                continue
            hit = any(not (x2 < px1 or x1 > px2 or y2 < py1 or y1 > py2) for (px1, py1, px2, py2) in placed_boxes)
            if not hit:
                chosen = (lx, ly, anc, (x1, y1, x2, y2))
                break
        if chosen:
            lx, ly, anc, box = chosen
            placed_boxes.append(box)
            labels_svg.append(
                f'<text class="rlabel" x="{lx:.1f}" y="{ly:.1f}" font-size="8.6" font-weight="800" text-anchor="{anc}" fill="{t["text"]}" pointer-events="none">{sym}</text>'
            )

    out.extend(circles_svg)
    out.extend(labels_svg)
    out.append("</svg>")
    return "".join(out)


def _mini_ribbon_svg(mar_short: list, mar_long: list) -> str:
    """Crisp 62x18 inline visual Guppy Ribbon stack strip right inside each table row."""
    vals_s = [float(r["val"]) for r in (mar_short or []) if not r.get("is_ltp")]
    vals_l = [float(r["val"]) for r in (mar_long or []) if not r.get("is_ltp")]
    ltp_list = [float(r["val"]) for r in (mar_short or []) if r.get("is_ltp")]
    all_v = vals_s + vals_l + ltp_list
    if len(all_v) < 4:
        return '<span class="muted">—</span>'
    lo, hi = min(all_v), max(all_v)
    span = hi - lo
    if span <= 0:
        span = 1.0
    def _px(v: float) -> float:
        return 3.5 + (v - lo) / span * 55.0
    lines = ['<svg width="62" height="18" viewBox="0 0 62 18" style="vertical-align:middle;display:inline-block;">']
    lines.append('<line x1="3" y1="9" x2="59" y2="9" stroke="rgba(148,163,184,0.28)" stroke-width="1"/>')
    for v in vals_l:
        lines.append(f'<line x1="{_px(v):.1f}" y1="3.5" x2="{_px(v):.1f}" y2="14.5" stroke="#64748b" stroke-opacity="0.72" stroke-width="1.2"/>')
    for v in vals_s:
        lines.append(f'<line x1="{_px(v):.1f}" y1="2" x2="{_px(v):.1f}" y2="16" stroke="#2563eb" stroke-opacity="0.9" stroke-width="1.4"/>')
    if ltp_list:
        lp = ltp_list[0]
        l_col = "#10b981" if (vals_s and lp >= max(vals_s)) else ("#ef4444" if (vals_s and lp <= min(vals_s)) else "#f59e0b")
        lines.append(f'<circle cx="{_px(lp):.1f}" cy="9" r="2.8" fill="{l_col}" stroke="#fff" stroke-width="0.9"/>')
    lines.append('</svg>')
    return "".join(lines)


# =====================================================================
# SHARED JS: SPREADSHEET CELL/COLUMN SELECTION + TRADINGVIEW CTX MENU
# =====================================================================
_SELECTION_AND_CTX_JS = r"""
(function initSelAndCtx() {
  const tbl = document.querySelector("table.rf, table.he");
  if (!tbl) return;
  const tbody = tbl.querySelector("tbody");
  if (!tbody) return;

  let toast = pDoc.getElementById("rf-global-toast");
  if (!toast) {
    toast = pDoc.createElement("div");
    toast.id = "rf-global-toast";
    pDoc.body.appendChild(toast);
  }
  let toastTimer = null;
  function showToast(msg) {
    toast.textContent = msg;
    toast.style.display = "block";
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.style.display = "none"; }, 1300);
  }

  function writeClipboard(txt, label) {
    const ta = document.createElement("textarea");
    ta.value = txt;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    ta.style.top = "0";
    ta.style.left = "0";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (_) { ok = false; }
    document.body.removeChild(ta);
    if (ok) {
      showToast(label);
      return;
    }
    try {
      const clip = (pWin.navigator && pWin.navigator.clipboard) || navigator.clipboard;
      if (clip && clip.writeText) {
        clip.writeText(txt).then(() => showToast(label)).catch(() => {});
      }
    } catch (_) {}
  }

  let anchorPos = null;
  let focusPos = null;
  let isDragging = false;

  function getCellPos(td) {
    if (!td || !td.parentElement) return null;
    const rows = Array.from(tbody.querySelectorAll("tr"));
    const r = rows.indexOf(td.parentElement);
    const c = td.cellIndex;
    if (r < 0 || c < 0) return null;
    return { r, c };
  }

  function clearSelection() {
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(el => {
      el.classList.remove("cell-sel", "cell-anchor");
    });
    anchorPos = null;
    focusPos = null;
  }

  function applySelection() {
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(el => {
      el.classList.remove("cell-sel", "cell-anchor");
    });
    if (!anchorPos || !focusPos) return;
    const r1 = Math.min(anchorPos.r, focusPos.r);
    const r2 = Math.max(anchorPos.r, focusPos.r);
    const c1 = Math.min(anchorPos.c, focusPos.c);
    const c2 = Math.max(anchorPos.c, focusPos.c);
    const rows = tbody.querySelectorAll("tr");
    for (let r = r1; r <= r2; r++) {
      const tr = rows[r];
      if (!tr) continue;
      for (let c = c1; c <= c2; c++) {
        const cell = tr.children[c];
        if (!cell) continue;
        cell.classList.add("cell-sel");
        if (r === anchorPos.r && c === anchorPos.c) cell.classList.add("cell-anchor");
      }
    }
  }

  function getSelectedText() {
    if (!anchorPos || !focusPos) return { text: "", count: 0 };
    const r1 = Math.min(anchorPos.r, focusPos.r);
    const r2 = Math.max(anchorPos.r, focusPos.r);
    const c1 = Math.min(anchorPos.c, focusPos.c);
    const c2 = Math.max(anchorPos.c, focusPos.c);
    const rows = tbody.querySelectorAll("tr");
    const lines = [];
    let count = 0;
    for (let r = r1; r <= r2; r++) {
      const tr = rows[r];
      if (!tr) continue;
      const vals = [];
      for (let c = c1; c <= c2; c++) {
        const cell = tr.children[c];
        if (!cell) continue;
        vals.push(cell.textContent.trim());
        count++;
      }
      lines.push(vals.join("\t"));
    }
    return { text: lines.join("\n"), count };
  }

  function copySelected(ev) {
    const res = getSelectedText();
    if (!res.count) return;
    const lbl = "Copied " + res.count + (res.count === 1 ? " cell" : " cells");
    if (ev && ev.clipboardData) {
      ev.preventDefault();
      ev.clipboardData.setData("text/plain", res.text);
      showToast(lbl);
      return;
    }
    writeClipboard(res.text, lbl);
  }

  tbody.addEventListener("mousedown", e => {
    if (e.button !== 0) return;
    const td = e.target.closest("td");
    if (!td) return;
    const pos = getCellPos(td);
    if (!pos) return;
    e.preventDefault();
    window.focus();
    if (e.shiftKey && anchorPos) {
      focusPos = pos;
    } else {
      anchorPos = pos;
      focusPos = pos;
      isDragging = true;
    }
    applySelection();
  });

  tbody.addEventListener("mouseenter", e => {
    if (!isDragging || !anchorPos) return;
    const td = e.target.closest("td");
    if (!td) return;
    const pos = getCellPos(td);
    if (!pos) return;
    focusPos = pos;
    applySelection();
  }, true);

  document.addEventListener("mouseup", () => { isDragging = false; });

  // Click any main header cell to select its entire column (ready for Ctrl+C!)
  const hdrRows = tbl.querySelectorAll("thead tr");
  const mainHdrRow = hdrRows[hdrRows.length - 1];
  if (mainHdrRow) {
    Array.from(mainHdrRow.querySelectorAll("th")).forEach(th => {
      th.title = "Click to select entire column (Ctrl+C to copy)";
      th.addEventListener("click", () => {
        const colIdx = th.cellIndex;
        const rows = tbody.querySelectorAll("tr");
        if (!rows.length || colIdx < 0) return;
        window.focus();
        anchorPos = { r: 0, c: colIdx };
        focusPos = { r: rows.length - 1, c: colIdx };
        applySelection();
        showToast("Selected " + rows.length + " rows · Press Ctrl+C to copy");
      });
    });
  }

  // Right-click context menu (exact MomentumDesk style: Open in Inspector, TradingView, Copy!)
  tbody.addEventListener("contextmenu", e => {
    const td = e.target.closest("td.tv-cell, td.sym-cell");
    if (!td) return;
    const tvSym = (td.getAttribute("data-tv") || td.textContent || "").trim().replace(/,+$/, "");
    if (!tvSym || tvSym === "—") return;
    e.preventDefault();
    e.stopPropagation();
    const tr = td.closest("tr");
    const symCell = tr ? tr.querySelector("td.sym-cell") : null;
    const baseSym = symCell
      ? ((symCell.querySelector(".sym-name") || symCell).textContent || "").replace("👁", "").trim()
      : tvSym.replace(/^NSE:/i, "");
    const sel = getSelectedText();
    if (typeof showRfCtx === "function") {
      showRfCtx(tvSym, baseSym, "", e.clientX, e.clientY, sel.count, () => copySelected(null));
      return;
    }
  });

  document.addEventListener("mousedown", e => { if (!ctx.contains(e.target)) ctx.style.display = "none"; });
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c") {
      if (anchorPos && focusPos) {
        e.preventDefault();
        copySelected(null);
      }
    } else if (e.key === "Escape") {
      ctx.style.display = "none";
      clearSelection();
    }
  });
  document.addEventListener("copy", e => {
    if (anchorPos && focusPos) copySelected(e);
  });
  const wrap = document.querySelector(".wrap");
  if (wrap) wrap.addEventListener("scroll", () => { ctx.style.display = "none"; });
  window.addEventListener("pagehide", hideOwnPop);
  window.addEventListener("beforeunload", hideOwnPop);
})();
"""


# =====================================================================
# INTERACTIVE HTML SCANNER TABLE + RICH HOVER CHART & RIBBON TABLES
# =====================================================================
def _build_table_html(
    df: pd.DataFrame,
    candle_map: Dict[str, pd.DataFrame],
    cfg: Dict[str, Any],
    df_bench: Optional[pd.DataFrame],
    t: Dict[str, str],
    key_prefix: str = "spot",
    is_option: bool = False,
    max_rows_charts: int = 120,
) -> str:
    if df.empty:
        return f"<div style='padding:18px;color:{t['muted']};font-size:0.86rem;text-align:center;'>No symbols match the current filter.</div>"

    bench_ts_ns = _ts_to_epoch_ns(df_bench["timestamp"]) if (df_bench is not None and not df_bench.empty) else None
    bench_close = df_bench["close"].to_numpy(dtype=float) if (df_bench is not None and not df_bench.empty) else None
    cf = cfg["cols"]
    key_col = _key_field(st.session_state.get("api_provider", "Upstox"))
    ltp_cache = load_ltp_cache()

    headers = ["Symbol", "Visual"]
    if is_option:
        headers.extend(["Type", "Strike"])
    headers.extend(["LTP", "% CHG"])
    if cf["score"]: headers.append("Score")
    if cf["setup"]: headers.append("Setup")
    if cf["ribbon"]: headers.append("Ribbon")
    if cf["breaks"]: headers.append("S/L Brk")
    if cf["squeeze"]: headers.append("Sqz")
    if cf["rib_time"]: headers.append("R-Time")
    if cf["meter"]: headers.append("Meter")
    if cf["sm"]: headers.append(f"SM({cfg['sm_back_days']})" if cfg["sm_back_days"] > 0 else "SM")
    if cf["bo"]: headers.append(f"BO:{cfg['bo_period']}")
    if cf["rs"]: headers.append("RS50%")
    if cf["ext"]: headers.append("Ext")
    if cf.get("tv_scrip", True): headers.append("Tradingview Scrip")
    if cf.get("tp_scrip", True): headers.append("Trade Point Scrip")
    if cf.get("broker_scrip", False): headers.append("Broker Scrip")

    rows_html: List[str] = []
    pop_data: Dict[str, Any] = {}
    chart_data: Dict[str, Any] = {}

    for idx, r in enumerate(df.to_dict("records")):
        rid = f"{key_prefix}_{idx}"
        sym = str(r.get("Symbol", ""))
        tv_sym = str(r.get("Tradingview Scrip", f"NSE:{sym},")).rstrip(",")
        ltp = float(r.get("LTP", 0.0) or 0.0)
        pct = float(r.get("% CHG", 0.0) or 0.0)
        pct_col = t["kpi_green"] if pct > 0 else (t["kpi_red"] if pct < 0 else t["muted"])

        pop_data[rid] = {
            "name": f"{sym} {r.get('StrikePrice','')} {r.get('OptionType','')}".strip() if is_option else sym,
            "tv": tv_sym,
            "ltp": f"₹{ltp:,.2f}",
            "pct": f"{pct:+.2f}%",
            "pctColor": pct_col,
            "score": int(r.get("Score", 0)),
            "grade": str(r.get("Grade", "—")),
            "setup": str(r.get("Setup", "—")),
            "ribbon": str(r.get("Ribbon", "—")),
            "reasons": str(r.get("Reasons", "")),
            "marShort": r.get("mar_short", []),
            "marLong": r.get("mar_long", []),
        }
        if idx < max_rows_charts:
            ckey = str(r.get(key_col, "")) if is_option else sym
            df_c = candle_map.get(ckey)
            if df_c is not None and not df_c.empty:
                lp = ltp_cache.get(ckey) if is_option else ltp_cache.get(str(r.get(key_col, "")))
                payload = build_hover_chart_data(
                    df_c, bench_ts_ns, bench_close,
                    tf_label=cfg["scan_tf"],
                    ma_type=cfg["ma_type"],
                    max_bars=int(cfg.get("chart_bars", 160)),
                    live_ltp=lp,
                )
                if payload:
                    chart_data[rid] = payload

        cells: List[str] = [
            f'<td class="sym-cell" data-tv="{html_lib.escape(tv_sym)}"><span class="sym-name">{html_lib.escape(sym)}</span></td>',
            f'<td style="text-align:center;" title="Blue=Short(3–15) · Slate=Long(30–60) · Dot=LTP">{_mini_ribbon_svg(r.get("mar_short", []), r.get("mar_long", []))}</td>',
        ]
        if is_option:
            ot = str(r.get("OptionType", ""))
            bg, tx = (t["green_bg"], t["green_txt"]) if ot == "CE" else (t["red_bg"], t["red_txt"])
            cells.append(f'<td style="background:{bg};color:{tx};font-weight:700;">{ot}</td>')
            sp = r.get("StrikePrice", "")
            cells.append(f'<td>{sp:g}</td>' if isinstance(sp, (int, float)) else f'<td>{sp}</td>')
        cells.append(f'<td class="num">{ltp:,.2f}</td>')
        cells.append(f'<td class="num" style="color:{pct_col};font-weight:700;">{pct:+.2f}%</td>')

        if cf["score"]:
            sc, gr = int(r.get("Score", 0)), str(r.get("Grade", "—"))
            if gr == "A+":
                bar_c, bg, tx = "#10b981", t["green_bg"], t["green_txt"]
            elif gr == "A":
                bar_c, bg, tx = "#0ea5e9", "rgba(14,165,233,0.09)", t["kpi_blue"]
            elif gr == "B":
                bar_c, bg, tx = "#f59e0b", t["amber_bg"], t["amber_txt"]
            else:
                bar_c, bg, tx = "#94a3b8", "transparent", t["muted"]
            cells.append(
                f'<td><div class="sc-wrap"><span class="pill" style="background:{bg};color:{tx};">{gr} {sc}</span>'
                f'<div class="sc-track"><div class="sc-fill" style="width:{sc}%;background:{bar_c};"></div></div></div></td>'
            )

        if cf["setup"]:
            su = str(r.get("Setup", "—"))
            if "▲" in su:
                cells.append(f'<td style="background:{t["green_bg"]};color:{t["green_txt"]};font-weight:700;">{html_lib.escape(su)}</td>')
            elif "▼" in su:
                cells.append(f'<td style="background:{t["red_bg"]};color:{t["red_txt"]};font-weight:700;">{html_lib.escape(su)}</td>')
            else:
                cells.append(f'<td class="muted">{html_lib.escape(su)}</td>')

        if cf["ribbon"]:
            rb = str(r.get("Ribbon", "—"))
            if rb == "SQUEEZE":
                bg, tx = t["violet_bg"], t["violet_txt"]
            elif "BULL" in rb or "▲" in rb:
                bg, tx = t["green_bg"], t["green_txt"]
            elif "BEAR" in rb or "▼" in rb:
                bg, tx = t["red_bg"], t["red_txt"]
            else:
                bg, tx = "transparent", t["muted"]
            cells.append(f'<td style="background:{bg};color:{tx};font-weight:700;">{html_lib.escape(rb)}</td>')

        if cf["breaks"]:
            sb, lb = r.get("S-Brk"), r.get("L-Brk")
            if pd.notna(sb) and pd.notna(lb):
                s_i, l_i = int(sb), int(lb)
                bg = t["green_bg"] if (s_i == 0 and l_i == 0) else (t["amber_bg"] if s_i <= 1 else "transparent")
                cells.append(f'<td style="background:{bg};font-weight:700;text-align:center;">{s_i}/{l_i}</td>')
            else:
                cells.append('<td class="muted">—</td>')

        if cf["squeeze"]:
            sqz = r.get("Squeeze")
            if pd.notna(sqz):
                if r.get("is_squeeze"):
                    cells.append(f'<td style="background:{t["violet_bg"]};color:{t["violet_txt"]};font-weight:700;">{sqz:.2f} SQZ</td>')
                elif r.get("is_expanding"):
                    cells.append(f'<td style="background:rgba(14,165,233,0.09);color:{t["kpi_blue"]};font-weight:700;">{sqz:.2f} EXP</td>')
                else:
                    cells.append(f'<td class="num">{sqz:.2f}</td>')
            else:
                cells.append('<td class="muted">—</td>')

        if cf["rib_time"]:
            rt, rd = str(r.get("Ribbon Time", "")), int(r.get("rib_dir", 0))
            bg = t["yellow_bg"] if r.get("rib_recent") else (t["green_bg"] if rd == 1 else (t["red_bg"] if rd == -1 else "transparent"))
            cells.append(f'<td style="background:{bg};">{rt or "—"}</td>')

        if cf["meter"]:
            mv = r.get("Meter Line")
            if pd.notna(mv):
                in_b = cfg["meter_lower"] <= float(mv) <= cfg["meter_upper"]
                bg = t["purple_bg"] if (cfg["show_meter_band"] and in_b) else "transparent"
                cells.append(f'<td class="num" style="background:{bg};font-weight:700;">{mv:.1f}</td>')
            else:
                cells.append('<td class="muted">—</td>')

        if cf["sm"]:
            ss, st_s, st_d = str(r.get("SM Time", "")), int(r.get("sm_state", 0)), int(r.get("sm_dir", 0))
            if r.get("sm_recent"):
                bg = t["yellow_bg"]
            elif cfg["color_all_sm"]:
                bg = t["green_bg"] if st_s == 1 else (t["red_bg"] if st_s == -1 else "transparent")
            else:
                bg = t["green_bg"] if st_d == 1 else (t["red_bg"] if st_d == -1 else "transparent")
            cells.append(f'<td style="background:{bg};">{ss or "—"}</td>')

        if cf["bo"]:
            bt, bd = str(r.get("BO Time", "")), int(r.get("bo_dir", 0))
            bg = t["yellow_bg"] if r.get("bo_recent") else (t["green_bg"] if bd == 1 else (t["red_bg"] if bd == -1 else "transparent"))
            cells.append(f'<td style="background:{bg};">{bt or "—"}</td>')

        if cf["rs"]:
            rv = r.get("RS vs 50%")
            if pd.notna(rv):
                arr = " ↑" if r.get("rs_rising") else " ↓"
                bg, tx = (t["green_bg"], t["green_txt"]) if r.get("rs_bull") else (t["red_bg"], t["red_txt"])
                cells.append(f'<td class="num" style="background:{bg};color:{tx};font-weight:700;">{rv:+.2f}%{arr}</td>')
            else:
                cells.append('<td class="muted">—</td>')

        if cf["ext"]:
            ev = r.get("Ext ATR")
            if pd.notna(ev):
                is_ext = abs(float(ev)) > 2.8
                bg = t["ext_bg"] if is_ext else "transparent"
                lbl = f"{ev:+.2f}!" if is_ext else f"{ev:+.2f}"
                cells.append(f'<td class="num" style="background:{bg};font-weight:700;">{lbl}</td>')
            else:
                cells.append('<td class="muted">—</td>')

        if cf.get("tv_scrip", True):
            tv_val = str(r.get("Tradingview Scrip", "") or "")
            cells.append(f'<td class="tv-cell" data-tv="{html_lib.escape(tv_val.rstrip(",").strip())}" title="Right-click for TradingView chart / copy">{html_lib.escape(tv_val)}</td>')
        if cf.get("tp_scrip", True):
            tp_val = str(r.get("Trade Point Scrip", "") or "")
            cells.append(f'<td class="scrip-cell">{html_lib.escape(tp_val)}</td>')
        if cf.get("broker_scrip", False):
            brk_val = str(r.get("Broker Scrip", "") or "")
            cells.append(f'<td class="scrip-cell">{html_lib.escape(brk_val)}</td>')

        rows_html.append(f'<tr class="rf-row" data-rid="{rid}">{"".join(cells)}</tr>')

    thead = "".join(f"<th>{html_lib.escape(h)}</th>" for h in headers)
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
body {{ margin: 0; padding: 0; background: transparent; color: {t['text']}; }}
.wrap {{ width: 100%; overflow-x: auto; border: 1px solid {t['border']}; border-radius: 10px; background: {t['surface']}; box-shadow: 0 1px 3px rgba(15,23,42,0.06); }}
table.rf {{ width: 100%; border-collapse: collapse; font-size: 11.4px; }}
table.rf thead th {{
  position: sticky; top: 0; z-index: 2;
  background: {t['tbl_head']}; color: {t['tbl_head_txt']};
  padding: 7px 6px; text-align: left; font-weight: 700; font-size: 10.2px;
  text-transform: uppercase; letter-spacing: 0.02em;
  white-space: nowrap; border-bottom: 1px solid {t['border']};
  cursor: pointer; user-select: none; -webkit-user-select: none;
}}
table.rf tbody td {{
  padding: 5.5px 6px; border-bottom: 1px solid {t['border']};
  white-space: nowrap; font-variant-numeric: tabular-nums;
  user-select: none; -webkit-user-select: none; cursor: default;
}}
table.rf tbody td.cell-sel {{
  box-shadow: inset 0 0 0 9999px rgba(37, 99, 235, 0.14) !important;
}}
table.rf tbody td.cell-anchor {{
  outline: 2px solid #2563eb;
  outline-offset: -2px;
}}
table.rf tbody tr:last-child td {{ border-bottom: none; }}
table.rf tbody tr {{ transition: background 0.1s ease; }}
table.rf tbody tr:hover {{ background: {t['row_hover']}; }}
.sym-name {{ font-weight: 800; color: {t['text']}; }}
.sym-cell {{ cursor: default; }}
.tv-cell {{ font-size: 10.6px; color: {t['kpi_blue']}; font-weight: 600; cursor: context-menu; }}
.scrip-cell {{ font-size: 10.6px; color: {t['muted']}; font-weight: 600; }}
.num {{ text-align: right; }}
.muted {{ color: {t['muted']}; }}
.pill {{ display: inline-block; padding: 2px 7px; border-radius: 999px; font-weight: 800; font-size: 10.6px; }}
.sc-wrap {{ display: flex; flex-direction: column; gap: 2.5px; min-width: 58px; }}
.sc-track {{ width: 100%; height: 3.5px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; }}
.sc-fill {{ height: 100%; border-radius: 999px; }}

#rf-pop {{
  display: none; position: fixed; z-index: 9999; pointer-events: none;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px;
  box-shadow: 0 20px 44px rgba(0,0,0,0.32); padding: 11px; color: {t['text']}; max-width: 96vw;
}}
.pop-hdr {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; padding-bottom: 6px; margin-bottom: 7px; border-bottom: 1px solid {t['border']}; }}
.pop-title {{ font-weight: 800; font-size: 13.5px; }}
.pop-sub {{ font-size: 11.2px; color: {t['muted']}; font-weight: 600; }}
.pop-body {{ display: flex; gap: 10px; align-items: flex-start; }}
.pop-tbls {{ display: flex; gap: 7px; flex-shrink: 0; }}
table.mar {{ border-collapse: separate; border-spacing: 0; font-size: 10.4px; border: 1px solid {t['border']}; border-radius: 8px; overflow: hidden; min-width: 118px; }}
table.mar th {{ background: {t['tbl_head']}; color: {t['tbl_head_txt']}; padding: 4px 7px; font-weight: 800; white-space: nowrap; text-align: left; font-size: 10px; }}
table.mar td {{ padding: 3.5px 6px; border-bottom: 1px solid {t['border']}; white-space: nowrap; font-variant-numeric: tabular-nums; line-height: 1.25; }}
table.mar tbody tr:last-child td {{ border-bottom: none; }}
table.mar tr.is-ltp td {{ background: rgba(37,99,235,0.08); color: #1d4ed8; font-weight: 800; }}
table.mar tr.is-brk td {{ background: rgba(245,158,11,0.08); }}
table.mar tr.is-m5 td {{ background: rgba(16,185,129,0.07); }}
table.mar tr.is-m5-dn td {{ background: rgba(100,116,139,0.06); }}
.mar-bar-wrap {{ width: 32px; height: 5px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; display: inline-block; vertical-align: middle; margin: 0 3px; }}
.mar-bar {{ height: 100%; border-radius: 999px; }}
.mar-tag {{ font-size: 9px; font-weight: 800; padding: 1px 4px; border-radius: 999px; margin-left: 3px; vertical-align: middle; }}
.mar-lbl {{ text-align: left; font-weight: 700; color: {t['text']}; }}
.mar-val {{ text-align: right; font-weight: 700; }}
.pop-foot {{ font-size: 10.8px; color: {t['muted']}; margin-top: 6px; }}

#rf-ctx {{
  display: none; position: fixed; z-index: 10000;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 8px;
  box-shadow: 0 12px 28px rgba(0,0,0,0.28); padding: 4px; min-width: 185px;
}}
#rf-ctx a, #rf-ctx button {{
  display: block; width: 100%; text-align: left; background: transparent; border: none;
  padding: 7px 10px; font-size: 12px; font-weight: 600; color: {t['text']}; text-decoration: none; cursor: pointer; border-radius: 6px;
}}
#rf-ctx a:hover, #rf-ctx button:hover {{ background: {t['row_hover']}; }}
.ctx-hdr {{ font-size: 10.5px; font-weight: 700; color: {t['muted']}; padding: 5px 10px 3px; border-bottom: 1px solid {t['border']}; margin-bottom: 2px; }}
</style></head><body>
<div class="wrap"><table class="rf"><thead><tr>{thead}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>
<script>
const OWNER_ID = {json.dumps(f"tbl_{key_prefix}")};
const DATA = {json.dumps(pop_data)};
const CHARTS = {json.dumps(chart_data)};
const SCAN_TF = {json.dumps(str(cfg['scan_tf']))};
{build_chart_cfg_js(cfg)}
const T = {{
  bg: {json.dumps(t['chart_bg'])},
  grid: {json.dumps(t['chart_grid'])},
  axis: {json.dumps(t['chart_axis'])},
}};
const PORTAL_CSS = {json.dumps(get_portal_css(t))};
const pWin = (() => {{
  try {{
    if (window.parent && window.parent !== window && window.parent.document && window.parent.document.body) return window.parent;
  }} catch (err) {{}}
  return window;
}})();
const pDoc = pWin.document;
let pStyle = pDoc.getElementById("rf-global-portal-css");
if (!pStyle) {{ pStyle = pDoc.createElement("style"); pStyle.id = "rf-global-portal-css"; pDoc.head.appendChild(pStyle); }}
pStyle.textContent = PORTAL_CSS;
let pop = pDoc.getElementById("rf-global-pop");
if (!pop) {{ pop = pDoc.createElement("div"); pop.id = "rf-global-pop"; pDoc.body.appendChild(pop); }}
let ctx = pDoc.getElementById("rf-global-ctx");
if (!ctx) {{ ctx = pDoc.createElement("div"); ctx.id = "rf-global-ctx"; pDoc.body.appendChild(ctx); }}
if (!pWin.__rfCtxDismissBound) {{
  pWin.__rfCtxDismissBound = true;
  pDoc.addEventListener("click", ev => {{ if (!ctx.contains(ev.target)) ctx.style.display = "none"; }});
}}
function toParentPt(x, y) {{
  if (pWin === window) return {{ x, y }};
  try {{
    const fe = window.frameElement;
    if (fe) {{ const r = fe.getBoundingClientRect(); return {{ x: r.left + x, y: r.top + y }}; }}
  }} catch (err) {{}}
  return {{ x, y }};
}}
function esc(s) {{ return String(s ?? "").replace(/[&<>"']/g, m => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m])); }}
{HOVER_PORTAL_JS}

function renderMar(rows, title) {{
  if (!rows || !rows.length) return "";
  const maRows = rows.filter(r => !r.is_ltp);
  const maxAbs = Math.max(0.25, ...maRows.map(r => Math.abs(Number(r.pct) || 0)));
  const bullBrks = maRows.filter(r => r.broken).length;
  const bearBrks = maRows.filter(r => r.bear_broken).length;
  const isBearDom = bearBrks < bullBrks;
  const isClean = bullBrks === 0 || bearBrks === 0;
  const ordTxt = bullBrks === 0 ? "BULL ▲" : (bearBrks === 0 ? "BEAR ▼" : "MIX");
  const ordBg = bullBrks === 0 ? "rgba(16,185,129,0.10)" : (bearBrks === 0 ? "rgba(239,68,68,0.10)" : "rgba(245,158,11,0.11)");
  const ordCol = bullBrks === 0 ? "#059669" : (bearBrks === 0 ? "#dc2626" : "#b45309");
  const ltpRank = rows.findIndex(r => r.is_ltp) + 1;

  let h = '<table class="mar ' + (title.indexOf("Long") >= 0 ? "mar-long" : "mar-short") + '"><thead><tr><th colspan="3" style="white-space:nowrap;">' +
    esc(title) +
    '<span class="mar-tag" style="background:' + ordBg + ';color:' + ordCol + ';">' + ordTxt + '</span>' +
    '</th></tr></thead><tbody>';
  for (const r of rows) {{
    if (r.is_ltp) {{
      h += '<tr class="is-ltp"><td class="mar-lbl">LTP</td><td style="text-align:center;font-size:9px;color:#1d4ed8;">#' + ltpRank + '/' + rows.length + '</td><td class="mar-val">' + Number(r.val).toFixed(1) + '</td></tr>';
      continue;
    }}
    const p = Number(r.pct) || 0;
    const isBrk = !isClean && (isBearDom ? r.bear_broken : r.broken);
    const cls = isBrk ? "is-brk" : (r.period === 5 ? (p >= 0 ? "is-m5" : "is-m5-dn") : "");
    const barW = Math.min(100, Math.round(Math.abs(p) / maxAbs * 100));
    const barCol = p >= 0 ? "#10b981" : "#ef4444";
    const pctCol = p >= 0 ? "#059669" : "#dc2626";
    const dot = r.period === 5 ? ' <span style="color:' + barCol + ';font-size:8px;">●</span>' : (isBrk ? ' <span style="color:#d97706;font-size:8.5px;">!</span>' : '');
    h += '<tr class="' + cls + '">' +
      '<td class="mar-lbl">' + esc(r.label) + dot + '</td>' +
      '<td><span class="mar-bar-wrap"><span class="mar-bar" style="display:block;width:' + barW + '%;background:' + barCol + ';"></span></span></td>' +
      '<td class="mar-val" style="color:' + pctCol + ';">' + (p >= 0 ? "+" : "") + p.toFixed(2) + '%</td>' +
    '</tr>';
  }}
  return h + '</tbody></table>';
}}

function renderSvg(ch) {{
  if (!ch || !ch.bars || ch.bars.length < 3) return "";
  const bars = ch.bars, n = bars.length;
  const vw = (typeof pWin !== "undefined" ? pWin.innerWidth : window.innerWidth) || 1200;
  const W = vw < 840 ? Math.max(260, Math.min(470, vw - 335)) : 470, H = vw < 840 ? 252 : 282;
  const lPad = 8, rPad = 52, pw = W - lPad - rPad;
  const pTop = 20, pH = Math.round(H * 0.49), smTop = pTop + pH + 12, smH = Math.round(H * 0.16), rsTop = smTop + smH + 10, rsH = H - rsTop - 16;
  const step = pw / n, cx = i => lPad + (i + 0.5) * step;
  let lo = Infinity, hi = -Infinity;
  for (const b of bars) {{
    if (b[3] > hi) hi = b[3]; if (b[4] < lo) lo = b[4];
    for (const v of (b[6] || [])) if (v !== null) {{ if (v > hi) hi = v; if (v < lo) lo = v; }}
    for (const v of (b[7] || [])) if (v !== null) {{ if (v > hi) hi = v; if (v < lo) lo = v; }}
    if (b[10] !== null) {{ if (b[10] > hi) hi = b[10]; if (b[10] < lo) lo = b[10]; }}
  }}
  if (!isFinite(lo) || hi <= lo) return "";
  const pad = (hi - lo) * 0.06; lo -= pad; hi += pad;
  const yp = v => pTop + (hi - v) / (hi - lo) * pH;
  const sCol = ["#93c5fd","#60a5fa","#3b82f6","#2563eb","#1d4ed8","#1e40af"];
  const lCol = ["#cbd5e1","#94a3b8","#64748b","#475569","#334155","#1e293b"];
  const out = ['<svg width="'+W+'" height="'+H+'" style="background:'+T.bg+';border:1px solid '+T.grid+';border-radius:8px;flex-shrink:0;">'];
  out.push('<text x="'+lPad+'" y="12" font-size="9" font-weight="700" fill="'+T.axis+'">'+esc(ch.ma)+' · '+esc(ch.tf)+' <tspan fill="#3b82f6">■ Short (3–15)</tspan> <tspan fill="#64748b">■ Long (30–60)</tspan></text>');
  for (let g = 0; g <= 3; g++) {{
    const y = pTop + pH/3*g, val = hi - (hi-lo)/3*g;
    out.push('<line x1="'+lPad+'" y1="'+y.toFixed(1)+'" x2="'+(W-rPad)+'" y2="'+y.toFixed(1)+'" stroke="'+T.grid+'" stroke-width="0.7"/>');
    out.push('<text x="'+(W-rPad+4)+'" y="'+(y+3).toFixed(1)+'" font-size="8.6" fill="'+T.axis+'">'+val.toFixed(1)+'</text>');
  }}
  for (let i = 0; i < n; i++) {{
    if (bars[i][1]) {{
      const x = cx(i);
      out.push('<line x1="'+x.toFixed(1)+'" y1="'+pTop+'" x2="'+x.toFixed(1)+'" y2="'+(H-14)+'" stroke="'+T.grid+'" stroke-dasharray="2,2" stroke-width="0.7"/>');
      out.push('<text x="'+(x+2).toFixed(1)+'" y="'+(H-4)+'" font-size="8" font-weight="700" fill="'+T.axis+'">'+esc(bars[i][1])+'</text>');
    }}
  }}
  for (let k = 0; k < 6; k++) {{
    let d = "";
    for (let i = 0; i < n; i++) {{ const v = bars[i][7]?bars[i][7][k]:null; if (v!==null) d+=(d?"L":"M")+cx(i).toFixed(1)+","+yp(v).toFixed(1); }}
    if (d) out.push('<path d="'+d+'" fill="none" stroke="'+lCol[k]+'" stroke-opacity="0.72" stroke-width="0.95"/>');
  }}
  for (let k = 0; k < 6; k++) {{
    let d = "";
    for (let i = 0; i < n; i++) {{ const v = bars[i][6]?bars[i][6][k]:null; if (v!==null) d+=(d?"L":"M")+cx(i).toFixed(1)+","+yp(v).toFixed(1); }}
    if (d) out.push('<path d="'+d+'" fill="none" stroke="'+sCol[k]+'" stroke-opacity="0.9" stroke-width="1.05"/>');
  }}
  let dh = "";
  for (let i = 0; i < n; i++) if (bars[i][10]!==null) dh+=(dh?"L":"M")+cx(i).toFixed(1)+","+yp(bars[i][10]).toFixed(1);
  if (dh) out.push('<path d="'+dh+'" fill="none" stroke="#f59e0b" stroke-dasharray="3,2" stroke-width="1.2"/>');
  const cw = Math.max(1.8, step * 0.56);
  for (let i = 0; i < n; i++) {{
    const [,,o,h,l,c] = bars[i], col = c>=o?"#10b981":"#ef4444", x = cx(i);
    out.push('<line x1="'+x.toFixed(1)+'" y1="'+yp(h).toFixed(1)+'" x2="'+x.toFixed(1)+'" y2="'+yp(l).toFixed(1)+'" stroke="'+col+'" stroke-width="0.9"/>');
    const y1 = yp(Math.max(o,c)), y2 = yp(Math.min(o,c));
    out.push('<rect x="'+(x-cw/2).toFixed(1)+'" y="'+y1.toFixed(1)+'" width="'+cw.toFixed(1)+'" height="'+Math.max(1.1,y2-y1).toFixed(1)+'" fill="'+col+'"/>');
  }}
  // SM pane
  out.push('<line x1="'+lPad+'" y1="'+(smTop-4)+'" x2="'+(W-rPad)+'" y2="'+(smTop-4)+'" stroke="'+T.grid+'" stroke-width="0.8"/>');
  const ys = v => smTop + (100 - v)/100 * smH;
  for (const lv of [20,50,80]) out.push('<line x1="'+lPad+'" y1="'+ys(lv).toFixed(1)+'" x2="'+(W-rPad)+'" y2="'+ys(lv).toFixed(1)+'" stroke="'+T.grid+'" stroke-dasharray="2,2" stroke-width="0.6"/>');
  let dS="", dM="";
  for (let i = 0; i < n; i++) {{
    if (bars[i][11]!==null) dS+=(dS?"L":"M")+cx(i).toFixed(1)+","+ys(bars[i][11]).toFixed(1);
    if (bars[i][12]!==null) dM+=(dM?"L":"M")+cx(i).toFixed(1)+","+ys(bars[i][12]).toFixed(1);
  }}
  if (dM) out.push('<path d="'+dM+'" fill="none" stroke="#f59e0b" stroke-width="1.25"/>');
  if (dS) out.push('<path d="'+dS+'" fill="none" stroke="#8b5cf6" stroke-width="1.25"/>');
  out.push('<text x="'+(lPad+2)+'" y="'+(smTop+8)+'" font-size="8.4" font-weight="700" fill="'+T.axis+'">SM <tspan fill="#8b5cf6">'+(ch.str??"-")+'</tspan> / <tspan fill="#f59e0b">'+(ch.mtr??"-")+'</tspan></text>');
  // RS pane
  out.push('<line x1="'+lPad+'" y1="'+(rsTop-4)+'" x2="'+(W-rPad)+'" y2="'+(rsTop-4)+'" stroke="'+T.grid+'" stroke-width="0.8"/>');
  let rMn=Infinity, rMx=-Infinity;
  for (const b of bars) {{
    if (b[13]!==null) {{ if (b[13]<rMn) rMn=b[13]; if (b[13]>rMx) rMx=b[13]; }}
    if (b[14]!==null) {{ if (b[14]<rMn) rMn=b[14]; if (b[14]>rMx) rMx=b[14]; }}
  }}
  if (isFinite(rMn) && rMx>rMn) {{
    const rp=(rMx-rMn)*0.1; rMn-=rp; rMx+=rp;
    const yr = v => rsTop + (rMx-v)/(rMx-rMn)*rsH;
    let dR="", dR5="";
    for (let i=0;i<n;i++) {{
      if (bars[i][13]!==null) dR+=(dR?"L":"M")+cx(i).toFixed(1)+","+yr(bars[i][13]).toFixed(1);
      if (bars[i][14]!==null) dR5+=(dR5?"L":"M")+cx(i).toFixed(1)+","+yr(bars[i][14]).toFixed(1);
    }}
    if (dR5) out.push('<path d="'+dR5+'" fill="none" stroke="#ef4444" stroke-width="1.2"/>');
    if (dR) out.push('<path d="'+dR+'" fill="none" stroke="#10b981" stroke-width="1.2"/>');
    out.push('<text x="'+(lPad+2)+'" y="'+(rsTop+8)+'" font-size="8.4" font-weight="700" fill="'+T.axis+'">RS/NIFTY <tspan fill="#10b981">'+(ch.rs??"-")+'</tspan> · SMA50 <tspan fill="#ef4444">'+(ch.rs50??"-")+'</tspan></text>');
  }}
  out.push('</svg>');
  return out.join("");
}}

function movePop(x, y) {{
  const pt = toParentPt(x, y);
  const vw = pWin.innerWidth || window.innerWidth;
  const vh = pWin.innerHeight || window.innerHeight;
  const pw = pop.offsetWidth || 540, ph = pop.offsetHeight || 320;
  let l = pt.x + 16; if (l + pw > vw - 8) l = pt.x - pw - 16;
  if (l < 8) l = 8;
  let top = pt.y - ph * 0.35; if (top + ph > vh - 8) top = vh - ph - 8;
  if (top < 8) top = 8;
  pop.style.left = l + "px"; pop.style.top = top + "px";
}}

document.querySelectorAll(".sym-cell").forEach(td => {{
  const tr = td.closest("tr.rf-row");
  const rid = tr ? tr.dataset.rid : "";
  const tvAttr = td.dataset.tv || "";
  let _touchT = 0;
  td.addEventListener("mouseenter", e => {{
    if ((Date.now() - _touchT) < 700 || pWin.__rfResizing || pWin.__rfInteracting) return;
    const d = DATA[rid]; if (!d) return;
    pWin.__rfOverTrigger = true; cancelHidePop();
    showLwcPop(d, CHARTS[rid], tvAttr || d.tv, e.clientX, e.clientY, false);
  }});
  td.addEventListener("mouseleave", () => {{
    pWin.__rfOverTrigger = false;
    scheduleHidePop(420);
  }});
  td.addEventListener("touchend", e => {{
    _touchT = Date.now();
    const d = DATA[rid]; if (!d) return;
    e.preventDefault();
    const now = Date.now();
    const baseSym = String(d.name || "").split(" ")[0].trim();
    if (td.dataset.lt && (now - Number(td.dataset.lt)) < 380) {{
      td.dataset.lt = ""; openInInspector(baseSym); return;
    }}
    td.dataset.lt = String(now);
    const t0 = (e.changedTouches && e.changedTouches[0]) || {{ clientX: 200, clientY: 200 }};
    showLwcPop(d, CHARTS[rid], tvAttr || d.tv, t0.clientX, t0.clientY, true);
  }});
  td.addEventListener("dblclick", e => {{
    e.preventDefault(); e.stopPropagation();
    const d = DATA[rid] || {{}};
    const baseSym = String(d.name || ((td.querySelector(".sym-name") || td).textContent || "")).split(" ")[0].trim();
    if (baseSym) openInInspector(baseSym);
  }});
}});
{_SELECTION_AND_CTX_JS}
</script></body></html>"""


# =====================================================================
# HAWKEYE INTERACTIVE TABLE (Hover Symbol -> CE · SPOT · PE 3-Leg Chart!)
# =====================================================================
def _build_hawkeye_table_html(
    rows: List[Dict[str, Any]],
    fo_candles: Dict[str, pd.DataFrame],
    sp_candles: Dict[str, pd.DataFrame],
    cfg: Dict[str, Any],
    df_bench: Optional[pd.DataFrame],
    t: Dict[str, str],
    max_rows_charts: int = 80,
) -> str:
    if not rows:
        return f"<div style='padding:18px;color:{t['muted']};font-size:0.86rem;text-align:center;'>No HawkEye rows available.</div>"

    bench_ts_ns = _ts_to_epoch_ns(df_bench["timestamp"]) if (df_bench is not None and not df_bench.empty) else None
    bench_close = df_bench["close"].to_numpy(dtype=float) if (df_bench is not None and not df_bench.empty) else None
    ltp_cache = load_ltp_cache()
    key_col = _key_field(st.session_state.get("api_provider", "Upstox"))

    pop_data: Dict[str, Any] = {}
    chart_data: Dict[str, Any] = {}
    body_rows: List[str] = []

    cf = cfg.get("cols", {})
    show_tv = bool(cf.get("tv_scrip", True))
    show_tp = bool(cf.get("tp_scrip", True))
    show_brk = bool(cf.get("broker_scrip", False))
    n_sc = int(show_tv) + int(show_tp) + int(show_brk)

    def _sc_tds(rec: Dict[str, Any]) -> str:
        parts: List[str] = []
        if show_tv:
            tv_v = str(rec.get("Tradingview Scrip", "") or "")
            parts.append(f'<td class="tv-cell" data-tv="{html_lib.escape(tv_v.rstrip(",").strip())}" title="Right-click for TradingView chart / copy">{html_lib.escape(tv_v) or "—"}</td>')
        if show_tp:
            parts.append(f'<td class="scrip-cell">{html_lib.escape(str(rec.get("Trade Point Scrip", "") or "")) or "—"}</td>')
        if show_brk:
            parts.append(f'<td class="scrip-cell">{html_lib.escape(str(rec.get("Broker Scrip", "") or "")) or "—"}</td>')
        return "".join(parts)

    def _sc_ths() -> str:
        parts: List[str] = []
        if show_tv:
            parts.append("<th>TV Scrip</th>")
        if show_tp:
            parts.append("<th>TP Scrip</th>")
        if show_brk:
            parts.append("<th>Broker Scrip</th>")
        return "".join(parts)

    def _sc_badge(rec: Dict[str, Any]) -> str:
        sc = int(rec.get("Score", 0) or 0)
        gr = str(rec.get("Grade", "—"))
        if gr == "A+":
            bar_c, bg, tx = "#10b981", t["green_bg"], t["green_txt"]
        elif gr == "A":
            bar_c, bg, tx = "#0ea5e9", "rgba(14,165,233,0.09)", t["kpi_blue"]
        elif gr == "B":
            bar_c, bg, tx = "#f59e0b", t["amber_bg"], t["amber_txt"]
        else:
            return f'<span class="muted">{gr} {sc if sc else ""}</span>'
        return f'<div class="sc-wrap"><span class="pill" style="background:{bg};color:{tx};">{gr} {sc}</span><div class="sc-track"><div class="sc-fill" style="width:{sc}%;background:{bar_c};"></div></div></div>'

    def _su_cell(rec: Dict[str, Any], leg: str, rid: str) -> str:
        su = str(rec.get("Setup", "—"))
        if "▲" in su:
            bg, tx = t["green_bg"], t["green_txt"]
        elif "▼" in su:
            bg, tx = t["red_bg"], t["red_txt"]
        else:
            bg, tx = "transparent", t["muted"]
        return f'<td class="he-leg" data-rid="{rid}" data-leg="{leg}" style="background:{bg};color:{tx};font-weight:700;">{html_lib.escape(su)}</td>'

    def _pct_cell(rec: Dict[str, Any], leg: str, rid: str) -> str:
        pv = rec.get("% CHG")
        if pv is None or (isinstance(pv, float) and math.isnan(pv)):
            return f'<td class="num muted he-leg" data-rid="{rid}" data-leg="{leg}">—</td>'
        pf = float(pv)
        col = t["kpi_green"] if pf > 0 else (t["kpi_red"] if pf < 0 else t["muted"])
        return f'<td class="num he-leg" data-rid="{rid}" data-leg="{leg}" style="color:{col};font-weight:700;">{pf:+.2f}%</td>'

    for idx, item in enumerate(rows):
        sym = str(item["sym"])
        ce, sp, pe = item["ce"], item["sp"], item["pe"]
        rid = f"he_{idx}"
        tv_sym = str(sp.get("Tradingview Scrip", f"NSE:{sym},")).rstrip(",")

        def _leg_info(rec: Dict[str, Any], fallback_lbl: str) -> Dict[str, Any]:
            ltp_v = float(rec.get("LTP", 0.0) or 0.0)
            pct_v = float(rec.get("% CHG", 0.0) or 0.0)
            return {
                "title": fallback_lbl,
                "sym": sym,
                "tv": str(rec.get("Tradingview Scrip", tv_sym) or tv_sym).rstrip(",").strip(),
                "ltp": f"₹{ltp_v:,.2f}" if ltp_v > 0 else "—",
                "pct": f"{pct_v:+.2f}%" if ltp_v > 0 else "—",
                "pctColor": t["kpi_green"] if pct_v > 0 else (t["kpi_red"] if pct_v < 0 else t["muted"]),
                "grade": str(rec.get("Grade", "—")),
                "score": int(rec.get("Score", 0) or 0),
                "setup": str(rec.get("Setup", "—")),
                "ribbon": str(rec.get("Ribbon", "—")),
                "reasons": str(rec.get("Reasons", "")),
                "marShort": rec.get("mar_short", []),
                "marLong": rec.get("mar_long", []),
            }

        ce_strk = f"{float(ce['StrikePrice']):g} CE" if ce.get("StrikePrice") is not None else "ATM CE"
        pe_strk = f"{float(pe['StrikePrice']):g} PE" if pe.get("StrikePrice") is not None else "ATM PE"
        pop_data[rid] = {
            "sym": sym,
            "ce": _leg_info(ce, f"{sym} {ce_strk}"),
            "sp": _leg_info(sp, f"{sym} SPOT"),
            "pe": _leg_info(pe, f"{sym} {pe_strk}"),
        }

        if idx < max_rows_charts:
            ce_k = str(ce.get(key_col, "") or "")
            pe_k = str(pe.get(key_col, "") or "")
            df_ce = fo_candles.get(ce_k)
            df_pe = fo_candles.get(pe_k)
            df_sp = sp_candles.get(sym)
            entry: Dict[str, Any] = {}
            _he_bars = max(60, min(180, int(cfg.get("chart_bars", 160))))
            if df_ce is not None and not df_ce.empty:
                entry["ce"] = build_hover_chart_data(df_ce, bench_ts_ns, bench_close, tf_label=cfg["scan_tf"], ma_type=cfg["ma_type"], max_bars=_he_bars, live_ltp=ltp_cache.get(ce_k))
            if df_sp is not None and not df_sp.empty:
                entry["sp"] = build_hover_chart_data(df_sp, bench_ts_ns, bench_close, tf_label=cfg["scan_tf"], ma_type=cfg["ma_type"], max_bars=_he_bars, live_ltp=ltp_cache.get(str(sp.get(key_col, ""))))
            if df_pe is not None and not df_pe.empty:
                entry["pe"] = build_hover_chart_data(df_pe, bench_ts_ns, bench_close, tf_label=cfg["scan_tf"], ma_type=cfg["ma_type"], max_bars=_he_bars, live_ltp=ltp_cache.get(pe_k))
            if entry:
                chart_data[rid] = entry

        rs_v = sp.get("RS vs 50%")
        if rs_v is not None and not (isinstance(rs_v, float) and math.isnan(rs_v)):
            rs_bg, rs_tx = (t["green_bg"], t["green_txt"]) if sp.get("rs_bull") else (t["red_bg"], t["red_txt"])
            rs_arr = " ↑" if sp.get("rs_rising") else " ↓"
            rs_td = f'<td class="num" style="background:{rs_bg};color:{rs_tx};font-weight:700;">{float(rs_v):+.2f}%{rs_arr}</td>'
        else:
            rs_td = '<td class="num muted">—</td>'

        sp_rb = str(sp.get("Ribbon", "—"))
        rb_bg, rb_tx = (t["violet_bg"], t["violet_txt"]) if sp_rb == "SQUEEZE" else ((t["green_bg"], t["green_txt"]) if ("BULL" in sp_rb or "▲" in sp_rb) else ((t["red_bg"], t["red_txt"]) if ("BEAR" in sp_rb or "▼" in sp_rb) else ("transparent", t["muted"])))
        body_rows.append(
            f'<tr>'
            f'<td class="sym-cell he-all" data-rid="{rid}" data-tv="{html_lib.escape(tv_sym)}" title="Hover for CE · SPOT · PE 3-panel chart · Right-click for TradingView"><span class="sym-name">{html_lib.escape(sym)}</span> <span class="eye">👁</span></td>'
            f'{_su_cell(ce, "ce", rid)}'
            f'<td class="he-leg" data-rid="{rid}" data-leg="ce">{_sc_badge(ce)}</td>'
            f'{_pct_cell(ce, "ce", rid)}'
            f'{_sc_tds(ce)}'
            f'<td class="he-leg" data-rid="{rid}" data-leg="sp" style="text-align:center;">{_mini_ribbon_svg(sp.get("mar_short", []), sp.get("mar_long", []))}</td>'
            f'{_su_cell(sp, "sp", rid)}'
            f'<td class="he-leg" data-rid="{rid}" data-leg="sp">{_sc_badge(sp)}</td>'
            f'<td class="he-leg" data-rid="{rid}" data-leg="sp" style="background:{rb_bg};color:{rb_tx};font-weight:700;">{html_lib.escape(sp_rb)}</td>'
            f'{_pct_cell(sp, "sp", rid)}'
            f'{rs_td}'
            f'{_sc_tds(sp)}'
            f'{_su_cell(pe, "pe", rid)}'
            f'<td class="he-leg" data-rid="{rid}" data-leg="pe">{_sc_badge(pe)}</td>'
            f'{_pct_cell(pe, "pe", rid)}'
            f'{_sc_tds(pe)}'
            f'</tr>'
        )

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
body {{ margin: 0; padding: 0; background: transparent; color: {t['text']}; }}
.wrap {{ width: 100%; overflow-x: auto; border: 1px solid {t['border']}; border-radius: 10px; background: {t['surface']}; box-shadow: 0 1px 3px rgba(15,23,42,0.06); }}
table.he {{ width: 100%; border-collapse: collapse; font-size: 11.4px; }}
table.he thead tr.grp th {{ text-align: center; font-size: 10px; letter-spacing: 0.05em; padding: 5px 6px; border-bottom: 1px solid {t['border']}; }}
table.he thead th {{
  position: sticky; top: 0; z-index: 2;
  background: {t['tbl_head']}; color: {t['tbl_head_txt']};
  padding: 6px 6px; text-align: left; font-weight: 700; font-size: 10.2px;
  text-transform: uppercase; white-space: nowrap; border-bottom: 1px solid {t['border']};
  cursor: pointer; user-select: none; -webkit-user-select: none;
}}
table.he tbody td {{
  padding: 5.5px 6px; border-bottom: 1px solid {t['border']}; white-space: nowrap;
  font-variant-numeric: tabular-nums; user-select: none; -webkit-user-select: none; cursor: default;
}}
table.he tbody td.cell-sel {{
  box-shadow: inset 0 0 0 9999px rgba(37, 99, 235, 0.14) !important;
}}
table.he tbody td.cell-anchor {{
  outline: 2px solid #2563eb;
  outline-offset: -2px;
}}
table.he tbody tr:hover {{ background: {t['row_hover']}; }}
.sym-name {{ font-weight: 800; color: {t['text']}; }}
.sym-cell {{ cursor: default; }}
.tv-cell {{ font-size: 10.6px; color: {t['kpi_blue']}; font-weight: 600; cursor: context-menu; }}
.scrip-cell {{ font-size: 10.6px; color: {t['muted']}; font-weight: 600; }}
.he-leg {{ cursor: pointer; }}
.eye {{ font-size: 10px; opacity: 0.55; }}
.num {{ text-align: right; }}
.muted {{ color: {t['muted']}; }}
.pill {{ display: inline-block; padding: 1.5px 6px; border-radius: 999px; font-weight: 800; font-size: 10.2px; }}
.sc-wrap {{ display: flex; flex-direction: column; gap: 2px; min-width: 52px; }}
.sc-track {{ width: 100%; height: 3px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; }}
.sc-fill {{ height: 100%; border-radius: 999px; }}
#he-pop {{
  display: none; position: fixed; z-index: 9999; pointer-events: none;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px;
  box-shadow: 0 22px 48px rgba(0,0,0,0.34); padding: 10px; color: {t['text']}; max-width: 98vw;
}}
.tri-grid {{ display: flex; gap: 8px; align-items: flex-start; }}
.leg-card {{ border: 1px solid {t['border']}; border-radius: 9px; padding: 6px; background: {t['chart_bg']}; }}
.leg-hdr {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-bottom: 4px; font-size: 11px; }}
.leg-title {{ font-weight: 800; }}
.leg-sub {{ font-size: 10px; color: {t['muted']}; font-weight: 600; }}
.pop-tbls {{ display: flex; gap: 6px; }}
table.mar {{ border-collapse: separate; border-spacing: 0; font-size: 10.2px; border: 1px solid {t['border']}; border-radius: 8px; overflow: hidden; min-width: 114px; }}
table.mar th {{ background: {t['tbl_head']}; color: {t['tbl_head_txt']}; padding: 3.5px 6px; font-weight: 800; white-space: nowrap; text-align: left; font-size: 9.8px; }}
table.mar td {{ padding: 3px 5.5px; border-bottom: 1px solid {t['border']}; white-space: nowrap; font-variant-numeric: tabular-nums; line-height: 1.25; }}
table.mar tbody tr:last-child td {{ border-bottom: none; }}
table.mar tr.is-ltp td {{ background: rgba(37,99,235,0.08); color: #1d4ed8; font-weight: 800; }}
table.mar tr.is-brk td {{ background: rgba(245,158,11,0.08); }}
table.mar tr.is-m5 td {{ background: rgba(16,185,129,0.07); }}
table.mar tr.is-m5-dn td {{ background: rgba(100,116,139,0.06); }}
.mar-bar-wrap {{ width: 28px; height: 5px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; display: inline-block; vertical-align: middle; margin: 0 2px; }}
.mar-bar {{ height: 100%; border-radius: 999px; }}
.mar-tag {{ font-size: 8.6px; font-weight: 800; padding: 1px 4px; border-radius: 999px; margin-left: 3px; vertical-align: middle; }}
.mar-lbl {{ text-align: left; font-weight: 700; color: {t['text']}; }}
.mar-val {{ text-align: right; font-weight: 700; }}
#he-ctx {{
  display: none; position: fixed; z-index: 10000;
  background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 8px;
  box-shadow: 0 12px 28px rgba(0,0,0,0.28); padding: 4px; min-width: 185px;
}}
#he-ctx a, #he-ctx button {{
  display: block; width: 100%; text-align: left; background: transparent; border: none;
  padding: 7px 10px; font-size: 12px; font-weight: 600; color: {t['text']}; text-decoration: none; cursor: pointer; border-radius: 6px;
}}
#he-ctx a:hover, #he-ctx button:hover {{ background: {t['row_hover']}; }}
.ctx-hdr {{ font-size: 10.5px; font-weight: 700; color: {t['muted']}; padding: 5px 10px 3px; border-bottom: 1px solid {t['border']}; margin-bottom: 2px; }}
</style></head><body>
<div class="wrap"><table class="he"><thead>
<tr class="grp">
  <th></th>
  <th colspan="{3 + n_sc}" style="background:rgba(16,185,129,0.08);color:{t['green_txt']};">📈 ATM CALL (CE)</th>
  <th colspan="{6 + n_sc}" style="background:rgba(59,130,246,0.07);color:{t['kpi_blue']};">🎯 SPOT</th>
  <th colspan="{3 + n_sc}" style="background:rgba(239,68,68,0.08);color:{t['red_txt']};">📉 ATM PUT (PE)</th>
</tr>
<tr>
  <th>Symbol</th>
  <th>Setup</th><th>Score</th><th>%</th>{_sc_ths()}
  <th>Visual</th><th>Setup</th><th>Score</th><th>Ribbon</th><th>%</th><th>RS50%</th>{_sc_ths()}
  <th>Setup</th><th>Score</th><th>%</th>{_sc_ths()}
</tr>
</thead><tbody>{"".join(body_rows)}</tbody></table></div>
<script>
const OWNER_ID = "hawkeye";
const DATA = {json.dumps(pop_data)};
const CHARTS = {json.dumps(chart_data)};
const SCAN_TF = {json.dumps(str(cfg['scan_tf']))};
{build_chart_cfg_js(cfg)}
const T = {{ bg: {json.dumps(t['chart_bg'])}, grid: {json.dumps(t['chart_grid'])}, axis: {json.dumps(t['chart_axis'])} }};
const PORTAL_CSS = {json.dumps(get_portal_css(t))};
const pWin = (() => {{
  try {{
    if (window.parent && window.parent !== window && window.parent.document && window.parent.document.body) return window.parent;
  }} catch (err) {{}}
  return window;
}})();
const pDoc = pWin.document;
let pStyle = pDoc.getElementById("rf-global-portal-css");
if (!pStyle) {{ pStyle = pDoc.createElement("style"); pStyle.id = "rf-global-portal-css"; pDoc.head.appendChild(pStyle); }}
pStyle.textContent = PORTAL_CSS;
let pop = pDoc.getElementById("rf-global-pop");
if (!pop) {{ pop = pDoc.createElement("div"); pop.id = "rf-global-pop"; pDoc.body.appendChild(pop); }}
let ctx = pDoc.getElementById("rf-global-ctx");
if (!ctx) {{ ctx = pDoc.createElement("div"); ctx.id = "rf-global-ctx"; pDoc.body.appendChild(ctx); }}
if (!pWin.__rfCtxDismissBound) {{
  pWin.__rfCtxDismissBound = true;
  pDoc.addEventListener("click", ev => {{ if (!ctx.contains(ev.target)) ctx.style.display = "none"; }});
}}
function toParentPt(x, y) {{
  if (pWin === window) return {{ x, y }};
  try {{
    const fe = window.frameElement;
    if (fe) {{ const r = fe.getBoundingClientRect(); return {{ x: r.left + x, y: r.top + y }}; }}
  }} catch (err) {{}}
  return {{ x, y }};
}}
function esc(s) {{ return String(s ?? "").replace(/[&<>"']/g, m => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m])); }}
{HOVER_PORTAL_JS}

function renderMar(rows, title) {{
  if (!rows || !rows.length) return "";
  const maRows = rows.filter(r => !r.is_ltp);
  const maxAbs = Math.max(0.25, ...maRows.map(r => Math.abs(Number(r.pct) || 0)));
  const bullBrks = maRows.filter(r => r.broken).length;
  const bearBrks = maRows.filter(r => r.bear_broken).length;
  const isBearDom = bearBrks < bullBrks;
  const isClean = bullBrks === 0 || bearBrks === 0;
  const ordTxt = bullBrks === 0 ? "BULL ▲" : (bearBrks === 0 ? "BEAR ▼" : "MIX");
  const ordBg = bullBrks === 0 ? "rgba(16,185,129,0.10)" : (bearBrks === 0 ? "rgba(239,68,68,0.10)" : "rgba(245,158,11,0.11)");
  const ordCol = bullBrks === 0 ? "#059669" : (bearBrks === 0 ? "#dc2626" : "#b45309");
  const ltpRank = rows.findIndex(r => r.is_ltp) + 1;

  let h = '<table class="mar ' + (title.indexOf("Long") >= 0 ? "mar-long" : "mar-short") + '"><thead><tr><th colspan="3" style="white-space:nowrap;">' +
    esc(title) +
    '<span class="mar-tag" style="background:' + ordBg + ';color:' + ordCol + ';">' + ordTxt + '</span>' +
    '</th></tr></thead><tbody>';
  for (const r of rows) {{
    if (r.is_ltp) {{
      h += '<tr class="is-ltp"><td class="mar-lbl">LTP</td><td style="text-align:center;font-size:9px;color:#1d4ed8;">#' + ltpRank + '/' + rows.length + '</td><td class="mar-val">' + Number(r.val).toFixed(1) + '</td></tr>';
      continue;
    }}
    const p = Number(r.pct) || 0;
    const isBrk = !isClean && (isBearDom ? r.bear_broken : r.broken);
    const cls = isBrk ? "is-brk" : (r.period === 5 ? (p >= 0 ? "is-m5" : "is-m5-dn") : "");
    const barW = Math.min(100, Math.round(Math.abs(p) / maxAbs * 100));
    const barCol = p >= 0 ? "#10b981" : "#ef4444";
    const pctCol = p >= 0 ? "#059669" : "#dc2626";
    const dot = r.period === 5 ? ' <span style="color:' + barCol + ';font-size:8px;">●</span>' : (isBrk ? ' <span style="color:#d97706;font-size:8.5px;">!</span>' : '');
    h += '<tr class="' + cls + '">' +
      '<td class="mar-lbl">' + esc(r.label) + dot + '</td>' +
      '<td><span class="mar-bar-wrap"><span class="mar-bar" style="display:block;width:' + barW + '%;background:' + barCol + ';"></span></span></td>' +
      '<td class="mar-val" style="color:' + pctCol + ';">' + (p >= 0 ? "+" : "") + p.toFixed(2) + '%</td>' +
    '</tr>';
  }}
  return h + '</tbody></table>';
}}

function renderSvg(ch, W, H) {{
  if (!ch || !ch.bars || ch.bars.length < 3) return '<div style="width:'+W+'px;height:'+H+'px;display:flex;align-items:center;justify-content:center;color:'+T.axis+';font-size:10px;">No candles loaded</div>';
  const bars = ch.bars, n = bars.length;
  const lPad = 5, rPad = 42, pw = W - lPad - rPad;
  const pTop = 14, pH = Math.round(H * 0.52), smTop = pTop + pH + 8, smH = Math.round(H * 0.16), rsTop = smTop + smH + 7, rsH = H - rsTop - 10;
  const step = pw / n, cx = i => lPad + (i + 0.5) * step;
  let lo = Infinity, hi = -Infinity;
  for (const b of bars) {{
    if (b[3] > hi) hi = b[3]; if (b[4] < lo) lo = b[4];
    for (const v of (b[6] || [])) if (v !== null) {{ if (v > hi) hi = v; if (v < lo) lo = v; }}
    for (const v of (b[7] || [])) if (v !== null) {{ if (v > hi) hi = v; if (v < lo) lo = v; }}
  }}
  if (!isFinite(lo) || hi <= lo) return "";
  const pad = (hi - lo) * 0.06; lo -= pad; hi += pad;
  const yp = v => pTop + (hi - v) / (hi - lo) * pH;
  const sCol = ["#93c5fd","#60a5fa","#3b82f6","#2563eb","#1d4ed8","#1e40af"];
  const lCol = ["#cbd5e1","#94a3b8","#64748b","#475569","#334155","#1e293b"];
  const out = ['<svg width="'+W+'" height="'+H+'" style="background:'+T.bg+';border-radius:6px;display:block;">'];
  for (let g = 0; g <= 2; g++) {{
    const y = pTop + pH/2*g, val = hi - (hi-lo)/2*g;
    out.push('<line x1="'+lPad+'" y1="'+y.toFixed(1)+'" x2="'+(W-rPad)+'" y2="'+y.toFixed(1)+'" stroke="'+T.grid+'" stroke-width="0.6"/>');
    out.push('<text x="'+(W-rPad+3)+'" y="'+(y+3).toFixed(1)+'" font-size="7.8" fill="'+T.axis+'">'+val.toFixed(1)+'</text>');
  }}
  for (let k = 0; k < 6; k++) {{
    let d = "";
    for (let i = 0; i < n; i++) {{ const v = bars[i][7]?bars[i][7][k]:null; if (v!==null) d+=(d?"L":"M")+cx(i).toFixed(1)+","+yp(v).toFixed(1); }}
    if (d) out.push('<path d="'+d+'" fill="none" stroke="'+lCol[k]+'" stroke-opacity="0.72" stroke-width="0.85"/>');
  }}
  for (let k = 0; k < 6; k++) {{
    let d = "";
    for (let i = 0; i < n; i++) {{ const v = bars[i][6]?bars[i][6][k]:null; if (v!==null) d+=(d?"L":"M")+cx(i).toFixed(1)+","+yp(v).toFixed(1); }}
    if (d) out.push('<path d="'+d+'" fill="none" stroke="'+sCol[k]+'" stroke-opacity="0.9" stroke-width="0.95"/>');
  }}
  const cw = Math.max(1.5, step * 0.56);
  for (let i = 0; i < n; i++) {{
    const [,,o,h,l,c] = bars[i], col = c>=o?"#10b981":"#ef4444", x = cx(i);
    out.push('<line x1="'+x.toFixed(1)+'" y1="'+yp(h).toFixed(1)+'" x2="'+x.toFixed(1)+'" y2="'+yp(l).toFixed(1)+'" stroke="'+col+'" stroke-width="0.8"/>');
    const y1 = yp(Math.max(o,c)), y2 = yp(Math.min(o,c));
    out.push('<rect x="'+(x-cw/2).toFixed(1)+'" y="'+y1.toFixed(1)+'" width="'+cw.toFixed(1)+'" height="'+Math.max(1,y2-y1).toFixed(1)+'" fill="'+col+'"/>');
  }}
  // SM pane
  const ys = v => smTop + (100 - v)/100 * smH;
  out.push('<line x1="'+lPad+'" y1="'+(smTop-3)+'" x2="'+(W-rPad)+'" y2="'+(smTop-3)+'" stroke="'+T.grid+'" stroke-width="0.6"/>');
  let dS="", dM="";
  for (let i = 0; i < n; i++) {{
    if (bars[i][11]!==null) dS+=(dS?"L":"M")+cx(i).toFixed(1)+","+ys(bars[i][11]).toFixed(1);
    if (bars[i][12]!==null) dM+=(dM?"L":"M")+cx(i).toFixed(1)+","+ys(bars[i][12]).toFixed(1);
  }}
  if (dM) out.push('<path d="'+dM+'" fill="none" stroke="#f59e0b" stroke-width="1.1"/>');
  if (dS) out.push('<path d="'+dS+'" fill="none" stroke="#8b5cf6" stroke-width="1.1"/>');
  out.push('<text x="'+(lPad+2)+'" y="'+(smTop+7)+'" font-size="7.5" font-weight="700" fill="'+T.axis+'">SM <tspan fill="#8b5cf6">'+(ch.str??"-")+'</tspan>/<tspan fill="#f59e0b">'+(ch.mtr??"-")+'</tspan></text>');
  // RS pane
  let rMn=Infinity, rMx=-Infinity;
  for (const b of bars) {{
    if (b[13]!==null) {{ if (b[13]<rMn) rMn=b[13]; if (b[13]>rMx) rMx=b[13]; }}
    if (b[14]!==null) {{ if (b[14]<rMn) rMn=b[14]; if (b[14]>rMx) rMx=b[14]; }}
  }}
  if (isFinite(rMn) && rMx>rMn) {{
    const rp=(rMx-rMn)*0.1; rMn-=rp; rMx+=rp;
    const yr = v => rsTop + (rMx-v)/(rMx-rMn)*rsH;
    out.push('<line x1="'+lPad+'" y1="'+(rsTop-3)+'" x2="'+(W-rPad)+'" y2="'+(rsTop-3)+'" stroke="'+T.grid+'" stroke-width="0.6"/>');
    let dR="", dR5="";
    for (let i=0;i<n;i++) {{
      if (bars[i][13]!==null) dR+=(dR?"L":"M")+cx(i).toFixed(1)+","+yr(bars[i][13]).toFixed(1);
      if (bars[i][14]!==null) dR5+=(dR5?"L":"M")+cx(i).toFixed(1)+","+yr(bars[i][14]).toFixed(1);
    }}
    if (dR5) out.push('<path d="'+dR5+'" fill="none" stroke="#ef4444" stroke-width="1.05"/>');
    if (dR) out.push('<path d="'+dR+'" fill="none" stroke="#10b981" stroke-width="1.05"/>');
    out.push('<text x="'+(lPad+2)+'" y="'+(rsTop+7)+'" font-size="7.5" font-weight="700" fill="'+T.axis+'">RS50</text>');
  }}
  out.push('</svg>');
  return out.join("");
}}

function movePop(x, y) {{
  const pt = toParentPt(x, y);
  const vw = pWin.innerWidth || window.innerWidth;
  const vh = pWin.innerHeight || window.innerHeight;
  const pw = pop.offsetWidth || 620, ph = pop.offsetHeight || 290;
  let l = pt.x + 14; if (l + pw > vw - 8) l = Math.max(8, vw - pw - 8);
  let top = pt.y - ph * 0.4; if (top + ph > vh - 8) top = vh - ph - 8;
  if (top < 8) top = 8;
  pop.style.left = l + "px"; pop.style.top = top + "px";
}}

function legCardHtml(info, ch, W, H, accent) {{
  return '<div class="leg-card" style="border-top:3px solid '+accent+';">' +
    '<div class="leg-hdr"><span class="leg-title">'+esc(info.title)+'</span><span class="leg-sub">'+esc(info.ltp)+' <span style="color:'+info.pctColor+';font-weight:800;">'+esc(info.pct)+'</span></span></div>' +
    '<div class="leg-sub" style="margin-bottom:4px;">'+esc(info.grade)+' · '+info.score+' · '+esc(info.setup)+' · '+esc(info.ribbon)+'</div>' +
    renderSvg(ch, W, H) +
  '</div>';
}}

document.querySelectorAll(".he-all").forEach(td => {{
  const rid = td.dataset.rid;
  let _tT = 0;
  td.addEventListener("mouseenter", e => {{
    if ((Date.now() - _tT) < 700 || pWin.__rfResizing || pWin.__rfInteracting) return;
    const d = DATA[rid], ch = CHARTS[rid] || {{}};
    if (!d) return;
    pWin.__rfOverTrigger = true; cancelHidePop();
    showTriLwcPop(d.sym, d, ch, e.clientX, e.clientY, false);
  }});
  td.addEventListener("mouseleave", () => {{ pWin.__rfOverTrigger = false; scheduleHidePop(420); }});
  td.addEventListener("dblclick", e => {{
    e.preventDefault(); e.stopPropagation();
    const d = DATA[rid]; if (d && d.sym) openInInspector(d.sym);
  }});
  td.addEventListener("touchend", e => {{
    _tT = Date.now();
    const d = DATA[rid], ch = CHARTS[rid] || {{}};
    if (!d) return;
    e.preventDefault();
    const now = Date.now();
    if (td.dataset.lt && (now - Number(td.dataset.lt)) < 380) {{ td.dataset.lt = ""; openInInspector(d.sym); return; }}
    td.dataset.lt = String(now);
    const t0 = (e.changedTouches && e.changedTouches[0]) || {{ clientX: 200, clientY: 200 }};
    showTriLwcPop(d.sym, d, ch, t0.clientX, t0.clientY, true);
  }});
}});

document.querySelectorAll(".he-leg").forEach(td => {{
  const rid = td.dataset.rid, leg = td.dataset.leg;
  td.addEventListener("mouseenter", e => {{
    if (pWin.__rfResizing || pWin.__rfInteracting) return;
    const d = DATA[rid], ch = CHARTS[rid] || {{}};
    if (!d || !d[leg]) return;
    pWin.__rfOverTrigger = true; cancelHidePop();
    const info = d[leg];
    const tvS = info.tv || (d.sp && d.sp.tv) || ("NSE:" + d.sym);
    showLwcPop({{ ...info, name: info.title, sym: d.sym }}, ch[leg], tvS, e.clientX, e.clientY, false);
  }});
  td.addEventListener("mouseleave", () => {{ pWin.__rfOverTrigger = false; scheduleHidePop(420); }});
  td.addEventListener("dblclick", e => {{
    e.preventDefault(); e.stopPropagation();
    const d = DATA[rid]; if (d && d.sym) openInInspector(d.sym);
  }});
}});
{_SELECTION_AND_CTX_JS}
</script></body></html>"""


def _render_auto_upload_box(default_seg: str, label: str, widget_key: str) -> None:
    """Q-Trendfilter-style instant auto-save Manual Upload (no extra Save button) with smart FO/CM detection."""
    session_key = f"_last_upload_{widget_key}"
    msg_key = f"_upload_msg_{widget_key}"
    with st.expander("Manual Upload", expanded=False):
        if msg_key in st.session_state:
            st.success(st.session_state.pop(msg_key))
        uploaded = st.file_uploader(
            label,
            type=["csv", "zip"],
            accept_multiple_files=True,
            key=widget_key,
        )
        if not uploaded:
            st.session_state.pop(session_key, None)
            return
        files = uploaded if isinstance(uploaded, list) else [uploaded]
        sig = tuple(getattr(f, "file_id", getattr(f, "name", "")) for f in files)
        if st.session_state.get(session_key) == sig:
            return
        raw, disp = process_uploaded_files(uploaded)
        if not raw:
            st.error("Could not read valid CSV data from the uploaded file.")
            return
        # Auto-detect FO vs CM using actual UDiFF row values (Sgmt / FinInstrmTp)
        target_seg = default_seg
        try:
            import io as _io
            _peek = pd.read_csv(_io.BytesIO(raw), nrows=5)
            if "Sgmt" in _peek.columns:
                _sgmts = _peek["Sgmt"].dropna().astype(str).str.upper().str.strip().unique().tolist()
                if "FO" in _sgmts:
                    target_seg = "FO"
                elif "CM" in _sgmts:
                    target_seg = "CM"
            elif "FinInstrmTp" in _peek.columns:
                _tps = _peek["FinInstrmTp"].dropna().astype(str).str.upper().str.strip().unique().tolist()
                if any(t_v in ("STF", "STO", "IDF", "IDO") for t_v in _tps):
                    target_seg = "FO"
                elif "STK" in _tps:
                    target_seg = "CM"
        except Exception:
            pass
        os.makedirs("data", exist_ok=True)
        with open(FILES["FO_Bhavcopy"] if target_seg == "FO" else FILES["CM_Bhavcopy"], "wb") as f:
            f.write(raw)
        save_meta(f"{target_seg}_Bhav", disp)
        st.session_state[session_key] = sig
        routed_note = f" (auto-detected as {target_seg})" if target_seg != default_seg else ""
        st.session_state[msg_key] = f"{target_seg} Bhavcopy updated from {disp}{routed_note}!"
        st.rerun()


# =====================================================================
# LEFT SIDEBAR: AUTH, DATA & THEME
# =====================================================================
def _render_left_sidebar(provider: str, access_token: str, creds: Dict[str, Any]) -> None:
    with st.sidebar:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:9px;margin-bottom:0.4rem;">{_ribbon_logo_svg(26)}'
            f'<span style="font-size:1.18rem;font-weight:800;letter-spacing:-0.02em;">Ribbon Filter</span></div>',
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown("#### 🔐 Broker Connection")
        p_idx = ["Upstox", "Definedge", "AliceBlue"].index(provider) if provider in ("Upstox", "Definedge", "AliceBlue") else 0
        sel_p = st.selectbox("Provider", ["Upstox", "Definedge", "AliceBlue"], index=p_idx, key="sel_broker_provider")
        if sel_p != provider:
            st.session_state["api_provider"] = sel_p
            creds["provider"] = sel_p
            save_api_creds(creds)
            st.rerun()

        if sel_p == "Upstox":
            tok_in = st.text_input("Access Token", value=access_token, type="password", key="inp_upstox_tok", placeholder="Paste daily Upstox token...")
            if st.button("Save Upstox Token", use_container_width=True, type="primary" if not access_token else "secondary"):
                st.session_state["upstox_token"] = tok_in.strip()
                creds.update({"provider": "Upstox", "upstox_token": tok_in.strip()})
                save_api_creds(creds)
                st.success("Saved for today!")
                st.rerun()
        elif sel_p == "Definedge":
            api_tok = st.text_input("API Token", value=creds.get("def_api_token", ""), key="inp_def_tok")
            api_sec = st.text_input("API Secret", value=creds.get("def_api_secret", ""), type="password", key="inp_def_sec")
            if st.button("1. Send OTP", use_container_width=True):
                otp_tok, msg = login_definedge_step1(api_tok, api_sec)
                if otp_tok:
                    st.session_state["def_otp_token"] = otp_tok
                    st.success(msg)
                else:
                    st.error(msg)
            otp_val = st.text_input("OTP", key="inp_def_otp")
            if st.button("2. Verify OTP", use_container_width=True):
                res, msg = login_definedge_step2(api_tok, api_sec, st.session_state.get("def_otp_token", ""), otp_val)
                if res:
                    st.session_state["definedge_session"] = res["api_session_key"]
                    st.session_state["definedge_ws_creds"] = res
                    creds.update({"provider": "Definedge", "definedge_session": res["api_session_key"], "definedge_ws_creds": res, "def_api_token": api_tok, "def_api_secret": api_sec})
                    save_api_creds(creds)
                    st.success("Definedge connected!")
                    st.rerun()
                else:
                    st.error(msg)
        else:
            ab_uid = st.text_input("User ID", value=creds.get("ab_user_id", ""), key="inp_ab_uid")
            ab_app = st.text_input("App Code", value=creds.get("ab_app_code", ""), key="inp_ab_app")
            ab_sec = st.text_input("API Secret", value=creds.get("ab_api_secret", ""), type="password", key="inp_ab_sec")
            if ab_app:
                st.link_button("Open AliceBlue Login", get_aliceblue_login_url(ab_app), use_container_width=True)
            ab_auth = st.text_input("Auth Code", key="inp_ab_auth")
            if st.button("Get Session", use_container_width=True):
                res, msg = login_aliceblue_get_session(ab_uid, ab_auth, ab_sec)
                if res:
                    st.session_state["aliceblue_session"] = res["user_session"]
                    creds.update({"provider": "AliceBlue", "aliceblue_session": res["user_session"], "ab_user_id": ab_uid, "ab_app_code": ab_app, "ab_api_secret": ab_sec})
                    save_api_creds(creds)
                    st.success("AliceBlue connected!")
                    st.rerun()
                else:
                    st.error(msg)

        st.markdown("---")
        st.markdown("#### 🗂️ Data Files")
        meta = load_meta()
        fo_ok = os.path.exists(FILES["FO_Bhavcopy"])
        cm_ok = os.path.exists(FILES["CM_Bhavcopy"])
        nse_ok = bool(meta.get("NSE_JSON"))
        _ok_svg = (
            '<span class="rf-ok-badge"><svg viewBox="0 0 12 12">'
            '<path d="M2.4 6.2L4.9 8.7L9.6 3.5" fill="none" stroke="#ffffff" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
        )
        _warn_dot = '<span style="color:#d97706;font-size:0.78rem;margin-left:5px;">●</span>'
        st.markdown(
            f'<div class="rf-data-row"><span>NSE.json</span><span><b>{html_lib.escape(str(meta.get("NSE_JSON", "Missing")))}</b>{_ok_svg if nse_ok else _warn_dot}</span></div>'
            f'<div class="rf-data-row"><span>FO Bhav</span><span><b>{html_lib.escape(str(meta.get("FO_Bhav", "Missing")))}</b>{_ok_svg if fo_ok else _warn_dot}</span></div>'
            f'<div class="rf-data-row" style="margin-bottom:6px;"><span>CM Bhav</span><span><b>{html_lib.escape(str(meta.get("CM_Bhav", "Missing")))}</b>{_ok_svg if cm_ok else _warn_dot}</span></div>',
            unsafe_allow_html=True,
        )

        # Dynamic sleek tick mark CSS on loaded Options / Spot checkboxes
        _chk_ok_sels = []
        if fo_ok:
            _chk_ok_sels.append(".st-key-rf_chk_fo_uploads label p")
        if cm_ok:
            _chk_ok_sels.append(".st-key-rf_chk_cm_uploads label p")
        if _chk_ok_sels:
            _p_sel = ", ".join(_chk_ok_sels)
            _a_sel = ", ".join(f"{s}::after" for s in _chk_ok_sels)
            st.markdown(
                f"""<style>
                {_p_sel} {{ display: inline-flex !important; align-items: center !important; gap: 7px !important; font-weight: 600 !important; }}
                {_a_sel} {{
                    content: "";
                    display: inline-block;
                    width: 16px;
                    height: 16px;
                    border-radius: 999px;
                    background:
                        url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12'%3E%3Cpath d='M2.4 6.2L4.9 8.7L9.6 3.5' fill='none' stroke='%23ffffff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/10px 10px no-repeat,
                        linear-gradient(135deg, #34d399 0%, #059669 100%);
                    box-shadow: 0 2px 7px rgba(16, 185, 129, 0.42);
                    flex-shrink: 0;
                }}
                </style>""",
                unsafe_allow_html=True,
            )

        if st.button("🔄 Update NSE.json", use_container_width=True):
            with st.spinner("Downloading NSE.json..."):
                ok, msg = download_nse_json()
                (st.success if ok else st.error)(msg)

        today_ist = get_ist_now().date()
        default_bhav_date = today_ist - timedelta(days=1)

        # Q-Trendfilter style clean separate Options / Spot Bhavcopy controls
        show_fo_up = st.checkbox(
            "Options",
            value=False,
            key="rf_chk_fo_uploads",
            help="F&O Bhavcopy — required for Options, HawkEye, and F&O Strike/Lot filtering in Inspector.",
        )
        if show_fo_up:
            fo_d, fo_b = st.columns([1.3, 1.0], vertical_alignment="center")
            fo_pick = fo_d.date_input("F&O Date", value=default_bhav_date, max_value=today_ist, key="rf_fo_pick_date", label_visibility="collapsed")
            if fo_b.button("📥 Fetch", key="rf_fetch_fo_btn", use_container_width=True):
                with st.spinner("Fetching F&O Bhavcopy..."):
                    _, raw, d_iso = fetch_single_nse_bhavcopy(fo_pick, segment="FO")
                if raw:
                    os.makedirs("data", exist_ok=True)
                    with open(FILES["FO_Bhavcopy"], "wb") as f:
                        f.write(raw)
                    save_meta("FO_Bhav", d_iso)
                    st.success(f"F&O Bhavcopy: {d_iso}")
                    st.rerun()
                else:
                    st.error("No F&O Bhavcopy found for that date.")
            with st.expander("Fetch F&O Date Range", expanded=False):
                fo_range = st.date_input(
                    "F&O Date Range",
                    value=(today_ist - timedelta(days=7), default_bhav_date),
                    max_value=today_ist,
                    key="rf_fo_range_pick",
                    label_visibility="collapsed",
                )
                if st.button("📥 Fetch F&O Range", key="rf_fetch_fo_rng_btn", use_container_width=True):
                    if isinstance(fo_range, (list, tuple)):
                        sd = fo_range[0]
                        ed = fo_range[1] if len(fo_range) > 1 else sd
                    else:
                        sd = ed = fo_range
                    with st.spinner(f"Fetching F&O ({sd} to {ed})..."):
                        raw, disp, err = fetch_nse_bhavcopy_range(sd, ed, segment="FO")
                    if raw:
                        os.makedirs("data", exist_ok=True)
                        with open(FILES["FO_Bhavcopy"], "wb") as f:
                            f.write(raw)
                        save_meta("FO_Bhav", disp)
                        st.success(f"F&O Data: {disp}")
                        st.rerun()
                    else:
                        st.error(err or "No F&O files found in range.")
            _render_auto_upload_box("FO", "Upload F&O Bhavcopy (CSV/ZIP)", "rf_fo_up_auto")
            if fo_ok and meta.get("FO_Bhav"):
                st.caption(f"📅 F&O Data: {meta['FO_Bhav']}")

        show_cm_up = st.checkbox(
            "Spot",
            value=False,
            key="rf_chk_cm_uploads",
            help="CM Bhavcopy — optional EOD fallback for Spot LTP, % CHG & PD/PW/PM levels when offline.",
        )
        if show_cm_up:
            cm_d, cm_b = st.columns([1.3, 1.0], vertical_alignment="center")
            cm_pick = cm_d.date_input("CM Date", value=default_bhav_date, max_value=today_ist, key="rf_cm_pick_date", label_visibility="collapsed")
            if cm_b.button("📥 Fetch", key="rf_fetch_cm_btn", use_container_width=True):
                with st.spinner("Fetching CM Bhavcopy..."):
                    _, raw, d_iso = fetch_single_nse_bhavcopy(cm_pick, segment="CM")
                if raw:
                    os.makedirs("data", exist_ok=True)
                    with open(FILES["CM_Bhavcopy"], "wb") as f:
                        f.write(raw)
                    save_meta("CM_Bhav", d_iso)
                    st.success(f"CM Bhavcopy: {d_iso}")
                    st.rerun()
                else:
                    st.error("No CM Bhavcopy found for that date.")
            _render_auto_upload_box("CM", "Upload NSE CM Bhavcopy (CSV/ZIP)", "rf_cm_up_auto")
            if cm_ok and meta.get("CM_Bhav"):
                st.caption(f"📅 CM Data: {meta['CM_Bhav']}")

        st.markdown("---")
        st.markdown("#### Auto Refresh")
        auto_ref_on = st.checkbox(
            "Enable Auto-Refresh",
            value=bool(st.session_state.get("rf_auto_refresh_on", True)),
            key="rf_auto_refresh_on",
        )
        auto_ref_sec = st.slider(
            "Refresh Interval (sec)",
            min_value=15,
            max_value=300,
            value=int(st.session_state.get("rf_auto_refresh_sec", 60)),
            step=5,
            key="rf_auto_refresh_sec",
            disabled=not auto_ref_on,
        )

        st.markdown("---")
        demo_on = st.toggle("👀 Demo Preview Mode", value=bool(st.session_state.get("rf_demo_mode", False)), key="rf_demo_toggle", help="Explore the full UI with realistic sample candles & setups while offline.")
        st.session_state["rf_demo_mode"] = demo_on


# =====================================================================
# DOCKED RIGHT FILTER SIDEBAR (Matches Q-Trend Filter UX!)
# =====================================================================
def _render_right_filter_sidebar() -> Dict[str, Any]:
    if "rf_filters" not in st.session_state:
        st.session_state["rf_filters"] = dict(DEFAULT_FILTERS)
    sf = st.session_state["rf_filters"]
    # Apply new defaults once to any existing open browser session
    if not st.session_state.get("_rf_defaults_v5"):
        sf["filter_ltp_on"] = True
        sf["filter_ltp_val"] = 1500.0
        sf["min_strike"] = 1000.0
        sf["max_lot"] = 300.0
        sf["use_stock_group"] = False
        sf["ma_type"] = "SMMA (RMA)"
        for _ck, _cv in (
            ("chart_show_struct", True),
            ("chart_show_mar", True),
            ("chart_show_sm", True),
            ("chart_show_rs", True),
            ("chart_show_price_line", True),
            ("chart_show_short_rib", True),
            ("chart_show_long_rib", True),
            ("chart_day_sep", True),
            ("chart_fit_days", 6),
            ("chart_bars", 160),
            ("chart_popup_width", 750),
        ):
            sf.setdefault(_ck, _cv)
        st.session_state["_rf_defaults_v5"] = True

    # Hidden checkbox powering CSS slide collapse (zero Python rerun!)
    st.html(
        '<input type="checkbox" id="rf-filter-toggle-cb" style="display:none;" />'
        '<label for="rf-filter-toggle-cb" class="rf-sidebar-arrow-btn rf-filter-expand-btn" '
        'title="Expand Scanner Filters"><span class="rf-material-icon">keyboard_double_arrow_left</span></label>'
    )

    with st.container(key="right_filter_sidebar"):
        h1, h2, h3 = st.columns([0.5, 2.3, 0.65], vertical_alignment="center")
        with h1:
            st.html('<label for="rf-filter-toggle-cb" class="rf-sidebar-arrow-btn" title="Collapse Filters"><span class="rf-material-icon">keyboard_double_arrow_right</span></label>')
        h2.markdown('<div style="font-size:1.0rem;font-weight:800;white-space:nowrap;">🎛️ Scanner Filters</div>', unsafe_allow_html=True)
        if h3.button("↺", key="rf_reset_btn", help="Reset all filters", use_container_width=True):
            st.session_state["rf_filters"] = dict(DEFAULT_FILTERS)
            st.session_state["_rf_defaults_v5"] = True
            for k in list(st.session_state.keys()):
                if k.startswith("rfw_") or k.startswith("rfwc_"):
                    st.session_state.pop(k, None)
            st.rerun()

        st.markdown("---")
        search = st.text_input("Search", value=sf["search"], placeholder="🔍 Symbol e.g. HAL, DIXON...", label_visibility="collapsed", key="rfw_search")

        # Scope (exact Q-Trend Filter toggle)
        sg1, sg2 = st.columns([1.25, 1.0], vertical_alignment="center")
        use_stock_group = sg1.checkbox(
            "Stock Group",
            value=bool(sf.get("use_stock_group", False)),
            help="OFF = All Spot (224 F&O stocks & indices). ON = pick a specific group.",
            key="rfw_use_group",
        )
        sg_badge = "Group" if use_stock_group else "All F&O (224)"
        sg2.markdown(f'<div style="text-align:right;font-size:0.70rem;font-weight:700;color:#2563eb;">{sg_badge}</div>', unsafe_allow_html=True)
        if use_stock_group:
            g_opts = list(STOCK_GROUPS.keys()) + ["All Groups"]
            cur_g = sf.get("group_sel", "High Alpha 1")
            group_sel = st.selectbox(
                "Select Group", g_opts,
                index=g_opts.index(cur_g) if cur_g in g_opts else 0,
                label_visibility="collapsed",
                key="rfw_group",
            )
        else:
            group_sel = sf.get("group_sel", "High Alpha 1")

        # Core 2x2 Grid (aligned!)
        st.markdown('<div class="rf-flt-card-lbl">Core Settings</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2, gap="small")
        scan_tf = c1.selectbox("Scan TF", SCAN_TF_OPTIONS, index=SCAN_TF_OPTIONS.index(sf["scan_tf"]) if sf["scan_tf"] in SCAN_TF_OPTIONS else 4, key="rfw_tf")
        sort_by = c2.selectbox("Sort By", SORT_OPTIONS, index=SORT_OPTIONS.index(sf["sort_by"]) if sf["sort_by"] in SORT_OPTIONS else 0, key="rfw_sort")

        r1, r2 = st.columns(2, gap="small")
        ma_type = r1.selectbox("MA Type", MA_TYPES, index=MA_TYPES.index(sf["ma_type"]) if sf["ma_type"] in MA_TYPES else MA_TYPES.index("SMMA (RMA)"), key="rfw_ma_v3")
        sqz_atr_thr = r2.number_input("Sqz ATR", min_value=0.2, max_value=3.0, value=float(sf["sqz_atr_thr"]), step=0.05, format="%.2f", help="Short ribbon compression threshold in ATR units.", key="rfw_sqz")

        l1, l2 = st.columns([1.15, 1.0], vertical_alignment="center", gap="small")
        filter_ltp_on = l1.checkbox("LTP ≥ ₹", value=bool(sf["filter_ltp_on"]), key="rfw_ltp_on_v2")
        filter_ltp_val = l2.number_input("Min LTP", min_value=0.0, value=float(sf["filter_ltp_val"]), step=50.0, format="%.0f", label_visibility="collapsed", key="rfw_ltp_val_v2")

        sk1, sk2 = st.columns(2, gap="small")
        min_strike = sk1.number_input("Min Strike", min_value=0.0, value=float(sf.get("min_strike", 1000.0)), step=100.0, format="%.0f", help="F&O filter for Options, HawkEye & Inspector (0 = Off).", key="rfw_min_strike")
        max_lot = sk2.number_input("Max Lot", min_value=0.0, value=float(sf.get("max_lot", 300.0)), step=25.0, format="%.0f", help="F&O filter for Options, HawkEye & Inspector (0 = Off).", key="rfw_max_lot")

        # Collapsible 1: Trade-Capture
        tc_active = sum([sf.get("setup_filter", "All") != "All", sf.get("bias_filter", "All") != "All", sf.get("rs_filter", "All") != "All", int(sf.get("min_score", 0)) > 0])
        tc_lbl = f"⚡ Trade-Capture ({tc_active} active)" if tc_active else "⚡ Trade-Capture"
        with st.expander(tc_lbl, expanded=True):
            setup_opts = ["All", "Actionable Only", "SQZ-BRK", "PB-M30", "BO-ALIGN", "EARLY", "TREND", "SQUEEZE"]
            setup_filter = st.selectbox("Setup Tag", setup_opts, index=setup_opts.index(sf["setup_filter"]) if sf["setup_filter"] in setup_opts else 0, key="rfw_setup")
            b1, b2 = st.columns(2, gap="small")
            bias_opts = ["All", "Bullish ▲", "Bearish ▼"]
            bias_filter = b1.selectbox("Bias", bias_opts, index=bias_opts.index(sf["bias_filter"]) if sf["bias_filter"] in bias_opts else 0, key="rfw_bias")
            rs_opts = ["All", "RS > SMA50", "RS < SMA50"]
            rs_filter = b2.selectbox("RS / NIFTY", rs_opts, index=rs_opts.index(sf["rs_filter"]) if sf["rs_filter"] in rs_opts else 0, key="rfw_rs")
            min_score = st.slider("Min Score", 0, 95, int(sf["min_score"]), 5, key="rfw_score")

        # Collapsible 2: Strength Meter & Breakout (sub-inputs only show when toggled ON!)
        jb_lbl = f"📡 SM & Breakout · {sf.get('bo_period','PD')}"
        with st.expander(jb_lbl, expanded=False):
            j1, j2 = st.columns(2, gap="small")
            bo_period = j1.selectbox("BO Period", PERIOD_OPTIONS, index=PERIOD_OPTIONS.index(sf["bo_period"]) if sf["bo_period"] in PERIOD_OPTIONS else 0, key="rfw_bo")
            bo_candle_size = j2.number_input("BO Body %", min_value=0.0, max_value=5.0, value=float(sf["bo_candle_size"]), step=0.05, format="%.2f", key="rfw_bo_sz")
            sm_back_days = st.number_input("SM Back Days (0 = Today)", min_value=0, max_value=9, value=int(sf["sm_back_days"]), step=1, key="rfw_sm_bd")

            st.markdown("---")
            show_meter_band = st.checkbox("Meter Band Highlight", value=bool(sf["show_meter_band"]), key="rfw_mtr_band")
            if show_meter_band:
                m1, m2 = st.columns(2, gap="small")
                meter_lower = m1.number_input("Min", value=float(sf["meter_lower"]), step=1.0, format="%.0f", key="rfw_mtr_lo")
                meter_upper = m2.number_input("Max", value=float(sf["meter_upper"]), step=1.0, format="%.0f", key="rfw_mtr_hi")
            else:
                meter_lower, meter_upper = float(sf["meter_lower"]), float(sf["meter_upper"])

            filter_extremes = st.checkbox("SM Extreme Filter Only", value=bool(sf["filter_extremes"]), key="rfw_ext_on")
            if filter_extremes:
                e1, e2 = st.columns(2, gap="small")
                sm_ext_high = e1.number_input("High", value=float(sf["sm_ext_high"]), format="%.0f", key="rfw_ext_hi")
                sm_ext_low = e2.number_input("Low", value=float(sf["sm_ext_low"]), format="%.0f", key="rfw_ext_lo")
            else:
                sm_ext_high, sm_ext_low = float(sf["sm_ext_high"]), float(sf["sm_ext_low"])

            show_time_hl = st.checkbox("SM Time Range (HHMM)", value=bool(sf["show_time_hl"]), key="rfw_tm_on")
            if show_time_hl:
                t1, t2 = st.columns(2, gap="small")
                time_hl_lower = t1.number_input("From", value=int(sf["time_hl_lower"]), step=5, key="rfw_tm_lo")
                time_hl_upper = t2.number_input("To", value=int(sf["time_hl_upper"]), step=5, key="rfw_tm_hi")
            else:
                time_hl_lower, time_hl_upper = int(sf["time_hl_lower"]), int(sf["time_hl_upper"])

            color_all_sm = st.checkbox("Fill All SM Rows", value=bool(sf["color_all_sm"]), key="rfw_fill_sm")

        # Collapsible 3: Chart Settings (MomentumDesk-matched!)
        _cf_days = int(sf.get("chart_fit_days", 6))
        with st.expander(f"📈 Chart Settings · {_cf_days}d", expanded=False):
            ch1, ch2 = st.columns(2, gap="small")
            chart_show_struct = ch1.checkbox("MSH / MSL", value=bool(sf.get("chart_show_struct", True)), help="Show MSH / MSL pivot speech-bubble badges on candles.", key="rfw_ch_struct")
            chart_show_mar = ch2.checkbox("MAR Tables", value=bool(sf.get("chart_show_mar", True)), help="Show stacked MAR-Short / MAR-Long tables beside Hover & Inspector charts.", key="rfw_ch_mar")
            ch3, ch4 = st.columns(2, gap="small")
            chart_show_sm = ch3.checkbox("SM Pane", value=bool(sf.get("chart_show_sm", True)), help="Show Strength Meter (SM) sub-pane.", key="rfw_ch_sm")
            chart_show_rs = ch4.checkbox("RS / NIFTY", value=bool(sf.get("chart_show_rs", True)), help="Show RS / NIFTY vs SMA(50) sub-pane.", key="rfw_ch_rs")
            ch5, ch6 = st.columns(2, gap="small")
            chart_show_short_rib = ch5.checkbox("Short (3–15)", value=bool(sf.get("chart_show_short_rib", True)), help="Show blue Short MA Ribbon lines.", key="rfw_ch_srib")
            chart_show_long_rib = ch6.checkbox("Long (30–60)", value=bool(sf.get("chart_show_long_rib", True)), help="Show slate Long MA Ribbon lines.", key="rfw_ch_lrib")
            ch7, ch8 = st.columns(2, gap="small")
            chart_show_price_line = ch7.checkbox("Price Line", value=bool(sf.get("chart_show_price_line", True)), help="Show dashed live LTP horizontal price line.", key="rfw_ch_pl")
            chart_day_sep = ch8.checkbox("Day Grid", value=bool(sf.get("chart_day_sep", True)), help="Show subtle dashed vertical separators on >=15m charts.", key="rfw_ch_dsep")
            ch9, ch10 = st.columns(2, gap="small")
            chart_fit_days = ch9.number_input("Fit Days", min_value=2, max_value=15, value=int(sf.get("chart_fit_days", 6)), step=1, help="Auto-fit latest N trading days on open & ↺ Fit.", key="rfw_ch_fdays")
            chart_bars = ch10.number_input("Candles", min_value=60, max_value=320, value=int(sf.get("chart_bars", 160)), step=20, help="Candles loaded per hover / popup chart.", key="rfw_ch_bars")
            chart_popup_width = st.slider("Hover Chart Width (px)", min_value=480, max_value=1040, value=int(sf.get("chart_popup_width", 750)), step=20, help="Default width of the floating hover chart popup.", key="rfw_ch_pw")

        # Collapsible 4: Display & Columns
        old_c = sf["cols"]
        old_c.pop("jstt", None)
        _active_col_keys = ("score", "setup", "ribbon", "breaks", "squeeze", "rib_time", "meter", "sm", "bo", "rs", "ext", "tv_scrip", "tp_scrip", "broker_scrip")
        col_count = sum(1 for k in _active_col_keys if old_c.get(k, k != "broker_scrip"))
        with st.expander(f"📋 Columns & Display ({col_count}/14)", expanded=False):
            show_idx_tb = st.checkbox("Show Sector Indices Table", value=bool(sf["show_idx_tb"]), key="rfw_idx")
            st.caption("Scrip Columns", help="TV: Tradingview Scrip · TP: Trade Point Scrip · Broker: Broker Scrip")
            sc_c = st.columns(3, gap="small")
            tv_scrip = sc_c[0].checkbox("TV", value=old_c.get("tv_scrip", True), key="rfwc_tv")
            tp_scrip = sc_c[1].checkbox("TP", value=old_c.get("tp_scrip", True), key="rfwc_tp")
            broker_scrip = sc_c[2].checkbox("Broker", value=old_c.get("broker_scrip", False), key="rfwc_brk_sc")
            st.markdown("---")
            cc = st.columns(2, gap="small")
            cols = {
                "score": cc[0].checkbox("Score", value=old_c.get("score", True), key="rfwc_score"),
                "setup": cc[1].checkbox("Setup", value=old_c.get("setup", True), key="rfwc_setup"),
                "ribbon": cc[0].checkbox("Ribbon", value=old_c.get("ribbon", True), key="rfwc_rib"),
                "breaks": cc[1].checkbox("S/L Brk", value=old_c.get("breaks", True), key="rfwc_brk"),
                "squeeze": cc[0].checkbox("Squeeze", value=old_c.get("squeeze", True), key="rfwc_sqz"),
                "rib_time": cc[1].checkbox("R-Time", value=old_c.get("rib_time", True), key="rfwc_rt"),
                "meter": cc[0].checkbox("Meter", value=old_c.get("meter", True), key="rfwc_mtr"),
                "sm": cc[1].checkbox("SM Time", value=old_c.get("sm", True), key="rfwc_sm"),
                "bo": cc[0].checkbox("BO Time", value=old_c.get("bo", True), key="rfwc_bo"),
                "rs": cc[1].checkbox("RS50%", value=old_c.get("rs", True), key="rfwc_rs"),
                "ext": cc[0].checkbox("Ext ATR", value=old_c.get("ext", True), key="rfwc_ext"),
                "tv_scrip": tv_scrip,
                "tp_scrip": tp_scrip,
                "broker_scrip": broker_scrip,
            }

    cfg = {
        "search": search, "use_stock_group": bool(use_stock_group), "group_sel": group_sel, "scan_tf": scan_tf, "sort_by": sort_by,
        "ma_type": ma_type, "sqz_atr_thr": float(sqz_atr_thr),
        "setup_filter": setup_filter, "bias_filter": bias_filter, "rs_filter": rs_filter,
        "min_score": int(min_score), "bo_period": bo_period, "bo_candle_size": float(bo_candle_size),
        "sm_back_days": int(sm_back_days),
        "filter_ltp_on": bool(filter_ltp_on), "filter_ltp_val": float(filter_ltp_val),
        "min_strike": float(min_strike), "max_lot": float(max_lot),
        "show_meter_band": bool(show_meter_band), "meter_lower": float(meter_lower), "meter_upper": float(meter_upper),
        "filter_extremes": bool(filter_extremes), "sm_ext_high": float(sm_ext_high), "sm_ext_low": float(sm_ext_low),
        "show_time_hl": bool(show_time_hl), "time_hl_lower": int(time_hl_lower), "time_hl_upper": int(time_hl_upper),
        "color_all_sm": bool(color_all_sm), "show_idx_tb": bool(show_idx_tb),
        "chart_show_struct": bool(chart_show_struct),
        "chart_show_mar": bool(chart_show_mar),
        "chart_show_sm": bool(chart_show_sm),
        "chart_show_rs": bool(chart_show_rs),
        "chart_show_price_line": bool(chart_show_price_line),
        "chart_show_short_rib": bool(chart_show_short_rib),
        "chart_show_long_rib": bool(chart_show_long_rib),
        "chart_day_sep": bool(chart_day_sep),
        "chart_fit_days": int(chart_fit_days),
        "chart_bars": int(chart_bars),
        "chart_popup_width": int(chart_popup_width),
        "cols": cols,
    }
    st.session_state["rf_filters"] = cfg
    return cfg


# =====================================================================
# MAIN APPLICATION
# =====================================================================
def main() -> None:
    _handle_aliceblue_oauth_redirect()
    theme_mode = get_active_theme_mode()
    t = THEMES[theme_mode]
    inject_theme_css(t)
    # Publish TradingView Lightweight Charts once into window.parent for all tab iframes
    _lwc_boot = publish_lwc_runtime_html()
    if _lwc_boot:
        components.html(_lwc_boot, height=0, scrolling=False)

    provider, access_token, ws_creds, creds = _get_auth_state()
    ensure_fresh_nse_json()
    _render_left_sidebar(provider, access_token, creds)
    cfg = _render_right_filter_sidebar()

    eq_df, idx_df, fo_df = load_nse_instruments()
    meta = load_meta()
    demo_mode = bool(st.session_state.get("rf_demo_mode", False))

    # Top Header Card
    if demo_mode:
        status_pill = '<span class="rf-pill rf-pill-cached"><span class="rf-dot rf-dot-cached"></span>Demo Preview</span>'
    elif access_token:
        status_pill = f'<span class="rf-pill rf-pill-live"><span class="rf-dot rf-dot-live"></span>{provider} Live</span>'
    else:
        status_pill = f'<span class="rf-pill">{provider} Offline</span>'

    tf_lbl = f"{cfg['scan_tf']}m" if str(cfg["scan_tf"]).isdigit() else str(cfg["scan_tf"])
    hero_svg = (
        '<svg class="rf-hero-wave" viewBox="0 0 1200 120" preserveAspectRatio="none">'
        '<path d="M0,92 C220,30 420,108 660,46 C860,4 1040,78 1200,26" fill="none" stroke="#2563eb" stroke-width="2.2"/>'
        '<path d="M0,98 C220,40 420,112 660,54 C860,12 1040,84 1200,34" fill="none" stroke="#3b82f6" stroke-width="1.8"/>'
        '<path d="M0,104 C220,50 420,116 660,62 C860,22 1040,90 1200,44" fill="none" stroke="#8b5cf6" stroke-width="1.5"/>'
        '<path d="M0,110 C220,62 420,120 660,74 C860,34 1040,96 1200,56" fill="none" stroke="#64748b" stroke-width="1.2"/>'
        '<path d="M0,116 C220,74 420,124 660,86 C860,46 1040,102 1200,68" fill="none" stroke="#64748b" stroke-width="1.0"/>'
        '</svg>'
    )
    st.markdown(
        f"""
        <div class="rf-topbar">
            {hero_svg}
            <div style="display:flex;align-items:center;gap:12px;">
                {_ribbon_logo_svg(36)}
                <div>
                    <div class="rf-title">Ribbon Filter</div>
                    <div class="rf-subtitle">MA Ribbon · Momentum &amp; Relative Strength Scanner</div>
                </div>
            </div>
            <div class="rf-badges">
                {status_pill}
                <span class="rf-pill rf-pill-mode">{cfg['ma_type']} · TF {tf_lbl}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Compact Active Filter Chips
    scope_label = cfg["group_sel"] if cfg["use_stock_group"] else "All Spot (F&O)"
    chips = [f"Scope: {scope_label}", f"Sort: {cfg['sort_by']}", f"BO: {cfg['bo_period']} ({cfg['bo_candle_size']}%)"]
    if cfg["filter_ltp_on"]:
        chips.append(f"LTP ≥ ₹{cfg['filter_ltp_val']:.0f}")
    if cfg.get("min_strike", 0) > 0:
        chips.append(f"Min Strike: {cfg['min_strike']:.0f}")
    if cfg.get("max_lot", 0) > 0:
        chips.append(f"Max Lot: {cfg['max_lot']:.0f}")
    if cfg["setup_filter"] != "All":
        chips.append(f"Setup: {cfg['setup_filter']}")
    if cfg["bias_filter"] != "All":
        chips.append(f"Bias: {cfg['bias_filter']}")
    if cfg["min_score"] > 0:
        chips.append(f"Score ≥ {cfg['min_score']}")

    if demo_mode:
        ac_l, ac_r = st.columns([5.2, 1.0], vertical_alignment="center")
        ac_l.markdown('<div class="rf-chip-bar" style="margin:0;">' + "".join(f'<span class="rf-chip">{html_lib.escape(c)}</span>' for c in chips) + '</div>', unsafe_allow_html=True)
        if ac_r.button("✖ Exit Demo", use_container_width=True):
            st.session_state["rf_demo_mode"] = False
            st.rerun()
    elif not access_token:
        ac_l, ac_r = st.columns([5.0, 1.2], vertical_alignment="center")
        ac_l.markdown('<div class="rf-chip-bar" style="margin:0;">' + "".join(f'<span class="rf-chip">{html_lib.escape(c)}</span>' for c in chips) + '</div>', unsafe_allow_html=True)
        if ac_r.button("👀 Sample Data", use_container_width=True):
            st.session_state["rf_demo_mode"] = True
            st.rerun()
    else:
        st.markdown('<div class="rf-chip-bar" style="margin:0 0 0.25rem 0;">' + "".join(f'<span class="rf-chip">{html_lib.escape(c)}</span>' for c in chips) + '</div>', unsafe_allow_html=True)

    # Tiny neutral Refresh button aligned right on the Spot tab line
    with st.container(key="rf_tabs_refresh_bar"):
        load_live = st.button("🔄", key="rf_mini_refresh_btn", help="Refresh live scan", disabled=demo_mode)

    # Background Auto-Refresh heartbeat (non-blocking, triggers live refresh every N sec)
    _ar_on = bool(st.session_state.get("rf_auto_refresh_on", True))
    _ar_sec = int(st.session_state.get("rf_auto_refresh_sec", 60))
    if _ar_on and access_token and not demo_mode and _ar_sec >= 15:
        import time as _time
        _last_ar = float(st.session_state.get("_rf_last_auto_ts", 0.0))
        _now_ar = _time.time()
        if _last_ar == 0.0:
            st.session_state["_rf_last_auto_ts"] = _now_ar
        elif (_now_ar - _last_ar) >= _ar_sec:
            st.session_state["_rf_last_auto_ts"] = _now_ar
            load_live = True

        @st.fragment(run_every=f"{_ar_sec}s")
        def _auto_refresh_tick():
            _now_t = _time.time()
            _prev_t = float(st.session_state.get("_rf_last_auto_ts", _now_t))
            if (_now_t - _prev_t) >= _ar_sec:
                st.rerun(scope="app")

        _auto_refresh_tick()

    # Data Load (Live vs Bhavcopy vs Demo Preview)
    cm_ohlc = extract_cm_ohlc_from_bhavcopy(FILES["CM_Bhavcopy"], bo_mode=cfg["bo_period"])
    max_bd = int(cfg["sm_back_days"])

    if demo_mode:
        df_spot_raw, demo_candles, df_bench = _build_demo_dataset(cfg["scan_tf"], cfg["ma_type"])
        spot_candle_map = demo_candles
    else:
        df_bench = _load_benchmark_df(idx_df, cfg["scan_tf"], cfg["bo_period"], max_bd, provider, access_token, force_refresh=load_live) if access_token else None
        if not cfg["use_stock_group"]:
            sym_list = _get_all_fo_stock_symbols(fo_df) or _get_group_symbols("All Groups")
        else:
            sym_list = _get_group_symbols(cfg["group_sel"])
        spot_insts = resolve_stock_instruments(sym_list, eq_df, idx_df)
        df_spot_raw = _run_spot_or_index_scan(
            spot_insts, cfg, provider, access_token, ws_creds, cm_ohlc, df_bench,
            cache_label="stocks", fetch_live=load_live,
        )
        spot_candle_map = st.session_state.get("_candles_stocks", {})

    tab_spot, tab_opts, tab_he, tab_insp, tab_manual = st.tabs([
        "📊 Spot",
        "🎯 Options",
        "🦅 HawkEye",
        "🧭 Inspector",
        "📘 User Manual",
    ])

    # ==================== TAB 1: SPOT & INDICES ====================
    with tab_spot:
        if df_spot_raw.empty and not demo_mode:
            st.markdown(
                f"""
                <div class="rf-onboard">
                    <div class="rf-onboard-title">Ready to scan with Ribbon Filter</div>
                    <div class="rf-onboard-sub">
                        Connect your broker in the left sidebar for live MA Ribbons, Strength Meter (SM), RS vs NIFTY(50) &amp; interactive hover charts — or click <b>Sample Data</b> above to explore the full dashboard immediately.
                    </div>
                    <div class="rf-steps">
                        <div class="rf-step"><b>1. Connect Broker</b><span>Upstox token, Definedge OTP, or AliceBlue in left sidebar</span></div>
                        <div class="rf-step"><b>2. Load Bhavcopy (optional)</b><span>Fetch latest CM / F&amp;O files for EOD fallback &amp; ATM options</span></div>
                        <div class="rf-step"><b>3. Filter &amp; Capture</b><span>Use right sidebar + one-click chips to spot A+ &amp; Squeeze setups</span></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # One-click Quick Filter Chips
            chip_opts = ["All", "🔥 Actionable", "🏆 A+ / A", "💥 Squeeze", "📈 Bullish", "📉 Bearish", "💪 RS > 50"]
            quick_chip = st.segmented_control("Quick View", chip_opts, default="All", label_visibility="collapsed", key="rf_quick_chip") or "All"

            df_spot = _apply_filters(df_spot_raw, cfg, quick_chip=quick_chip)

            # 5-Card KPI Strip (reflects active filters incl. LTP ≥ ₹!)
            if not df_spot.empty:
                n_aplus = int((df_spot["Grade"] == "A+").sum())
                n_a = int((df_spot["Grade"] == "A").sum())
                n_sqz = int(df_spot["is_squeeze"].sum()) if "is_squeeze" in df_spot.columns else 0
                n_exp = int(df_spot["is_expanding"].sum()) if "is_expanding" in df_spot.columns else 0
                n_bfan = int(df_spot["Ribbon"].astype(str).str.contains("BULL", na=False).sum())
                n_sfan = int(df_spot["Ribbon"].astype(str).str.contains("BEAR", na=False).sum())
                n_rs = int(df_spot["rs_bull"].sum()) if "rs_bull" in df_spot.columns else 0
                top_row = df_spot.sort_values("Score", ascending=False).iloc[0]
                n_tot = max(1, len(df_spot))
                b_pct = n_bfan / n_tot * 100.0
                s_pct = n_sfan / n_tot * 100.0
                m_pct = max(0.0, 100.0 - b_pct - s_pct)
                st.markdown(
                    f"""
                    <div class="rf-kpi-grid">
                        <div class="rf-kpi-card">
                            <div class="rf-kpi-label">A+ / A Setups</div>
                            <div class="rf-kpi-value"><span style="color:{t['kpi_green']};">{n_aplus}</span> / <span style="color:{t['kpi_blue']};">{n_a}</span></div>
                            <div class="rf-kpi-sub">Confluence ≥ 65</div>
                        </div>
                        <div class="rf-kpi-card">
                            <div class="rf-kpi-label">Squeeze / Exp</div>
                            <div class="rf-kpi-value"><span style="color:{t['kpi_purple']};">{n_sqz}</span> / <span style="color:{t['kpi_blue']};">{n_exp}</span></div>
                            <div class="rf-kpi-sub">ATR width ≤ {cfg['sqz_atr_thr']:.2f}</div>
                        </div>
                        <div class="rf-kpi-card">
                            <div class="rf-kpi-label">Bull / Bear Fan</div>
                            <div class="rf-kpi-value"><span style="color:{t['kpi_green']};">{n_bfan}</span> / <span style="color:{t['kpi_red']};">{n_sfan}</span></div>
                            <div class="rf-kpi-sub">MA stack alignment</div>
                        </div>
                        <div class="rf-kpi-card">
                            <div class="rf-kpi-label">RS &gt; SMA50</div>
                            <div class="rf-kpi-value">{n_rs} <span style="font-size:0.85rem;color:{t['muted']};">/ {len(df_spot)}</span></div>
                            <div class="rf-kpi-sub">Outperforming NIFTY</div>
                        </div>
                        <div class="rf-kpi-card">
                            <div class="rf-kpi-label">Top Signal</div>
                            <div class="rf-kpi-value" style="font-size:1.08rem;">{html_lib.escape(str(top_row['Symbol']))}</div>
                            <div class="rf-kpi-sub" style="color:{t['kpi_green']};font-weight:700;">{top_row['Grade']} · {top_row['Score']} · {html_lib.escape(str(top_row['Setup']))}</div>
                        </div>
                    </div>
                    <div class="rf-breadth-bar" title="Market Breadth: Bull {b_pct:.0f}% · Squeeze/Mixed {m_pct:.0f}% · Bear {s_pct:.0f}%">
                        <div class="rf-breadth-seg" style="width:{b_pct:.1f}%;background:#10b981;"></div>
                        <div class="rf-breadth-seg" style="width:{m_pct:.1f}%;background:#8b5cf6;"></div>
                        <div class="rf-breadth-seg" style="width:{s_pct:.1f}%;background:#ef4444;"></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Interactive Scroll-Zoom & Pan Ribbon Radar with live LWC hover previews!
                radar_svg = _build_ribbon_radar_svg(df_spot, t)
                if radar_svg:
                    with st.expander("🎯 Ribbon Radar — Spot Fresh Launchpad Setups at a Glance", expanded=True):
                        _r_pop: Dict[str, Any] = {}
                        _r_ch: Dict[str, Any] = {}
                        _b_ts_r = _ts_to_epoch_ns(df_bench["timestamp"]) if (df_bench is not None and not df_bench.empty) else None
                        _b_cl_r = df_bench["close"].to_numpy(dtype=float) if (df_bench is not None and not df_bench.empty) else None
                        _ltp_r = load_ltp_cache()
                        _kc_r = _key_field(provider)
                        for _ri, _rr in enumerate(df_spot.sort_values("Score", ascending=False).to_dict("records")):
                            _rsym = str(_rr.get("Symbol", ""))
                            _rltp = float(_rr.get("LTP", 0.0) or 0.0)
                            _rpct = float(_rr.get("% CHG", 0.0) or 0.0)
                            _rtv = str(_rr.get("Tradingview Scrip", f"NSE:{_rsym},")).rstrip(",")
                            _r_pop[_rsym] = {
                                "name": _rsym, "tv": _rtv,
                                "ltp": f"₹{_rltp:,.2f}", "pct": f"{_rpct:+.2f}%",
                                "pctColor": t["kpi_green"] if _rpct > 0 else (t["kpi_red"] if _rpct < 0 else t["muted"]),
                                "score": int(_rr.get("Score", 0)), "grade": str(_rr.get("Grade", "—")),
                                "setup": str(_rr.get("Setup", "—")), "ribbon": str(_rr.get("Ribbon", "—")),
                                "reasons": str(_rr.get("Reasons", "")),
                                "marShort": _rr.get("mar_short", []), "marLong": _rr.get("mar_long", []),
                            }
                            if _ri < 60:
                                _dfc_r = spot_candle_map.get(_rsym)
                                if _dfc_r is not None and not _dfc_r.empty:
                                    _pl_r = build_hover_chart_data(_dfc_r, _b_ts_r, _b_cl_r, tf_label=cfg["scan_tf"], ma_type=cfg["ma_type"], max_bars=max(60, min(180, int(cfg.get("chart_bars", 160)))), live_ltp=_ltp_r.get(str(_rr.get(_kc_r, ""))))
                                    if _pl_r:
                                        _r_ch[_rsym] = _pl_r
                        components.html(
                            build_ribbon_radar_html(df_spot, t, cfg["scan_tf"], radar_svg, _r_pop, _r_ch, chart_cfg=cfg),
                            height=304, scrolling=False,
                        )

            hdr_l, hdr_r = st.columns([6.2, 1.0], vertical_alignment="center")
            hdr_l.markdown(
                f'<div class="rf-sec-hdr"><span>📊 {"Demo Sample Basket" if demo_mode else (cfg["group_sel"] if cfg["use_stock_group"] else "All Spot (F&O Stocks & Indices)")} · {cfg["ma_type"]} · TF {tf_lbl} <span style="font-weight:500;color:{t["muted"]};font-size:0.78rem;">(hover Symbol for live chart &amp; ribbon table · right-click for TradingView)</span></span>'
                f'<span class="rf-count">{len(df_spot)} rows</span></div>',
                unsafe_allow_html=True,
            )
            csv_cols = [c for c in ["Symbol", "LTP", "% CHG", "Score", "Grade", "Setup", "Ribbon", "S-Brk", "L-Brk", "Squeeze", "Ribbon Time", "Meter Line", "SM Time", "BO Time", "RS vs 50%", "Ext ATR", "Tradingview Scrip", "Trade Point Scrip", "Broker Scrip", "Reasons"] if c in df_spot.columns]
            if not df_spot.empty:
                hdr_r.download_button(
                    "📥 CSV",
                    data=df_spot[csv_cols].to_csv(index=False).encode("utf-8"),
                    file_name=f"ribbon_spot_{get_ist_now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            components.html(
                _build_table_html(df_spot, spot_candle_map, cfg, df_bench, t, key_prefix="spot", is_option=False),
                height=min(620, max(170, 58 + len(df_spot) * 33)),
                scrolling=True,
            )

            if cfg["show_idx_tb"] and not demo_mode:
                idx_insts = resolve_index_instruments(idx_df)
                df_idx_raw = _run_spot_or_index_scan(
                    idx_insts, cfg, provider, access_token, ws_creds, cm_ohlc, df_bench,
                    cache_label="indices", fetch_live=load_live,
                )
                df_idx = _apply_filters(df_idx_raw, cfg)
                if not df_idx.empty:
                    st.markdown(
                        f'<div class="rf-sec-hdr rf-sec-hdr-idx"><span>🏛️ NSE Sector Indices · TF {tf_lbl}</span><span class="rf-count">{len(df_idx)} indices</span></div>',
                        unsafe_allow_html=True,
                    )
                    components.html(
                        _build_table_html(df_idx, st.session_state.get("_candles_indices", {}), cfg, df_bench, t, key_prefix="idx", is_option=False),
                        height=min(480, max(160, 58 + len(df_idx) * 33)),
                        scrolling=True,
                    )

    # ==================== TAB 2: OPTIONS (ATM CE/PE) ====================
    with tab_opts:
        if not os.path.exists(FILES["FO_Bhavcopy"]) or fo_df.empty:
            st.markdown(
                f'<div class="rf-onboard"><div class="rf-onboard-title">F&amp;O Bhavcopy needed for ATM Options</div><div class="rf-onboard-sub">Check <b>Options</b> under <b>Data Files</b> in the left sidebar to fetch or upload the latest F&amp;O file and scan ATM CE &amp; PE contracts with MA Ribbons, Strength Meter &amp; RS vs NIFTY.</div></div>',
                unsafe_allow_html=True,
            )
        else:
            oc = st.columns([1.2, 1.0], vertical_alignment="bottom")
            exp_idx = 0 if oc[0].selectbox("Expiry", ["Near Month", "Next Month"], index=0, key="opt_exp") == "Near Month" else 1
            opt_layout = oc[1].selectbox("Layout", ["Split", "CE Only", "PE Only"], index=0, key="opt_layout_v2")

            df_fo_atm, target_exp, _ = process_fo_bhavcopy(FILES["FO_Bhavcopy"], fo_df, target_expiry_index=exp_idx, bo_mode=cfg["bo_period"])
            if df_fo_atm is not None and not df_fo_atm.empty:
                scoped = df_fo_atm.copy()
                if cfg["use_stock_group"] and cfg["group_sel"] != "All Groups":
                    scoped = scoped[scoped["Symbol"].isin(set(_get_group_symbols(cfg["group_sel"])))]
                scoped = _filter_fo_by_strike_lot(scoped, cfg)

                df_opt_raw = _run_fo_scan(scoped, cfg, provider, access_token, ws_creds, df_bench, fetch_live=load_live, auto_fetch=True)
                df_opt = _apply_filters(df_opt_raw, cfg, is_option=True)
                if opt_layout == "CE Only":
                    df_opt = df_opt[df_opt["OptionType"] == "CE"]
                elif opt_layout == "PE Only":
                    df_opt = df_opt[df_opt["OptionType"] == "PE"]

                st.caption(
                    f"Expiry: **{target_exp.strftime('%d-%b-%Y') if target_exp else '—'}** · Contracts: **{len(df_opt)}**"
                    f" · Min Strike: **{cfg['min_strike']:.0f}** · Max Lot: **{cfg['max_lot']:.0f}** *(change in Scanner Filters)*"
                )
                if opt_layout == "Split":
                    c_ce, c_pe = st.columns(2)
                    with c_ce:
                        d_ce = df_opt[df_opt["OptionType"] == "CE"]
                        st.markdown(f'<div class="rf-sec-hdr rf-sec-hdr-opt"><span>📈 Calls (CE)</span><span class="rf-count">{len(d_ce)}</span></div>', unsafe_allow_html=True)
                        components.html(_build_table_html(d_ce, st.session_state.get("_fo_candles", {}), cfg, df_bench, t, key_prefix="optce", is_option=True), height=min(620, max(160, 58 + len(d_ce) * 33)), scrolling=True)
                    with c_pe:
                        d_pe = df_opt[df_opt["OptionType"] == "PE"]
                        st.markdown(f'<div class="rf-sec-hdr" style="border-left-color:#ef4444;"><span>📉 Puts (PE)</span><span class="rf-count">{len(d_pe)}</span></div>', unsafe_allow_html=True)
                        components.html(_build_table_html(d_pe, st.session_state.get("_fo_candles", {}), cfg, df_bench, t, key_prefix="optpe", is_option=True), height=min(620, max(160, 58 + len(d_pe) * 33)), scrolling=True)
                else:
                    components.html(_build_table_html(df_opt, st.session_state.get("_fo_candles", {}), cfg, df_bench, t, key_prefix="optall", is_option=True), height=min(650, max(160, 58 + len(df_opt) * 33)), scrolling=True)

    # ==================== TAB 3: HAWKEYE ====================
    with tab_he:
        if not os.path.exists(FILES["FO_Bhavcopy"]) or fo_df.empty:
            st.markdown(
                f'<div class="rf-onboard"><div class="rf-onboard-title">🦅 HawkEye (CE · SPOT · PE)</div><div class="rf-onboard-sub">Fetch or upload an <b>F&amp;O Bhavcopy</b> in the left sidebar to compare ATM CE, Spot, and ATM PE Ribbon scores side-by-side with 3-panel hover charts.</div></div>',
                unsafe_allow_html=True,
            )
        else:
            df_fo_he, _, _ = process_fo_bhavcopy(FILES["FO_Bhavcopy"], fo_df, target_expiry_index=0, bo_mode=cfg["bo_period"])
            if df_fo_he is not None and not df_fo_he.empty:
                g_syms = set(_get_group_symbols(cfg["group_sel"])) if (cfg["use_stock_group"] and cfg["group_sel"] != "All Groups") else set(df_fo_he["Symbol"].unique())
                sc_fo = _filter_fo_by_strike_lot(df_fo_he[df_fo_he["Symbol"].isin(g_syms)], cfg)
                df_fo_r = _run_fo_scan(sc_fo, cfg, provider, access_token, ws_creds, df_bench, fetch_live=load_live, auto_fetch=True)
                sp_insts = resolve_stock_instruments(sorted(sc_fo["Symbol"].unique().tolist()), eq_df, idx_df)
                df_sp_r = _run_spot_or_index_scan(sp_insts, cfg, provider, access_token, ws_creds, cm_ohlc, df_bench, cache_label="stocks", fetch_live=load_live)
                df_sp_filt = _apply_filters(df_sp_r, cfg) if not df_sp_r.empty else df_sp_r
                he_syms = sorted(df_sp_filt["Symbol"].unique().tolist()) if not df_sp_filt.empty else []
                ce_m = {r["Symbol"]: r for r in df_fo_r.to_dict("records") if r.get("OptionType") == "CE"} if not df_fo_r.empty else {}
                pe_m = {r["Symbol"]: r for r in df_fo_r.to_dict("records") if r.get("OptionType") == "PE"} if not df_fo_r.empty else {}
                sp_m = {r["Symbol"]: r for r in df_sp_filt.to_dict("records")} if not df_sp_filt.empty else {}
                he_items = [
                    {"sym": s, "ce": ce_m.get(s, {}), "sp": sp_m.get(s, {}), "pe": pe_m.get(s, {})}
                    for s in he_syms
                ]
                he_items.sort(key=lambda x: (-int(x["sp"].get("Score", 0) or 0), x["sym"]))
                fo_c_map = st.session_state.get("_fo_candles", {})
                sp_c_map = st.session_state.get("_candles_stocks", {})
                st.markdown(
                    f'<div class="rf-sec-hdr"><span>🦅 HawkEye (CE · SPOT · PE) · TF {tf_lbl} <span style="font-weight:500;color:{t["muted"]};font-size:0.78rem;">(hover Symbol for 3-panel CE/SPOT/PE chart · hover any leg for MAR tables · right-click for TradingView)</span></span>'
                    f'<span class="rf-count">{len(he_items)} symbols</span></div>',
                    unsafe_allow_html=True,
                )
                components.html(
                    _build_hawkeye_table_html(he_items, fo_c_map, sp_c_map, cfg, df_bench, t),
                    height=min(660, max(190, 74 + len(he_items) * 33)),
                    scrolling=True,
                )

    # ==================== TAB 4: RIBBON INSPECTOR ====================
    with tab_insp:
        if df_spot_raw.empty:
            st.markdown(
                f'<div class="rf-onboard"><div class="rf-onboard-title">🧭 Ribbon Inspector</div><div class="rf-onboard-sub">Load Spot scan data (or click <b>Preview Sample Data</b>) to inspect any symbol\'s full Guppy Ribbon chart alongside its descending-sorted <b>MAR-Short</b> and <b>MAR-Long</b> tables.</div></div>',
                unsafe_allow_html=True,
            )
        else:
            df_insp = _apply_filters(df_spot_raw, cfg)
            if not demo_mode and os.path.exists(FILES["FO_Bhavcopy"]) and not fo_df.empty and (cfg.get("min_strike", 0) > 0 or cfg.get("max_lot", 0) > 0):
                df_fo_insp, _, _ = process_fo_bhavcopy(FILES["FO_Bhavcopy"], fo_df, target_expiry_index=0, bo_mode=cfg["bo_period"])
                if df_fo_insp is not None and not df_fo_insp.empty:
                    df_fo_insp_f = _filter_fo_by_strike_lot(df_fo_insp, cfg)
                    allowed_insp = set(df_fo_insp_f["Symbol"].unique().tolist())
                    df_insp = df_insp[df_insp["Symbol"].isin(allowed_insp)]
            syms = sorted(df_insp["Symbol"].unique().tolist()) if not df_insp.empty else []
            if not syms:
                st.info("No symbols match your current Scanner Filters (LTP ≥ ₹, Min Strike, Max Lot, Search, etc.). Adjust filters on the right.")
            else:
                p1, p2 = st.columns([1.4, 3.6], vertical_alignment="center")
                pick = p1.selectbox("Inspect Symbol", syms, key="insp_sym")
                row = df_insp[df_insp["Symbol"] == pick].iloc[0].to_dict()
                _insp_tv_raw = str(row.get("Tradingview Scrip", f"NSE:{pick},")).rstrip(",").strip()
                _insp_tv_url = f"https://in.tradingview.com/chart/?symbol={_insp_tv_raw}&interval={cfg['scan_tf']}"
                p2.markdown(
                    f'<div style="padding-top:12px;font-size:0.86rem;color:{t["muted"]};">'
                    f'<a href="{_insp_tv_url}" target="_blank" rel="noopener" style="font-weight:800;font-size:1.05rem;color:{t["text"]};text-decoration:none;border-bottom:1.5px dotted #2563eb;margin-right:10px;" title="Open {html_lib.escape(pick)} in TradingView">📈 {html_lib.escape(pick)} ↗</a>'
                    f'⚡ <b>Confluence:</b> {html_lib.escape(str(row.get("Reasons") or "No active flags"))}</div>',
                    unsafe_allow_html=True,
                )

                # 5 Metric Cards
                sqz_txt = f"{row['Squeeze']:.2f}" if pd.notna(row.get("Squeeze")) else "—"
                rs_txt = f"{row['RS vs 50%']:+.2f}%" if pd.notna(row.get("RS vs 50%")) else "—"
                st.markdown(
                    f"""
                    <div class="rf-kpi-grid">
                        <div class="rf-kpi-card"><div class="rf-kpi-label">Score &amp; Grade</div><div class="rf-kpi-value">{row.get('Grade','—')} · {row.get('Score',0)}</div><div class="rf-kpi-sub">LTP ₹{row.get('LTP',0):,.2f} ({row.get('% CHG',0):+.2f}%)</div></div>
                        <div class="rf-kpi-card"><div class="rf-kpi-label">Setup</div><div class="rf-kpi-value" style="font-size:1.1rem;">{html_lib.escape(str(row.get('Setup','—')))}</div><div class="rf-kpi-sub">Ribbon: {html_lib.escape(str(row.get('Ribbon','—')))}</div></div>
                        <div class="rf-kpi-card"><div class="rf-kpi-label">Squeeze (ATR)</div><div class="rf-kpi-value">{sqz_txt}</div><div class="rf-kpi-sub">S/L Brk: {row.get('S-Brk','—')}/{row.get('L-Brk','—')} · Ext: {row.get('Ext ATR','—')}</div></div>
                        <div class="rf-kpi-card"><div class="rf-kpi-label">Strength Meter (SM)</div><div class="rf-kpi-value" style="font-size:1.1rem;">{row.get('Meter Line','—')}</div><div class="rf-kpi-sub">Str {row.get('SM Str','—')} · SM {row.get('SM Time') or '—'}</div></div>
                        <div class="rf-kpi-card"><div class="rf-kpi-label">RS vs NIFTY(50)</div><div class="rf-kpi-value">{rs_txt}</div><div class="rf-kpi-sub">BO: {row.get('BO High','—')} / {row.get('BO Low','—')}</div></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Interactive chart + optional vertical MAR-Short ABOVE MAR-Long stack (matches Visible chart.txt!)
                _show_insp_mar = bool(cfg.get("chart_show_mar", True))
                if _show_insp_mar:
                    col_ch, col_mar = st.columns([3.55, 1.0], gap="small")
                else:
                    col_ch = st.container()
                    col_mar = None

                with col_ch:
                    df_c = spot_candle_map.get(pick)
                    b_ts = _ts_to_epoch_ns(df_bench["timestamp"]) if (df_bench is not None and not df_bench.empty) else None
                    b_cl = df_bench["close"].to_numpy(dtype=float) if (df_bench is not None and not df_bench.empty) else None
                    _insp_bars = max(int(cfg.get("chart_bars", 160)), 180 if str(cfg["scan_tf"]) == "D" else 260)
                    ch_payload = build_hover_chart_data(df_c, b_ts, b_cl, tf_label=cfg["scan_tf"], ma_type=cfg["ma_type"], max_bars=_insp_bars)
                    _lwc_html = build_inspector_lwc_html(pick, ch_payload, _insp_tv_url, t, chart_cfg=cfg)
                    if _lwc_html:
                        _ih1 = 316 + (0 if cfg.get("chart_show_sm", True) else 48) + (0 if cfg.get("chart_show_rs", True) else 54)
                        _ih2 = 96 if cfg.get("chart_show_sm", True) else 0
                        _ih3 = 106 if cfg.get("chart_show_rs", True) else 0
                        components.html(_lwc_html, height=_ih1 + _ih2 + _ih3 + 48, scrolling=False)
                    else:
                        st.markdown(_build_full_svg_chart(ch_payload, t, width=920, height=420), unsafe_allow_html=True)

                def _render_pos_html(title: str, items: List[Dict[str, Any]], accent: str = "#60a5fa") -> str:
                    if not items:
                        return f"<div style='color:{t['muted']};font-size:0.80rem;'>No data</div>"
                    ma_rows = [x for x in items if not x["is_ltp"]]
                    max_abs = max([0.25] + [abs(float(x["pct"])) for x in ma_rows])
                    bull_b = sum(1 for x in ma_rows if x.get("broken"))
                    bear_b = sum(1 for x in ma_rows if x.get("bear_broken"))
                    is_bear = bear_b < bull_b
                    is_clean = bull_b == 0 or bear_b == 0
                    ord_txt = "BULL ▲" if bull_b == 0 else ("BEAR ▼" if bear_b == 0 else "MIX")
                    ord_bg = t["green_bg"] if bull_b == 0 else (t["red_bg"] if bear_b == 0 else t["amber_bg"])
                    ord_tx = t["green_txt"] if bull_b == 0 else (t["red_txt"] if bear_b == 0 else t["amber_txt"])
                    ltp_rank = next((i + 1 for i, x in enumerate(items) if x["is_ltp"]), 1)
                    trs = []
                    for r in items:
                        if r["is_ltp"]:
                            trs.append(
                                f'<tr style="background:rgba(37,99,235,0.09);color:#1d4ed8;font-weight:800;border-top:1px solid rgba(37,99,235,0.16);">'
                                f'<td style="white-space:nowrap;padding:4px 7px;">LTP <span style="font-size:0.68rem;opacity:0.85;">#{ltp_rank}/{len(items)}</span></td>'
                                f'<td style="white-space:nowrap;padding:4px 6px;text-align:right;">{r["val"]:,.1f}</td>'
                                f'<td style="white-space:nowrap;padding:4px 7px;text-align:right;">—</td></tr>'
                            )
                            continue
                        p = float(r["pct"])
                        is_brk = (not is_clean) and (r.get("bear_broken") if is_bear else r.get("broken"))
                        bg = "rgba(245,158,11,0.10)" if is_brk else (("rgba(16,185,129,0.08)" if p >= 0 else "rgba(239,68,68,0.06)") if r["period"] == 5 else "transparent")
                        bar_c = "#10b981" if p >= 0 else "#ef4444"
                        bar_w = min(100, int(round(abs(p) / max_abs * 100)))
                        dot = f' <span style="color:{bar_c};font-size:0.65rem;">●</span>' if r["period"] == 5 else (' <span style="color:#d97706;font-size:0.68rem;">!</span>' if is_brk else "")
                        trs.append(
                            f'<tr style="background:{bg};">'
                            f'<td style="white-space:nowrap;font-weight:700;padding:3.5px 7px;">{html_lib.escape(r["label"])}{dot}</td>'
                            f'<td style="white-space:nowrap;padding:3.5px 6px;text-align:right;">{r["val"]:,.1f}</td>'
                            f'<td style="white-space:nowrap;color:{bar_c};font-weight:700;padding:3.5px 7px;text-align:right;">'
                            f'<span style="display:inline-block;width:28px;height:4.5px;border-radius:999px;background:rgba(148,163,184,0.20);vertical-align:middle;margin-right:4px;overflow:hidden;">'
                            f'<span style="display:block;width:{bar_w}%;height:100%;background:{bar_c};border-radius:999px;"></span></span>'
                            f'{p:+.2f}%</td></tr>'
                        )
                    badge = f'<span style="float:right;background:{ord_bg};color:{ord_tx};padding:1px 6px;border-radius:999px;font-size:0.64rem;font-weight:800;">{ord_txt}</span>'
                    return (
                        f'<table class="rf-pos-tbl" style="width:100%;border-top:2.5px solid {accent};border-radius:9px;overflow:hidden;font-size:0.74rem;box-shadow:0 1px 3px rgba(15,23,42,0.04);">'
                        f'<thead><tr><th colspan="3" style="text-align:left;white-space:nowrap;padding:5px 7px;background:#f8fafc;">{title}{badge}</th></tr></thead>'
                        f'<tbody>{"".join(trs)}</tbody></table>'
                    )

                if col_mar is not None:
                    with col_mar:
                        st.markdown(
                            '<div style="display:flex;flex-direction:column;gap:8px;">'
                            + _render_pos_html("MAR-Short", row.get("mar_short", []), accent="#60a5fa")
                            + _render_pos_html("MAR-Long", row.get("mar_long", []), accent="#94a3b8")
                            + '</div>',
                            unsafe_allow_html=True,
                        )

                st.markdown(
                    """
                    <div class="rf-playbook">
                        <div class="rf-pb-card"><b>💥 SQZ-BRK ▲/▼</b><span>Tight ribbon knot releasing with SM + RS vs NIFTY confirmation. Highest R:R breakout.</span></div>
                        <div class="rf-pb-card"><b>🎯 PB-M30 ▲/▼</b><span>Trend intact, dipped into M10–M60 zone, reclaimed M5 with SM alignment. Low-risk entry.</span></div>
                        <div class="rf-pb-card"><b>🚀 BO-ALIGN ▲/▼</b><span>Fresh PD/PW/PM breakout candle backed by Ribbon fan, SM &amp; RS strength.</span></div>
                        <div class="rf-pb-card"><b>🌱 EARLY ▲/▼</b><span>SM extreme reversal or fresh Short-over-Long ribbon flip — early turn watch.</span></div>
                        <div class="rf-pb-card"><b>⚠️ EXT Guard</b><span>Price stretched &gt; 2.8 ATR from M30. Trail winners; avoid fresh chasing entries.</span></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # ==================== TAB 5: USER MANUAL ====================
    with tab_manual:
        render_user_manual()


if __name__ == "__main__":
    main()
