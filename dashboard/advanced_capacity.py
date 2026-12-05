"""V2.3 advanced capacity exploration for T-100 (inside Capacity Tab 3)."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from capacity_core import (
    CLASS_NAMES,
    aircraft_rollup,
    class_rollup,
    filter_capacity,
    prepare_capacity,
    scheduled_rollup,
    totals,
)
from data import period_label, plot_config, read_mart, selected_months, style_plot
from ui import (
    BLUE,
    NAVY,
    ORANGE,
    TEAL,
    dataframe_with_controls,
    download_csv,
    filter_bar_header,
    fmt_compact,
    fmt_int,
    month_label,
    note,
    render_flip_kpi_row,
)

CLASS_COLORS = {'F': '#0D9488', 'G': '#2563EB', 'L': '#F26A21', 'P': '#6366F1'}
METRICS = {
    'Keberangkatan terlaksana': ('departures_performed', 'keberangkatan'),
    'Penumpang': ('passengers', 'penumpang'),
    'Kapasitas kursi': ('seats', 'kursi'),
    'Kargo (satuan BTS)': ('freight', 'satuan BTS'),
}


def _name_for_airline(row):
    return f'{row.airline_code} — {row.airline_name}' if pd.notna(row.airline_name) else str(row.airline_code)


def _fmt_num(value):
    return f'{int(round(float(value))):,}'


def _bar_chart_class(data, measure, unit):
    fig = go.Figure()
    labels = data['class_code'].astype(str).tolist()
    vals = data[measure].astype(float).tolist()
    max_v = max(vals) if vals else 1.0
    fig.add_trace(go.Bar(
        x=labels,
        y=vals,
        marker_color=[CLASS_COLORS.get(c, '#0284C7') for c in labels],
        text=[fmt_compact(v) if v > 0 else '0' for v in vals],
        textposition='outside',
        textfont=dict(color='#0B2545', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[[CLASS_NAMES.get(c, c), _fmt_num(v)] for c, v in zip(labels, vals)],
        hovertemplate='<b>%{customdata[0]}</b><br><b>%{customdata[1]} ' + unit + '</b><extra></extra>',
        showlegend=False,
    ))
    fig.update_layout(bargap=0.46, showlegend=False)
    fig.update_xaxes(title='Kelas layanan (kode BTS)', categoryorder='array', categoryarray=['F', 'G', 'L', 'P'])
    fig.update_yaxes(title=unit.capitalize(), range=[0, max_v * 1.22 if max_v > 0 else 1])
    fig = style_plot(fig, 350)
    fig.update_layout(margin=dict(l=52, r=20, t=30, b=54), showlegend=False)
    return fig


def _chart_schedule(data):
    fig = go.Figure()
    max_v = max(float(data['departures_scheduled'].max()), float(data['departures_performed'].max()), 1.0)
    for name, col, color, tcolor in [
        ('Dijadwalkan', 'departures_scheduled', '#2563EB', '#1D4ED8'),
        ('Terlaksana', 'departures_performed', '#0D9488', '#0F766E'),
    ]:
        fig.add_bar(
            x=data['class_code'],
            y=data[col].astype(float),
            name=name,
            marker_color=color,
            text=[fmt_compact(v) for v in data[col]],
            textposition='outside',
            textfont=dict(color=tcolor, size=11, family='Manrope, sans-serif'),
            cliponaxis=False,
            customdata=[_fmt_num(v) for v in data[col]],
            hovertemplate='<b>' + name + '</b> (Kelas %{x})<br><b>%{customdata} keberangkatan</b><extra></extra>',
        )
    fig.update_layout(barmode='group', bargap=0.46, bargroupgap=0.14, hovermode='closest')
    fig.update_yaxes(title='Jumlah keberangkatan', range=[0, max_v * 1.22])
    fig.update_xaxes(title='Layanan terjadwal (F dan G)', categoryorder='array', categoryarray=['F', 'G'])
    fig = style_plot(fig, 350)
    fig.update_layout(margin=dict(l=52, r=20, t=58, b=54))
    return fig


def _chart_aircraft(top, metric, unit):
    plot = top.sort_values(metric, ascending=True)
    max_v = float(plot[metric].max()) if not plot.empty else 1.0
    fig = go.Figure(go.Bar(
        x=plot[metric].astype(float),
        y=plot['short_label'],
        orientation='h',
        marker_color='#0D9488',
        text=[f' {fmt_compact(v)}' for v in plot[metric]],
        textposition='outside',
        textfont=dict(color='#0B2545', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[[str(lbl), _fmt_num(v)] for lbl, v in zip(plot['aircraft_label'], plot[metric])],
        hovertemplate='<b>%{customdata[0]}</b><br><b>%{customdata[1]} ' + unit + '</b><extra></extra>',
    ))
    fig.update_layout(showlegend=False, bargap=0.32)
    fig.update_xaxes(title=unit.capitalize(), range=[0, max_v * 1.20 if max_v > 0 else 1])
    fig = style_plot(fig, max(370, len(plot) * 32 + 120))
    fig.update_layout(margin=dict(l=102, r=44, t=22, b=52), showlegend=False)
    return fig


def render_advanced_capacity():
    try:
        raw = prepare_capacity(read_mart('v_traffic_capacity_breakdown'))
    except Exception as exc:
        st.warning('Analitik kapasitas lanjutan belum tersedia. Jalankan SQL `21_create_capacity_mart.sql` di database `reinusa_bi`, lalu klik **Segarkan** di sidebar.')
        with st.expander('Detail teknis untuk pemeriksaan'):
            st.code(f'{type(exc).__name__}: {exc}')
        return

    base = filter_capacity(raw, selected_months())
    if base.empty:
        st.info('Belum ada data kapasitas untuk periode yang dipilih.')
        return

    airline_dim = (
        base[['airline_key', 'airline_code', 'airline_name']]
        .drop_duplicates('airline_key')
        .sort_values(['airline_code', 'airline_name'])
    )
    airline_labels = {row.airline_key: _name_for_airline(row) for row in airline_dim.itertuples(index=False)}
    carrier_options = [None] + list(airline_labels.keys())
    code_options = sorted(base.class_code.dropna().unique().tolist())

    with st.container(border=True):
        filter_bar_header('Filter Kapasitas Lanjutan (Sumber T-100)', period_label(selected_months()))
        controls = st.columns([1.25, 2], gap='medium')
        with controls[0]:
            chosen_carrier = st.selectbox(
                'Filter maskapai',
                carrier_options,
                format_func=lambda x: 'Semua maskapai' if x is None else airline_labels.get(x, str(x)),
                key='capacity_v9_airline',
                help='Filter ini berlaku untuk analisis kelas layanan dan tipe pesawat (T-100).',
            )
        with controls[1]:
            chosen_classes = st.multiselect(
                'Kelas layanan',
                code_options,
                default=code_options,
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
    sched = totals(selected[selected.class_code.isin(['F', 'G'])])
    nonsched = totals(selected[selected.class_code.isin(['L', 'P'])])

    render_flip_kpi_row([
        {
            'label': 'Terjadwal (kelas F/G)',
            'value': fmt_int(sched['departures_scheduled']),
            'explanation': 'Keberangkatan terjadwal T-100 khusus kelas F dan G. Bukan jumlah penerbangan OTP.',
            'accent': NAVY,
        },
        {
            'label': 'Terlaksana (kelas F/G)',
            'value': fmt_int(sched['departures_performed']),
            'explanation': 'Keberangkatan terlaksana kelas F dan G. Selisih terhadap terjadwal bukan ukuran pembatalan.',
            'accent': TEAL,
        },
        {
            'label': 'Terlaksana nonjadwal (L/P)',
            'value': fmt_int(nonsched['departures_performed']),
            'explanation': 'Aktivitas penerbangan nonjadwal (charter/kargo nonjadwal) pada kelas L dan P.',
            'accent': BLUE,
        },
        {
            'label': 'Catatan bertanda anomali',
            'value': fmt_int(t['flagged_fact_rows']),
            'explanation': 'Kombinasi T-100 dengan penanda anomali durasi. Volume penumpang, kursi, dan kargo tetap utuh.',
            'accent': ORANGE,
        },
    ], compact=True)

    with st.container(border=True):
        filter_bar_header('Tampilan Grafik T-100', 'Klik tombol untuk langsung mengganti grafik di bawah', badge_prefix='')
        ctrl_left, ctrl_right = st.columns([1.35, 1.35], gap='medium', vertical_alignment='bottom')
        with ctrl_left:
            view_mode = st.segmented_control(
                'Fokus rincian T-100',
                options=['Menurut Kelas Layanan', 'Menurut Tipe Pesawat'],
                default='Menurut Kelas Layanan',
                selection_mode='single',
                key='capacity_v2_subview_seg',
            )
            if not view_mode:
                view_mode = 'Menurut Kelas Layanan'
        with ctrl_right:
            metric_label = st.selectbox(
                'Indikator yang ditampilkan pada grafik',
                list(METRICS),
                key='capacity_v2_shared_metric',
            )

    measure, unit = METRICS[metric_label]

    if view_mode == 'Menurut Kelas Layanan':
        c_left, c_right = st.columns(2, gap='medium')
        with c_left:
            st.markdown(f'**{metric_label} menurut kelas layanan (F, G, L, P)**')
            st.plotly_chart(_bar_chart_class(class_data, measure, unit), use_container_width=True, config=plot_config('reinusa_v9_class_comparison'))
            st.caption('F/G = terjadwal; L/P = nonjadwal. Kursi nol pada layanan kargo penuh (G/P) adalah kondisi normal.')
        with c_right:
            st.markdown('**Jadwal vs realisasi (khusus layanan terjadwal F & G)**')
            only_scheduled = scheduled_rollup(class_data)
            if only_scheduled.empty:
                st.info('Filter kelas tidak mencakup layanan terjadwal F/G. Aktifkan kelas F atau G untuk melihat grafik ini.')
            else:
                st.plotly_chart(_chart_schedule(only_scheduled), use_container_width=True, config=plot_config('reinusa_v9_schedule_vs_performed'))
                st.caption('Keberangkatan terlaksana dapat mencakup penerbangan tambahan di luar jadwal.')

        with st.expander('Tabel ringkasan kelas layanan & ekspor CSV', expanded=False):
            detail = class_data[['class_label', 'source_rows_represented', 'departures_scheduled',
                                 'departures_performed', 'seats', 'passengers', 'freight', 'flagged_fact_rows']].copy()
            detail.columns = ['Kelas layanan', 'Baris sumber', 'Terjadwal', 'Terlaksana',
                              'Kursi', 'Penumpang', 'Kargo (BTS)', 'Anomali waktu']
            display = dataframe_with_controls(detail, key_prefix='v9_class_summary')
            download_csv(detail, 'reinusa_v9_kelas_layanan.csv', key='v9_class_csv', visible_columns=display)

    else:
        a = aircraft_rollup(selected)
        if a.empty:
            st.info('Tidak ada tipe pesawat pada filter saat ini.')
        else:
            top_n = st.slider('Jumlah tipe pesawat ditampilkan pada peringkat', 5, 30, 12, key='capacity_v9_aircraft_n')
            st.markdown(f'**Peringkat {top_n} tipe pesawat menurut {metric_label.lower()}**')
            a = a.sort_values([measure, 'departures_performed'], ascending=False)
            a['short_label'] = a.aircraft_type_code.map(lambda x: f'Kode {int(x)}' if pd.notna(x) else 'Kode tidak tersedia')
            top = a.head(top_n).copy()
            st.plotly_chart(_chart_aircraft(top, measure, unit), use_container_width=True, config=plot_config('reinusa_v9_aircraft_ranking'))
            st.caption('Kode tipe pesawat mengikuti laporan T-100. Kode yang belum terverifikasi di Data Warehouse ditampilkan apa adanya tanpa menebak model.')

            codes = a.aircraft_type_code.dropna().tolist()
            if codes:
                descriptions = {row.aircraft_type_code: row.aircraft_label for row in a.itertuples(index=False)}
                with st.container(border=True):
                    selected_code = st.selectbox(
                        'Lihat rincian satu tipe pesawat',
                        codes,
                        format_func=lambda x: descriptions.get(x, f'Kode {x}'),
                        key='capacity_v9_aircraft_detail',
                    )
                one = selected[selected.aircraft_type_code == selected_code]
                selected_t = totals(one)
                render_flip_kpi_row([
                    {
                        'label': 'Keberangkatan terlaksana',
                        'value': _fmt_num(selected_t['departures_performed']),
                        'explanation': 'Total keberangkatan terlaksana tipe pesawat terpilih pada filter aktif.',
                        'accent': NAVY,
                    },
                    {
                        'label': 'Penumpang',
                        'value': _fmt_num(selected_t['passengers']),
                        'explanation': 'Total penumpang yang diangkut tipe pesawat terpilih pada filter aktif.',
                        'accent': TEAL,
                    },
                    {
                        'label': 'Kargo (satuan BTS)',
                        'value': _fmt_num(selected_t['freight']),
                        'explanation': 'Total kargo (satuan asli BTS) pada tipe pesawat terpilih.',
                        'accent': ORANGE,
                    },
                ], compact=True)
                sc = class_rollup(one)
                mini = sc[['class_label', 'departures_performed', 'seats', 'passengers', 'freight']].copy()
                mini.columns = ['Kelas layanan', 'Terlaksana', 'Kursi', 'Penumpang', 'Kargo (BTS)']
                st.dataframe(mini, hide_index=True, use_container_width=True)
                if int(selected_t['flagged_fact_rows']):
                    st.warning(f"Tipe ini memiliki {int(selected_t['flagged_fact_rows'])} kombinasi bertanda anomali durasi; volume penumpang dan kargo tetap utuh.")

    note('Angka terjadwal vs terlaksana T-100 bukan ukuran pembatalan penerbangan. Rasio penumpang/kursi hanya dihitung untuk kelas F/L dengan kapasitas kursi > 0.')

    with st.expander('Rincian audit kapasitas (bulan × maskapai × kelas × tipe pesawat)', expanded=False):
        st.caption('Satu baris adalah agregasi T-100, bukan penerbangan individu. Mengikuti seluruh filter aktif.')
        detail = selected[[
            'month_key', 'airline_code', 'class_code', 'aircraft_type_code',
            'aircraft_mapping_status', 'departures_scheduled', 'departures_performed',
            'seats', 'passengers', 'freight', 'fact_rows', 'source_rows_represented',
            'flagged_fact_rows', 'eligible_passengers', 'eligible_seats',
        ]].copy()
        detail.columns = [
            'Bulan', 'Maskapai', 'Kelas', 'Kode tipe', 'Status pemetaan tipe', 'Terjadwal',
            'Terlaksana', 'Kursi', 'Penumpang', 'Kargo (BTS)', 'Baris fakta',
            'Baris sumber terwakili', 'Anomali waktu', 'Penumpang eligible', 'Kursi eligible',
        ]
        detail['Bulan'] = detail['Bulan'].map(month_label)
        visible = dataframe_with_controls(
            detail,
            key_prefix='capacity_v9_audit',
            default_columns=['Bulan', 'Maskapai', 'Kelas', 'Kode tipe', 'Terjadwal', 'Terlaksana',
                             'Kursi', 'Penumpang', 'Kargo (BTS)', 'Anomali waktu'],
            height=380,
        )
        download_csv(detail, 'reinusa_v9_rincian_kapasitas.csv', key='v9_audit_export', visible_columns=visible)

    if t['eligible_seats'] > 0:
        st.caption(
            f"Rasio penumpang/kursi pada filter lanjutan: {t['seat_proxy_pct']:.2f}% — "
            f"dari total {fmt_int(t['eligible_passengers'])} penumpang dan {fmt_int(t['eligible_seats'])} kursi eligible (F/L, SEATS > 0)."
        )
    else:
        st.caption('Rasio penumpang/kursi tidak ditampilkan karena tidak ada kursi F/L yang memenuhi kriteria pada filter ini.')
