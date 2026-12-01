"""Pure capacity aggregation helpers; no UI or database dependency.

All metrics come from mart.v_traffic_capacity_breakdown. Do not average
row-level percentages: the proxy uses SUM(eligible_passengers) /
SUM(eligible_seats). Scheduled and performed are distinct T-100 measures.
"""
from __future__ import annotations

import pandas as pd

CLASS_NAMES = {
    'F': 'F · Penumpang/kargo terjadwal',
    'G': 'G · Kargo terjadwal',
    'L': 'L · Penumpang/kargo nonjadwal',
    'P': 'P · Kargo nonjadwal',
}
SCHEDULED_CLASSES = {'F', 'G'}
PASSENGER_CLASSES = {'F', 'L'}
SUM_COLUMNS = [
    'fact_rows', 'source_rows_represented',
    'departures_scheduled', 'departures_performed', 'seats', 'passengers',
    'freight', 'flagged_fact_rows', 'flagged_source_rows',
    'eligible_passengers', 'eligible_seats', 'eligible_passenger_fact_rows',
    'rows_passengers_exceed_seats',
]


def prepare_capacity(df: pd.DataFrame) -> pd.DataFrame:
    required = set(SUM_COLUMNS) | {
        'month_key', 'airline_key', 'airline_code', 'airline_name',
        'class_code', 'aircraft_type_code', 'aircraft_model', 'aircraft_mapping_status',
    }
    missing = required - set(df.columns)
    if missing:
        raise ValueError('Kolom Data Mart kapasitas tidak lengkap: ' + ', '.join(sorted(missing)))
    clean = df.copy()
    for col in SUM_COLUMNS:
        clean[col] = pd.to_numeric(clean[col], errors='raise').fillna(0)
    clean['class_code'] = clean['class_code'].astype(str).str.strip().str.upper()
    return clean


def filter_capacity(df: pd.DataFrame, months, airline_key=None, class_codes=None) -> pd.DataFrame:
    result = df[df['month_key'].isin([int(k) for k in months])].copy()
    if airline_key is not None:
        result = result[result['airline_key'] == airline_key]
    if class_codes is not None:
        result = result[result['class_code'].isin(list(class_codes))]
    return result


def totals(df: pd.DataFrame) -> dict:
    d = {c: float(df[c].sum()) for c in SUM_COLUMNS}
    d['seat_proxy_pct'] = 100.0 * d['eligible_passengers'] / d['eligible_seats'] if d['eligible_seats'] > 0 else None
    return d


def class_rollup(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=['class_code', 'class_label'] + SUM_COLUMNS)
    out = df.groupby('class_code', as_index=False, dropna=False)[SUM_COLUMNS].sum()
    out['class_label'] = out['class_code'].map(lambda c: CLASS_NAMES.get(c, f'{c} · Kelas lain'))
    return out.sort_values('class_code').reset_index(drop=True)


def aircraft_label(code, model, status) -> str:
    try:
        code_label = str(int(code))
    except (TypeError, ValueError, OverflowError):
        code_label = str(code)
    if str(status).upper() == 'VERIFIED' and pd.notna(model) and str(model).strip():
        return f'{code_label} · {str(model).strip()}'
    return f'Tipe {code_label} (model belum terverifikasi)'


def aircraft_rollup(df: pd.DataFrame) -> pd.DataFrame:
    keys = ['aircraft_type_code', 'aircraft_model', 'aircraft_mapping_status']
    if df.empty:
        return pd.DataFrame(columns=keys + ['aircraft_label'] + SUM_COLUMNS)
    out = df.groupby(keys, as_index=False, dropna=False)[SUM_COLUMNS].sum()
    out['aircraft_label'] = [
        aircraft_label(code, model, status)
        for code, model, status in zip(out.aircraft_type_code, out.aircraft_model, out.aircraft_mapping_status)
    ]
    return out.sort_values('departures_performed', ascending=False).reset_index(drop=True)


def scheduled_rollup(classes: pd.DataFrame) -> pd.DataFrame:
    """Scheduled/Performed paired chart ONLY for F/G, not nonscheduled L/P."""
    return classes[classes['class_code'].isin(SCHEDULED_CLASSES)].copy()
