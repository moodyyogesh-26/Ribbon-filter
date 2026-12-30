"""Ribbon Filter — Visual Interactive User Manual (light pastel theme, zero external dependencies)."""

from __future__ import annotations

import streamlit.components.v1 as components


def render_user_manual() -> None:
    """Render the complete visual User Manual with SVG diagrams, glossary, shortcuts & pastel color key."""
    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
* { box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
html { scroll-behavior: smooth; }
body { margin: 0; padding: 0 6px 26px 4px; background: #fbfcfe; color: #334155; line-height: 1.52; }

/* Sticky navigation toolbar — ultra-light frosted bar */
.nav-bar {
  position: sticky; top: 0; z-index: 50;
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(8px);
  border: 1px solid #e6edf7; border-radius: 11px;
  padding: 7px 10px; margin: 2px 0 12px 0;
  box-shadow: 0 3px 10px rgba(100, 116, 139, 0.06);
}
.nav-group { display: inline-flex; align-items: center; gap: 4px; }
.nav-sep { width: 1px; height: 18px; background: #e8eef5; margin: 0 2px; }
.nav-btn {
  appearance: none; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; gap: 4px;
  height: 28px; padding: 0 10px; border-radius: 7px;
  border: 1px solid #dde6f2; background: #f8fafc; color: #334155;
  font-size: 11.6px; font-weight: 700; line-height: 1; white-space: nowrap;
  transition: background 0.12s, border-color 0.12s, color 0.12s, opacity 0.12s;
}
.nav-btn:hover:not(:disabled) { background: #eff6ff; border-color: #bfdbfe; color: #2563eb; }
.nav-btn:active:not(:disabled) { transform: translateY(0.5px); }
.nav-btn:disabled { opacity: 0.4; cursor: not-allowed; background: #f8fafc; }
.nav-btn.primary { background: #f0f6ff; border-color: #cfe0fc; color: #2563eb; }
.nav-btn.primary:hover:not(:disabled) { background: #e3efff; border-color: #b4d0fa; }
.nav-select {
  height: 28px; max-width: 215px; border-radius: 7px;
  border: 1px solid #dde6f2; background: #ffffff; color: #334155;
  font-size: 11.6px; font-weight: 600; padding: 0 8px; cursor: pointer;
}
.nav-select:focus { outline: 2px solid #bfdbfe; outline-offset: 1px; }
.nav-pos {
  font-size: 10.8px; font-weight: 800; color: #64748b;
  background: #f3f6fa; border: 1px solid #e6edf5;
  border-radius: 999px; padding: 3px 9px; white-space: nowrap;
}
.nav-hint {
  margin-left: auto; font-size: 10.4px; color: #8494a7; white-space: nowrap;
}
.nav-hint kbd { font-size: 9.6px; padding: 1px 4px; }

.foot-nav {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  background: #f8fafd; border: 1px solid #e6edf5; border-radius: 12px;
  padding: 10px 14px; margin-top: 10px;
}

/* Soft airy hero */
.hero {
  background: linear-gradient(135deg, #fcfdff 0%, #f2f7ff 52%, #f8f5ff 100%);
  border: 1px solid #e4ecfa; border-radius: 16px; padding: 18px 22px;
  display: flex; align-items: center; gap: 18px; flex-wrap: wrap; margin-bottom: 12px;
  box-shadow: 0 2px 8px rgba(148, 163, 184, 0.08);
}
.hero h1 { margin: 0; font-size: 20.5px; font-weight: 800; letter-spacing: -0.02em; color: #1e293b; }
.hero p { margin: 4px 0 0; font-size: 12.6px; color: #64748b; }
.hero-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.htag {
  font-size: 10.4px; font-weight: 700; padding: 2px 8px; border-radius: 999px;
  border: 1px solid transparent;
}

/* Light pastel TOC pills */
.toc { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
.toc a {
  text-decoration: none; font-size: 11.2px; font-weight: 700; color: #3b6fd8;
  background: #f3f7ff; border: 1px solid #dbe8fc; padding: 4px 10px; border-radius: 999px;
  transition: background 0.12s, border-color 0.12s, color 0.12s;
}
.toc a:hover { background: #e6f0ff; border-color: #c2d9fb; }
.toc a.active { background: #dbeafe; border-color: #93c5fd; color: #1e40af; }

/* Sections */
.sec {
  background: #ffffff; border: 1px solid #e9eff7; border-radius: 14px;
  padding: 16px 20px; margin-bottom: 14px;
  scroll-margin-top: 58px;
  box-shadow: 0 1px 4px rgba(148, 163, 184, 0.07);
  transition: border-color 0.25s, box-shadow 0.25s;
}
.sec.flash {
  border-color: #93c5fd;
  box-shadow: 0 0 0 3px rgba(147, 197, 253, 0.26);
}
.sec-title {
  display: flex; align-items: center; gap: 8px; margin: 0 0 10px;
  font-size: 15px; font-weight: 800; color: #1e293b;
  border-bottom: 1px solid #f1f5f9; padding-bottom: 7px;
}
.sec-sub { font-size: 12px; color: #64748b; margin: -4px 0 12px; }

/* Soft 3-Step Flow */
.flow { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; }
.step {
  background: #f9fbff; border: 1px solid #e6edf7; border-top: 3px solid #93c5fd;
  border-radius: 11px; padding: 12px 14px;
}
.step.s2 { background: #faf8ff; border-color: #ece6fa; border-top-color: #c4b5fd; }
.step.s3 { background: #f6fcf9; border-color: #dff3e8; border-top-color: #6ee7b7; }
.step-num {
  display: inline-block; font-size: 9.8px; font-weight: 800; letter-spacing: 0.04em;
  text-transform: uppercase; color: #1d4ed8; background: #e0edff;
  border: 1px solid #c7dfff; padding: 2px 8px; border-radius: 999px; margin-bottom: 6px;
}
.step.s2 .step-num { color: #6d28d9; background: #ede9fe; border-color: #ddd6fe; }
.step.s3 .step-num { color: #047857; background: #dcfce7; border-color: #bbf7d0; }
.step > b { display: block; font-size: 12.8px; color: #1e293b; margin-bottom: 3px; }
.step > span { font-size: 11.6px; color: #526277; }

/* Diagram Cards */
.dg-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; }
.dg-card {
  background: #fafcff; border: 1px solid #e8eef6; border-radius: 11px; padding: 10px;
}
.dg-card h4 {
  margin: 0 0 6px; font-size: 12px; font-weight: 800; color: #1e293b;
  display: flex; justify-content: space-between; align-items: center;
}
.dg-card p { margin: 6px 0 0; font-size: 11px; color: #526277; }
.dg-svg {
  background: #ffffff; border: 1px solid #edf2f7; border-radius: 8px; display: block;
}

.two-col { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 11px; margin-top: 11px; }

/* Pastel badges */
.badge { font-size: 9.8px; font-weight: 800; padding: 2px 7px; border-radius: 999px; white-space: nowrap; }
.b-g { background: #e8faf2; color: #047857; border: 1px solid #c6f1dc; }
.b-r { background: #fef0f0; color: #b91c1c; border: 1px solid #fbd5d5; }
.b-v { background: #f3effe; color: #6d28d9; border: 1px solid #e0d6fc; }
.b-b { background: #eaf4ff; color: #0369a1; border: 1px solid #cbe4fb; }
.b-a { background: #fef8e7; color: #b45309; border: 1px solid #fae5b2; }
.b-n { background: #f4f6f9; color: #64748b; border: 1px solid #e5eaf0; }

/* Tables */
table { width: 100%; border-collapse: collapse; font-size: 11.9px; }
th {
  background: #f6f9fc; color: #475569; font-size: 10.6px; text-transform: uppercase;
  letter-spacing: 0.03em; font-weight: 800; text-align: left;
  padding: 7px 9px; border-bottom: 1px solid #e6edf5;
}
td { padding: 7px 9px; border-bottom: 1px solid #f2f5f9; vertical-align: top; color: #334155; }
tr:last-child td { border-bottom: none; }
kbd {
  display: inline-block; padding: 1.5px 6px; font-size: 10.6px; font-weight: 700;
  color: #334155; background: #f4f7fb; border: 1px solid #d7e1ee;
  border-bottom-width: 2px; border-radius: 5px; white-space: nowrap;
}
code {
  background: #f3f6fb; border: 1px solid #e6edf6; padding: 1px 5px; border-radius: 4px;
  font-size: 11px; font-weight: 700; color: #334155;
}

/* Pastel Score stacked bar */
.score-bar {
  display: flex; width: 100%; height: 32px; border-radius: 10px; overflow: hidden;
  border: 1px solid #e2eaf4; margin: 8px 0 10px;
}
.sb {
  display: flex; align-items: center; justify-content: center;
  font-size: 10.6px; font-weight: 800; white-space: nowrap;
  border-right: 1px solid rgba(255,255,255,0.85);
}
.sb:last-child { border-right: none; }

/* Setup cards with mini pattern SVGs */
.su-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; }
.su-card {
  border: 1px solid #e8eef6; border-radius: 11px; padding: 10px 12px; background: #fcfdff;
}
.su-card > b { font-size: 12.1px; color: #1e293b; display: block; margin-bottom: 5px; }
.su-card > p { margin: 6px 0 0; font-size: 11.2px; color: #526277; }

/* Color legend swatches */
.sw-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 8px; }
.sw {
  display: flex; align-items: center; gap: 9px; padding: 7px 10px;
  border: 1px solid #e8eef6; border-radius: 10px; background: #fcfdff;
}
.sw-box { width: 30px; height: 22px; border-radius: 6px; border: 1px solid rgba(100,116,139,0.12); flex-shrink: 0; }
.sw div b { display: block; font-size: 11.3px; color: #1e293b; }
.sw div span { display: block; font-size: 10.3px; color: #64748b; }

/* Pill showcase */
.pill-row {
  display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
  margin-top: 10px; padding: 10px 12px;
  background: #f9fbfe; border: 1px solid #e8eef6; border-radius: 10px;
}

/* Tabs overview cards with mini wireframes */
.tab-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(205px, 1fr)); gap: 10px; }
.tab-card {
  border: 1px solid #e6edf7; border-left: 4px solid #93c5fd;
  border-radius: 10px; padding: 10px 12px; background: #f9fbff;
}
.tab-card.t2 { border-left-color: #6ee7b7; background: #f7fdf9; border-color: #e2f3ea; }
.tab-card.t3 { border-left-color: #c4b5fd; background: #faf8ff; border-color: #ece6fa; }
.tab-card.t4 { border-left-color: #fcd34d; background: #fffdf5; border-color: #f6eed5; }
.tab-card > b { font-size: 12.4px; color: #1e293b; display: block; margin-bottom: 5px; }
.tab-card > span { display: block; font-size: 11.2px; color: #526277; margin-top: 6px; }

.note {
  background: #f3f7ff; border: 1px solid #dce8fc; border-radius: 10px;
  padding: 10px 14px; font-size: 11.6px; color: #2d4f8f; margin-top: 10px;
}
.note.warm {
  background: #fffaf0; border-color: #f8e4bc; color: #8a5314;
}
.caption-box {
  background: #f8fafd; border: 1px solid #e8eef6; border-radius: 10px;
  padding: 10px 14px; margin-top: 10px;
}
</style>
</head>
<body>

<!-- STICKY NAV BAR -->
<div class="nav-bar" role="navigation" aria-label="User manual navigation">
  <div class="nav-group">
    <button type="button" class="nav-btn" id="btn-back" title="Go back to previous visited section (Alt + Left)" disabled>← Back</button>
    <button type="button" class="nav-btn" id="btn-fwd" title="Go forward to next visited section (Alt + Right)" disabled>Forward →</button>
  </div>
  <span class="nav-sep"></span>
  <div class="nav-group">
    <button type="button" class="nav-btn primary" id="btn-prev" title="Previous section ([)">‹ Prev</button>
    <select class="nav-select" id="sec-jump" aria-label="Jump to section">
      <option value="start">1. Quick Start</option>
      <option value="shortcuts">2. UI Map &amp; Shortcuts</option>
      <option value="tabs">3. Tabs Guide</option>
      <option value="ribbon">4. MA Ribbon &amp; SM Diagrams</option>
      <option value="radar">5. Ribbon Radar Map</option>
      <option value="score">6. Confluence Score</option>
      <option value="setups">7. Trade Setups</option>
      <option value="mar">8. MAR-Short / Long</option>
      <option value="glossary">9. Column Dictionary</option>
      <option value="colors">10. Pastel Color Legend</option>
      <option value="filtering">11. Stock Filtering Playbook</option>
      <option value="data">12. Data Flow &amp; Tips</option>
    </select>
    <button type="button" class="nav-btn primary" id="btn-next" title="Next section (])">Next ›</button>
  </div>
  <span class="nav-sep"></span>
  <span class="nav-pos" id="sec-pos">1 / 12</span>
  <button type="button" class="nav-btn" id="btn-top" title="Scroll back to top (Home)">↑ Top</button>
  <span class="nav-hint">Keys: <kbd>Alt</kbd>+<kbd>←/→</kbd> history · <kbd>[</kbd>/<kbd>]</kbd> section</span>
</div>

<!-- HERO -->
<div class="hero">
  <svg width="58" height="58" viewBox="0 0 48 48" style="flex-shrink:0;">
    <rect x="2" y="2" width="44" height="44" rx="13" fill="#ffffff" stroke="#e4ecfa"/>
    <path d="M7 29 C15 26 21 12 40 10" fill="none" stroke="#7dd3fc" stroke-width="3.2" stroke-linecap="round"/>
    <path d="M7 33 C16 30 23 17 40 15" fill="none" stroke="#93c5fd" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M7 36.5 C17 34 24 22.5 40 21" fill="none" stroke="#c4b5fd" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M7 39.5 C18 38 25 28 40 26.5" fill="none" stroke="#6ee7b7" stroke-width="1.9" stroke-linecap="round"/>
    <circle cx="40" cy="10" r="3" fill="#34d399" stroke="#ffffff" stroke-width="1"/>
  </svg>
  <div style="flex:1;min-width:240px;">
    <h1>Ribbon Filter — Visual User Manual</h1>
    <p>Light, picture-first guide to every tab, shortcut, ribbon pattern, Strength Meter signal, breakout rule, and filter recipe.</p>
    <div class="hero-tags">
      <span class="htag" style="background:#eff6ff;color:#1d4ed8;border-color:#dbeafe;">〰️ MA Ribbon 3–60</span>
      <span class="htag" style="background:#f5f3ff;color:#6d28d9;border-color:#e9d5ff;">⚡ Strength Meter (SM)</span>
      <span class="htag" style="background:#ecfdf5;color:#047857;border-color:#d1fae5;">📈 RS vs NIFTY SMA(50)</span>
      <span class="htag" style="background:#fffbeb;color:#b45309;border-color:#fde68a;">🚀 PD / PW / PM Breakout</span>
    </div>
  </div>
</div>

<!-- QUICK JUMP -->
<div class="toc">
  <a href="#start">1. Quick Start</a>
  <a href="#shortcuts">2. UI Map &amp; Shortcuts</a>
  <a href="#tabs">3. Tabs Guide</a>
  <a href="#ribbon">4. Ribbon &amp; SM Diagrams</a>
  <a href="#radar">5. Ribbon Radar</a>
  <a href="#score">6. Confluence Score</a>
  <a href="#setups">7. Trade Setups</a>
  <a href="#mar">8. MAR-Short / Long</a>
  <a href="#glossary">9. Column Dictionary</a>
  <a href="#colors">10. Color Legend</a>
  <a href="#filtering">11. Filtering Playbook</a>
  <a href="#data">12. Data Flow &amp; Tips</a>
</div>

<!-- 1. QUICK START -->
<div class="sec" id="start">
  <h2 class="sec-title">🚀 1. Quick Start — 3-Step Workflow</h2>
  <p class="sec-sub">Pure chart-timeframe <b>SMMA (RMA)</b> MA Ribbons + <b>Strength Meter (SM)</b> + <b>RS vs NIFTY(50)</b>.</p>

  <!-- Visual 3-Step Pipeline Banner -->
  <svg viewBox="0 0 760 88" width="100%" height="88" class="dg-svg" style="margin-bottom:11px;background:linear-gradient(90deg,#f9fbff 0%,#faf8ff 50%,#f6fcf9 100%);">
    <defs>
      <marker id="arrLight" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0 1 L8 5 L0 9 z" fill="#94a3b8"/>
      </marker>
    </defs>
    <!-- Box 1 -->
    <rect x="18" y="14" width="212" height="60" rx="12" fill="#eff6ff" stroke="#cfe0fc"/>
    <circle cx="48" cy="44" r="16" fill="#dbeafe" stroke="#bfdbfe"/>
    <text x="48" y="48.5" font-size="14" text-anchor="middle">🔌</text>
    <text x="74" y="38" font-size="12" font-weight="800" fill="#1e40af">1. Connect &amp; Sync</text>
    <text x="74" y="54" font-size="10.2" fill="#4f6d9e">Broker Login · NSE.json · F&amp;O</text>
    <!-- Arrow 1 -->
    <line x1="234" y1="44" x2="268" y2="44" stroke="#94a3b8" stroke-width="1.8" stroke-dasharray="3,2" marker-end="url(#arrLight)"/>
    <!-- Box 2 -->
    <rect x="274" y="14" width="212" height="60" rx="12" fill="#f5f3ff" stroke="#e4d9fb"/>
    <circle cx="304" cy="44" r="16" fill="#ede9fe" stroke="#ddd6fe"/>
    <text x="304" y="48.5" font-size="14" text-anchor="middle">🎛️</text>
    <text x="330" y="38" font-size="12" font-weight="800" fill="#6d28d9">2. Filter Universe</text>
    <text x="330" y="54" font-size="10.2" fill="#705999">TF 15m · SMMA · LTP ≥ ₹1500</text>
    <!-- Arrow 2 -->
    <line x1="490" y1="44" x2="524" y2="44" stroke="#94a3b8" stroke-width="1.8" stroke-dasharray="3,2" marker-end="url(#arrLight)"/>
    <!-- Box 3 -->
    <rect x="530" y="14" width="212" height="60" rx="12" fill="#ecfdf5" stroke="#ccf2e0"/>
    <circle cx="560" cy="44" r="16" fill="#d1fae5" stroke="#a7f3d0"/>
    <text x="560" y="48.5" font-size="14" text-anchor="middle">🎯</text>
    <text x="586" y="38" font-size="12" font-weight="800" fill="#047857">3. Radar → Execute</text>
    <text x="586" y="54" font-size="10.2" fill="#3b7d66">Hover SVG · Right-click TV</text>
  </svg>

  <div class="flow">
    <div class="step">
      <span class="step-num">Step 1 · Connect</span>
      <b>Broker Login &amp; Bhavcopy</b>
      <span>Open the <b>left sidebar</b>, log in with <b>Upstox</b>, <b>Definedge OTP</b>, or <b>AliceBlue</b>. <code>NSE.json</code> updates daily automatically. Fetch or upload <b>F&amp;O</b> (default) or <b>CM</b> Bhavcopy — the app auto-detects the segment from <code>Sgmt</code>.</span>
    </div>
    <div class="step s2">
      <span class="step-num">Step 2 · Filter</span>
      <b>Scan TF, Scope &amp; Core Rules</b>
      <span>Use the <b>right Scanner Filters sidebar</b>. By default, <b>Stock Group</b> is unchecked = <b>All Spot (224 F&amp;O stocks &amp; 6 indices)</b>, <code>MA Type = SMMA (RMA)</code>, <code>LTP ≥ ₹1500</code>, and <code>Sqz ATR = 0.45</code>.</span>
    </div>
    <div class="step s3">
      <span class="step-num">Step 3 · Capture</span>
      <b>Radar → Hover → Execute</b>
      <span>Scan the <b>Ribbon Radar</b> for soft green <b>LAUNCHPAD</b> bubbles, click a quick chip (e.g. <code>🔥 Actionable</code> or <code>💥 Squeeze</code>), <b>hover the Symbol</b> to verify the live SVG ribbon chart + <code>MAR-Short/Long</code>, then <b>right-click → TradingView</b>.</span>
    </div>
  </div>
</div>

<!-- 2. UI MAP & SHORTCUTS -->
<div class="sec" id="shortcuts">
  <h2 class="sec-title">⌨️ 2. Screen Layout Map &amp; Shortcuts</h2>
  <p class="sec-sub">Where every button, sidebar, hover preview, and refresh control lives on screen.</p>

  <!-- UI Anatomy Mockup SVG -->
  <svg viewBox="0 0 760 198" width="100%" height="198" class="dg-svg" style="margin-bottom:12px;background:#fafcff;">
    <!-- Left Sidebar -->
    <rect x="10" y="10" width="118" height="178" rx="9" fill="#f4f7fb" stroke="#dce5f2"/>
    <text x="69" y="29" font-size="9.8" font-weight="800" text-anchor="middle" fill="#475569">LEFT SIDEBAR</text>
    <rect x="20" y="39" width="98" height="26" rx="5" fill="#ffffff" stroke="#e2eaf4"/>
    <text x="69" y="55" font-size="8.8" text-anchor="middle" fill="#64748b">Broker Login</text>
    <rect x="20" y="72" width="98" height="30" rx="5" fill="#eff6ff" stroke="#cfe0fc"/>
    <text x="69" y="86" font-size="8.5" font-weight="700" text-anchor="middle" fill="#2563eb">NSE.json · CM · FO</text>
    <text x="69" y="96" font-size="7.8" text-anchor="middle" fill="#64748b">Bhavcopy Sync</text>
    <rect x="20" y="110" width="98" height="30" rx="5" fill="#ecfdf5" stroke="#ccf2e0"/>
    <text x="69" y="124" font-size="8.6" font-weight="700" text-anchor="middle" fill="#047857">Auto Refresh</text>
    <text x="69" y="134" font-size="7.8" text-anchor="middle" fill="#64748b">ON · 60s slider</text>
    <rect x="20" y="148" width="98" height="26" rx="5" fill="#ffffff" stroke="#e2eaf4"/>
    <text x="69" y="164" font-size="8.4" text-anchor="middle" fill="#64748b">Token &amp; Cache Info</text>

    <!-- Main Center -->
    <rect x="138" y="10" width="466" height="44" rx="9" fill="linear-gradient(90deg,#f2f7ff,#f8f5ff)" stroke="#dce8fc"/>
    <rect x="138" y="10" width="466" height="44" rx="9" fill="#f3f7ff" stroke="#dce8fc"/>
    <path d="M150 37 C157 34 162 23 175 21" fill="none" stroke="#7dd3fc" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M150 41 C158 38 163 29 175 27" fill="none" stroke="#c4b5fd" stroke-width="1.8" stroke-linecap="round"/>
    <text x="184" y="30" font-size="11.5" font-weight="800" fill="#1e293b">Ribbon Filter</text>
    <text x="184" y="42" font-size="8.4" fill="#64748b">MA Ribbon · Momentum &amp; Relative Strength Scanner</text>
    <rect x="522" y="21" width="70" height="22" rx="11" fill="#e8faf2" stroke="#c6f1dc"/>
    <text x="557" y="35" font-size="8.5" font-weight="700" text-anchor="middle" fill="#047857">● LIVE</text>

    <!-- Tab Bar -->
    <rect x="138" y="61" width="466" height="25" rx="6" fill="#ffffff" stroke="#e6edf5"/>
    <text x="164" y="77" font-size="8.8" font-weight="800" fill="#2563eb">Spot</text>
    <line x1="146" y1="84" x2="188" y2="84" stroke="#60a5fa" stroke-width="2"/>
    <text x="206" y="77" font-size="8.8" fill="#64748b">Options</text>
    <text x="260" y="77" font-size="8.8" fill="#64748b">HawkEye</text>
    <text x="319" y="77" font-size="8.8" fill="#64748b">Inspector</text>
    <text x="378" y="77" font-size="8.8" fill="#64748b">User Manual</text>
    <rect x="577" y="65" width="20" height="17" rx="4" fill="#f4f7fb" stroke="#d7e1ee"/>
    <text x="587" y="76.5" font-size="9" text-anchor="middle">🔄</text>

    <!-- Table + Hover Callout -->
    <rect x="138" y="93" width="466" height="95" rx="8" fill="#ffffff" stroke="#e6edf5"/>
    <rect x="145" y="100" width="205" height="18" rx="4" fill="#f4f7fb"/>
    <text x="152" y="112" font-size="8" font-weight="700" fill="#475569">SYMBOL  │  VISUAL  │  LTP  │  SCORE  │  SETUP</text>
    <rect x="145" y="122" width="60" height="18" rx="4" fill="#eff6ff" stroke="#93c5fd" stroke-dasharray="2,2"/>
    <text x="175" y="134" font-size="8.2" font-weight="800" text-anchor="middle" fill="#1d4ed8">RELIANCE</text>
    <line x1="206" y1="131" x2="232" y2="131" stroke="#93c5fd" stroke-width="1.3"/>
    <rect x="232" y="119" width="222" height="60" rx="8" fill="#fcfdff" stroke="#c7dfff"/>
    <text x="242" y="132" font-size="8.2" font-weight="800" fill="#1e40af">Live Hover SVG Popup</text>
    <path d="M242 166 C265 158 290 144 332 138" fill="none" stroke="#60a5fa" stroke-width="1.5"/>
    <path d="M242 170 C268 164 292 152 332 146" fill="none" stroke="#cbd5e1" stroke-width="1.3"/>
    <rect x="344" y="126" width="50" height="44" rx="4" fill="#f3fcf7" stroke="#d5f2e3"/>
    <text x="369" y="140" font-size="7" font-weight="700" text-anchor="middle" fill="#047857">MAR-S</text>
    <line x1="351" y1="147" x2="387" y2="147" stroke="#6ee7b7" stroke-width="3"/>
    <line x1="351" y1="154" x2="379" y2="154" stroke="#6ee7b7" stroke-width="3"/>
    <line x1="351" y1="161" x2="372" y2="161" stroke="#93c5fd" stroke-width="3"/>
    <rect x="399" y="126" width="48" height="44" rx="4" fill="#f8fafd" stroke="#e4ecf5"/>
    <text x="423" y="140" font-size="7" font-weight="700" text-anchor="middle" fill="#64748b">MAR-L</text>
    <line x1="406" y1="147" x2="439" y2="147" stroke="#cbd5e1" stroke-width="3"/>
    <line x1="406" y1="154" x2="432" y2="154" stroke="#cbd5e1" stroke-width="3"/>
    <line x1="406" y1="161" x2="426" y2="161" stroke="#cbd5e1" stroke-width="3"/>

    <!-- Right-click note -->
    <rect x="466" y="124" width="128" height="48" rx="7" fill="#fffdf5" stroke="#f5e6bd"/>
    <text x="530" y="139" font-size="8" font-weight="800" text-anchor="middle" fill="#92400e">Right-Click Symbol</text>
    <text x="530" y="152" font-size="7.6" text-anchor="middle" fill="#a16207">• Open TradingView</text>
    <text x="530" y="163" font-size="7.6" text-anchor="middle" fill="#a16207">• Copy Ticker</text>
    <text x="175" y="154" font-size="7.6" text-anchor="middle" fill="#64748b">Hover Symbol only</text>
    <text x="175" y="164" font-size="7.6" text-anchor="middle" fill="#94a3b8">(normal cursor)</text>

    <!-- Right Filter Drawer -->
    <rect x="614" y="10" width="136" height="178" rx="9" fill="#faf8ff" stroke="#e4d9fb"/>
    <text x="676" y="29" font-size="9.5" font-weight="800" text-anchor="middle" fill="#6d28d9">SCANNER FILTERS</text>
    <text x="734" y="29" font-size="10" font-weight="800" fill="#7c3aed">»</text>
    <rect x="624" y="39" width="116" height="22" rx="5" fill="#ffffff" stroke="#e6dff7"/>
    <text x="682" y="53" font-size="8.2" text-anchor="middle" fill="#64748b">Search · Stock Group</text>
    <rect x="624" y="67" width="116" height="34" rx="5" fill="#ffffff" stroke="#e6dff7"/>
    <text x="682" y="81" font-size="8.2" font-weight="700" text-anchor="middle" fill="#5b21b6">Core 2×2 Grid</text>
    <text x="682" y="93" font-size="7.6" text-anchor="middle" fill="#64748b">TF · Sort · MA · Sqz ATR</text>
    <rect x="624" y="107" width="116" height="21" rx="5" fill="#ffffff" stroke="#e6dff7"/>
    <text x="682" y="121" font-size="8" text-anchor="middle" fill="#64748b">LTP ≥ ₹1500 (ON)</text>
    <rect x="624" y="134" width="116" height="21" rx="5" fill="#f3effe" stroke="#ddd6fe"/>
    <text x="682" y="148" font-size="8" text-anchor="middle" fill="#6d28d9">⚡ Trade-Capture</text>
    <rect x="624" y="160" width="116" height="21" rx="5" fill="#f3effe" stroke="#ddd6fe"/>
    <text x="682" y="174" font-size="8" text-anchor="middle" fill="#6d28d9">📡 SM &amp; Breakout · Cols</text>
  </svg>

  <table>
    <thead>
      <tr><th style="width:27%;">Action / Control</th><th style="width:22%;">Where</th><th>What It Does</th></tr>
    </thead>
    <tbody>
      <tr><td><kbd>Hover Symbol</kbd></td><td><b>Spot · Options · Indices</b></td><td>Opens the floating live SVG chart (candles, Short 3–15, Long 30–60, SM, RS/NIFTY SMA50) + descending <code>MAR-Short</code> / <code>MAR-Long</code> tables. Other columns stay clear for reading numbers.</td></tr>
      <tr><td><kbd>Hover Symbol 👁</kbd></td><td><b>HawkEye</b></td><td>Opens a <b>3-panel side-by-side live chart</b> showing <b>ATM CE · SPOT · ATM PE</b> together for instant directional confirmation.</td></tr>
      <tr><td><kbd>Hover CE / SPOT / PE</kbd></td><td><b>HawkEye</b></td><td>Opens the focused single-leg live SVG chart alongside its <code>MAR-Short</code> / <code>MAR-Long</code> tables and signal reasons.</td></tr>
      <tr><td><kbd>Right-Click Symbol</kbd></td><td>All tables</td><td>Opens context menu: <b>Open Chart on TradingView</b> (synced to active <code>Scan TF</code>) or <b>Copy Ticker</b>.</td></tr>
      <tr><td><kbd>»</kbd> / <kbd>«</kbd></td><td>Right Sidebar edge</td><td>Instantly collapses or expands the <b>Scanner Filters</b> drawer (CSS-only, zero reload).</td></tr>
      <tr><td><kbd>↺</kbd></td><td>Top-right of Filters</td><td>Resets all filters, setup tags, and visible columns back to clean defaults.</td></tr>
      <tr><td><kbd>🔄</kbd></td><td>Far right of Tab Bar</td><td>Manually refreshes live LTP &amp; today's intraday candles across all loaded symbols.</td></tr>
      <tr><td><kbd>Auto Refresh</kbd></td><td>Left Sidebar</td><td>Non-blocking timer (<code>15–300 sec</code>, default <b>60s</b>) that automatically updates Spot, Indices, Options &amp; HawkEye live.</td></tr>
      <tr><td><kbd>Alt + ← / →</kbd> · <kbd>[ / ]</kbd></td><td>User Manual</td><td>History Back / Forward and Prev / Next section navigation inside this manual.</td></tr>
      <tr><td><kbd>📥 CSV</kbd></td><td>Spot Table header</td><td>Downloads the currently filtered table (with all metrics &amp; confluence reasons) as a timestamped CSV.</td></tr>
    </tbody>
  </table>
</div>

<!-- 3. TABS GUIDE -->
<div class="sec" id="tabs">
  <h2 class="sec-title">🗂️ 3. Segment / Tab Guide</h2>
  <div class="tab-grid">
    <div class="tab-card">
      <b>📊 Spot</b>
      <svg viewBox="0 0 180 48" width="100%" height="48" class="dg-svg">
        <rect x="6" y="7" width="40" height="8" rx="4" fill="#dbeafe"/>
        <rect x="50" y="7" width="36" height="8" rx="4" fill="#e8faf2"/>
        <rect x="90" y="7" width="38" height="8" rx="4" fill="#f3effe"/>
        <rect x="6" y="21" width="168" height="8" rx="3" fill="#f1f5f9"/>
        <rect x="6" y="33" width="120" height="8" rx="3" fill="#eff6ff"/>
        <rect x="130" y="33" width="44" height="8" rx="3" fill="#dcfce7"/>
      </svg>
      <span>Scans all <b>224 F&amp;O underlyings</b> (218 stocks + 6 indices: <code>NIFTY</code>, <code>BANKNIFTY</code>, <code>FINNIFTY</code>, <code>MIDCPNIFTY</code>, <code>NIFTYFPI</code>, <code>NIFTYNXT50</code>), or 1 sector basket when <b>Stock Group</b> is checked.</span>
    </div>
    <div class="tab-card t2">
      <b>🎯 Options</b>
      <svg viewBox="0 0 180 48" width="100%" height="48" class="dg-svg">
        <rect x="6" y="7" width="80" height="34" rx="5" fill="#ecfdf5" stroke="#ccf2e0"/>
        <text x="46" y="22" font-size="9" font-weight="800" text-anchor="middle" fill="#047857">ATM CE</text>
        <rect x="18" y="28" width="56" height="6" rx="3" fill="#bbf7d0"/>
        <rect x="94" y="7" width="80" height="34" rx="5" fill="#fef2f2" stroke="#fbd5d5"/>
        <text x="134" y="22" font-size="9" font-weight="800" text-anchor="middle" fill="#b91c1c">ATM PE</text>
        <rect x="106" y="28" width="56" height="6" rx="3" fill="#fecaca"/>
      </svg>
      <span><b>Auto-scans on open</b> (no Scan button!). Defaults: <code>Near Month</code>, <code>Split</code> layout, <code>Min Strike 1000</code>, <code>Max Lot 300</code>. Follows the right-sidebar <b>Stock Group</b> toggle.</span>
    </div>
    <div class="tab-card t3">
      <b>🦅 HawkEye</b>
      <svg viewBox="0 0 180 48" width="100%" height="48" class="dg-svg">
        <rect x="6" y="7" width="52" height="34" rx="5" fill="#ecfdf5" stroke="#ccf2e0"/>
        <text x="32" y="27" font-size="8.6" font-weight="800" text-anchor="middle" fill="#047857">CE</text>
        <rect x="64" y="7" width="52" height="34" rx="5" fill="#eff6ff" stroke="#cfe0fc"/>
        <text x="90" y="27" font-size="8.6" font-weight="800" text-anchor="middle" fill="#1d4ed8">SPOT</text>
        <rect x="122" y="7" width="52" height="34" rx="5" fill="#fef2f2" stroke="#fbd5d5"/>
        <text x="148" y="27" font-size="8.6" font-weight="800" text-anchor="middle" fill="#b91c1c">PE</text>
      </svg>
      <span>Auto-loads side-by-side <b>ATM CE · SPOT · ATM PE</b> scores, Setups, mini Spot Ribbon sparkline, <code>% CHG</code>, and <code>RS50%</code>. Hover <b>Symbol</b> for all 3 live charts at once.</span>
    </div>
    <div class="tab-card t4">
      <b>🧭 Inspector</b>
      <svg viewBox="0 0 180 48" width="100%" height="48" class="dg-svg">
        <path d="M10 38 C38 35 66 18 112 12" fill="none" stroke="#60a5fa" stroke-width="1.8" stroke-linecap="round"/>
        <path d="M10 41 C40 38 68 24 112 19" fill="none" stroke="#cbd5e1" stroke-width="1.4" stroke-linecap="round"/>
        <rect x="122" y="8" width="23" height="32" rx="3" fill="#eff6ff" stroke="#dbeafe"/>
        <rect x="149" y="8" width="23" height="32" rx="3" fill="#f8fafc" stroke="#e6edf5"/>
      </svg>
      <span>Deep-dive view for any single stock: full-width <b>68-bar SVG Ribbon Chart</b>, 5 KPI cards, complete <b>MAR-Short</b> &amp; <b>MAR-Long</b> tables, confluence reasons, and Setup Playbook cards.</span>
    </div>
  </div>
</div>

<!-- 4. MA RIBBON & STRENGTH METER DIAGRAMS -->
<div class="sec" id="ribbon">
  <h2 class="sec-title">〰️ 4. MA Ribbon &amp; Strength Meter Diagrams</h2>
  <p class="sec-sub">Short Ribbon = <b>3, 5, 8, 10, 12, 15</b> (soft blue lines, momentum) · Long Ribbon = <b>30, 35, 40, 45, 50, 60</b> (soft slate lines, trend).</p>
  <div class="dg-grid">
    <div class="dg-card">
      <h4>BULL FAN <span class="badge b-g">0/0 Brk</span></h4>
      <svg viewBox="0 0 180 76" width="100%" height="76" class="dg-svg">
        <path d="M8 62 C55 58 100 44 172 36" fill="none" stroke="#cbd5e1" stroke-width="1.3"/>
        <path d="M8 60 C55 55 100 40 172 31" fill="none" stroke="#94a3b8" stroke-width="1.3"/>
        <path d="M8 58 C55 52 100 36 172 26" fill="none" stroke="#64748b" stroke-width="1.3"/>
        <path d="M8 50 C55 42 100 22 172 10" fill="none" stroke="#93c5fd" stroke-width="1.5"/>
        <path d="M8 52 C55 45 100 26 172 14" fill="none" stroke="#60a5fa" stroke-width="1.5"/>
        <path d="M8 54 C55 48 100 30 172 18" fill="none" stroke="#3b82f6" stroke-width="1.4"/>
        <circle cx="172" cy="8" r="3.2" fill="#34d399" stroke="#fff" stroke-width="1"/>
      </svg>
      <p>Perfect ascending stack (<code>3&gt;5&gt;8&gt;10&gt;12&gt;15</code> above <code>30..60</code>). Strong uptrend — look for <b>PB-M30 ▲</b> pullbacks.</p>
    </div>

    <div class="dg-card">
      <h4>SQUEEZE <span class="badge b-v">SQZ</span></h4>
      <svg viewBox="0 0 180 76" width="100%" height="76" class="dg-svg">
        <path d="M8 22 C45 38 75 40 135 39 C150 39 162 39 172 38" fill="none" stroke="#cbd5e1" stroke-width="1.3"/>
        <path d="M8 28 C45 40 75 41 135 40 C150 40 162 40 172 39" fill="none" stroke="#94a3b8" stroke-width="1.3"/>
        <path d="M8 46 C45 42 75 40 135 40 C150 40 162 39 172 37" fill="none" stroke="#93c5fd" stroke-width="1.5"/>
        <path d="M8 50 C45 44 75 41 135 41 C150 41 162 40 172 38" fill="none" stroke="#60a5fa" stroke-width="1.5"/>
        <rect x="92" y="30" width="76" height="19" rx="9" fill="rgba(167,139,250,0.16)" stroke="#a78bfa" stroke-dasharray="3,2" stroke-width="1.1"/>
        <circle cx="172" cy="36" r="3.2" fill="#fbbf24" stroke="#fff" stroke-width="1"/>
      </svg>
      <p>Short ribbon tightly pinched (<code>≤ Sqz ATR</code> or bottom 15% of 40 bars). Coiled spring — watch for <b>SQZ-BRK</b> release!</p>
    </div>

    <div class="dg-card">
      <h4>BEAR FAN <span class="badge b-r">0/0 Brk</span></h4>
      <svg viewBox="0 0 180 76" width="100%" height="76" class="dg-svg">
        <path d="M8 14 C55 18 100 32 172 40" fill="none" stroke="#cbd5e1" stroke-width="1.3"/>
        <path d="M8 16 C55 21 100 36 172 45" fill="none" stroke="#94a3b8" stroke-width="1.3"/>
        <path d="M8 18 C55 24 100 40 172 50" fill="none" stroke="#64748b" stroke-width="1.3"/>
        <path d="M8 22 C55 28 100 46 172 58" fill="none" stroke="#3b82f6" stroke-width="1.4"/>
        <path d="M8 24 C55 31 100 50 172 62" fill="none" stroke="#60a5fa" stroke-width="1.5"/>
        <path d="M8 26 C55 34 100 54 172 66" fill="none" stroke="#93c5fd" stroke-width="1.5"/>
        <circle cx="172" cy="68" r="3.2" fill="#f87171" stroke="#fff" stroke-width="1"/>
      </svg>
      <p>Perfect descending stack (<code>3&lt;5&lt;8&lt;10&lt;12&lt;15</code> below <code>30..60</code>). Strong downtrend — favor PE / short rallies.</p>
    </div>

    <div class="dg-card">
      <h4>TWIST ▲ <span class="badge b-b">Early Flip</span></h4>
      <svg viewBox="0 0 180 76" width="100%" height="76" class="dg-svg">
        <path d="M8 26 C60 32 110 38 172 44" fill="none" stroke="#cbd5e1" stroke-width="1.3"/>
        <path d="M8 30 C60 36 110 42 172 47" fill="none" stroke="#94a3b8" stroke-width="1.3"/>
        <path d="M8 58 C65 56 105 32 172 16" fill="none" stroke="#60a5fa" stroke-width="1.6"/>
        <path d="M8 61 C65 59 105 36 172 21" fill="none" stroke="#93c5fd" stroke-width="1.4"/>
        <circle cx="104" cy="39" r="6" fill="rgba(52,211,153,0.18)" stroke="#34d399" stroke-width="1.4"/>
      </svg>
      <p>Short ribbon flips order &amp; crosses over Long ribbon. Marks the <b>R-Time</b> crossover for early turn watching.</p>
    </div>
  </div>

  <!-- Two deep visual explainers: EXT ATR Ruler + Strength Meter Oscillator -->
  <div class="two-col">
    <div class="dg-card">
      <h4>Candles + Ribbon + EXT ATR Ruler <span class="badge b-a">Stretch</span></h4>
      <svg viewBox="0 0 320 112" width="100%" height="112" class="dg-svg">
        <!-- Long ribbon -->
        <path d="M12 92 C95 86 185 74 306 66" fill="none" stroke="#cbd5e1" stroke-width="1.5"/>
        <path d="M12 86 C95 80 185 68 306 58" fill="none" stroke="#94a3b8" stroke-width="1.6"/>
        <text x="16" y="79" font-size="8.2" font-weight="700" fill="#64748b">M30 (Long start)</text>
        <!-- Short ribbon -->
        <path d="M12 76 C95 66 185 48 306 32" fill="none" stroke="#93c5fd" stroke-width="1.5"/>
        <path d="M12 71 C95 60 185 40 306 24" fill="none" stroke="#60a5fa" stroke-width="1.6"/>
        <!-- Candles -->
        <line x1="48" y1="60" x2="48" y2="75" stroke="#6ee7b7" stroke-width="1.2"/>
        <rect x="44" y="63" width="8" height="9" rx="1" fill="#a7f3d0" stroke="#34d399" stroke-width="0.8"/>
        <line x1="92" y1="53" x2="92" y2="69" stroke="#6ee7b7" stroke-width="1.2"/>
        <rect x="88" y="55" width="8" height="11" rx="1" fill="#a7f3d0" stroke="#34d399" stroke-width="0.8"/>
        <line x1="142" y1="45" x2="142" y2="61" stroke="#fca5a5" stroke-width="1.2"/>
        <rect x="138" y="48" width="8" height="9" rx="1" fill="#fecaca" stroke="#f87171" stroke-width="0.8"/>
        <line x1="196" y1="31" x2="196" y2="51" stroke="#6ee7b7" stroke-width="1.2"/>
        <rect x="192" y="34" width="8" height="13" rx="1" fill="#a7f3d0" stroke="#34d399" stroke-width="0.8"/>
        <line x1="250" y1="14" x2="250" y2="34" stroke="#6ee7b7" stroke-width="1.2"/>
        <rect x="246" y="16" width="8" height="15" rx="1" fill="#6ee7b7" stroke="#10b981" stroke-width="0.8"/>
        <!-- EXT vertical ruler -->
        <line x1="268" y1="16" x2="268" y2="61" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="3,2"/>
        <line x1="263" y1="16" x2="273" y2="16" stroke="#f59e0b" stroke-width="1.4"/>
        <line x1="263" y1="61" x2="273" y2="61" stroke="#f59e0b" stroke-width="1.4"/>
        <rect x="275" y="30" width="38" height="18" rx="4" fill="#fef8e7" stroke="#fae5b2"/>
        <text x="294" y="42" font-size="8.2" font-weight="800" text-anchor="middle" fill="#b45309">EXT</text>
        <text x="16" y="106" font-size="8.4" fill="#64748b">Healthy: ≤ 2.0 ATR · Extended warning: &gt; 2.8 ATR</text>
      </svg>
      <p><b>EXT</b> measures how many <code>ATR(14)</code> bars price has stretched away from <code>M30</code>. Avoid chasing large vertical gaps.</p>
    </div>

    <div class="dg-card">
      <h4>Strength Meter (SM) Oscillator Guide <span class="badge b-v">SM</span></h4>
      <svg viewBox="0 0 320 112" width="100%" height="112" class="dg-svg">
        <!-- Extreme high & low soft bands -->
        <rect x="10" y="10" width="300" height="18" rx="3" fill="rgba(248,113,113,0.09)"/>
        <rect x="10" y="84" width="300" height="18" rx="3" fill="rgba(52,211,153,0.09)"/>
        <!-- Meter 60-70 highlight band -->
        <rect x="10" y="32" width="300" height="13" rx="2" fill="rgba(167,139,250,0.14)"/>
        <line x1="10" y1="28" x2="310" y2="28" stroke="#fca5a5" stroke-dasharray="3,2" stroke-width="1"/>
        <line x1="10" y1="56" x2="310" y2="56" stroke="#e2e8f0" stroke-width="1"/>
        <line x1="10" y1="84" x2="310" y2="84" stroke="#86efac" stroke-dasharray="3,2" stroke-width="1"/>
        <text x="14" y="23" font-size="7.6" font-weight="700" fill="#dc2626">80 Extreme OB</text>
        <text x="14" y="41" font-size="7.6" font-weight="700" fill="#7c3aed">60–70 Meter Band</text>
        <text x="14" y="96" font-size="7.6" font-weight="700" fill="#059669">20 Extreme OS</text>
        <!-- Meter EMA(21) line -->
        <path d="M12 78 C58 76 112 68 168 48 C220 34 264 36 306 42" fill="none" stroke="#c4b5fd" stroke-width="2" stroke-linecap="round"/>
        <!-- Strength line -->
        <path d="M12 88 C45 86 68 62 96 58 C126 54 148 34 195 30 C235 28 265 44 306 50" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round"/>
        <!-- Bull cross dot -->
        <circle cx="79" cy="69" r="4.5" fill="#d1fae5" stroke="#10b981" stroke-width="1.6"/>
        <text x="80" y="81" font-size="7.6" font-weight="800" text-anchor="middle" fill="#047857">SM ▲</text>
        <!-- Bear cross dot -->
        <circle cx="246" cy="36" r="4.5" fill="#fee2e2" stroke="#ef4444" stroke-width="1.6"/>
        <text x="246" y="24" font-size="7.6" font-weight="800" text-anchor="middle" fill="#b91c1c">SM ▼</text>
      </svg>
      <p><b>Strength</b> (blue) crossing above <b>Meter</b> (soft violet) logs a bullish <b>SM</b> time; crossing below logs a bearish <b>SM</b> time.</p>
    </div>
  </div>

  <!-- Inline VISUAL sparkline decoder -->
  <div class="caption-box" style="display:flex;align-items:center;flex-wrap:wrap;gap:14px;">
    <svg width="112" height="32" viewBox="0 0 62 18" class="dg-svg" style="padding:2px;">
      <line x1="3" y1="9" x2="59" y2="9" stroke="#cbd5e1" stroke-width="1"/>
      <line x1="10" y1="3.5" x2="10" y2="14.5" stroke="#94a3b8" stroke-width="1.2"/>
      <line x1="14" y1="3.5" x2="14" y2="14.5" stroke="#94a3b8" stroke-width="1.2"/>
      <line x1="18" y1="3.5" x2="18" y2="14.5" stroke="#94a3b8" stroke-width="1.2"/>
      <line x1="34" y1="2" x2="34" y2="16" stroke="#60a5fa" stroke-width="1.5"/>
      <line x1="39" y1="2" x2="39" y2="16" stroke="#60a5fa" stroke-width="1.5"/>
      <line x1="44" y1="2" x2="44" y2="16" stroke="#60a5fa" stroke-width="1.5"/>
      <circle cx="53" cy="9" r="2.8" fill="#34d399" stroke="#fff" stroke-width="0.9"/>
    </svg>
    <div style="font-size:11.4px;color:#475569;">
      <b>How to read the inline <code>VISUAL</code> column in 0.1 seconds:</b><br>
      <span style="color:#64748b;font-weight:700;">▮ Slate bars</span> = Long Ribbon (30–60) &nbsp;·&nbsp;
      <span style="color:#3b82f6;font-weight:700;">▮ Blue bars</span> = Short Ribbon (3–15) &nbsp;·&nbsp;
      <span style="color:#059669;font-weight:700;">● Green dot</span> = LTP above Short ·
      <span style="color:#d97706;font-weight:700;">● Amber</span> = inside Short ·
      <span style="color:#dc2626;font-weight:700;">● Red</span> = below Short.
    </div>
  </div>
</div>

<!-- 5. RIBBON RADAR -->
<div class="sec" id="radar">
  <h2 class="sec-title">🎯 5. Ribbon Radar — 2D Trade-Capture Map</h2>
  <p class="sec-sub">Horizontal = <b>Stretch from M30 (Ext ATR)</b> · Vertical = <b>Relative Strength (RS vs SMA50%)</b> · Bubble size = <b>Confluence Score</b>.</p>
  <svg viewBox="0 0 760 220" width="100%" height="220" class="dg-svg">
    <rect x="48" y="18" width="440" height="90" fill="rgba(52,211,153,0.09)"/>
    <rect x="488" y="18" width="252" height="90" fill="rgba(251,191,36,0.10)"/>
    <rect x="48" y="108" width="692" height="84" fill="rgba(248,113,113,0.06)"/>
    <line x1="360" y1="18" x2="360" y2="192" stroke="#cbd5e1" stroke-dasharray="4,3" stroke-width="1.3"/>
    <line x1="48" y1="108" x2="740" y2="108" stroke="#cbd5e1" stroke-dasharray="4,3" stroke-width="1.3"/>
    <text x="58" y="38" font-size="11.2" font-weight="800" fill="#047857">★ LAUNCHPAD (BEST BUY ZONE)</text>
    <text x="58" y="54" font-size="10" fill="#3b7d66">Outperforming NIFTY (RS &gt; SMA50) + NOT stretched yet</text>
    <text x="730" y="38" font-size="11.2" font-weight="800" text-anchor="end" fill="#b45309">⚠ LEADERS (EXTENDED)</text>
    <text x="730" y="54" font-size="10" text-anchor="end" fill="#a16207">Strong but stretched — trail stops, avoid chasing</text>
    <text x="58" y="180" font-size="10.4" font-weight="700" fill="#64748b">↺ OVERSOLD WATCH (Stretched down · reversal candidates)</text>
    <text x="730" y="180" font-size="10.4" font-weight="700" text-anchor="end" fill="#b91c1c">▼ WEAK / SHORT ZONE (Underperforming NIFTY)</text>
    <!-- Soft pastel bubbles -->
    <circle cx="405" cy="68" r="12" fill="#a7f3d0" stroke="#34d399" stroke-width="1.8"/>
    <text x="405" y="50" font-size="9.4" font-weight="800" text-anchor="middle" fill="#047857">Fresh Breakout</text>
    <circle cx="348" cy="100" r="10.5" fill="#ddd6fe" stroke="#a78bfa" stroke-width="1.8"/>
    <text x="328" y="92" font-size="9.4" font-weight="800" text-anchor="end" fill="#6d28d9">Squeeze Coil</text>
    <circle cx="620" cy="70" r="13" fill="#fde68a" stroke="#f59e0b" stroke-width="1.6"/>
    <text x="620" y="96" font-size="9.4" font-weight="700" text-anchor="middle" fill="#b45309">High Ext ATR</text>
    <circle cx="215" cy="148" r="11.5" fill="#fecaca" stroke="#f87171" stroke-width="1.8"/>
    <text x="215" y="130" font-size="9.4" font-weight="800" text-anchor="middle" fill="#b91c1c">Bear Breakdown</text>
    <text x="394" y="210" font-size="10" font-weight="700" text-anchor="middle" fill="#64748b">← Below M30 · Ext ATR (Stretch) · Above M30 →</text>
    <text x="18" y="108" font-size="10" font-weight="700" text-anchor="middle" fill="#64748b" transform="rotate(-90 18 108)">RS vs SMA50 %</text>
  </svg>
</div>

<!-- 6. CONFLUENCE SCORE -->
<div class="sec" id="score">
  <h2 class="sec-title">🏆 6. Confluence Score (0–100) &amp; Grade Gauge</h2>
  <p class="sec-sub">Scored symmetrically for Bullish and Bearish directions; the stronger side becomes the stock's Score &amp; Bias.</p>

  <div class="score-bar">
    <div class="sb" style="width:35%;background:#dbeafe;color:#1e40af;">Ribbon 35</div>
    <div class="sb" style="width:25%;background:#ede9fe;color:#5b21b6;">SM 25</div>
    <div class="sb" style="width:20%;background:#e0f2fe;color:#075985;">Sqz/Slope 20</div>
    <div class="sb" style="width:15%;background:#d1fae5;color:#065f46;">RS 50 15</div>
    <div class="sb" style="width:5%;background:#fef3c7;color:#92400e;">+5</div>
  </div>

  <!-- Visual Grade Gauge SVG -->
  <svg viewBox="0 0 760 54" width="100%" height="54" class="dg-svg" style="margin-bottom:10px;background:#fcfdff;">
    <rect x="14" y="12" width="366" height="18" rx="6" fill="#f1f5f9" stroke="#e2e8f0"/>
    <rect x="382" y="12" width="110" height="18" rx="4" fill="#fef8e7" stroke="#fae5b2"/>
    <rect x="494" y="12" width="110" height="18" rx="4" fill="#e0f2fe" stroke="#bae6fd"/>
    <rect x="606" y="12" width="140" height="18" rx="6" fill="#dcfce7" stroke="#a7f3d0"/>
    <text x="197" y="24.5" font-size="9.6" font-weight="800" text-anchor="middle" fill="#64748b">W · 0–49 (Watch / Chop)</text>
    <text x="437" y="24.5" font-size="9.6" font-weight="800" text-anchor="middle" fill="#b45309">B · 50–64</text>
    <text x="549" y="24.5" font-size="9.6" font-weight="800" text-anchor="middle" fill="#0369a1">A · 65–79</text>
    <text x="676" y="24.5" font-size="9.6" font-weight="800" text-anchor="middle" fill="#047857">A+ · 80–100 (Prime)</text>
    <text x="14" y="44" font-size="8.6" fill="#94a3b8">0</text>
    <text x="381" y="44" font-size="8.6" font-weight="700" text-anchor="middle" fill="#64748b">50</text>
    <text x="493" y="44" font-size="8.6" font-weight="700" text-anchor="middle" fill="#0369a1">65</text>
    <text x="605" y="44" font-size="8.6" font-weight="700" text-anchor="middle" fill="#047857">80</text>
    <text x="746" y="44" font-size="8.6" text-anchor="end" fill="#94a3b8">100</text>
  </svg>

  <table>
    <thead><tr><th>Component</th><th>Max Points</th><th>How Points Are Awarded</th></tr></thead>
    <tbody>
      <tr><td><b>Ribbon Stack Quality</b></td><td><span class="badge b-b">35 pts</span></td><td>Short ribbon order (<code>14</code>) + Long ribbon order (<code>14</code>) + Short avg vs Long avg alignment (<code>7</code>).</td></tr>
      <tr><td><b>Strength Meter (SM)</b></td><td><span class="badge b-v">25 pts</span></td><td><code>Strength</code> vs <code>Meter</code> alignment (<code>14</code>), level ≥50/≤50 (<code>5</code>), fresh cross or extreme turn (<code>6</code>).</td></tr>
      <tr><td><b>Squeeze / Expansion / Slope</b></td><td><span class="badge b-b">20 pts</span></td><td>Recent squeeze expansion (<code>14</code>) or widening ribbon gap (<code>10</code>) + fresh Short/Long flip (<code>6</code>).</td></tr>
      <tr><td><b>RS vs NIFTY SMA(50)</b></td><td><span class="badge b-g">15 pts</span></td><td>Stock/NIFTY ratio above/below its 50-bar average (<code>12</code>) + RS slope rising/falling over 3 bars (<code>3</code>).</td></tr>
      <tr><td><b>BO Confirmation Bonus</b></td><td><span class="badge b-a">+5 pts</span></td><td>Fresh <code>PD</code>/<code>PW</code>/<code>PM</code> close breakout candle with body <code>≥ BO Body %</code> (default <code>0.33%</code>).</td></tr>
      <tr><td><b>Overextension Guard</b></td><td><span class="badge b-r">−10 pts</span></td><td>Penalty when <code>|Ext ATR| &gt; 3.0</code> (warns against chasing vertical climax candles).</td></tr>
    </tbody>
  </table>
</div>

<!-- 7. TRADE SETUPS — WITH MINI PATTERN SVGs -->
<div class="sec" id="setups">
  <h2 class="sec-title">⚡ 7. Actionable Setup Tags — Visual Pattern Cards</h2>
  <p class="sec-sub">Each tag includes a quick price-shape thumbnail so you can spot the exact setup structure immediately.</p>
  <div class="su-grid">
    <div class="su-card">
      <b>💥 SQZ-BRK ▲ / ▼</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <rect x="14" y="21" width="96" height="16" rx="8" fill="rgba(167,139,250,0.16)" stroke="#a78bfa" stroke-dasharray="3,2"/>
        <path d="M12 29 L110 29 C132 28 156 14 186 10" fill="none" stroke="#60a5fa" stroke-width="2" stroke-linecap="round"/>
        <path d="M12 31 L110 31 C132 32 156 26 186 24" fill="none" stroke="#cbd5e1" stroke-width="1.5"/>
        <circle cx="118" cy="26" r="4" fill="#d1fae5" stroke="#10b981" stroke-width="1.5"/>
      </svg>
      <p>Tight squeeze expanding with <b>SM</b> and <b>RS vs NIFTY</b> confirming the same direction. Highest risk-reward breakout.</p>
    </div>

    <div class="su-card">
      <b>🚀 BO-ALIGN ▲ / ▼</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <line x1="12" y1="24" x2="188" y2="24" stroke="#f59e0b" stroke-dasharray="4,2" stroke-width="1.2"/>
        <text x="16" y="19" font-size="7.6" font-weight="700" fill="#b45309">PD / PW / PM High</text>
        <path d="M14 40 L52 34 L94 30 L122 27" fill="none" stroke="#93c5fd" stroke-width="1.8"/>
        <rect x="128" y="10" width="10" height="20" rx="1.5" fill="#6ee7b7" stroke="#10b981" stroke-width="1"/>
        <path d="M146 15 L184 9" fill="none" stroke="#34d399" stroke-width="1.8" stroke-linecap="round"/>
      </svg>
      <p>Fresh <code>PD</code> / <code>PW</code> / <code>PM</code> close breakout with strong body <code>%</code>, backed by stacked Short ribbon, <b>SM</b>, and confirming RS.</p>
    </div>

    <div class="su-card">
      <b>🎯 PB-M30 ▲ / ▼</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <path d="M12 45 C65 40 125 32 188 22" fill="none" stroke="#cbd5e1" stroke-width="2"/>
        <path d="M12 36 L68 20 L102 33 L130 22 L184 10" fill="none" stroke="#60a5fa" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="102" cy="33" r="5" fill="rgba(52,211,153,0.18)" stroke="#34d399" stroke-width="1.4"/>
        <text x="102" y="47" font-size="7.5" font-weight="700" text-anchor="middle" fill="#047857">Bounce @ M30</text>
      </svg>
      <p>Intact trend pulled back into <code>M10–M60</code> over the last 3 bars, then reclaimed <code>M5</code> with aligned <b>SM</b>. Low-risk entry.</p>
    </div>

    <div class="su-card">
      <b>🌱 EARLY ▲ / ▼</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <path d="M14 18 C65 26 112 34 186 38" fill="none" stroke="#cbd5e1" stroke-width="1.6"/>
        <path d="M14 44 C52 46 84 44 106 32 C132 18 158 14 186 12" fill="none" stroke="#60a5fa" stroke-width="2" stroke-linecap="round"/>
        <circle cx="106" cy="32" r="4.5" fill="#d1fae5" stroke="#10b981" stroke-width="1.5"/>
        <text x="64" y="49" font-size="7.5" font-weight="700" fill="#6d28d9">Extreme turn / flip</text>
      </svg>
      <p><b>Strength</b> crossed out of an extreme zone (<code>≤ 30</code> up / <code>≥ 70</code> down) OR a fresh ribbon flip (<code>R-Time</code>) with SM/RS backing.</p>
    </div>

    <div class="su-card">
      <b>📈 TREND ▲ / ▼</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <path d="M12 46 C72 42 128 34 188 26" fill="none" stroke="#cbd5e1" stroke-width="1.8"/>
        <path d="M12 40 C72 34 128 24 188 16" fill="none" stroke="#93c5fd" stroke-width="1.8"/>
        <path d="M12 34 C72 28 128 16 188 8" fill="none" stroke="#3b82f6" stroke-width="1.8"/>
      </svg>
      <p>Clean multi-factor trend alignment (Score ≥ 65, ≤ 1 Short break, ≤ 2 Long breaks, <b>SM</b> aligned) for riding established moves.</p>
    </div>

    <div class="su-card">
      <b>⏳ WAIT</b>
      <svg viewBox="0 0 200 54" width="100%" height="54" class="dg-svg">
        <path d="M12 22 L44 36 L76 18 L112 38 L146 20 L186 34" fill="none" stroke="#cbd5e1" stroke-width="1.7" stroke-linecap="round"/>
        <path d="M12 36 L44 20 L76 34 L112 18 L146 36 L186 22" fill="none" stroke="#93c5fd" stroke-width="1.5" stroke-dasharray="3,2"/>
      </svg>
      <p>Mixed ribbons, chop, or conflicting signals. Stand aside patiently until a clean setup triggers.</p>
    </div>
  </div>
</div>

<!-- 8. MAR-SHORT / MAR-LONG -->
<div class="sec" id="mar">
  <h2 class="sec-title">📋 8. How to Read MAR-Short &amp; MAR-Long Tables</h2>
  <p class="sec-sub">Direct port of <code>Visible chart.txt</code>, enhanced with single-line labels, order badges &amp; soft pastel distance bars.</p>
  <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start;">
    <!-- MAR-Short sample -->
    <table style="width:198px;border:1px solid #e6edf5;border-radius:9px;overflow:hidden;font-size:10.5px;flex-shrink:0;">
      <thead><tr><th colspan="3" style="padding:5px 7px;">MAR-Short <span class="badge b-g" style="margin-left:3px;">BULL ▲</span></th></tr></thead>
      <tbody>
        <tr><td><b>3-ma</b></td><td><span style="display:inline-block;width:28px;height:5px;border-radius:99px;background:#6ee7b7;"></span></td><td style="text-align:right;color:#059669;font-weight:700;">+0.29%</td></tr>
        <tr style="background:rgba(16,185,129,0.07);"><td><b>5-ma</b> <span style="color:#10b981;">●</span></td><td><span style="display:inline-block;width:33px;height:5px;border-radius:99px;background:#6ee7b7;"></span></td><td style="text-align:right;color:#059669;font-weight:700;">+0.40%</td></tr>
        <tr><td><b>8-ma</b></td><td><span style="display:inline-block;width:38px;height:5px;border-radius:99px;background:#6ee7b7;"></span></td><td style="text-align:right;color:#059669;font-weight:700;">+0.51%</td></tr>
        <tr style="background:#eff6ff;color:#1d4ed8;font-weight:800;"><td>LTP</td><td style="text-align:center;font-size:9.3px;">#1/7</td><td style="text-align:right;">388.0</td></tr>
      </tbody>
    </table>
    <!-- MAR-Long sample -->
    <table style="width:198px;border:1px solid #e6edf5;border-radius:9px;overflow:hidden;font-size:10.5px;flex-shrink:0;">
      <thead><tr><th colspan="3" style="padding:5px 7px;">MAR-Long <span class="badge b-a" style="margin-left:3px;">MIX</span></th></tr></thead>
      <tbody>
        <tr><td><b>30-ma</b></td><td><span style="display:inline-block;width:36px;height:5px;border-radius:99px;background:#6ee7b7;"></span></td><td style="text-align:right;color:#059669;font-weight:700;">+0.82%</td></tr>
        <tr style="background:rgba(245,158,11,0.09);"><td><b>40-ma</b> <span style="color:#d97706;">!</span></td><td><span style="display:inline-block;width:29px;height:5px;border-radius:99px;background:#fcd34d;"></span></td><td style="text-align:right;color:#b45309;font-weight:700;">+0.64%</td></tr>
        <tr><td><b>35-ma</b></td><td><span style="display:inline-block;width:24px;height:5px;border-radius:99px;background:#6ee7b7;"></span></td><td style="text-align:right;color:#059669;font-weight:700;">+0.51%</td></tr>
        <tr><td><b>60-ma</b></td><td><span style="display:inline-block;width:22px;height:5px;border-radius:99px;background:#fca5a5;"></span></td><td style="text-align:right;color:#dc2626;font-weight:700;">-0.31%</td></tr>
      </tbody>
    </table>
    <div style="flex:1;min-width:220px;font-size:11.8px;color:#475569;">
      <ul style="margin:0;padding-left:18px;line-height:1.7;">
        <li><b>Sorted Descending:</b> Highest price sits at top, lowest at bottom.</li>
        <li><b>Header Badge (<code>BULL ▲</code> / <code>BEAR ▼</code> / <code>MIX</code>):</b> Confirms full 6-MA order.</li>
        <li><b><code>5-ma ●</code> Dot:</b> Momentum anchor — soft green when LTP &gt; 5-MA.</li>
        <li><b><code>!</code> Soft Amber Tint:</b> Appears <i>only</i> on genuine counter-trend breaks inside a mixed stack.</li>
        <li><b><code>LTP #rank/7</code>:</b> <code>#1/7</code> = above all 6 MAs · <code>#7/7</code> = below all 6 MAs.</li>
        <li><b>Distance Bar:</b> Soft green = % above MA · Soft red = % below MA.</li>
      </ul>
    </div>
  </div>
</div>

<!-- 9. FULL COLUMN DICTIONARY + BREAKOUT BODY SVG -->
<div class="sec" id="glossary">
  <h2 class="sec-title">📖 9. Complete Column &amp; Indicator Dictionary</h2>
  <table>
    <thead><tr><th style="width:15%;">Column / Term</th><th style="width:27%;">Formula / Source</th><th>What It Tells You</th></tr></thead>
    <tbody>
      <tr><td><b>LTP</b></td><td>Live Broker LTP / Candle Close</td><td>Latest traded price (auto-filtered by <code>LTP ≥ ₹1500</code> on Spot by default).</td></tr>
      <tr><td><b>% CHG</b></td><td><code>(LTP − Prev Close) / Prev Close</code></td><td>Today's intraday percentage change.</td></tr>
      <tr><td><b>VISUAL</b></td><td>Mini 6+6 MA Ribbon strip</td><td>Instant visual ribbon stack: Slate = Long, Blue = Short, Dot = LTP.</td></tr>
      <tr><td><b>SCORE</b></td><td>Weighted 0–100 Confluence</td><td>Grade pill (<code>A+ / A / B / W</code>) + progress bar measuring full alignment.</td></tr>
      <tr><td><b>SETUP</b></td><td>Rule-based classifier</td><td>Actionable setup tag (<code>SQZ-BRK</code>, <code>BO-ALIGN</code>, <code>PB-M30</code>, <code>EARLY</code>, <code>TREND</code>, <code>WAIT</code>).</td></tr>
      <tr><td><b>RIBBON</b></td><td><code>S/L Breaks</code> + Short vs Long avg</td><td><code>BULL FAN</code>, <code>BEAR FAN</code>, <code>BULL ↑</code>, <code>BEAR ↓</code>, <code>SQUEEZE</code>, <code>TWIST ▲/▼</code>, or <code>MIXED</code>.</td></tr>
      <tr><td><b>S/L BRK</b></td><td><code>Short Breaks / Long Breaks</code></td><td>Out-of-order MA pairs (<code>0–5</code>). <b>0/0</b> = textbook perfect fan alignment!</td></tr>
      <tr><td><b>SQZ</b></td><td><code>(Max Short − Min Short) / ATR(14)</code></td><td>ATR-normalized compression width. <code>SQZ</code> = tight coil (≤ threshold or bottom 15% of 40 bars); <code>EXP</code> = expanding.</td></tr>
      <tr><td><b>R-TIME</b></td><td>Short Avg crossing Long Avg</td><td>Exact IST timestamp when the Short ribbon crossed the Long ribbon. Soft yellow = recent.</td></tr>
      <tr><td><b>METER</b></td><td><code>EMA(RSI(EMA(C,14),14), 21)</code></td><td>Strength Meter (SM) smoothing line. Soft purple tint when inside your <b>Meter Band</b> (default <code>60–70</code>).</td></tr>
      <tr><td><b>SM</b></td><td><code>Strength × Meter</code> cross</td><td>Exact IST time of the last SM crossover (supports <b>SM Back Days</b>, extreme filter <code>≥80 / ≤20</code>, and HHMM window).</td></tr>
      <tr><td><b>BO:PD/PW/PM</b></td><td>Close beyond Prev Day/Wk/Mo H/L</td><td>Breakout IST timestamp where candle body <code>|C−O|/O ≥ BO Body %</code> (default <code>0.33%</code>).</td></tr>
      <tr><td><b>RS50%</b></td><td><code>(Close / NIFTY) vs SMA(RS, 50)</code></td><td>How strongly the stock is outperforming (+) or underperforming (−) NIFTY. <code>↑ / ↓</code> = 3-bar RS slope.</td></tr>
      <tr><td><b>EXT</b></td><td><code>(Close − M30) / ATR(14)</code></td><td>How stretched price is from Long Ribbon start (<code>M30</code>). <code>!</code> warns when <code>|EXT| &gt; 2.8 ATR</code>.</td></tr>
    </tbody>
  </table>

  <!-- Breakout Body % Visual Explainer -->
  <div class="caption-box" style="display:flex;align-items:center;flex-wrap:wrap;gap:16px;">
    <svg viewBox="0 0 260 66" width="240" height="62" class="dg-svg" style="flex-shrink:0;">
      <line x1="8" y1="31" x2="252" y2="31" stroke="#f59e0b" stroke-dasharray="4,2" stroke-width="1.1"/>
      <text x="12" y="26" font-size="7.4" font-weight="700" fill="#b45309">PD / PW / PM High</text>
      <!-- Valid BO candle -->
      <line x1="78" y1="8" x2="78" y2="54" stroke="#34d399" stroke-width="1.4"/>
      <rect x="70" y="13" width="16" height="34" rx="2" fill="#a7f3d0" stroke="#10b981" stroke-width="1"/>
      <text x="78" y="62" font-size="7.8" font-weight="800" text-anchor="middle" fill="#047857">✓ Body ≥ 0.33%</text>
      <!-- Weak wick/doji rejected -->
      <line x1="186" y1="9" x2="186" y2="51" stroke="#fca5a5" stroke-width="1.4"/>
      <rect x="178" y="27" width="16" height="7" rx="1.5" fill="#fecaca" stroke="#f87171" stroke-width="1"/>
      <text x="186" y="62" font-size="7.8" font-weight="800" text-anchor="middle" fill="#b91c1c">✗ Weak Body Skipped</text>
    </svg>
    <div style="flex:1;min-width:220px;font-size:11.6px;color:#475569;">
      <b>💡 Breakout Body Filter &amp; Default MA Type:</b> Requiring a solid body (<code>≥ 0.33%</code>) blocks fake wick spikes above <code>PD / PW / PM</code>. And <b>SMMA (RMA)</b> is the default because Wilder's smoothing filters intraday whipsaws while staying responsive. Switch to <code>EMA</code>, <code>SMA</code>, <code>HMA</code>, <code>WMA</code>, or <code>VWMA</code> anytime in <b>Core Settings</b>.
    </div>
  </div>
</div>

<!-- 10. SOFT PASTEL COLOR LEGEND -->
<div class="sec" id="colors">
  <h2 class="sec-title">🎨 10. Soft Pastel Color Legend</h2>
  <div class="sw-grid">
    <div class="sw"><div class="sw-box" style="background:rgba(16,185,129,0.08);"></div><div><b>Soft Green</b><span>Bullish signal / above MA / RS &gt; 50</span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(239,68,68,0.08);"></div><div><b>Soft Red</b><span>Bearish signal / below MA / RS &lt; 50</span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(139,92,246,0.09);"></div><div><b>Soft Violet</b><span>Ribbon <b>SQUEEZE</b> (tight coil)</span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(14,165,233,0.09);"></div><div><b>Soft Sky</b><span><b>EXP</b> expansion / Grade <b>A</b></span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(250,204,21,0.16);"></div><div><b>Soft Yellow</b><span>Recent fresh timestamp (R-Time/SM/BO)</span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(168,85,247,0.12);"></div><div><b>Soft Purple</b><span>SM Meter inside highlight band (60–70)</span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(245,158,11,0.09);"></div><div><b>Soft Amber</b><span>Grade <b>B</b> / Counter-trend MA break <code>!</code></span></div></div>
    <div class="sw"><div class="sw-box" style="background:rgba(244,63,94,0.10);"></div><div><b>Soft Rose</b><span><b>EXT !</b> overextended (&gt; 2.8 ATR)</span></div></div>
  </div>
  <div class="pill-row">
    <span style="font-size:11px;font-weight:700;color:#64748b;margin-right:4px;">Live Pill Preview:</span>
    <span class="badge b-g">A+ · 86</span>
    <span class="badge b-b">A · 72</span>
    <span class="badge b-a">B · 58</span>
    <span class="badge b-n">W · 41</span>
    <span class="badge b-v">SQZ-BRK ▲</span>
    <span class="badge b-g">BO-ALIGN ▲</span>
    <span class="badge b-b">PB-M30 ▲</span>
    <span class="badge b-r">EXT !</span>
  </div>
</div>

<!-- 11. STOCK FILTERING PLAYBOOK + FUNNEL SVG -->
<div class="sec" id="filtering">
  <h2 class="sec-title">🧪 11. Stock Filtering Funnel &amp; Trade Recipes</h2>
  <p class="sec-sub">Every filter in the right <b>Scanner Filters</b> drawer flows cleanly across <b>Spot</b>, <b>Options</b>, and <b>HawkEye</b>.</p>

  <!-- Visual Filter Funnel SVG -->
  <svg viewBox="0 0 760 82" width="100%" height="82" class="dg-svg" style="margin-bottom:12px;background:#fcfdff;">
    <defs>
      <marker id="arrFun" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0 1 L8 5 L0 9 z" fill="#94a3b8"/>
      </marker>
    </defs>
    <rect x="14" y="10" width="132" height="62" rx="10" fill="#f1f5f9" stroke="#e2e8f0"/>
    <text x="80" y="34" font-size="14" font-weight="800" text-anchor="middle" fill="#334155">224</text>
    <text x="80" y="50" font-size="9" font-weight="700" text-anchor="middle" fill="#64748b">All F&amp;O Underlyings</text>
    <text x="80" y="62" font-size="7.8" text-anchor="middle" fill="#94a3b8">218 Stocks + 6 Indices</text>

    <line x1="150" y1="41" x2="167" y2="41" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrFun)"/>

    <rect x="171" y="14" width="128" height="54" rx="10" fill="#eff6ff" stroke="#cfe0fc"/>
    <text x="235" y="35" font-size="11.5" font-weight="800" text-anchor="middle" fill="#1d4ed8">LTP ≥ ₹1500</text>
    <text x="235" y="50" font-size="8.6" text-anchor="middle" fill="#4f6d9e">Or select 1 Stock Group</text>

    <line x1="303" y1="41" x2="320" y2="41" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrFun)"/>

    <rect x="324" y="18" width="132" height="46" rx="10" fill="#f5f3ff" stroke="#e2d6fc"/>
    <text x="390" y="37" font-size="11" font-weight="800" text-anchor="middle" fill="#6d28d9">Setup · Bias · RS</text>
    <text x="390" y="51" font-size="8.5" text-anchor="middle" fill="#705999">e.g. SQZ-BRK + RS &gt; 50</text>

    <line x1="460" y1="41" x2="477" y2="41" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrFun)"/>

    <rect x="481" y="21" width="124" height="40" rx="10" fill="#e0f2fe" stroke="#bae6fd"/>
    <text x="543" y="38" font-size="10.8" font-weight="800" text-anchor="middle" fill="#0369a1">Min Score 65+</text>
    <text x="543" y="51" font-size="8.4" text-anchor="middle" fill="#3b7594">Grade A / A+ only</text>

    <line x1="609" y1="41" x2="626" y2="41" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrFun)"/>

    <rect x="630" y="16" width="116" height="50" rx="10" fill="#ecfdf5" stroke="#bbf7d0"/>
    <text x="688" y="36" font-size="13" font-weight="800" text-anchor="middle" fill="#047857">3 – 8 Trades</text>
    <text x="688" y="51" font-size="8.4" text-anchor="middle" fill="#3b7d66">Verify in HawkEye</text>
  </svg>

  <table>
    <thead><tr><th style="width:21%;">Filter Control</th><th style="width:15%;">Default</th><th>What It Filters &amp; When To Adjust</th></tr></thead>
    <tbody>
      <tr><td><b>Stock Group</b></td><td><code>OFF</code> (All 224)</td><td>Unchecked = <b>All F&amp;O</b> (218 stocks + 6 indices). Check it to restrict <b>Spot</b>, <b>Options</b>, and <b>HawkEye</b> to 1 of 15 sector/alpha groups.</td></tr>
      <tr><td><b>Scan TF</b></td><td><code>15</code> min</td><td>Timeframe for candles, ribbons, SM, RS &amp; BO (<code>2, 3, 5, 10, 15, 30, 60, D</code>). Use <code>5m/15m</code> intraday, <code>60m/D</code> swing.</td></tr>
      <tr><td><b>Sort By</b></td><td><code>Score</code></td><td><code>12</code> sort modes: <code>Score</code>, <code>Setup</code>, <code>Percentage</code>, <code>Squeeze</code> (tightest first), <code>Ribbon Time</code>, <code>SM Time</code>, <code>BO Time</code>, <code>Meter Line</code>, <code>RS vs 50%</code>, <code>Ext ATR</code>, <code>Price</code>, <code>Alphabetical</code>.</td></tr>
      <tr><td><b>MA Type</b></td><td><code>SMMA (RMA)</code></td><td><code>SMMA (RMA)</code> gives the cleanest noise-free ribbon. Try <code>EMA</code> for faster entries or <code>HMA</code> for ultra-responsive momentum.</td></tr>
      <tr><td><b>Sqz ATR</b></td><td><code>0.45</code></td><td>Lower (<code>0.30</code>) = only ultra-tight coiled springs. Higher (<code>0.65</code>) = broader consolidation watch.</td></tr>
      <tr><td><b>LTP ≥ ₹</b></td><td><code>ON · 1500</code></td><td>Filters Spot stocks above minimum share price (ignored automatically for Options so low-premium contracts stay visible).</td></tr>
      <tr><td><b>Setup Tag</b></td><td><code>All</code></td><td>Filter directly to <code>Actionable Only</code>, <code>SQZ-BRK</code>, <code>PB-M30</code>, <code>BO-ALIGN</code>, <code>EARLY</code>, <code>TREND</code>, or <code>SQUEEZE</code>.</td></tr>
      <tr><td><b>Bias &amp; RS / NIFTY</b></td><td><code>All</code></td><td>Pair <code>Bullish ▲</code> + <code>RS &gt; SMA50</code> for market leaders, or <code>Bearish ▼</code> + <code>RS &lt; SMA50</code> for weak shorts.</td></tr>
      <tr><td><b>Min Score</b></td><td><code>0</code></td><td>Slide to <b>65+</b> for Grade A/A+ setups only, or <b>80+</b> for strictly top A+ trades.</td></tr>
      <tr><td><b>BO Period &amp; Body %</b></td><td><code>PD · 0.33%</code></td><td>Switch between Previous Day (<code>PD</code>), Week (<code>PW</code>), or Month (<code>PM</code>) H/L breakouts. Raise Body % (e.g. <code>0.50%</code>) to block doji breaks.</td></tr>
      <tr><td><b>SM Back Days</b></td><td><code>0</code> (Today)</td><td>Inspect Strength Meter (SM) crossovers from previous trading sessions (<code>0–9</code> days back).</td></tr>
      <tr><td><b>Meter Band</b></td><td><code>ON · 60–70</code></td><td>Highlights strong momentum-continuation stocks in soft purple without hiding other rows.</td></tr>
      <tr><td><b>SM Extreme Only</b></td><td><code>OFF · 80/20</code></td><td>Hard filter: shows <i>only</i> stocks whose SM crossover happened in extreme overbought (≥80) or oversold (≤20) zones.</td></tr>
      <tr><td><b>SM Time Range</b></td><td><code>OFF · 915–1530</code></td><td>Hard filter: restricts rows to SM crossovers inside a chosen <code>HHMM</code> window (e.g. <code>1400–1530</code> late-day surge scan).</td></tr>
      <tr><td><b>Options Filters</b></td><td><code>1000 / 300</code></td><td>On <b>Options</b> tab: <code>Expiry</code> (Near/Next), <code>Layout</code> (Split/CE/PE), <code>Min Strike</code> (<code>1000</code>), and <code>Max Lot</code> (<code>300</code>).</td></tr>
    </tbody>
  </table>

  <div class="su-grid" style="margin-top:12px;">
    <div class="su-card" style="border-top:3px solid #c4b5fd;background:#faf8ff;">
      <b>Recipe 1 · 💥 Squeeze Breakout Sniper</b>
      <p><code>TF: 15m</code> · <code>Setup: SQZ-BRK</code> · <code>Min Score: 70</code> · <code>RS &gt; SMA50</code> (or <code>&lt; SMA50</code> for shorts). Confirm option agreement in <b>HawkEye</b>!</p>
    </div>
    <div class="su-card" style="border-top:3px solid #6ee7b7;background:#f7fdf9;">
      <b>Recipe 2 · 🎯 Low-Risk Pullback Entry</b>
      <p><code>TF: 15m</code> · <code>Setup: PB-M30</code> · <code>Bias: Bullish ▲</code> · <code>RS &gt; SMA50</code> · Pick bubbles in <b>★ LAUNCHPAD</b> (<code>Ext ATR &lt; 1.6</code>).</p>
    </div>
    <div class="su-card" style="border-top:3px solid #93c5fd;background:#f8fbff;">
      <b>Recipe 3 · 🚀 Opening / Weekly Breakout</b>
      <p><code>TF: 15m</code> or <code>60m</code> · <code>BO Period: PW</code> · <code>BO Body: 0.45%</code> · <code>Sort By: BO Time</code> · Click <code>🏆 A+ / A</code> chip.</p>
    </div>
    <div class="su-card" style="border-top:3px solid #fcd34d;background:#fffdf5;">
      <b>Recipe 4 · 🌱 Early Reversal Catch</b>
      <p><code>TF: 15m</code> · <code>Setup: EARLY</code> · <code>SM Extreme: ON (80/20)</code> · Hover <b>Symbol</b> to verify <code>5-ma ●</code> reclaim &amp; rising RS slope.</p>
    </div>
  </div>
</div>

<!-- 12. DATA FLOW, CACHING & TIPS -->
<div class="sec" id="data">
  <h2 class="sec-title">⚙️ 12. Data Flow, Caching &amp; Best-Practice Tips</h2>

  <!-- Architecture SVG -->
  <svg viewBox="0 0 760 88" width="100%" height="88" class="dg-svg" style="margin-bottom:11px;background:#fcfdff;">
    <defs>
      <marker id="arrData" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0 1 L8 5 L0 9 z" fill="#94a3b8"/>
      </marker>
    </defs>
    <rect x="14" y="16" width="160" height="56" rx="10" fill="#eff6ff" stroke="#cfe0fc"/>
    <text x="94" y="39" font-size="10.4" font-weight="800" text-anchor="middle" fill="#1d4ed8">Broker APIs</text>
    <text x="94" y="54" font-size="8.6" text-anchor="middle" fill="#4f6d9e">Upstox · Definedge · Alice</text>

    <line x1="178" y1="44" x2="202" y2="44" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrData)"/>

    <rect x="206" y="16" width="166" height="56" rx="10" fill="#ecfdf5" stroke="#ccf2e0"/>
    <text x="289" y="39" font-size="10.4" font-weight="800" text-anchor="middle" fill="#047857">NSE &amp; Bhavcopy</text>
    <text x="289" y="54" font-size="8.6" text-anchor="middle" fill="#3b7d66">NSE.json · F&amp;O · CM (Sgmt)</text>

    <line x1="376" y1="44" x2="400" y2="44" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrData)"/>

    <rect x="404" y="16" width="160" height="56" rx="10" fill="#f5f3ff" stroke="#e2d6fc"/>
    <text x="484" y="39" font-size="10.4" font-weight="800" text-anchor="middle" fill="#6d28d9">Disk Candle Cache</text>
    <text x="484" y="54" font-size="8.6" text-anchor="middle" fill="#705999">Delta live refresh (60s)</text>

    <line x1="568" y1="44" x2="592" y2="44" stroke="#cbd5e1" stroke-width="1.6" marker-end="url(#arrData)"/>

    <rect x="596" y="16" width="150" height="56" rx="10" fill="#fffbeb" stroke="#fae5b2"/>
    <text x="671" y="39" font-size="10.4" font-weight="800" text-anchor="middle" fill="#b45309">Live Scanner UI</text>
    <text x="671" y="54" font-size="8.6" text-anchor="middle" fill="#a16207">Spot · Options · HawkEye</text>
  </svg>

  <div class="flow">
    <div class="step" style="border-top-color:#7dd3fc;">
      <b>Daily Auto-Sync</b>
      <span><code>NSE.json</code> refreshes automatically from Upstox once per IST day. Login tokens are stored per day in <code>data/token.json</code> (never shared across other apps).</span>
    </div>
    <div class="step s3">
      <b>Smart Bhavcopy Routing</b>
      <span>Uploader defaults to <b>F&amp;O</b> and inspects the actual UDiFF <code>Sgmt</code> column (<code>FO</code> vs <code>CM</code>), so files always save to the right slot automatically.</span>
    </div>
    <div class="step s2">
      <b>Fast Disk Candle Cache</b>
      <span>Historical OHLCV bars persist under <code>data/candle_cache/</code>. During live hours, <b>Auto Refresh</b> fetches <i>only</i> today's forming bars for speed &amp; API safety.</span>
    </div>
  </div>
  <div class="note warm">
    <b>⚠️ Trading Discipline Reminder:</b> Treat <b>Score ≥ 80 (A+)</b> and <b>Ribbon Radar LAUNCHPAD</b> signals as structured trade <i>candidates</i>, not guaranteed triggers. Always confirm price structure, risk/reward, and stop-loss (e.g., beyond <code>M30</code> or opposite side of the Short Ribbon) on your TradingView chart via <b>Right-Click → Open Chart</b>.
  </div>
</div>

<!-- BOTTOM NAVIGATION FOOTER -->
<div class="foot-nav">
  <div class="nav-group">
    <button type="button" class="nav-btn" id="foot-back" disabled>← Back</button>
    <button type="button" class="nav-btn" id="foot-fwd" disabled>Forward →</button>
  </div>
  <button type="button" class="nav-btn" id="foot-top">↑ Back to Top</button>
  <div class="nav-group">
    <button type="button" class="nav-btn primary" id="foot-prev">‹ Prev Section</button>
    <button type="button" class="nav-btn primary" id="foot-next">Next Section ›</button>
  </div>
</div>

<script>
(function () {
  var sections = Array.prototype.slice.call(document.querySelectorAll('.sec[id]'));
  if (!sections.length) return;
  var ids = sections.map(function (s) { return s.id; });
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.toc a[href^="#"]'));
  var jumpSel = document.getElementById('sec-jump');
  var posBadge = document.getElementById('sec-pos');

  var btnBack = document.getElementById('btn-back');
  var btnFwd = document.getElementById('btn-fwd');
  var btnPrev = document.getElementById('btn-prev');
  var btnNext = document.getElementById('btn-next');
  var btnTop = document.getElementById('btn-top');

  var footBack = document.getElementById('foot-back');
  var footFwd = document.getElementById('foot-fwd');
  var footPrev = document.getElementById('foot-prev');
  var footNext = document.getElementById('foot-next');
  var footTop = document.getElementById('foot-top');

  var historyStack = [ids[0]];
  var histIdx = 0;
  var currentId = ids[0];
  var lockScrollSync = false;
  var lockTimer = null;
  var flashTimer = null;

  function updateUI() {
    var idx = Math.max(0, ids.indexOf(currentId));
    var canBack = histIdx > 0;
    var canFwd = histIdx < historyStack.length - 1;
    var canPrev = idx > 0;
    var canNext = idx < ids.length - 1;

    btnBack.disabled = !canBack;
    footBack.disabled = !canBack;
    btnFwd.disabled = !canFwd;
    footFwd.disabled = !canFwd;
    btnPrev.disabled = !canPrev;
    footPrev.disabled = !canPrev;
    btnNext.disabled = !canNext;
    footNext.disabled = !canNext;

    if (jumpSel && jumpSel.value !== currentId) jumpSel.value = currentId;
    if (posBadge) posBadge.textContent = (idx + 1) + ' / ' + ids.length;

    tocLinks.forEach(function (a) {
      var target = (a.getAttribute('href') || '').slice(1);
      a.classList.toggle('active', target === currentId);
    });
  }

  function flashSection(el) {
    sections.forEach(function (s) { s.classList.remove('flash'); });
    if (!el) return;
    el.classList.add('flash');
    clearTimeout(flashTimer);
    flashTimer = setTimeout(function () { el.classList.remove('flash'); }, 900);
  }

  function goToSection(id, pushHistory, doFlash) {
    var el = document.getElementById(id);
    if (!el) return;
    if (pushHistory && historyStack[histIdx] !== id) {
      historyStack = historyStack.slice(0, histIdx + 1);
      historyStack.push(id);
      histIdx = historyStack.length - 1;
    }
    currentId = id;
    lockScrollSync = true;
    clearTimeout(lockTimer);
    updateUI();
    var navEl = document.querySelector('.nav-bar');
    var navH = navEl ? navEl.offsetHeight : 48;
    var targetY = Math.max(0, el.getBoundingClientRect().top + window.scrollY - navH - 10);
    window.scrollTo({ top: targetY, behavior: 'smooth' });
    if (doFlash) flashSection(el);
    lockTimer = setTimeout(function () { lockScrollSync = false; }, 850);
  }

  function goBack() {
    if (histIdx <= 0) return;
    histIdx -= 1;
    goToSection(historyStack[histIdx], false, true);
  }

  function goForward() {
    if (histIdx >= historyStack.length - 1) return;
    histIdx += 1;
    goToSection(historyStack[histIdx], false, true);
  }

  function goPrev() {
    var idx = ids.indexOf(currentId);
    if (idx > 0) goToSection(ids[idx - 1], true, true);
  }

  function goNext() {
    var idx = ids.indexOf(currentId);
    if (idx < ids.length - 1) goToSection(ids[idx + 1], true, true);
  }

  function goTop() {
    lockScrollSync = true;
    clearTimeout(lockTimer);
    if (historyStack[histIdx] !== ids[0]) {
      historyStack = historyStack.slice(0, histIdx + 1);
      historyStack.push(ids[0]);
      histIdx = historyStack.length - 1;
    }
    currentId = ids[0];
    updateUI();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    lockTimer = setTimeout(function () { lockScrollSync = false; }, 850);
  }

  btnBack.addEventListener('click', goBack);
  footBack.addEventListener('click', goBack);
  btnFwd.addEventListener('click', goForward);
  footFwd.addEventListener('click', goForward);
  btnPrev.addEventListener('click', goPrev);
  footPrev.addEventListener('click', goPrev);
  btnNext.addEventListener('click', goNext);
  footNext.addEventListener('click', goNext);
  btnTop.addEventListener('click', goTop);
  footTop.addEventListener('click', goTop);

  if (jumpSel) {
    jumpSel.addEventListener('change', function () {
      goToSection(jumpSel.value, true, true);
    });
  }

  tocLinks.forEach(function (a) {
    a.addEventListener('click', function (ev) {
      var id = (a.getAttribute('href') || '').slice(1);
      if (id && document.getElementById(id)) {
        ev.preventDefault();
        goToSection(id, true, true);
      }
    });
  });

  var scrollTick = null;
  window.addEventListener('scroll', function () {
    if (lockScrollSync) return;
    if (scrollTick) return;
    scrollTick = setTimeout(function () {
      scrollTick = null;
      var bestId = ids[0];
      var navEl = document.querySelector('.nav-bar');
      var offset = (navEl ? navEl.offsetHeight : 48) + 64;
      for (var i = 0; i < sections.length; i++) {
        var rect = sections[i].getBoundingClientRect();
        if (rect.top <= offset) {
          bestId = sections[i].id;
        }
      }
      if (bestId !== currentId) {
        currentId = bestId;
        updateUI();
      }
    }, 80);
  }, { passive: true });

  window.addEventListener('keydown', function (ev) {
    var tag = (ev.target && ev.target.tagName) ? ev.target.tagName.toLowerCase() : '';
    if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
    if (ev.altKey && ev.key === 'ArrowLeft') { ev.preventDefault(); goBack(); }
    else if (ev.altKey && ev.key === 'ArrowRight') { ev.preventDefault(); goForward(); }
    else if (ev.key === '[') { ev.preventDefault(); goPrev(); }
    else if (ev.key === ']') { ev.preventDefault(); goNext(); }
    else if (ev.key === 'Home') { ev.preventDefault(); goTop(); }
  });

  updateUI();
})();
</script>

</body>
</html>"""
    components.html(html, height=700, scrolling=True)
