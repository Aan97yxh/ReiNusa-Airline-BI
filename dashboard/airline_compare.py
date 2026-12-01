"""Streamlit UI for like-for-like airline comparison using OTP Data Mart."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comparison_core import matched_route_months, summarize_matched, route_summary
from data import month_full, month_short, plot_config, read_dim_airport, style_plot
from ui import dataframe_with_controls, download_csv, fmt_int, format_airline_option, note, section

COLOR_A = '#39DDD1'
COLOR_B = '#83A9FF'


def _metric_pct(value):
    return f'{value:.2f}%' if value is not None else 'Tidak tersedia'


def _metric_diff(left, right):
    return left - right if left is not None and right is not None else None


def _bar_comparison(title, metric_a, metric_b, name_a, name_b, height=270,
                    *, percent=False, y_range=None, chart_key='comparison'):
    if metric_a is None or metric_b is None:
        st.info(f'{title}: jumlah data yang dapat dinilai belum mencukupi.')
        return
    fig = go.Figure()
    for name, val, color in [(name_a, metric_a, COLOR_A), (name_b, metric_b, COLOR_B)]:
        code = name.split(' — ')[0]  # narrow charts: short code; full name in hover and cards
        fig.add_bar(x=[code], y=[val], name=name, marker_color=color, customdata=[name],
                    text=[f'{val:.2f}%' if percent else fmt_int(val)],
                    textposition='outside', cliponaxis=False,
                    hovertemplate=('<b>%{customdata}</b><br>%{y:.2f}%<extra></extra>'
                                   if percent else '<b>%{customdata}</b><br>%{y:,.0f} penerbangan<extra></extra>'))
    fig.update_layout(showlegend=False, hovermode='closest', title=dict(text=title, font=dict(size=15)),
                      uniformtext_minsize=10, uniformtext_mode='show', bargap=.52)
    fig.update_xaxes(title='')
    fig.update_yaxes(title='Persentase (%)' if percent else 'Jumlah penerbangan',
                     range=y_range if y_range is not None else [0, max(metric_a, metric_b) * 1.18])
    fig = style_plot(fig, height)
    fig.update_layout(margin=dict(t=56, b=40, l=42, r=24))
    st.plotly_chart(fig, use_container_width=True, config=plot_config(f'reinusa_{chart_key}'))


def _friendly_route_label(route: str, lookup: dict[str, str]) -> str:
    start, end = route.split(' → ', 1)
    left = f'{start} ({lookup[start]})' if start in lookup else start
    right = f'{end} ({lookup[end]})' if end in lookup else end
    return f'{left} → {right}'


def show_airline_comparison(d: pd.DataFrame, airline_dim: pd.DataFrame):
    """Compare only matching directional route-month pairs from selected period."""
    st.markdown('Bandingkan ketepatan kedatangan dan pembatalan dua maskapai pada **rute dan bulan yang sama**. Perbedaan jumlah penerbangan tetap diperlihatkan agar hasil tidak disalahartikan.')

    names = airline_dim.drop_duplicates('airline_key').set_index('airline_key')
    totals = d.groupby('airline_key').flight_records.sum().sort_values(ascending=False)
    available_keys = [int(k) for k in totals.index if k in names.index and
                      pd.notna(names.loc[k, 'airline_code']) and
                      str(names.loc[k, 'airline_code']).strip()]
    if len(available_keys) < 2:
        st.info('Belum ada dua maskapai dengan data pada periode yang dipilih.')
        return

    def airline_name(key):
        info = names.loc[key]
        return format_airline_option(info.airline_code, info.airline_name)

    defaults = {str(names.loc[k, 'airline_code']).upper(): k for k in available_keys}
    default_a = defaults.get('AA', available_keys[0])
    default_b = defaults.get('DL', next(k for k in available_keys if k != default_a))
    c1, c2 = st.columns(2)
    with c1:
        airline_a = st.selectbox('Maskapai A', available_keys,
                                 index=available_keys.index(default_a),
                                 format_func=airline_name, key='compare_airline_a')
    with c2:
        b_options = [k for k in available_keys if k != airline_a]
        airline_b = st.selectbox('Maskapai B', b_options,
                                 index=b_options.index(default_b) if default_b in b_options else 0,
                                 format_func=airline_name, key='compare_airline_b')

    c3, c4 = st.columns([1.5, 1])
    with c3:
        compare_scope = st.radio('Cakupan perbandingan', ['Satu rute yang sama', 'Semua rute bersama'],
                                 horizontal=True, key='compare_scope',
                                 help='Rute adalah perjalanan berarah: A → B berbeda dari B → A.')
    with c4:
        threshold = st.select_slider('Minimal penerbangan setiap maskapai / rute-bulan',
                                      options=[0, 10, 30, 50, 100], value=30,
                                      key='compare_min_flights',
                                      help='Ambang berlaku untuk masing-masing maskapai pada setiap pasangan rute–bulan yang sama.')

    # No joins of individual OTP/T100 flights; aggregates come exclusively from
    # mart.v_airline_route_monthly_otp (one flight counted once).
    matched = matched_route_months(d, airline_a, airline_b, min_each=threshold)
    if matched.empty:
        st.warning('Tidak ditemukan pasangan rute dan bulan yang sama untuk kedua maskapai dengan batas volume ini. Coba turunkan batas atau pilih maskapai lain.')
        return

    if compare_scope == 'Satu rute yang sama':
        route_popularity = matched.groupby('route')[['flight_records_a', 'flight_records_b']].sum()
        route_order = route_popularity.sum(axis=1).sort_values(ascending=False).index.tolist()
        lookup = {}
        for _, r in read_dim_airport().iterrows():
            code = r.airport_code
            place = r.city_name if pd.notna(r.city_name) and str(r.city_name).strip() else r.airport_name
            if pd.notna(code) and pd.notna(place) and code not in lookup:
                lookup[str(code)] = str(place).strip()
        chosen_route = st.selectbox('Rute yang dibandingkan', route_order,
                                    format_func=lambda x: _friendly_route_label(x, lookup),
                                    key='compare_route')
        paired = matched[matched.route == chosen_route].copy()
    else:
        paired = matched.copy()
        st.caption('Mode ini hanya memakai pasangan rute–bulan yang sama, tetapi komposisi volume tiap maskapai pada setiap rute dapat berbeda. Gunakan mode satu rute untuk perbandingan yang lebih spesifik.')

    one, two = summarize_matched(paired)
    display_a, display_b = airline_name(airline_a), airline_name(airline_b)
    st.caption(f'Data yang dibandingkan: **{paired.route.nunique()} rute berarah**, **{len(paired)} pasangan rute–bulan**, pada **{paired.month_key.nunique()} bulan yang sama-sama dilayani**.')

    # Baseline operational KPIs; on-time and cancellation use DIFFERENT denominators.
    section('Perbandingan operasional', 'Bagaimana kinerja kedua maskapai?')
    upper = st.columns(2)
    for col, title, record, accent in [(upper[0], display_a, one, COLOR_A),
                                        (upper[1], display_b, two, COLOR_B)]:
        with col:
            st.markdown(f'**{title}**')
            m1, m2, m3 = st.columns(3)
            m1.metric('Tepat waktu', _metric_pct(record['on_time_pct']),
                      help='Kedatangan ≤14 menit terlambat ÷ kedatangan yang memenuhi kriteria.')
            m2.metric('Pembatalan', _metric_pct(record['cancel_pct']),
                      help='Penerbangan dibatalkan ÷ seluruh penerbangan pada pasangan rute–bulan yang dibandingkan.')
            m3.metric('Penerbangan', fmt_int(record['flight_records']),
                      help='Total baris penerbangan dari sumber OTP, setelah pencocokan rute–bulan.')

    diff = _metric_diff(one['on_time_pct'], two['on_time_pct'])
    if diff is not None:
        higher = display_a if diff > 0 else display_b
        if abs(diff) < 0.005:
            comment = 'Kedua maskapai memiliki tingkat ketepatan kedatangan yang hampir sama pada cakupan ini.'
        else:
            comment = (f'{higher} memiliki ketepatan kedatangan lebih tinggi '
                       f'**{abs(diff):.2f} poin persentase** pada cakupan yang dibandingkan.')
        st.info(comment + ' Selisih ini bersifat deskriptif, bukan bukti sebab-akibat atau peringkat keseluruhan maskapai.')
    else:
        st.warning('Persentase ketepatan kedatangan tidak dapat dihitung karena tidak ada kedatangan yang memenuhi kriteria untuk sedikitnya satu maskapai.')
    if min(one['eligible_arrivals'], two['eligible_arrivals']) < 30:
        st.warning('Perhatian: jumlah kedatangan yang dapat dinilai pada salah satu maskapai kurang dari 30. Persentase dapat tidak stabil.')

    c_left, c_right = st.columns(2, gap='medium')
    with c_left:
        _bar_comparison('Ketepatan kedatangan', one['on_time_pct'], two['on_time_pct'],
                        display_a, display_b, percent=True, y_range=[0, 108], chart_key='compare_ontime')
    with c_right:
        _bar_comparison('Tingkat pembatalan', one['cancel_pct'], two['cancel_pct'],
                        display_a, display_b, percent=True,
                        y_range=[0, max(one['cancel_pct'] or 0, two['cancel_pct'] or 0, 0.5)*1.28],
                        chart_key='compare_cancel')

    _bar_comparison('Jumlah penerbangan pada cakupan perbandingan',
                    one['flight_records'], two['flight_records'], display_a, display_b,
                    height=275, chart_key='compare_volume')
    note('Ketepatan kedatangan = Σ tepat waktu / Σ kedatangan eligible. Pembatalan = Σ dibatalkan / Σ seluruh penerbangan. Setiap maskapai dihitung dari total pembilang dan penyebutnya sendiri; persentase bulanan tidak dirata-ratakan. Tidak ada penggabungan langsung dengan T-100.')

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
        with st.expander('Lihat ringkasan per rute'):
            by_route = route_summary(paired)
            visible_routes = dataframe_with_controls(by_route, key_prefix='compare_route_table')
            download_csv(by_route, 'reinusa_perbandingan_per_rute.csv',
                         key='dl_compare_routes', visible_columns=visible_routes)

    st.caption('Sumber: mart.v_airline_route_monthly_otp. Pencocokan dilakukan pada maskapai berbeda dengan kombinasi bulan dan rute berarah yang identik. Jadwal keberangkatan, tipe pesawat, cuaca, serta profil penumpang belum disetarakan.')
