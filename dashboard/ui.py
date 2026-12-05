"""Shared Aviation Daylight theme and interactive 3D Flip / Solar KPI components (ReiNusa v2.3)."""
from __future__ import annotations

import html
from typing import Iterable

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from data import FULL_MONTHS, MONTHS, ratio

# Core brand tokens (ReiNusa Airlines PPT: Deep Navy + Orange + Aviation Teal)
NAVY = '#0B2545'
TEAL = '#0D9488'
BLUE = '#2563EB'
SKY = '#0284C7'
ORANGE = '#F26A21'
SLATE = '#475569'
INK = '#0F172A'

DELAY_HELP = {
    'Late Aircraft Delay': (
        'Pesawat sebelumnya terlambat',
        'Pesawat yang digunakan tiba terlambat dari penerbangan sebelumnya, sehingga keberangkatan berikutnya ikut tertunda.',
    ),
    'Carrier Delay': (
        'Operasional maskapai',
        'Keterlambatan yang berada dalam kendali maskapai, seperti penanganan kru, perawatan pesawat, bagasi, atau persiapan kabin.',
    ),
    'National Aviation System Delay': (
        'Sistem & lalu lintas udara',
        'Keterlambatan terkait sistem penerbangan nasional, seperti kepadatan lalu lintas udara, pengaturan ATC, atau kondisi bandara.',
    ),
    'Weather Delay': (
        'Cuaca',
        'Keterlambatan akibat kondisi cuaca signifikan yang membatasi atau menghambat operasi penerbangan.',
    ),
    'Security Delay': (
        'Keamanan',
        'Keterlambatan akibat prosedur atau kejadian keamanan bandara maupun pesawat yang memengaruhi jadwal.',
    ),
}

DELAY_ORDER_COLORS = {
    'Pesawat sebelumnya terlambat': '#0D9488',
    'Operasional maskapai': '#2563EB',
    'Sistem & lalu lintas udara': '#F26A21',
    'Cuaca': '#0284C7',
    'Keamanan': '#6366F1',
}


def delay_label_id(raw_name: str) -> str:
    """Return consistent Indonesian label for a BTS delay cause name."""
    return DELAY_HELP.get(raw_name, (raw_name, ''))[0]


def fmt_compact(value: float) -> str:
    """Format large numbers compactly in Indonesian (rb / jt / M) for direct chart labels."""
    v = float(value)
    av = abs(v)
    if av >= 1_000_000_000:
        return f'{v / 1_000_000_000:.2f} M'.replace('.', ',')
    if av >= 1_000_000:
        return f'{v / 1_000_000:.2f} jt'.replace('.', ',') if av < 10_000_000 else f'{v / 1_000_000:.1f} jt'.replace('.', ',')
    if av >= 10_000:
        return f'{v / 1_000:.1f} rb'.replace('.', ',')
    if av >= 1_000:
        return f'{int(round(v)):,}'
    return f'{int(round(v))}'


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #0F172A;
}

.stApp {
    background: radial-gradient(circle at 92% 0%, rgba(14, 116, 144, 0.05) 0%, transparent 45%), #F5F8FC;
}

.block-container {
    max-width: 1420px;
    padding-top: 2rem;
    padding-bottom: 3.4rem;
    padding-left: 2rem;
    padding-right: 2rem;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif;
    letter-spacing: -0.03em;
    color: #0B2545;
}
h2 { font-size: 1.5rem !important; font-weight: 800 !important; margin-bottom: 0.4rem !important; }
h3 { font-size: 1.18rem !important; font-weight: 800 !important; }

/* ====== KEYFRAMES ====== */
@keyframes rnRiseIn {
    0% { opacity: 0; transform: translateY(12px); }
    100% { opacity: 1; transform: translateY(0); }
}

@keyframes rnScrollReveal {
    0% { opacity: 0.55; transform: translateY(12px) scale(0.994); }
    100% { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes rnArcPulse {
    0%, 100% { opacity: 0.65; }
    50% { opacity: 1; }
}

/* ====== SIDEBAR ====== */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
[data-testid="stSidebarHeader"] {
    min-height: 74px !important;
    height: auto !important;
    padding-top: 10px !important;
    padding-bottom: 8px !important;
    border-bottom: 1px solid #F1F5F9;
}
[data-testid="stSidebarHeader"] img {
    height: 45px !important;
    max-height: 45px !important;
    width: auto !important;
    max-width: 100% !important;
    object-fit: contain !important;
    object-position: left center !important;
}
[data-testid="stSidebarNav"] { padding-top: 0.55rem !important; }
[data-testid="stSidebarNav"] a {
    border-radius: 11px !important;
    padding: 0.5rem 0.76rem !important;
    margin-bottom: 4px !important;
    color: #334155 !important;
    transition: background-color 0.18s ease, color 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
}
[data-testid="stSidebarNav"] a:hover {
    background-color: #EEF4FA !important;
    color: #0B2545 !important;
    transform: translateX(3px);
}
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background: linear-gradient(120deg, #091E3A 0%, #123663 100%) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 6px 16px rgba(11, 37, 69, 0.20);
    transform: none;
}
[data-testid="stSidebarNav"] a[aria-current="page"] span,
[data-testid="stSidebarNav"] a[aria-current="page"] p,
[data-testid="stSidebarNav"] a[aria-current="page"] svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #475569; }
[data-testid="stSidebar"] .stButton > button {
    padding: 0.42rem 0.48rem !important;
    font-size: 0.83rem !important;
    white-space: nowrap !important;
}

/* ====== HIGH-CONTRAST CHIPS & FORM CONTROLS ====== */
[data-baseweb="tag"] {
    background-color: #0B2545 !important;
    color: #FFFFFF !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 2px 6px !important;
}
[data-baseweb="tag"] span,
[data-baseweb="tag"] svg { color: #FFFFFF !important; fill: #FFFFFF !important; }

[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="base-input"] {
    background-color: #FFFFFF !important;
    border: 1.5px solid #B8CBE0 !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
[data-baseweb="select"] > div:hover,
[data-baseweb="input"] > div:hover { border-color: #0B2545 !important; }
[data-baseweb="select"] > div:focus-within,
[data-baseweb="input"] > div:focus-within {
    border-color: #0D9488 !important;
    box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.16) !important;
}

/* Filter Bar wrapper */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(180deg, #F0F6FD 0%, #EAF2FB 100%) !important;
    border: 1.5px solid #C5D9EE !important;
    border-radius: 16px !important;
    padding: 14px 18px 10px !important;
    margin-bottom: 1.1rem !important;
    box-shadow: 0 2px 10px rgba(11, 37, 69, 0.03);
}

/* ====== PROMINENT BLOCK-PILL TABS (Matches Streamlit 1.45+ role="tablist" & BaseWeb) ====== */
[data-testid="stTabs"] {
    margin-top: 0.55rem;
}
[data-testid="stTabs"] [role="tablist"],
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    display: inline-flex !important;
    flex-wrap: wrap !important;
    width: fit-content !important;
    max-width: 100% !important;
    background: #E8F1FC !important;
    border: 1.5px solid #C2D8EF !important;
    border-radius: 14px !important;
    padding: 6px !important;
    gap: 8px !important;
    margin-bottom: 1.3rem !important;
    box-shadow: 0 2px 8px rgba(11, 37, 69, 0.05), inset 0 1px 2px rgba(255, 255, 255, 0.7) !important;
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] {
    display: none !important;
    height: 0 !important;
    background: transparent !important;
}
[data-testid="stTabs"] button[role="tab"],
[data-testid="stTabs"] button[data-baseweb="tab"] {
    background-color: rgba(255, 255, 255, 0.72) !important;
    color: #334155 !important;
    border: 1.5px solid #CFE0F2 !important;
    border-radius: 10px !important;
    padding: 0.56rem 1.2rem !important;
    height: auto !important;
    min-height: 42px !important;
    margin: 0 !important;
    box-shadow: 0 1px 2px rgba(11, 37, 69, 0.03) !important;
    transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1) !important;
}
[data-testid="stTabs"] button[role="tab"] p,
[data-testid="stTabs"] button[data-baseweb="tab"] p {
    font-size: 0.92rem !important;
    font-weight: 600 !important;
    color: #334155 !important;
    margin: 0 !important;
}
[data-testid="stTabs"] button[role="tab"]:hover,
[data-testid="stTabs"] button[data-baseweb="tab"]:hover {
    background-color: #FFFFFF !important;
    border-color: #0B2545 !important;
    transform: translateY(-2px);
    box-shadow: 0 6px 14px rgba(11, 37, 69, 0.10) !important;
}
[data-testid="stTabs"] button[role="tab"]:hover p,
[data-testid="stTabs"] button[data-baseweb="tab"]:hover p {
    color: #0B2545 !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(120deg, #091E3A 0%, #143D6E 100%) !important;
    border-color: #091E3A !important;
    box-shadow: 0 6px 16px rgba(11, 37, 69, 0.22) !important;
    transform: none !important;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p,
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] span,
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] svg,
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] p,
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] span,
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] svg {
    color: #FFFFFF !important;
    fill: #FFFFFF !important;
    font-weight: 700 !important;
}

/* ====== CLEAN SEGMENTED CONTROL (Native Streamlit 1.45+ pills) ====== */
div[data-testid="stSegmentedControl"] button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.16s ease !important;
}
div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
div[data-testid="stSegmentedControl"] button[kind="pillsActive"] {
    background: #0B2545 !important;
    color: #FFFFFF !important;
    border-color: #0B2545 !important;
}

/* ====== TACTILE BUTTONS ====== */
.stButton > button,
.stDownloadButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: transform 0.16s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease !important;
}
.stButton > button[kind="secondary"],
.stDownloadButton > button {
    background: #FFFFFF !important;
    color: #0B2545 !important;
    border: 1.5px solid #B0C4DA !important;
    box-shadow: 0 2px 5px rgba(15, 23, 42, 0.04);
}
.stButton > button[kind="secondary"]:hover,
.stDownloadButton > button:hover {
    background: #0B2545 !important;
    color: #FFFFFF !important;
    border-color: #0B2545 !important;
    transform: translateY(-2px);
    box-shadow: 0 8px 18px rgba(11, 37, 69, 0.16);
}
.stButton > button[kind="primary"] {
    background: linear-gradient(120deg, #0B2545 0%, #143D6E 100%) !important;
    color: #FFFFFF !important;
    border: 1.5px solid #0B2545 !important;
    box-shadow: 0 4px 12px rgba(11, 37, 69, 0.18);
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(120deg, #123663 0%, #184C87 100%) !important;
    transform: translateY(-2px);
    box-shadow: 0 10px 22px rgba(11, 37, 69, 0.24);
}
.stButton > button:active,
.stDownloadButton > button:active {
    transform: translateY(0px) scale(0.985) !important;
}

/* ====== CHART CONTAINERS (Zero Inner Scrollbar + Soft Hover Lift) ====== */
[data-testid="stPlotlyChart"],
.stPlotlyChart {
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    border-radius: 18px;
    padding: 16px 16px 14px;
    box-shadow: 0 4px 16px rgba(11, 37, 69, 0.04);
    overflow: hidden !important;
    isolation: isolate;
    transition: box-shadow 0.22s ease, border-color 0.22s ease;
}
[data-testid="stPlotlyChart"] > div,
[data-testid="stPlotlyChart"] .js-plotly-plot,
[data-testid="stPlotlyChart"] .plot-container {
    overflow: hidden !important;
}
[data-testid="stPlotlyChart"]:hover {
    border-color: #C2D6EB;
    box-shadow: 0 12px 28px rgba(11, 37, 69, 0.08);
}
[data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar,
[data-testid="stPlotlyChart"] [data-testid="stElementToolbar"],
[data-testid="stPlotlyChart"] [data-testid="stElementToolbarButton"] {
    display: none !important;
}

/* Seamless iframe wrapper for Flip KPI & Solar components */
iframe[title="streamlit_app"],
[data-testid="stIFrame"] {
    border: none !important;
    background: transparent !important;
}

/* DataFrames */
[data-testid="stDataFrame"] {
    border: 1px solid #DCE6F2;
    border-radius: 14px;
    overflow: hidden;
    background: #FFFFFF;
    box-shadow: 0 2px 10px rgba(11, 37, 69, 0.03);
}

/* Expanders */
[data-testid="stExpander"] {
    background: #FFFFFF !important;
    border: 1.5px solid #D0DFEE !important;
    border-radius: 14px !important;
    margin-top: 0.7rem;
    margin-bottom: 0.7rem;
    overflow: hidden;
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
[data-testid="stExpander"]:hover {
    border-color: #9BB8D6 !important;
    box-shadow: 0 6px 16px rgba(11, 37, 69, 0.05);
}
[data-testid="stExpander"] details summary {
    background: #F4F8FD !important;
    padding: 0.75rem 1.05rem !important;
    font-weight: 600 !important;
    color: #0B2545 !important;
    transition: background-color 0.16s ease;
}
[data-testid="stExpander"] details summary:hover { background: #E8F1FA !important; }

[data-testid="stAlert"] { border-radius: 14px !important; }

/* ====== CLEAN AVIATION COCKPIT HERO BANNER ====== */
.rn-hero {
    padding: 25px 30px 24px;
    border: 1px solid #183E6B;
    background: linear-gradient(118deg, #071A34 0%, #0E2C54 56%, #114769 100%);
    border-radius: 22px;
    margin: 0 0 1.35rem 0;
    position: relative;
    overflow: hidden;
    box-shadow: 0 14px 32px rgba(9, 30, 58, 0.15), 0 4px 10px rgba(9, 30, 58, 0.07);
    animation: rnRiseIn 0.38s cubic-bezier(0.22, 1, 0.36, 1) both;
}
.rn-hero-bg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 0;
}
.rn-hero-arc-glow { animation: rnArcPulse 4.5s ease-in-out infinite; }
.rn-hero-content { position: relative; z-index: 1; }
.rn-hero-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 10px;
}
.rn-eyebrow {
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.15em;
    color: #FF9F66;
    font-size: 0.74rem;
}
.rn-hero-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(255, 255, 255, 0.12);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #E2F4FA;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 4px 13px;
    border-radius: 999px;
}
.rn-heading {
    font: 800 clamp(1.65rem, 2.5vw, 2.38rem)/1.16 'Manrope', sans-serif;
    letter-spacing: -0.04em;
    color: #FFFFFF;
    margin: 0 0 8px 0;
}
.rn-subtitle {
    color: #CBDDF0;
    font-size: 0.94rem;
    line-height: 1.55;
    max-width: 780px;
    margin: 0;
}

/* Filter bar header inside container */
.rn-filter-head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 10px;
}
.rn-filter-title {
    font-family: 'Manrope', sans-serif;
    font-size: 0.8rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #0B2545;
}
.rn-period-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #FFFFFF;
    border: 1px solid #B8CBE0;
    color: #0B2545;
    font-size: 0.8rem;
    font-weight: 600;
    padding: 3px 11px;
    border-radius: 999px;
}
.rn-period-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #0D9488;
    display: inline-block;
}

/* Section header */
.rn-section-wrap { margin: 1.85rem 0 0.75rem 0; }
.rn-section-kicker {
    color: #0E7490;
    font-size: 0.74rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    font-weight: 800;
    margin-bottom: 3px;
}
.rn-section-title {
    font-family: 'Manrope', sans-serif;
    font-size: 1.38rem;
    font-weight: 800;
    color: #0B2545;
    letter-spacing: -0.03em;
    margin: 0;
}
.rn-section-sub { color: #475569; font-size: 0.89rem; margin-top: 4px; }

/* Distinct Insight Card */
.rn-insight-box {
    background: linear-gradient(135deg, #EFF8FB 0%, #F5FBFE 100%);
    border: 1px solid #C2E0EC;
    border-left: 4px solid #0D9488;
    border-radius: 15px;
    padding: 16px 20px 14px;
    margin: 0.6rem 0 1.25rem 0;
    box-shadow: 0 4px 14px rgba(13, 148, 136, 0.05);
}
.rn-insight-box.is-warning {
    background: linear-gradient(135deg, #FFF7ED 0%, #FFFBF5 100%);
    border-color: #FED7AA;
    border-left-color: #F26A21;
}
.rn-insight-header {
    font-family: 'Manrope', sans-serif;
    font-size: 0.78rem;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #0E7490;
    margin-bottom: 10px;
}
.rn-insight-item { margin-bottom: 8px; }
.rn-insight-item:last-of-type { margin-bottom: 4px; }
.rn-insight-item-title { font-weight: 700; font-size: 0.92rem; color: #0B2545; margin-bottom: 2px; }
.rn-insight-item-body { font-size: 0.9rem; color: #334155; line-height: 1.55; }
.rn-insight-foot {
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px dashed #C2DCE8;
    font-size: 0.79rem;
    color: #64748B;
}
.rn-val {
    display: inline-block;
    background: #FFF1E6;
    color: #C2410C;
    border: 1px solid #FDBA74;
    border-radius: 6px;
    padding: 0px 6px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
}

.rn-note {
    border-left: 3px solid #2563EB;
    padding: 10px 15px;
    background: #F1F6FC;
    border-radius: 0 10px 10px 0;
    color: #334155;
    font-size: 0.85rem;
    line-height: 1.5;
    margin: 0.9rem 0 1rem 0;
}

/* Donut legend */
.rn-donut-legend {
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    border-radius: 14px;
    margin-top: 10px;
    padding: 12px 14px;
    display: grid;
    gap: 8px;
    box-shadow: 0 3px 10px rgba(11, 37, 69, 0.03);
}
.rn-donut-legend-row {
    display: grid;
    grid-template-columns: 14px minmax(0, 1fr) 58px;
    align-items: center;
    gap: 9px;
    font-size: 0.83rem;
    line-height: 1.4;
    color: #1E293B;
}
.rn-donut-legend-row span:nth-child(2) { overflow-wrap: anywhere; }
.rn-donut-legend-row b { text-align: right; color: #0B2545; font-size: 0.85rem; white-space: nowrap; }
.rn-donut-key { width: 11px; height: 11px; border-radius: 3px; }

/* Delay definition & Guide/Glossary cards */
.rn-delay-meaning {
    padding: 13px 16px;
    background: #F8FBFF;
    border: 1px solid #DCE6F2;
    border-radius: 12px;
    margin: 8px 0;
}
.rn-delay-meaning-title { font-weight: 700; font-size: 0.93rem; color: #0B2545; margin-bottom: 2px; }
.rn-delay-meaning-sub { font-size: 0.78rem; color: #0E7490; font-weight: 600; margin-bottom: 5px; }
.rn-delay-meaning-description { font-size: 0.86rem; color: #334155; line-height: 1.55; }

.rn-guide-card {
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    border-top: 3px solid #DCE6F2;
    border-radius: 16px;
    padding: 18px 20px 20px;
    height: 100%;
    box-shadow: 0 4px 14px rgba(11, 37, 69, 0.04);
    margin-bottom: 12px;
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.22s ease, border-color 0.22s ease;
}
.rn-guide-card:hover {
    transform: translateY(-4px);
    border-color: #B8D0E8;
    border-top-color: #F26A21;
    box-shadow: 0 14px 28px rgba(11, 37, 69, 0.09);
}
.rn-guide-step {
    font-family: 'Manrope', sans-serif;
    font-size: 0.75rem;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #F26A21;
    margin-bottom: 5px;
}
.rn-guide-title { font-family: 'Manrope', sans-serif; font-size: 1.03rem; font-weight: 800; color: #0B2545; margin-bottom: 5px; }
.rn-guide-body { font-size: 0.87rem; color: #475569; line-height: 1.52; margin: 0; }

.rn-glossary-card {
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    border-radius: 14px;
    padding: 15px 18px 16px;
    margin-bottom: 12px;
    box-shadow: 0 2px 10px rgba(11, 37, 69, 0.03);
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s ease, border-color 0.2s ease;
}
.rn-glossary-card:hover {
    transform: translateY(-3px);
    border-color: #9DDCE8;
    box-shadow: 0 12px 24px rgba(11, 37, 69, 0.08);
}
.rn-glossary-cat {
    display: inline-block;
    font-size: 0.71rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #0E7490;
    background: #ECFEFF;
    border: 1px solid #A5F3FC;
    padding: 2px 8px;
    border-radius: 999px;
    margin-bottom: 6px;
}
.rn-glossary-term { font-family: 'Manrope', sans-serif; font-size: 0.99rem; font-weight: 800; color: #0B2545; margin-bottom: 3px; }
.rn-glossary-alias { font-size: 0.77rem; color: #64748B; margin-bottom: 6px; }
.rn-glossary-def { font-size: 0.87rem; color: #334155; line-height: 1.52; margin: 0; }

.rn-empty-state {
    background: #FFFFFF;
    border: 1.5px solid #FED7AA;
    border-top: 4px solid #F26A21;
    border-radius: 18px;
    padding: 30px 32px;
    margin: 2rem auto 1.2rem auto;
    max-width: 680px;
    box-shadow: 0 10px 26px rgba(11, 37, 69, 0.07);
}
.rn-empty-title { font-family: 'Manrope', sans-serif; font-size: 1.35rem; font-weight: 800; color: #0B2545; margin-bottom: 8px; }
.rn-empty-body { color: #475569; font-size: 0.94rem; line-height: 1.6; margin: 0; }

.rn-sb-label {
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #64748B;
    margin: 0.4rem 0 0.35rem 0;
}

@supports (animation-timeline: view()) {
    .rn-section-wrap,
    [data-testid="stPlotlyChart"] {
        animation: rnScrollReveal linear both;
        animation-timeline: view();
        animation-range: entry 0% cover 16%;
    }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}

@media (max-width: 800px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 1.4rem;
    }
    .rn-hero { padding: 20px; }
}
</style>
"""


# ==============================================================================
# ROCK-SOLID 3D FLIP KPI & RADIANT SOLAR-BEACON ENGINE (via components.html)
# Immune to Markdown/DOMPurify stripping; genuine 60fps JS click-to-flip!
# ==============================================================================

_FLIP_SHARED_CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
* { box-sizing: border-box; }
html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #0F172A;
    overflow: hidden;
}
.rn-wrap {
    padding: 12px 6px 16px 6px;
}

/* ====== Standard 3D Flip KPI Card ====== */
.rn-grid {
    display: grid;
    gap: 16px;
}
.rn-flip {
    position: relative;
    height: 132px;
    perspective: 1100px;
    cursor: pointer;
    user-select: none;
    outline: none;
}
.rn-flip.compact {
    height: 118px;
}
.rn-flip-inner {
    position: relative;
    width: 100%;
    height: 100%;
    transform-style: preserve-3d;
    transition: transform 0.62s cubic-bezier(0.22, 1, 0.36, 1);
}
/* Special clickable hover affordance: 3D peek-tilt + lift */
.rn-flip:hover:not(.is-flipped) .rn-flip-inner {
    transform: translateY(-5px) rotateY(6deg);
}
.rn-flip:active .rn-flip-inner {
    transform: scale(0.985);
}
.rn-flip.is-flipped .rn-flip-inner {
    transform: rotateY(180deg);
}
.rn-flip.is-flipped:hover .rn-flip-inner {
    transform: rotateY(180deg) translateY(-3px);
}
.rn-face {
    position: absolute;
    inset: 0;
    backface-visibility: hidden;
    -webkit-backface-visibility: hidden;
    border-radius: 16px;
    padding: 15px 18px 14px 18px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    overflow: hidden;
}
.rn-front {
    background: #FFFFFF;
    border: 1.5px solid #DCE6F2;
    border-top: 3.5px solid var(--accent, #0B2545);
    box-shadow: 0 4px 14px rgba(11, 37, 69, 0.05), 0 1px 2px rgba(11, 37, 69, 0.03);
    transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease;
}
.rn-flip:hover .rn-front,
.rn-flip:focus-visible .rn-front {
    border-color: var(--accent, #0D9488);
    background: linear-gradient(180deg, #FFFFFF 0%, #F5FAFF 100%);
    box-shadow: 0 14px 28px rgba(11, 37, 69, 0.11), 0 0 0 3px rgba(13, 148, 136, 0.11);
}
.rn-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
}
.rn-label {
    color: #475569;
    font-size: 13.5px;
    font-weight: 600;
    line-height: 1.3;
}
.rn-cue {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
    font-size: 11px;
    font-weight: 700;
    color: #64748B;
    background: #F1F5F9;
    border: 1px solid #DCE6F2;
    border-radius: 999px;
    padding: 2px 8px;
    transition: all 0.22s ease;
}
.rn-cue-ico {
    display: inline-block;
    font-size: 12px;
    transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1);
}
.rn-flip:hover .rn-cue {
    background: #0B2545;
    border-color: #0B2545;
    color: #FFFFFF;
    box-shadow: 0 3px 8px rgba(11, 37, 69, 0.18);
}
.rn-flip:hover .rn-cue-ico {
    transform: rotate(180deg);
}
.rn-val-num {
    color: #0B2545;
    font-family: 'Manrope', sans-serif;
    font-size: clamp(22px, 2.3vw, 31px);
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 1.12;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.rn-flip.compact .rn-val-num {
    font-size: clamp(19px, 1.9vw, 25px);
}
.rn-sub {
    font-size: 11.5px;
    color: #64748B;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
}
.rn-sub-left {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.rn-hover-hint {
    color: #0E7490;
    font-weight: 700;
    flex-shrink: 0;
    opacity: 0;
    transform: translateX(-5px);
    transition: opacity 0.2s ease, transform 0.2s ease;
}
.rn-flip:hover .rn-hover-hint {
    opacity: 1;
    transform: translateX(0);
}
.rn-back {
    transform: rotateY(180deg);
    background: linear-gradient(145deg, #EEF6FF 0%, #FFFFFF 100%);
    border: 1.5px solid var(--accent, #0D9488);
    border-top: 3.5px solid var(--accent, #0D9488);
    box-shadow: 0 12px 24px rgba(11, 37, 69, 0.10);
    padding: 13px 16px 11px;
}
.rn-back-title {
    font-family: 'Manrope', sans-serif;
    font-size: 11.5px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #0B2545;
    margin-bottom: 4px;
}
.rn-back-body {
    font-size: 12.2px;
    color: #334155;
    line-height: 1.45;
    overflow-y: auto;
    flex: 1;
}
.rn-back-foot {
    margin-top: 5px;
    font-size: 11px;
    font-weight: 700;
    color: #0E7490;
    text-align: right;
}

/* ====== Radiant Solar-Beacon Star KPI ====== */
@keyframes rnSunWave {
    0% { transform: scale(0.68); opacity: 0.65; }
    65% { opacity: 0.20; }
    100% { transform: scale(1.48); opacity: 0; }
}
@keyframes rnRaysSpin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}
@keyframes rnSparkDrift {
    0% { transform: rotate(var(--ang)) translateX(58px) scale(0.55); opacity: 0; }
    22% { opacity: 0.92; }
    78% { opacity: 0.38; }
    100% { transform: rotate(var(--ang)) translateX(148px) scale(0.15); opacity: 0; }
}
.rn-solar-stage {
    position: relative;
    width: 100%;
    height: 282px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    border-radius: 22px;
    background: radial-gradient(circle at 50% 50%, rgba(255, 232, 206, 0.78) 0%, rgba(224, 245, 249, 0.52) 48%, rgba(245, 248, 252, 0) 78%);
}
.rn-solar-aura {
    position: absolute;
    inset: 0;
    pointer-events: none;
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 0;
}
.rn-sun-ring {
    position: absolute;
    width: 196px;
    height: 196px;
    border-radius: 50%;
    border: 2px solid rgba(242, 106, 33, 0.42);
    box-shadow: 0 0 28px rgba(242, 106, 33, 0.18);
    animation: rnSunWave 5.2s cubic-bezier(0.16, 1, 0.3, 1) infinite;
}
.rn-sun-ring.r2 {
    border-color: rgba(13, 148, 136, 0.38);
    box-shadow: 0 0 26px rgba(13, 148, 136, 0.16);
    animation-delay: 2.6s;
}
.rn-sun-rays-svg {
    position: absolute;
    width: 310px;
    height: 310px;
    opacity: 0.72;
    animation: rnRaysSpin 32s linear infinite;
}
.rn-sun-sparks {
    position: absolute;
    width: 0;
    height: 0;
    top: 50%;
    left: 50%;
}
.rn-spark {
    position: absolute;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: radial-gradient(circle, #F26A21 0%, rgba(242, 106, 33, 0) 72%);
    animation: rnSparkDrift 6.0s ease-out infinite;
    animation-delay: var(--del);
}
.rn-spark.teal {
    width: 6px;
    height: 6px;
    background: radial-gradient(circle, #0D9488 0%, rgba(13, 148, 136, 0) 72%);
}
.rn-solar-flip {
    position: relative;
    z-index: 2;
    width: min(88%, 316px);
    height: 218px;
    perspective: 1100px;
    cursor: pointer;
    user-select: none;
    outline: none;
}
.rn-solar-flip:hover:not(.is-flipped) .rn-flip-inner {
    transform: translateY(-5px) rotateY(5deg) scale(1.015);
}
.rn-solar-flip.is-flipped .rn-flip-inner {
    transform: rotateY(180deg);
}
.rn-solar-flip .rn-front {
    background: rgba(255, 255, 255, 0.93);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1.5px solid rgba(242, 106, 33, 0.36);
    border-top: 4px solid #F26A21;
    border-radius: 20px;
    padding: 18px 22px 16px;
    box-shadow: 0 14px 36px rgba(11, 37, 69, 0.09), 0 0 30px rgba(242, 106, 33, 0.12);
    text-align: center;
    align-items: center;
}
.rn-solar-flip:hover .rn-front {
    border-color: #F26A21;
    box-shadow: 0 20px 44px rgba(11, 37, 69, 0.14), 0 0 38px rgba(242, 106, 33, 0.22);
}
.rn-solar-flip .rn-back {
    border-radius: 20px;
    border: 1.5px solid #0D9488;
    border-top: 4px solid #0D9488;
    padding: 18px 20px 15px;
    text-align: left;
}
.rn-solar-kicker {
    font-family: 'Manrope', sans-serif;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: #C2410C;
    background: #FFF1E6;
    border: 1px solid #FDBA74;
    border-radius: 999px;
    padding: 3px 11px;
}
.rn-solar-val {
    font-family: 'Manrope', sans-serif;
    font-size: clamp(36px, 3.6vw, 46px);
    font-weight: 800;
    letter-spacing: -0.045em;
    line-height: 1.05;
    color: #0B2545;
    margin: 6px 0 2px;
}
.rn-solar-sub {
    font-size: 12.5px;
    color: #475569;
    line-height: 1.4;
}
.rn-solar-track {
    width: 100%;
    height: 8px;
    border-radius: 999px;
    background: #E2E8F0;
    overflow: hidden;
    margin-top: 8px;
}
.rn-solar-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #0B2545 0%, #0D9488 60%, #F26A21 100%);
}
.rn-solar-cue {
    margin-top: 8px;
    font-size: 11.5px;
    font-weight: 700;
    color: #0E7490;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 10px;
    border-radius: 999px;
    background: #F0F9FF;
    border: 1px solid #BAE6FD;
    transition: all 0.2s ease;
}
.rn-solar-flip:hover .rn-solar-cue {
    background: #0B2545;
    border-color: #0B2545;
    color: #FFFFFF;
}

/* Overview combined showcase grid */
.rn-showcase {
    display: grid;
    grid-template-columns: minmax(290px, 1.08fr) minmax(0, 1.92fr);
    gap: 20px;
    align-items: center;
}
.rn-subgrid-2x2 {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
}

/* Airline Compare dual panel */
.rn-compare-wrap {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 22px;
}
.rn-airline-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 10px;
    background: #FFFFFF;
    border: 1px solid #DCE6F2;
    font-family: 'Manrope', sans-serif;
    font-weight: 700;
    font-size: 14px;
    color: #0B2545;
    margin-bottom: 12px;
    box-shadow: 0 2px 6px rgba(11, 37, 69, 0.04);
}
.rn-airline-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }

@media (prefers-reduced-motion: reduce) {
    .rn-sun-ring, .rn-sun-rays-svg, .rn-spark { animation: none !important; }
    .rn-flip-inner { transition: none !important; }
}
"""

_FLIP_SHARED_JS = """
<script>
document.querySelectorAll('.rn-flip, .rn-solar-flip').forEach(function(card) {
    function toggle() {
        card.classList.toggle('is-flipped');
        card.setAttribute('aria-pressed', card.classList.contains('is-flipped') ? 'true' : 'false');
    }
    card.addEventListener('click', toggle);
    card.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            toggle();
        }
    });
});
</script>
"""


def _flip_card_markup(card: dict, *, compact: bool = False) -> str:
    label = html.escape(str(card.get('label', '')))
    value = html.escape(str(card.get('value', '')))
    explanation = html.escape(str(card.get('explanation', '')))
    accent = html.escape(str(card.get('accent', NAVY)))
    sub = html.escape(str(card.get('sub', '')))
    cls = 'rn-flip compact' if compact else 'rn-flip'
    sub_left = sub if sub else '&nbsp;'
    return (
        f'<div class="{cls}" style="--accent:{accent}" role="button" tabindex="0" aria-pressed="false" '
        f'title="Klik kartu untuk membalik dan membaca penjelasan">'
        f'  <div class="rn-flip-inner">'
        f'    <div class="rn-face rn-front">'
        f'      <div class="rn-top">'
        f'        <div class="rn-label">{label}</div>'
        f'        <div class="rn-cue"><span class="rn-cue-ico">↻</span> Info</div>'
        f'      </div>'
        f'      <div class="rn-val-num">{value}</div>'
        f'      <div class="rn-sub"><span class="rn-sub-left">{sub_left}</span>'
        f'        <span class="rn-hover-hint">Klik untuk balik →</span></div>'
        f'    </div>'
        f'    <div class="rn-face rn-back">'
        f'      <div class="rn-back-title">{label}</div>'
        f'      <div class="rn-back-body">{explanation}</div>'
        f'      <div class="rn-back-foot">↺ Klik lagi untuk kembali</div>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )


def _solar_markup(kicker: str, value: str, subtitle: str, explanation: str, progress_pct: float | None = None) -> str:
    rays = []
    for deg in range(0, 360, 24):
        color = '#F26A21' if deg % 48 == 0 else '#0D9488'
        rays.append(
            f'<line x1="155" y1="155" x2="155" y2="10" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-dasharray="16 10" opacity="0.38" transform="rotate({deg} 155 155)"/>'
        )
    rays_svg = '<svg class="rn-sun-rays-svg" viewBox="0 0 310 310" aria-hidden="true">' + ''.join(rays) + '</svg>'

    spark_specs = [
        (10, 0.0, False), (42, 1.1, True), (76, 2.3, False), (112, 0.7, True), (148, 3.1, False),
        (184, 1.8, True), (218, 4.0, False), (254, 0.4, True), (290, 2.7, False), (326, 4.7, True),
        (25, 3.6, True), (198, 5.1, False),
    ]
    sparks_html = ''.join(
        f'<span class="rn-spark{" teal" if is_teal else ""}" style="--ang:{ang}deg;--del:-{delay:.1f}s"></span>'
        for ang, delay, is_teal in spark_specs
    )

    prog_html = ''
    if progress_pct is not None:
        clamped = max(0.0, min(100.0, float(progress_pct)))
        prog_html = f'<div class="rn-solar-track"><div class="rn-solar-fill" style="width:{clamped:.1f}%"></div></div>'

    return (
        f'<div class="rn-solar-stage">'
        f'  <div class="rn-solar-aura" aria-hidden="true">'
        f'    <div class="rn-sun-ring"></div>'
        f'    <div class="rn-sun-ring r2"></div>'
        f'    {rays_svg}'
        f'    <div class="rn-sun-sparks">{sparks_html}</div>'
        f'  </div>'
        f'  <div class="rn-solar-flip" role="button" tabindex="0" aria-pressed="false" '
        f'       title="Klik kartu utama ini untuk melihat penjelasan indikator">'
        f'    <div class="rn-flip-inner">'
        f'      <div class="rn-face rn-front">'
        f'        <div class="rn-solar-kicker">{html.escape(kicker)}</div>'
        f'        <div class="rn-solar-val">{html.escape(str(value))}</div>'
        f'        <div class="rn-solar-sub">{html.escape(subtitle)}</div>'
        f'        {prog_html}'
        f'        <div class="rn-solar-cue">↻ Klik kartu untuk lihat penjelasan</div>'
        f'      </div>'
        f'      <div class="rn-face rn-back">'
        f'        <div class="rn-back-title">{html.escape(kicker)}</div>'
        f'        <div class="rn-back-body">{html.escape(explanation)}</div>'
        f'        <div class="rn-back-foot">↺ Klik lagi untuk kembali</div>'
        f'      </div>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )


def _wrap_doc(body_html: str) -> str:
    return (
        '<!doctype html><html lang="id"><head><meta charset="utf-8"/>'
        f'<style>{_FLIP_SHARED_CSS}</style></head><body>'
        f'<div class="rn-wrap">{body_html}</div>'
        f'{_FLIP_SHARED_JS}</body></html>'
    )


def render_flip_kpi_row(cards: list[dict], *, compact: bool = False):
    """Render a responsive row of genuine 3D Flip KPI Cards inside a seamless iframe."""
    n = max(1, len(cards))
    cards_html = ''.join(_flip_card_markup(c, compact=compact) for c in cards)
    body = f'<div class="rn-grid" style="grid-template-columns:repeat({n},minmax(0,1fr));">{cards_html}</div>'
    height = 152 if compact else 166
    components.html(_wrap_doc(body), height=height, scrolling=False)


def render_radiant_kpi(
    kicker: str,
    value: str,
    subtitle: str,
    explanation: str,
    *,
    progress_pct: float | None = None,
):
    """Render a standalone Radiant Solar-Beacon Star KPI inside a seamless iframe."""
    body = _solar_markup(kicker, value, subtitle, explanation, progress_pct)
    components.html(_wrap_doc(body), height=312, scrolling=False)


def render_overview_kpi_stage(star: dict, cards: list[dict]):
    """Render the Overview focal stage: Radiant Solar-Beacon Star KPI + 2x2 3D Flip KPI Cards."""
    solar_html = _solar_markup(
        star['kicker'],
        star['value'],
        star['subtitle'],
        star['explanation'],
        star.get('progress_pct'),
    )
    cards_html = ''.join(_flip_card_markup(c, compact=False) for c in cards)
    body = f'<div class="rn-showcase">{solar_html}<div class="rn-subgrid-2x2">{cards_html}</div></div>'
    components.html(_wrap_doc(body), height=318, scrolling=False)


def render_compare_kpi_panels(
    left_title: str,
    left_color: str,
    left_cards: list[dict],
    right_title: str,
    right_color: str,
    right_cards: list[dict],
):
    """Render matched side-by-side Airline Comparison KPI flip cards cleanly."""
    l_html = ''.join(_flip_card_markup(c, compact=True) for c in left_cards)
    r_html = ''.join(_flip_card_markup(c, compact=True) for c in right_cards)
    body = (
        '<div class="rn-compare-wrap">'
        f'  <div>'
        f'    <div class="rn-airline-pill"><span class="rn-airline-dot" style="background:{html.escape(left_color)}"></span>{html.escape(left_title)}</div>'
        f'    <div class="rn-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;">{l_html}</div>'
        f'  </div>'
        f'  <div>'
        f'    <div class="rn-airline-pill"><span class="rn-airline-dot" style="background:{html.escape(right_color)}"></span>{html.escape(right_title)}</div>'
        f'    <div class="rn-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;">{r_html}</div>'
        f'  </div>'
        '</div>'
    )
    components.html(_wrap_doc(body), height=206, scrolling=False)


def val(text: str) -> str:
    """Wrap a dynamic numeric/route value in a distinct orange highlight pill."""
    return f'<span class="rn-val">{html.escape(str(text))}</span>'


def hero(kicker: str, title: str, subtitle: str, period: str | None = None):
    """Clean Aviation Cockpit Hero Banner with subtle SVG flight arcs."""
    pill_html = f'<div class="rn-hero-pill">Periode: {html.escape(period)}</div>' if period else ''
    svg_bg = (
        '<svg class="rn-hero-bg" viewBox="0 0 1100 210" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">'
        '<defs>'
        '<linearGradient id="rnArc1" x1="0%" y1="100%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#38E2D6" stop-opacity="0"/>'
        '<stop offset="55%" stop-color="#38E2D6" stop-opacity="0.38"/>'
        '<stop offset="100%" stop-color="#FF9F66" stop-opacity="0.62"/>'
        '</linearGradient>'
        '<radialGradient id="rnGlow" cx="85%" cy="50%" r="36%">'
        '<stop offset="0%" stop-color="#F26A21" stop-opacity="0.24"/>'
        '<stop offset="55%" stop-color="#0D9488" stop-opacity="0.11"/>'
        '<stop offset="100%" stop-color="#0D9488" stop-opacity="0"/>'
        '</radialGradient>'
        '</defs>'
        '<rect width="1100" height="210" fill="url(#rnGlow)"/>'
        '<circle cx="935" cy="110" r="74" fill="none" stroke="rgba(255,255,255,0.07)" stroke-width="1"/>'
        '<circle cx="935" cy="110" r="128" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="1" stroke-dasharray="4 6"/>'
        '<circle cx="935" cy="110" r="188" fill="none" stroke="rgba(255,255,255,0.04)" stroke-width="1"/>'
        '<path class="rn-hero-arc-glow" d="M 460 215 Q 700 28 970 74" fill="none" stroke="url(#rnArc1)" stroke-width="2.1" stroke-dasharray="6 5"/>'
        '<path d="M 560 220 Q 765 82 1035 138" fill="none" stroke="rgba(56,226,214,0.22)" stroke-width="1.4"/>'
        '<circle cx="970" cy="74" r="4" fill="#FF9F66"/>'
        '<circle cx="970" cy="74" r="10" fill="#FF9F66" opacity="0.24"/>'
        '<circle cx="690" cy="108" r="2.8" fill="#38E2D6" opacity="0.80"/>'
        '</svg>'
    )
    st.markdown(
        f'<div class="rn-hero">'
        f'{svg_bg}'
        f'<div class="rn-hero-content">'
        f'<div class="rn-hero-top"><div class="rn-eyebrow">{html.escape(kicker)}</div>{pill_html}</div>'
        f'<div class="rn-heading">{html.escape(title)}</div>'
        f'<div class="rn-subtitle">{html.escape(subtitle)}</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def filter_bar_header(title: str, badge_text: str, *, badge_prefix: str = 'Periode aktif: '):
    full_badge = f'{badge_prefix}{badge_text}' if badge_prefix else badge_text
    st.markdown(
        f'<div class="rn-filter-head">'
        f'<div class="rn-filter-title">{html.escape(title)}</div>'
        f'<div class="rn-period-badge"><span class="rn-period-dot"></span>{html.escape(full_badge)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def section(label: str, title: str, subtitle: str | None = None):
    sub_html = f'<div class="rn-section-sub">{html.escape(subtitle)}</div>' if subtitle else ''
    st.markdown(
        f'<div class="rn-section-wrap">'
        f'<div class="rn-section-kicker">{html.escape(label)}</div>'
        f'<div class="rn-section-title">{html.escape(title)}</div>'
        f'{sub_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def note(text: str):
    st.markdown(f'<div class="rn-note">{html.escape(text)}</div>', unsafe_allow_html=True)


def insight_panel(header: str, items: list[tuple[str, str]], footer: str | None = None, *, warning: bool = False):
    blocks = []
    for item_title, body_html in items:
        blocks.append(
            f'<div class="rn-insight-item">'
            f'<div class="rn-insight-item-title">{html.escape(item_title)}</div>'
            f'<div class="rn-insight-item-body">{body_html}</div>'
            f'</div>'
        )
    foot_html = f'<div class="rn-insight-foot">{html.escape(footer)}</div>' if footer else ''
    cls = 'rn-insight-box is-warning' if warning else 'rn-insight-box'
    st.markdown(
        f'<div class="{cls}">'
        f'<div class="rn-insight-header">{html.escape(header)}</div>'
        f'{"".join(blocks)}'
        f'{foot_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def insight(title: str, body: str, *, kind: str = 'neutral'):
    insight_panel('Ringkasan Otomatis', [(title, html.escape(body))], warning=(kind == 'warning'))


def explain(label: str, meaning: str):
    with st.expander('ⓘ  ' + label, expanded=False):
        st.write(meaning)


def empty_period_state(on_reset):
    st.markdown(
        '<div class="rn-empty-state">'
        '<div class="rn-empty-title">Belum ada periode bulan yang dipilih</div>'
        '<p class="rn-empty-body">Filter <strong>Periode analisis</strong> di sidebar kiri saat ini kosong, '
        'sehingga grafik dan angka belum dapat ditampilkan. Pilih minimal satu bulan di sidebar atau klik tombol '
        'di bawah ini untuk langsung menampilkan seluruh periode yang tersedia.</p>'
        '</div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1.2, 1.4, 1.2])
    with mid:
        st.button(
            'Pulihkan Semua Bulan',
            icon=':material/restart_alt:',
            type='primary',
            use_container_width=True,
            on_click=on_reset,
            key='main_restore_months',
        )


def month_label(v):
    return MONTHS.get(int(v), str(v))


def month_full_label(v):
    return FULL_MONTHS.get(int(v), str(v))


def fmt_int(x):
    return f'{int(round(float(x))):,}'


def fmt_pct(n, d):
    p = ratio(n, d)
    return f'{p:.2f}%' if p is not None else 'N/A'


def format_airline_option(code: str | None, name: str | None):
    code = (code or 'UNK').strip()
    name = (name or 'Unknown Airline').strip()
    return f'{code} — {name}'


def download_csv(df: pd.DataFrame, filename: str, key: str | None = None, visible_columns: Iterable[str] | None = None):
    visible = list(visible_columns) if visible_columns is not None else list(df.columns)
    visible = [c for c in visible if c in df.columns]
    key = key or filename.replace('.', '_')
    left, right, _ = st.columns([1.25, 1.15, 1.4])
    with left:
        st.download_button(
            f'Ekspor kolom tampil ({len(visible)})',
            icon=':material/download:',
            data=df[visible].to_csv(index=False).encode('utf-8-sig') if visible else b'',
            file_name=filename,
            mime='text/csv',
            key=f'{key}_visible',
            disabled=not visible,
            use_container_width=True,
            help='Hanya mengunduh kolom yang aktif pada kontrol Kolom ditampilkan.',
        )
    with right:
        st.download_button(
            'Ekspor semua kolom',
            icon=':material/table_view:',
            data=df.to_csv(index=False).encode('utf-8-sig'),
            file_name=filename.replace('.csv', '_all_columns.csv'),
            mime='text/csv',
            key=f'{key}_all',
            use_container_width=True,
            help='Mengunduh seluruh kolom data yang mengikuti filter aktif.',
        )


def dataframe_with_controls(df: pd.DataFrame, *, key_prefix: str, default_columns: Iterable[str] | None = None, height: int | None = None):
    all_cols = list(df.columns)
    default_cols = list(default_columns) if default_columns is not None else all_cols
    state_key = f'{key_prefix}_visible_cols'
    widget_key = f'{key_prefix}_multiselect'
    if state_key not in st.session_state:
        st.session_state[state_key] = [c for c in default_cols if c in all_cols]
    if widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state[state_key].copy()

    def reset_cols():
        st.session_state[state_key] = default_cols.copy()
        st.session_state[widget_key] = default_cols.copy()

    controls = st.columns([5, 1.3], vertical_alignment='bottom')
    with controls[0]:
        chosen = st.multiselect(
            'Kolom ditampilkan',
            options=all_cols,
            key=widget_key,
            help='Pilih kolom yang ingin ditampilkan di tabel. Klik Reset kolom untuk mengembalikan pilihan awal.',
        )
    with controls[1]:
        st.button(
            'Reset kolom',
            icon=':material/restart_alt:',
            key=f'{key_prefix}_reset_cols',
            on_click=reset_cols,
            use_container_width=True,
        )

    visible = [c for c in chosen if c in all_cols]
    if not visible:
        st.info('Pilih minimal satu kolom agar tabel dapat ditampilkan.')
        return []
    st.session_state[state_key] = visible
    kwargs = dict(hide_index=True, use_container_width=True)
    if height is not None:
        kwargs['height'] = height
    st.dataframe(df[visible], **kwargs)
    return visible
