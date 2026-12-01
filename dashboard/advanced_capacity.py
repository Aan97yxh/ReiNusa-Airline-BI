"""V9 advanced capacity exploration for T-100. Uses the read-only capacity Data Mart."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from capacity_core import (
    CLASS_NAMES, aircraft_label, aircraft_rollup, class_rollup,
    filter_capacity, prepare_capacity, scheduled_rollup, totals,
)
from data import plot_config, read_mart, selected_months, style_plot
from ui import dataframe_with_controls, download_csv, fmt_int, month_label, note, section

CLASS_COLORS = {'F': '#39D5CB', 'G': '#83A9FF', 'L': '#FFAC83', 'P': '#A18CFF'}
METRICS = {
    'Keberangkatan terlaksana': ('departures_performed', 'keberangkatan'),
    'Penumpang': ('passengers', 'penumpang'),
    'Kapasitas kursi': ('seats', 'kursi'),
    'Kargo (satuan sumber)': ('freight', 'satuan BTS'),
}


def _name_for_airline(row):
    return f"{row.airline_code} — {row.airline_name}" if pd.notna(row.airline_name) else str(row.airline_code)


def _fmt_num(value):
    return f'{int(round(float(value))):,}'


def _bar_chart_class(data, measure, unit):
    fig = go.Figure()
    labels = data['class_code'].astype(str).tolist()
    fig.add_trace(go.Bar(
        x=labels, y=data[measure].astype(float),
        marker_color=[CLASS_COLORS.get(c, '#5F9FB8') for c in labels],
        customdata=[[CLASS_NAMES.get(c, c), _fmt_num(v)] for c, v in zip(labels, data[measure])],
        hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]} ' + unit + '<extra></extra>',
        showlegend=False,
    ))
    fig.update_layout(margin=dict(l=40, r=15, t=24, b=45), showlegend=False)
    fig.update_xaxes(title='Kelas layanan (kode BTS)', categoryorder='array', categoryarray=['F','G','L','P'])
    fig.update_yaxes(title=unit.capitalize())
    fig = style_plot(fig, 340)
    fig.update_layout(margin=dict(l=48, r=18, t=27, b=57), showlegend=False)
    return fig


def _chart_schedule(data):
    fig = go.Figure()
    for name, col, color in [
        ('Dijadwalkan', 'departures_scheduled', '#83A9FF'),
        ('Terlaksana', 'departures_performed', '#39D5CB'),
    ]:
        fig.add_bar(
            x=data['class_code'], y=data[col].astype(float),
            name=name, marker_color=color,
            customdata=[_fmt_num(v) for v in data[col]],
            hovertemplate='<b>' + name + '</b><br>Kelas %{x}<br>%{customdata} keberangkatan<extra></extra>',
        )
    fig.update_layout(barmode='group', margin=dict(l=40, r=15, t=55, b=45), hovermode='closest')
    fig.update_yaxes(title='Jumlah keberangkatan')
    fig.update_xaxes(title='Layanan terjadwal (F dan G)', categoryorder='array', categoryarray=['F','G'])
    fig = style_plot(fig, 340)
    fig.update_layout(margin=dict(l=48, r=18, t=65, b=54))
    return fig


def _chart_aircraft(top, metric, unit):
    plot = top.sort_values(metric, ascending=True)
    fig = go.Figure(go.Bar(
        x=plot[metric].astype(float),
        y=plot['short_label'],
        orientation='h',
        marker_color='#39D5CB',
        customdata=[[str(lbl), _fmt_num(v)] for lbl, v in zip(plot['aircraft_label'], plot[metric])],
        hovertemplate='<b>%{customdata[0]}</b><br>%{customdata[1]} ' + unit + '<extra></extra>',
    ))
    fig.update_layout(showlegend=False, margin=dict(l=100, r=18, t=16, b=45))
    fig.update_xaxes(title=unit.capitalize())
    fig = style_plot(fig, max(350, len(plot) * 29 + 110))
    fig.update_layout(margin=dict(l=100, r=18, t=20, b=52), showlegend=False)
    return fig


def render_advanced_capacity():
    section('Analitik lanjutan T-100', 'Eksplorasi kelas layanan dan tipe pesawat')
    st.caption('Analisis aktivitas menurut maskapai, kelas layanan, dan kode tipe pesawat. Seluruh angka berasal dari sumber T-100; tidak digabungkan langsung dengan catatan penerbangan OTP.')

    try:
        raw = prepare_capacity(read_mart('v_traffic_capacity_breakdown'))
    except Exception as exc:
        st.warning('Analitik kapasitas v9 belum tersedia. Jalankan SQL `21_create_capacity_mart.sql` di database `reinusa_bi`, lalu klik **Segarkan data** pada sidebar. Halaman kapasitas v8 tetap bisa digunakan.')
        with st.expander('Detail teknis untuk pemeriksaan'):
            st.code(f'{type(exc).__name__}: {exc}')
        return

    base = filter_capacity(raw, selected_months())
    if base.empty:
        st.info('Belum ada data kapasitas untuk periode yang dipilih.')
        return

    airline_dim = (base[['airline_key', 'airline_code', 'airline_name']]
                   .drop_duplicates('airline_key').sort_values(['airline_code','airline_name']))
    airline_labels = {row.airline_key: _name_for_airline(row) for row in airline_dim.itertuples(index=False)}
    carrier_options = [None] + list(airline_labels.keys())
    code_options = sorted(base.class_code.dropna().unique().tolist())

    controls = st.columns([1.3, 2], gap='medium')
    with controls[0]:
        chosen_carrier = st.selectbox(
            'Filter maskapai (kapasitas)', carrier_options,
            format_func=lambda x: 'Semua maskapai' if x is None else airline_labels.get(x, str(x)),
            key='capacity_v9_airline',
            help='Filter ini hanya berlaku untuk analisis kapasitas lanjutan. Sumber T-100 mencakup layanan terjadwal dan nonjadwal.',
        )
    with controls[1]:
        chosen_classes = st.multiselect(
            'Kelas layanan', code_options, default=code_options,
            format_func=lambda x: CLASS_NAMES.get(x, str(x)),
            key='capacity_v9_classes',
            help='F = penumpang/kargo terjadwal; G = kargo terjadwal; L = penumpang/kargo nonjadwal; P = kargo nonjadwal.',
        )
    selected = filter_capacity(base, selected_months(), chosen_carrier, chosen_classes)
    if selected.empty:
        st.info('Tidak ada data untuk kombinasi filter saat ini. Pilih kembali maskapai atau kelas layanan.')
        return

    t = totals(selected)
    class_data = class_rollup(selected)
    n_scheduled = selected[selected.class_code.isin(['F','G'])]
    n_nonscheduled = selected[selected.class_code.isin(['L','P'])]
    sched = totals(n_scheduled)
    nonsched = totals(n_nonscheduled)

    k = st.columns(4)
    k[0].metric('Terjadwal (kelas F/G)', fmt_int(sched['departures_scheduled']),
                help='DEPARTURES_SCHEDULED dari T-100 hanya pada kelas layanan terjadwal F dan G. Bukan jumlah penerbangan OTP.')
    k[1].metric('Terlaksana (kelas F/G)', fmt_int(sched['departures_performed']),
                help='DEPARTURES_PERFORMED dari kelas F dan G. Selisih terhadap terjadwal tidak otomatis berarti pembatalan.')
    k[2].metric('Terlaksana nonjadwal (L/P)', fmt_int(nonsched['departures_performed']),
                help='Aktivitas penerbangan nonjadwal kelas L dan P. Tidak diperlakukan sebagai kegagalan memenuhi jadwal.')
    k[3].metric('Catatan bertanda anomali', fmt_int(t['flagged_fact_rows']),
                help='Jumlah kombinasi grain T-100 yang diberi penanda anomali durasi. Data sumber dan volume penerbangan tidak dihapus.')

    note('Penting: angka terjadwal dan terlaksana T-100 bukan ukuran pembatalan penerbangan. Keberangkatan terlaksana dapat mencakup aktivitas tambahan, sedangkan kelas L/P merupakan layanan nonjadwal. Rasio penumpang/kursi hanya dihitung untuk F/L dengan SEATS > 0.')

    tab_class, tab_aircraft = st.tabs(['🧩 Menurut Kelas Layanan', '✈️ Menurut Tipe Pesawat'])
    with tab_class:
        st.subheader('Aktivitas berdasarkan kelas layanan')
        metric_label = st.selectbox('Indikator untuk membandingkan kelas', list(METRICS), key='capacity_v9_class_metric')
        measure, unit = METRICS[metric_label]
        st.plotly_chart(_bar_chart_class(class_data, measure, unit), use_container_width=True, config=plot_config('reinusa_v9_class_comparison'))
        st.caption('F/G = layanan terjadwal; L/P = nonjadwal. Kargo tidak boleh dianggap mempunyai keterisian kursi; kursi nol pada layanan all-cargo dapat merupakan nilai wajar.')

        st.subheader('Jadwal dan realisasi pada layanan terjadwal')
        only_scheduled = scheduled_rollup(class_data)
        if only_scheduled.empty:
            st.info('Filter kelas tidak mencakup layanan terjadwal F/G. Pilih F atau G untuk melihat grafik ini.')
        else:
            st.plotly_chart(_chart_schedule(only_scheduled), use_container_width=True, config=plot_config('reinusa_v9_schedule_vs_performed'))
            st.caption('Perbandingan hanya pada kelas F/G. Selisih kedua batang bukan tingkat pembatalan; DEPARTURES_PERFORMED dapat meliputi keberangkatan tambahan di luar jadwal.')

        detail = class_data[['class_label','source_rows_represented','departures_scheduled',
                             'departures_performed','seats','passengers','freight','flagged_fact_rows']].copy()
        detail.columns=['Kelas layanan','Baris sumber','Terjadwal','Terlaksana',
                        'Kursi','Penumpang','Kargo (BTS)','Anomali waktu']
        display = dataframe_with_controls(detail, key_prefix='v9_class_summary')
        download_csv(detail, 'reinusa_v9_kelas_layanan.csv', key='v9_class_csv', visible_columns=display)

    with tab_aircraft:
        st.subheader('Tipe pesawat yang paling banyak digunakan')
        st.caption('Kode tipe pesawat mengikuti T-100. Jika nama model belum terverifikasi di Data Warehouse, dashboard tetap memakai kode asli dan tidak menebak merek/model.')
        a = aircraft_rollup(selected)
        if a.empty:
            st.info('Tidak ada tipe pesawat pada filter saat ini.')
        else:
            cols = st.columns([1.25, 1])
            with cols[0]:
                metric_label_a = st.selectbox('Indikator menurut tipe pesawat', list(METRICS), key='capacity_v9_aircraft_metric')
            with cols[1]:
                top_n = st.slider('Jumlah tipe dalam peringkat', 5, 30, 12, key='capacity_v9_aircraft_n')
            measure_a, unit_a = METRICS[metric_label_a]
            a = a.sort_values([measure_a, 'departures_performed'], ascending=False)
            a['short_label'] = a.aircraft_type_code.map(lambda x: f'Kode {int(x)}' if pd.notna(x) else 'Kode tidak tersedia')
            top = a.head(top_n).copy()
            st.plotly_chart(_chart_aircraft(top, measure_a, unit_a), use_container_width=True, config=plot_config('reinusa_v9_aircraft_ranking'))

            codes = a.aircraft_type_code.dropna().tolist()
            if codes:
                descriptions = {row.aircraft_type_code: row.aircraft_label for row in a.itertuples(index=False)}
                selected_code = st.selectbox('Lihat rincian satu tipe pesawat', codes,
                                             format_func=lambda x: descriptions.get(x, f'Kode {x}'),
                                             key='capacity_v9_aircraft_detail')
                one = selected[selected.aircraft_type_code == selected_code]
                selected_t = totals(one)
                kp = st.columns(3)
                kp[0].metric('Keberangkatan terlaksana', _fmt_num(selected_t['departures_performed']))
                kp[1].metric('Penumpang', _fmt_num(selected_t['passengers']))
                kp[2].metric('Kargo (satuan BTS)', _fmt_num(selected_t['freight']))
                sc = class_rollup(one)
                mini = sc[['class_label','departures_performed','seats','passengers','freight']].copy()
                mini.columns=['Kelas layanan','Terlaksana','Kursi','Penumpang','Kargo (BTS)']
                st.dataframe(mini, hide_index=True, use_container_width=True)
                if int(selected_t['flagged_fact_rows']):
                    st.warning(f"Tipe ini memiliki {int(selected_t['flagged_fact_rows'])} kombinasi yang ditandai anomali durasi; penandanya tidak membuang volume atau kargo.")

    with st.expander('🔍 Rincian audit kapasitas (bulan × maskapai × kelas × tipe pesawat)', expanded=False):
        st.caption('Satu baris adalah agregasi T-100, bukan satu penerbangan. Seluruh baris mengikuti filter periode, maskapai, dan kelas layanan saat ini.')
        detail = selected[[
            'month_key','airline_code','class_code','aircraft_type_code',
            'aircraft_mapping_status','departures_scheduled','departures_performed',
            'seats','passengers','freight','fact_rows','source_rows_represented',
            'flagged_fact_rows','eligible_passengers','eligible_seats',
        ]].copy()
        detail.columns = [
            'Bulan','Maskapai','Kelas','Kode tipe','Status pemetaan tipe','Terjadwal',
            'Terlaksana','Kursi','Penumpang','Kargo (BTS)','Baris fakta',
            'Baris sumber terwakili','Anomali waktu','Penumpang eligible','Kursi eligible',
        ]
        detail['Bulan'] = detail['Bulan'].map(month_label)
        visible = dataframe_with_controls(
            detail, key_prefix='capacity_v9_audit',
            default_columns=['Bulan','Maskapai','Kelas','Kode tipe','Terjadwal','Terlaksana',
                             'Kursi','Penumpang','Kargo (BTS)','Anomali waktu'],
            height=380,
        )
        download_csv(detail, 'reinusa_v9_rincian_kapasitas.csv', key='v9_audit_export', visible_columns=visible)

    if t['eligible_seats'] > 0:
        st.caption(f"Rasio penumpang/kursi pada filter lanjutan: {t['seat_proxy_pct']:.2f}% — dihitung dari total {fmt_int(t['eligible_passengers'])} penumpang dan {fmt_int(t['eligible_seats'])} kursi eligible (F/L, SEATS > 0), bukan rata-rata rasio per kelas.")
    else:
        st.caption('Rasio penumpang/kursi tidak ditampilkan: tidak ada kursi F/L yang memenuhi kriteria pada pilihan ini.')
