"""Shared style and reusable UI components."""
from __future__ import annotations

import html
from typing import Iterable

import pandas as pd
import streamlit as st

from data import FULL_MONTHS, MONTHS, ratio

TEAL = '#39DDD1'
BLUE = '#83A9FF'
ORANGE = '#FFAC83'
INK = '#DCE9FF'

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"],.stApp {font-family:'DM Sans',sans-serif;}
.stApp {background:radial-gradient(ellipse 1000px 600px at 87% 0%,#173258 0%,transparent 70%),#071224;color:#EAF4FF;}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#091a30,#0c203a);border-right:1px solid #274366;}
[data-testid="stSidebar"] .stButton button {border-color:#315373;}
.block-container {max-width:1550px;padding-top:3.1rem;padding-bottom:3rem;padding-left:1.35rem;padding-right:1.35rem;}
h1,h2,h3 {font-family:'Manrope',sans-serif;letter-spacing:-.04em;}
h1 {font-size:clamp(2.05rem,3vw,3rem)!important;font-weight:800!important;}
h2,h3 {font-weight:800!important;}
[data-testid="stMetric"] {background:linear-gradient(142deg,#173451,#10263f);border:1px solid #325575;border-radius:18px;padding:17px 18px;box-shadow:0px 8px 22px #03101f40;}
[data-testid="stMetricLabel"] {color:#B4C6DD;}
[data-testid="stMetricValue"] {color:#F1FAFF;font-family:'Manrope',sans-serif;font-weight:800;letter-spacing:-.04em;}
[data-testid="stMetricDelta"] {font-size:.85rem;}
[data-testid="stPlotlyChart"] {background:#0d2038;border:1px solid #2b4667;border-radius:20px;padding:12px 12px 10px;overflow:visible;}
[data-testid="stPlotlyChart"] .js-plotly-plot .plotly .modebar {display:none!important;}
/* The Streamlit chart toolbar overlays charts and triggers an inner-scroll fullscreen. */
[data-testid="stPlotlyChart"] [data-testid="stElementToolbar"] {display:none!important;}
[data-testid="stPlotlyChart"] [data-testid="stElementToolbarButton"] {display:none!important;}
[data-testid="stDataFrame"] {border:1px solid #274663;border-radius:12px;overflow:hidden;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#315271!important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#B7CADF;}
[data-testid="stSidebarNav"] a {border-radius:10px!important;}
/* Logo remains in Streamlit's native slot, above navigation. Support 1.45+ presets. */
[data-testid="stSidebarHeader"] {min-height:74px!important; height:auto!important; padding-top:7px!important; padding-bottom:7px!important;}
[data-testid="stSidebarHeader"] img {height:53px!important; max-height:53px!important; width:auto!important; max-width:100%!important; object-fit:contain!important; object-position:left center!important;}

.stButton>button[kind="secondary"] {background:#143353;border:1px solid #325878;border-radius:11px;}
[data-testid="stAlert"] {border-radius:13px;}
.rn-hero {padding:28px 26px 24px;border:1px solid #315779;background:linear-gradient(110deg,#173653,#0d2544 55%,#123c50);border-radius:22px;margin:.2rem 0 18px;position:relative;overflow:hidden;box-shadow:0 10px 24px rgba(4,13,26,.18);}
.rn-hero::after {content:'';position:absolute;inset:auto -30px -48px auto;width:180px;height:180px;background:radial-gradient(circle,#39ddd120 0%,transparent 72%);pointer-events:none;}
.rn-eyebrow {font-weight:800;text-transform:uppercase;letter-spacing:.16em;color:#6BE7DB;font-size:.72rem;margin-bottom:8px;}
.rn-heading {font:800 clamp(1.7rem,2.7vw,2.65rem)/1.15 'Manrope',sans-serif;letter-spacing:-.05em;color:#F6FCFF;margin:0 0 8px;}
.rn-subtitle {color:#D2E2F2;font-size:.94rem;line-height:1.55;max-width:910px;}
.rn-note {border-left:3px solid #39DDD1;padding:10px 16px;background:#12263E;border-radius:0 12px 12px 0;color:#D7E6F6;font-size:.89rem;margin:10px 0 18px;}
.rn-section {color:#8CD8E8;font-size:.75rem;letter-spacing:.12em;text-transform:uppercase;font-weight:800;margin:12px 0 4px;}
.rn-brand {background:linear-gradient(120deg,#173a59,#0d3044);border:1px solid #2e6076;padding:16px;border-radius:17px;margin-bottom:18px;}
.rn-brand-title {font:800 1.16rem 'Manrope',sans-serif;color:#f6faff;}
.rn-brand-sub {font-size:.7rem;letter-spacing:.09em;color:#8fbdd4;margin-top:5px;}
.rn-minihelp {font-size:.84rem;color:#AFC5DA;}
/* Keep tooltip cards fully visible instead of hiding them behind chart wrappers. */
.rn-donut-legend {padding:4px 12px 14px;display:grid;gap:5px;}
.rn-donut-legend-row {display:grid;grid-template-columns:13px minmax(0,1fr) 48px;align-items:start;gap:8px;font-size:.77rem;line-height:1.5;color:#DCE9FF;}
.rn-donut-legend-row b {text-align:right;color:#F3FBFF;white-space:nowrap;}
.rn-donut-key {width:11px;height:11px;margin-top:3px;border-radius:2px;}

.rn-ratio-card {background:linear-gradient(155deg,#163554,#10243e);border:1px solid #355a77;
  border-radius:19px;padding:24px 25px 20px;min-height:260px;box-shadow:0 8px 24px #02102455;}
.rn-ratio-title {font:700 1rem 'Manrope',sans-serif;color:#D9EAF7;}
.rn-ratio-number {font:800 2.9rem/1.3 'Manrope',sans-serif;color:#F1FAFF;margin:10px 0 15px;}
.rn-ratio-track {width:100%;height:20px;border-radius:999px;background:#29455f;overflow:hidden;}
.rn-ratio-fill {height:100%;background:linear-gradient(90deg,#207E9F,#3AE0D1);border-radius:999px;}
.rn-ratio-explain {margin:17px 0 6px;font-size:.94rem;line-height:1.5;color:#E2F3FC;}
.rn-ratio-foot {margin:0;color:#B2C7D8;font-size:.79rem;line-height:1.5;}
.rn-donut-legend {margin-top:8px;padding:8px 8px 10px;}
.rn-donut-legend-row {grid-template-columns:14px minmax(0,1fr) 62px;font-size:.81rem;line-height:1.5;}
.rn-donut-legend-row span:nth-child(2) {overflow-wrap:anywhere;}
.rn-donut-legend-row b {font-size:.83rem;color:#F1FAFF;}
.rn-delay-meaning {padding:11px 15px;background:#0E2943;border:1px solid #2E5876;border-radius:12px;margin:8px 0;}
.rn-delay-meaning-title {font-weight:800;font-size:.91rem;color:#F2FAFF;margin-bottom:4px;}
.rn-delay-meaning-sub {font-size:.79rem;color:#8BDCD9;margin-bottom:5px;}
.rn-delay-meaning-description {font-size:.86rem;color:#D1E4F2;line-height:1.5;}
[data-testid="stMetric"] {overflow:visible;}
[data-testid="stPlotlyChart"] {isolation:isolate;}

@media(max-width:800px){.block-container{padding-left:1rem;padding-right:1rem;padding-top:2rem}.rn-hero{padding:18px}}
</style>
"""


def hero(kicker: str, title: str, subtitle: str):
    st.markdown(
        f'<div class="rn-hero"><div class="rn-eyebrow">{html.escape(kicker)}</div>'
        f'<div class="rn-heading">{html.escape(title)}</div>'
        f'<div class="rn-subtitle">{html.escape(subtitle)}</div></div>',
        unsafe_allow_html=True,
    )


def section(label: str, title: str):
    st.markdown(f'<div class="rn-section">{html.escape(label)}</div>', unsafe_allow_html=True)
    st.subheader(title)


def note(text: str):
    st.markdown(f'<div class="rn-note">{html.escape(text)}</div>', unsafe_allow_html=True)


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
    """Export exactly the columns selected in the visible table by default.

    Users can deliberately choose to export the full original dataframe.
    Filtering rows happens upstream, so both downloads respect page filters.
    """
    visible = list(visible_columns) if visible_columns is not None else list(df.columns)
    visible = [c for c in visible if c in df.columns]
    key = key or filename.replace('.', '_')
    left, right = st.columns([1.25, 1.15])
    with left:
        st.download_button(
            f'↓ Ekspor kolom tampil ({len(visible)})',
            data=df[visible].to_csv(index=False).encode('utf-8-sig') if visible else b'',
            file_name=filename,
            mime='text/csv',
            key=f'{key}_visible',
            disabled=not visible,
            help='Hanya kolom yang dipilih di kontrol Kolom ditampilkan. Filter baris tetap berlaku.',
        )
    with right:
        st.download_button(
            '↓ Ekspor semua kolom',
            data=df.to_csv(index=False).encode('utf-8-sig'),
            file_name=filename.replace('.csv', '_all_columns.csv'),
            mime='text/csv',
            key=f'{key}_all',
            help='Semua kolom data yang sudah mengikuti filter aktif.',
        )


def insight(title: str, body: str, *, kind: str = 'neutral'):
    """Display a filter-aware descriptive insight without causal claims."""
    icon = {'positive': '📈', 'negative': '📉', 'neutral': '💡', 'warning': '⚠️'}.get(kind, '💡')
    st.markdown(f'**{icon} {title}**')
    st.caption(body)


def explain(label: str, meaning: str):
    """Consistent inline helper for nontechnical audience."""
    with st.expander('ⓘ ' + label, expanded=False):
        st.write(meaning)


def dataframe_with_controls(df: pd.DataFrame, *, key_prefix: str, default_columns: Iterable[str] | None = None, height: int | None = None):
    """Show a dataframe with user-managed visible columns and reset button."""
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

    controls = st.columns([5, 1.2])
    with controls[0]:
        chosen = st.multiselect(
            'Kolom ditampilkan',
            options=all_cols,
            key=widget_key,
            help='Pilih kolom yang ingin tampil. Gunakan Reset kolom untuk memulihkan pilihan.',
        )
    with controls[1]:
        st.write('')
        st.button('Reset kolom', key=f'{key_prefix}_reset_cols',
                  on_click=reset_cols, use_container_width=True)

    visible = [c for c in chosen if c in all_cols]
    if not visible:
        st.caption('Pilih minimal satu kolom agar tabel ditampilkan.')
        return []
    st.session_state[state_key] = visible
    kwargs = dict(hide_index=True, use_container_width=True)
    if height is not None:
        kwargs['height'] = height
    st.dataframe(df[visible], **kwargs)
    return visible
