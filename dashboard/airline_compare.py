"""Streamlit UI for like-for-like airline comparison using OTP Data Mart (v2.3)."""
from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comparison_core import matched_route_months, route_summary, summarize_matched
from data import month_full, period_label, plot_config, read_dim_airport, selected_months, style_plot
from ui import (
    NAVY,
    ORANGE,
    dataframe_with_controls,
    download_csv,
    filter_bar_header,
    fmt_int,
    format_airline_option,
    insight_panel,
    note,
    render_compare_kpi_panels,
    section,
    val,
)

COLOR_A = '#0D9488'
COLOR_B = '#2563EB'


def _metric_pct(value):
    return f'{value:.2f}%' if value is not None else 'Tidak tersedia'


def _metric_diff(left, right):
    return left - right if left is not None and right is not None else None


def _bar_comparison(title, metric_a, metric_b, name_a, name_b, height=275,
                    *, percent=False, y_range=None, chart_key='comparison'):
    if metric_a is None or metric_b is None:
        st.info(f'{title}: jumlah data yang dapat dinilai belum mencukupi.')
        return
    fig = go.Figure()
    for name, val_num, color in [(name_a, metric_a, COLOR_A), (name_b, metric_b, COLOR_B)]:
        code = name.split(' — ')[0]
        fig.add_bar(
            x=[code],
            y=[val_num],
            name=name,
            marker_color=color,
            customdata=[name],
            text=[f'{val_num:.2f}%' if percent else fmt_int(val_num)],
            textposition='outside',
            textfont=dict(color='#0B2545', size=12),
            cliponaxis=False,
            hovertemplate=(
                '<b>%{customdata}</b><br><b>%{y:.2f}%</b><extra></extra>'
                if percent else '<b>%{customdata}</b><br><b>%{y:,.0f} penerbangan</b><extra></extra>'
            ),
        )
    fig.update_layout(
        showlegend=False,
        hovermode='closest',
        title=dict(text=title, font=dict(size=14, color='#0B2545')),
        uniformtext_minsize=10,
        uniformtext_mode='show',
        bargap=0.46,
    )
    fig.update_xaxes(title='')
    fig.update_yaxes(
        title='Persentase (%)' if percent else 'Jumlah penerbangan',
        range=y_range if y_range is not None else [0, max(metric_a, metric_b) * 1.24],
    )
    fig = style_plot(fig, height)
    fig.update_layout(margin=dict(t=56, b=36, l=44, r=18))
    st.plotly_chart(fig, use_container_width=True, config=plot_config(f'reinusa_{chart_key}'))


def _friendly_route_label(route: str, lookup: dict[str, str]) -> str:
    start, end = route.split(' → ', 1)
    left = f'{start} ({lookup[start]})' if start in lookup else start
    right = f'{end} ({lookup[end]})' if end in lookup else end
    return f'{left} → {right}'


def show_airline_comparison(d: pd.DataFrame, airline_dim: pd.DataFrame):
    """Compare only matching directional route-month pairs from selected period."""
    names = airline_dim.drop_duplicates('airline_key').set_index('airline_key')
    totals = d.groupby('airline_key').flight_records.sum().sort_values(ascending=False)
    available_keys = [
        int(k) for k in totals.index
        if k in names.index and pd.notna(names.loc[k, 'airline_code']) and str(names.loc[k, 'airline_code']).strip()
    ]
    if len(available_keys) < 2:
        st.info('Belum ada dua maskapai dengan data pada periode yang dipilih.')
        return

    def airline_name(key):
        info = names.loc[key]
        return format_airline_option(info.airline_code, info.airline_name)

    defaults = {str(names.loc[k, 'airline_code']).upper(): k for k in available_keys}
    default_a = defaults.get('AA', available_keys[0])
    default_b = defaults.get('DL', next(k for k in available_keys if k != default_a))

    with st.container(border=True):
        filter_bar_header('Filter Perbandingan Maskapai (Rute & Bulan Setara)', period_label(selected_months()))
        c1, c2 = st.columns(2, gap='medium')
        with c1:
            airline_a = st.selectbox(
                'Maskapai A',
                available_keys,
                index=available_keys.index(default_a),
                format_func=airline_name,
                key='compare_airline_a',
            )
        with c2:
            b_options = [k for k in available_keys if k != airline_a]
            airline_b = st.selectbox(
                'Maskapai B',
                b_options,
                index=b_options.index(default_b) if default_b in b_options else 0,
                format_func=airline_name,
                key='compare_airline_b',
            )

        c3, c4 = st.columns([1.45, 1], gap='medium')
        with c3:
            compare_scope = st.segmented_control(
                'Cakupan perbandingan',
                options=['Satu rute yang sama', 'Semua rute bersama'],
                default='Satu rute yang sama',
                selection_mode='single',
                key='compare_scope_seg',
                help='Rute bersifat berarah: A → B berbeda dari B → A.',
            )
            if not compare_scope:
                compare_scope = 'Satu rute yang sama'
        with c4:
            threshold = st.select_slider(
                'Minimal penerbangan per maskapai / rute-bulan',
                options=[0, 10, 30, 50, 100],
                value=30,
                key='compare_min_flights',
                help='Ambang minimum untuk masing-masing maskapai pada setiap pasangan rute–bulan yang sama.',
            )

        matched = matched_route_months(d, airline_a, airline_b, min_each=threshold)
        chosen_route = None
        if not matched.empty and compare_scope == 'Satu rute yang sama':
            route_popularity = matched.groupby('route')[['flight_records_a', 'flight_records_b']].sum()
            route_order = route_popularity.sum(axis=1).sort_values(ascending=False).index.tolist()
            lookup = {}
            for _, r in read_dim_airport().iterrows():
                code = r.airport_code
                place = r.city_name if pd.notna(r.city_name) and str(r.city_name).strip() else r.airport_name
                if pd.notna(code) and pd.notna(place) and code not in lookup:
                    lookup[str(code)] = str(place).strip()
            chosen_route = st.selectbox(
                'Rute yang dibandingkan',
                route_order,
                format_func=lambda x: _friendly_route_label(x, lookup),
                key='compare_route',
            )

    if matched.empty:
        st.warning('Tidak ditemukan pasangan rute dan bulan yang sama untuk kedua maskapai dengan batas volume ini. Coba turunkan ambang volume atau pilih maskapai lain.')
        return

    paired = matched[matched.route == chosen_route].copy() if compare_scope == 'Satu rute yang sama' else matched.copy()
    one, two = summarize_matched(paired)
    display_a, display_b = airline_name(airline_a), airline_name(airline_b)

    section(
        'Perbandingan operasional',
        'Bagaimana kinerja kedua maskapai?',
        f'Cakupan setara: {paired.route.nunique()} rute berarah · {len(paired)} pasangan rute–bulan · {paired.month_key.nunique()} bulan bersama.',
    )

    def _build_side_cards(rec, accent):
        return [
            {
                'label': 'Tepat waktu',
                'value': _metric_pct(rec['on_time_pct']),
                'explanation': 'Kedatangan terlambat ≤ 14 menit ÷ seluruh kedatangan eligible pada pasangan rute–bulan ini.',
                'accent': accent,
            },
            {
                'label': 'Pembatalan',
                'value': _metric_pct(rec['cancel_pct']),
                'explanation': 'Penerbangan dibatalkan ÷ seluruh penerbangan pada pasangan rute–bulan yang dibandingkan.',
                'accent': ORANGE,
            },
            {
                'label': 'Penerbangan',
                'value': fmt_int(rec['flight_records']),
                'explanation': 'Total catatan penerbangan OTP setelah pencocokan pasangan rute dan bulan yang sama.',
                'accent': NAVY,
            },
        ]

    render_compare_kpi_panels(
        display_a, COLOR_A, _build_side_cards(one, COLOR_A),
        display_b, COLOR_B, _build_side_cards(two, COLOR_B),
    )

    diff = _metric_diff(one['on_time_pct'], two['on_time_pct'])
    if diff is not None:
        higher = display_a if diff > 0 else display_b
        if abs(diff) < 0.005:
            body_html = 'Kedua maskapai memiliki tingkat ketepatan kedatangan yang hampir sama pada cakupan ini.'
        else:
            body_html = (
                f'<strong>{html.escape(higher)}</strong> mencatat ketepatan kedatangan lebih tinggi '
                f'{val(f"{abs(diff):.2f} poin persentase")} pada {val(f"{len(paired)} pasangan rute–bulan")} yang sama.'
            )
        insight_panel(
            'Ringkasan Perbandingan',
            [('Selisih ketepatan kedatangan', body_html)],
            footer='Selisih bersifat deskriptif pada pasangan rute–bulan yang sama, bukan bukti sebab-akibat atau peringkat keseluruhan maskapai.',
        )
    else:
        st.warning('Persentase ketepatan kedatangan tidak dapat dihitung karena tidak ada kedatangan eligible untuk salah satu maskapai.')

    if min(one['eligible_arrivals'], two['eligible_arrivals']) < 30:
        st.warning('Perhatian: jumlah kedatangan yang dapat dinilai pada salah satu maskapai kurang dari 30. Persentase dapat tidak stabil.')

    c_1, c_2, c_3 = st.columns(3, gap='medium')
    with c_1:
        _bar_comparison('Ketepatan kedatangan', one['on_time_pct'], two['on_time_pct'],
                        display_a, display_b, height=290, percent=True, y_range=[0, 114],
                        chart_key='compare_ontime')
    with c_2:
        _bar_comparison('Tingkat pembatalan', one['cancel_pct'], two['cancel_pct'],
                        display_a, display_b, height=290, percent=True,
                        y_range=[0, max(one['cancel_pct'] or 0, two['cancel_pct'] or 0, 0.5) * 1.34],
                        chart_key='compare_cancel')
    with c_3:
        _bar_comparison('Jumlah penerbangan', one['flight_records'], two['flight_records'],
                        display_a, display_b, height=290, chart_key='compare_volume')

    note('Setiap maskapai dihitung dari total pembilang ÷ total penyebutnya sendiri (bukan rata-rata persentase bulanan). Sumber murni OTP; tidak dicampur dengan T-100.')

    section('Transparansi data', 'Rincian rute dan bulan yang dibandingkan')
    detail = paired[['month_key', 'route', 'flight_records_a', 'flight_records_b',
                     'eligible_arrivals_a', 'eligible_arrivals_b',
                     'on_time_arrivals_a', 'on_time_arrivals_b',
                     'cancelled_records_a', 'cancelled_records_b']].copy()
    detail.columns = ['Bulan', 'Rute', 'Penerbangan A', 'Penerbangan B',
                      'Eligible A', 'Eligible B', 'Tepat waktu A', 'Tepat waktu B',
                      'Dibatalkan A', 'Dibatalkan B']
    detail['Bulan'] = detail['Bulan'].map(month_full)
    visible = dataframe_with_controls(detail, key_prefix='compare_detail')
    download_csv(detail, 'reinusa_perbandingan_maskapai_rute_bulan.csv', key='dl_compare', visible_columns=visible)

    if compare_scope == 'Semua rute bersama':
        with st.expander('Lihat ringkasan agregat per rute'):
            by_route = route_summary(paired)
            visible_routes = dataframe_with_controls(by_route, key_prefix='compare_route_table')
            download_csv(by_route, 'reinusa_perbandingan_per_rute.csv',
                         key='dl_compare_routes', visible_columns=visible_routes)
