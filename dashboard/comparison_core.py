"""Auditable, DB-independent comparison rules for two OTP carriers.

The comparison is matched on (month_key, directional route_key).  A carrier's
flight count is NOT used as a weight for the other carrier.  Each carrier's
rates are SUM(numerator)/SUM(denominator), never AVG(monthly percentages).
"""
from __future__ import annotations

import pandas as pd

MATCH_KEYS = ['month_key', 'route_key']
METRICS = ['flight_records', 'eligible_arrivals', 'on_time_arrivals',
           'cancelled_records', 'diverted_records']


def matched_route_months(source: pd.DataFrame, airline_a: int, airline_b: int,
                         min_each: int = 0) -> pd.DataFrame:
    """Return only route-month pairs where BOTH distinct airlines operated.

    Includes each side's numerator and denominator to preserve auditability.
    A row is one directional route in one month, *not* an individual flight.
    """
    if airline_a == airline_b:
        raise ValueError('Dua maskapai yang dibandingkan harus berbeda.')
    if min_each < 0:
        raise ValueError('Batas volume minimum tidak boleh negatif.')

    required = {'airline_key', 'origin_airport_code', 'dest_airport_code',
                *MATCH_KEYS, *METRICS}
    missing = sorted(required.difference(source.columns))
    if missing:
        raise ValueError(f'Kolom Data Mart belum lengkap: {missing}')

    raw = source[source.airline_key.isin([airline_a, airline_b])].copy()
    for name in METRICS:
        raw[name] = pd.to_numeric(raw[name], errors='raise')
    raw = raw.groupby(['airline_key', *MATCH_KEYS, 'origin_airport_code',
                       'dest_airport_code'], as_index=False, dropna=False)[METRICS].sum()

    one = raw[raw.airline_key == airline_a].drop(columns='airline_key').copy()
    two = raw[raw.airline_key == airline_b].drop(columns=[
        'airline_key', 'origin_airport_code', 'dest_airport_code']).copy()
    one = one.rename(columns={m: m + '_a' for m in METRICS})
    two = two.rename(columns={m: m + '_b' for m in METRICS})

    paired = one.merge(two, on=MATCH_KEYS, how='inner', validate='one_to_one')
    if paired.empty:
        paired['route'] = pd.Series(dtype='str')
        return paired

    # Check facts before comparison: no negative counts, no numerator > denominator.
    for side in ['a', 'b']:
        for metric in METRICS:
            if (paired[f'{metric}_{side}'] < 0).any():
                raise ValueError(f'Ada angka negatif pada {metric}_{side}')
        if (paired[f'on_time_arrivals_{side}'] > paired[f'eligible_arrivals_{side}']).any():
            raise ValueError(f'On-time > eligible untuk maskapai {side}')
        if (paired[f'cancelled_records_{side}'] > paired[f'flight_records_{side}']).any():
            raise ValueError(f'Cancelled > penerbangan untuk maskapai {side}')

    paired = paired[(paired.flight_records_a >= min_each) &
                    (paired.flight_records_b >= min_each)].copy()
    paired['route'] = (paired.origin_airport_code.astype(str) + ' → ' +
                       paired.dest_airport_code.astype(str))
    return paired.sort_values(['route', 'month_key']).reset_index(drop=True)


def summarize_matched(paired: pd.DataFrame) -> tuple[dict, dict]:
    """Aggregate matched records with separate denominators for both carriers."""
    result = []
    for side in ['a', 'b']:
        totals = {m: int(paired[f'{m}_{side}'].sum()) for m in METRICS}
        flights = totals['flight_records']
        eligible = totals['eligible_arrivals']
        totals.update({
            'on_time_pct': (100 * totals['on_time_arrivals'] / eligible) if eligible else None,
            'cancel_pct': (100 * totals['cancelled_records'] / flights) if flights else None,
            'divert_pct': (100 * totals['diverted_records'] / flights) if flights else None,
        })
        result.append(totals)
    return result[0], result[1]


def route_summary(paired: pd.DataFrame) -> pd.DataFrame:
    """One row per shared directional route with separately weighted KPIs."""
    if paired.empty:
        return pd.DataFrame(columns=['Rute', 'Penerbangan A', 'Penerbangan B',
                                     'Tepat waktu A (%)', 'Tepat waktu B (%)',
                                     'Pembatalan A (%)', 'Pembatalan B (%)'])
    totals = paired.groupby('route', as_index=False)[
        [f'{m}_{side}' for m in METRICS for side in ('a', 'b')]
    ].sum()

    def pct(a, b):
        return (100 * a / b.replace(0, float('nan'))).round(2)

    totals['Tepat waktu A (%)'] = pct(totals.on_time_arrivals_a, totals.eligible_arrivals_a)
    totals['Tepat waktu B (%)'] = pct(totals.on_time_arrivals_b, totals.eligible_arrivals_b)
    totals['Pembatalan A (%)'] = pct(totals.cancelled_records_a, totals.flight_records_a)
    totals['Pembatalan B (%)'] = pct(totals.cancelled_records_b, totals.flight_records_b)
    return totals.rename(columns={
        'route': 'Rute', 'flight_records_a': 'Penerbangan A',
        'flight_records_b': 'Penerbangan B',
    })[['Rute', 'Penerbangan A', 'Penerbangan B',
        'Tepat waktu A (%)', 'Tepat waktu B (%)',
        'Pembatalan A (%)', 'Pembatalan B (%)']].sort_values(
            ['Penerbangan A', 'Penerbangan B'], ascending=False).reset_index(drop=True)
