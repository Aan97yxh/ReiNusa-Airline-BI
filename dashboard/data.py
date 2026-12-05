"""Database access helpers for ReiNusa dashboard.
Reads PostgreSQL Data Mart views plus selected read-only dimension tables.
"""
import os
from pathlib import Path

import pandas as pd
import psycopg
import streamlit as st
from dotenv import load_dotenv

# Load .env from the dashboard directory and its parent project directory.
# Existing environment variables (including Streamlit Cloud secrets) take priority.
load_dotenv(Path(__file__).resolve().parent / '.env')
load_dotenv(Path(__file__).resolve().parent.parent / '.env')


def _setting(name: str, default=None):
    """Read environment first, then Streamlit secrets when available."""
    value = os.getenv(name)
    if value is not None:
        return value
    try:
        return st.secrets.get(name, default)
    except (FileNotFoundError, RuntimeError, OSError):
        return default


def config():
    mode = str(_setting('REINUSA_DB_MODE', 'local')).strip().lower()
    if mode == 'neon':
        url = _setting('NEON_READONLY_URL')
        if not url:
            raise RuntimeError('NEON_READONLY_URL belum diatur untuk mode neon')
        return {'conninfo': str(url)}
    if mode != 'local':
        raise ValueError('REINUSA_DB_MODE harus local atau neon')
    return dict(
        host=_setting('PGHOST') or _setting('DB_HOST') or 'localhost',
        port=int(_setting('PGPORT') or _setting('DB_PORT') or '5432'),
        dbname=_setting('PGDATABASE') or _setting('DB_NAME') or 'reinusa_bi',
        user=_setting('PGUSER') or _setting('DB_USER') or 'postgres',
        password=_setting('PGPASSWORD') or _setting('DB_PASSWORD') or '',
    )


def _read_sql(query: str) -> pd.DataFrame:
    with psycopg.connect(**config(), connect_timeout=15) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
            cur.execute(query)
            cols = [c.name for c in cur.description]
            records = cur.fetchall()
    return pd.DataFrame.from_records(records, columns=cols)


@st.cache_data(ttl=180, show_spinner=False)
def read_mart(view: str) -> pd.DataFrame:
    allowed = {
        'v_otp_monthly', 'v_otp_daily', 'v_delay_cause_monthly',
        'v_traffic_monthly', 'v_traffic_passenger_monthly',
        'v_airline_route_monthly_otp', 'v_airline_route_monthly_traffic',
        'v_otp_calendar_airline', 'v_otp_hourly_airline',
        'v_traffic_capacity_breakdown',
    }
    if view not in allowed:
        raise ValueError('View tidak diizinkan')
    return _read_sql(f'SELECT * FROM mart.{view}')


@st.cache_data(ttl=180, show_spinner=False)
def read_dim_airline() -> pd.DataFrame:
    return _read_sql(
        """
        SELECT airline_key, airline_code, airline_name, airline_id, mapping_status
        FROM dw.dim_airline
        ORDER BY airline_code NULLS LAST, airline_name NULLS LAST
        """
    )


@st.cache_data(ttl=180, show_spinner=False)
def read_dim_airport() -> pd.DataFrame:
    return _read_sql(
        """
        SELECT airport_key, airport_id, airport_code, city_name, state_code, state_name, airport_name, mapping_status
        FROM dw.dim_airport
        ORDER BY airport_code NULLS LAST
        """
    )


@st.cache_data(ttl=86400, show_spinner=False)
def get_airport_coordinates() -> pd.DataFrame:
    """Offline airport coordinate lookup via airportsdata package."""
    try:
        import airportsdata  # type: ignore
    except Exception:
        return pd.DataFrame(columns=['airport_code', 'lookup_name', 'lat', 'lon'])

    try:
        airport_dict = airportsdata.load('IATA')
    except Exception:
        try:
            airport_dict = airportsdata.load('LID')
        except Exception:
            return pd.DataFrame(columns=['airport_code', 'lookup_name', 'lat', 'lon'])

    rows = []
    for code, meta in airport_dict.items():
        code = (code or '').upper()
        lat = meta.get('lat')
        lon = meta.get('lon')
        if code and lat is not None and lon is not None:
            rows.append({
                'airport_code': code,
                'lookup_name': meta.get('name'),
                'lat': float(lat),
                'lon': float(lon),
                'lookup_city': meta.get('city'),
                'lookup_country': meta.get('country'),
            })
    return pd.DataFrame(rows)


def ratio(n, d):
    return 100.0 * float(n) / float(d) if float(d) else None


ID_MONTH_NAMES = ('', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
                  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember')


def month_short(key):
    key = int(key)
    year, month = divmod(key, 100)
    if not 1 <= month <= 12:
        return str(key)
    return f'{ID_MONTH_NAMES[month][:3]} {year}'


def month_full(key):
    key = int(key)
    year, month = divmod(key, 100)
    if not 1 <= month <= 12:
        return str(key)
    return f'{ID_MONTH_NAMES[month]} {year}'


def period_label(keys):
    keys = sorted(int(k) for k in keys)
    if not keys:
        return 'Tidak ada periode'
    if len(keys) == 1:
        return month_full(keys[0])
    return f'{month_short(keys[0])} – {month_short(keys[-1])}'


class MonthLabels(dict):
    def __init__(self, full=False):
        super().__init__()
        self._full = full

    def get(self, key, default=None):
        try:
            return month_full(key) if self._full else month_short(key)
        except (TypeError, ValueError):
            return default


MONTHS = MonthLabels()
FULL_MONTHS = MonthLabels(full=True)


def selected_months():
    return st.session_state.get('selected_months', [])


def style_plot(fig, height=360):
    """Apply clean Aviation Daylight styling with soft light hover tooltips."""
    fig.update_layout(
        height=height,
        autosize=True,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#1E293B', family='DM Sans, Inter, sans-serif', size=12),
        margin=dict(l=46, r=28, t=42, b=50),
        legend=dict(
            orientation='h',
            y=1.14,
            x=0,
            font=dict(size=12, color='#334155'),
            bgcolor='rgba(0,0,0,0)',
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            linecolor='#CBD5E1',
            tickfont=dict(color='#475569', size=11),
            title_font=dict(color='#334155', size=12),
            automargin=True,
        ),
        yaxis=dict(
            gridcolor='#E6EEF6',
            zeroline=False,
            tickfont=dict(color='#475569', size=11),
            title_font=dict(color='#334155', size=12),
            automargin=True,
        ),
        hoverlabel=dict(
            bgcolor='#FFFFFF',
            bordercolor='#94A3B8',
            align='left',
            namelength=-1,
            font=dict(color='#0F172A', size=12, family='DM Sans, Arial, sans-serif'),
        ),
    )
    return fig


def plot_config(download_name: str | None = None):
    config = {
        'displaylogo': False,
        'displayModeBar': False,
        'scrollZoom': False,
        'responsive': True,
        'modeBarButtonsToRemove': [
            'lasso2d', 'select2d', 'zoom2d', 'pan2d', 'autoScale2d',
            'hoverCompareCartesian', 'toggleSpikelines', 'orbitRotation',
            'tableRotation', 'hoverClosest3d', 'hoverClosestCartesian',
            'resetCameraDefault3d', 'resetCameraLastSave3d',
        ],
    }
    if download_name:
        config['toImageButtonOptions'] = {
            'filename': download_name,
            'format': 'png',
            'height': 900,
            'width': 1500,
            'scale': 1,
        }
    return config
