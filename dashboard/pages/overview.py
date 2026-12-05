import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import period_label, plot_config, ratio, read_mart, selected_months, style_plot
from ui import (
    BLUE,
    NAVY,
    ORANGE,
    SKY,
    TEAL,
    dataframe_with_controls,
    download_csv,
    explain,
    fmt_int,
    hero,
    insight_panel,
    month_label,
    render_flip_kpi_row,
    render_overview_kpi_stage,
    section,
    val,
)

months = selected_months()
active_period = period_label(months)

hero(
    '01 / Ringkasan Operasional',
    'Ringkasan Kinerja Penerbangan',
    'Gambaran umum keandalan operasional (OTP) dan kapasitas penerbangan Amerika Serikat untuk studi kasus ReiNusa.',
    period=active_period,
)

m = read_mart('v_otp_monthly')
m = m[m.month_key.isin(months)].sort_values('month_key')
d = read_mart('v_otp_daily')
d = d[d.month_key.isin(months)].sort_values('full_date').copy()
t = read_mart('v_traffic_monthly')
t = t[t.month_key.isin(months)]
p = read_mart('v_traffic_passenger_monthly')
p = p[p.month_key.isin(months)]

if m.empty:
    st.info('Tidak ada data untuk filter periode ini.')
    st.stop()

flights = int(m.flight_records.sum())
eligible = int(m.eligible_arrivals.sum())
on = ratio(m.on_time_arrivals.sum(), eligible)
cancel = ratio(m.cancelled_records.sum(), flights)
divert = ratio(m.diverted_records.sum(), flights)
avg = float(m.sum_arr_delay_signed_minutes.sum() / m.count_arr_delay.sum()) if m.count_arr_delay.sum() else None

c_ctx, c_btn = st.columns([4.2, 1.35], vertical_alignment='center')
with c_ctx:
    st.caption('Klik kartu KPI mana saja untuk membaliknya (animasi 3D) dan membaca penjelasan metrik. Rasio gabungan = total pembilang ÷ total penyebut.')
with c_btn:
    st.page_link('pages/glossary.py', label='Buka Panduan & Glosarium', icon=':material/menu_book:', use_container_width=True)

# Unified focal showcase: Radiant Solar-Beacon Star KPI + 2x2 3D Flip KPI Cards (zero duplication, zero overlap!)
render_overview_kpi_stage(
    star={
        'kicker': 'Ketepatan Kedatangan',
        'value': f'{on:.2f}%' if on is not None else 'N/A',
        'subtitle': f'Dari {fmt_int(eligible)} kedatangan yang dapat dinilai (eligible)',
        'explanation': (
            'Persentase kedatangan penerbangan yang tiba tepat waktu atau terlambat ≤ 14 menit, '
            'dihitung dari seluruh kedatangan eligible (tidak dibatalkan dan tidak dialihkan).'
        ),
        'progress_pct': on,
    },
    cards=[
        {
            'label': 'Jumlah penerbangan',
            'value': fmt_int(flights),
            'explanation': 'Total catatan penerbangan pada sumber OTP (FACT_FLIGHT) selama periode bulan yang dipilih.',
            'accent': NAVY,
            'sub': f'{len(m)} bulan terpilih',
        },
        {
            'label': 'Tingkat pembatalan',
            'value': f'{cancel:.2f}%',
            'explanation': 'Proporsi penerbangan yang dibatalkan dari seluruh catatan operasional OTP pada periode terpilih.',
            'accent': ORANGE,
            'sub': f'{fmt_int(m.cancelled_records.sum())} dibatalkan',
        },
        {
            'label': 'Tingkat pengalihan',
            'value': f'{divert:.2f}%',
            'explanation': 'Proporsi penerbangan yang dialihkan mendarat ke bandara lain (diverted) dari seluruh catatan OTP.',
            'accent': BLUE,
            'sub': f'{fmt_int(m.diverted_records.sum())} dialihkan',
        },
        {
            'label': 'Rata-rata terlambat',
            'value': f'{avg:.2f} mnt' if avg is not None else 'N/A',
            'explanation': 'Rata-rata selisih waktu tiba (signed arrival delay) pada kedatangan eligible. Nilai negatif untuk pesawat tiba lebih awal tetap dipertahankan.',
            'accent': SKY,
            'sub': 'Signed arrival delay',
        },
    ],
)

insight_items = []
if len(m) > 1:
    first = m.iloc[0]
    last = m.iloc[-1]
    delta = float(last.on_time_pct) - float(first.on_time_pct)
    direction = 'meningkat' if delta > 0 else 'menurun' if delta < 0 else 'tetap'
    insight_items.append((
        'Perubahan ketepatan kedatangan',
        f'Antara {month_label(first.month_key)} dan {month_label(last.month_key)}, ketepatan kedatangan {direction} '
        f'{val(f"{abs(delta):.2f} poin persentase")} '
        f'(dari {val(f"{float(first.on_time_pct):.2f}%")} menjadi {val(f"{float(last.on_time_pct):.2f}%")}).',
    ))
    worst = m.loc[m.on_time_pct.astype(float).idxmin()]
    insight_items.append((
        'Bulan dengan ketepatan terendah',
        f'{val(month_label(worst.month_key))} mencatat ketepatan kedatangan terendah sebesar '
        f'{val(f"{float(worst.on_time_pct):.2f}%")} dalam periode terpilih.',
    ))
else:
    only = m.iloc[0]
    insight_items.append((
        'Ringkasan bulan terpilih',
        f'Pada {val(month_label(only.month_key))}, ketepatan kedatangan mencapai '
        f'{val(f"{float(only.on_time_pct):.2f}%")} dari {val(f"{fmt_int(only.flight_records)} penerbangan")} (OTP).',
    ))

insight_panel(
    'Ringkasan Otomatis Periode Terpilih',
    insight_items,
    footer='Ringkasan bersifat deskriptif dan otomatis berubah mengikuti filter bulan di sidebar.',
)

section('Tren operasional', 'Tren ketepatan dan keandalan', 'Pergerakan harian kedatangan tepat waktu dibandingkan proporsi pembatalan & pengalihan bulanan.')
left, right = st.columns([1.55, 1], gap='medium')
with left:
    d['full_date'] = pd.to_datetime(d.full_date)
    f = go.Figure()
    f.add_trace(
        go.Scatter(
            x=d.full_date,
            y=d.on_time_pct.astype(float),
            name='Tepat waktu',
            mode='lines+markers',
            line=dict(color='#0D9488', width=2.8),
            marker=dict(size=5, color='#0B2545'),
            fill='tozeroy',
            fillcolor='rgba(13, 148, 136, 0.09)',
            hovertemplate='<b>%{x|%d %b %Y}</b><br>Ketepatan: <b>%{y:.2f}%</b><extra></extra>',
        )
    )
    f.update_yaxes(title='Kedatangan tepat waktu (%)', range=[0, 105])
    f = style_plot(f, 365)
    f.update_layout(margin=dict(l=52, r=24, t=34, b=54))
    st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_daily_otp'))

with right:
    max_rel = max(float(m.cancellation_pct.max()), float(m.diversion_pct.max()), 0.5)
    f = go.Figure()
    f.add_bar(
        x=m.month_key.map(month_label),
        y=m.cancellation_pct.astype(float),
        name='Pembatalan',
        marker_color='#F26A21',
        text=[f'{float(v):.2f}%' for v in m.cancellation_pct],
        textposition='outside',
        textfont=dict(color='#9A3412', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[f'{int(v):,}' for v in m.cancelled_records],
        hovertemplate='Pembatalan: <b>%{y:.2f}%</b> (%{customdata} penerbangan)<extra></extra>',
    )
    f.add_bar(
        x=m.month_key.map(month_label),
        y=m.diversion_pct.astype(float),
        name='Pengalihan',
        marker_color='#2563EB',
        text=[f'{float(v):.2f}%' for v in m.diversion_pct],
        textposition='outside',
        textfont=dict(color='#1E40AF', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[f'{int(v):,}' for v in m.diverted_records],
        hovertemplate='Pengalihan: <b>%{y:.2f}%</b> (%{customdata} penerbangan)<extra></extra>',
    )
    f.update_layout(barmode='group', bargap=0.42, bargroupgap=0.14, hovermode='x unified')
    f.update_yaxes(title='Persentase (%)', range=[0, max_rel * 1.24])
    f = style_plot(f, 365)
    f.update_layout(margin=dict(l=52, r=22, t=44, b=54))
    st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_reliability'))

section(
    'Permintaan & kapasitas',
    'Ringkasan Penumpang & Kapasitas (T-100)',
    'Berasal dari laporan kapasitas bulanan T-100 yang terpisah dari data operasional OTP.',
)
lf = ratio(p.passenger_total.sum(), p.seat_total.sum()) if not p.empty else None
render_flip_kpi_row([
    {
        'label': 'Keberangkatan terlaksana',
        'value': fmt_int(t.departures_performed.sum()),
        'explanation': 'DEPARTURES_PERFORMED dari sumber T-100. Tidak sama dengan jumlah penerbangan OTP dan tidak boleh dijumlahkan langsung.',
        'accent': NAVY,
    },
    {
        'label': 'Penumpang',
        'value': fmt_int(t.passengers.sum()),
        'explanation': 'Total penumpang yang dilaporkan pada data kapasitas T-100 selama periode terpilih.',
        'accent': TEAL,
    },
    {
        'label': 'Kapasitas kursi',
        'value': fmt_int(t.seats.sum()),
        'explanation': 'Total kapasitas kursi tersedia yang dilaporkan pada data T-100. Berbeda dari jumlah penumpang terangkut.',
        'accent': BLUE,
    },
    {
        'label': 'Rasio penumpang/kursi',
        'value': f'{lf:.2f}%' if lf is not None else 'N/A',
        'explanation': 'Total penumpang ÷ total kursi khusus layanan penumpang (kelas F/L) dengan kapasitas kursi > 0. Bukan load factor resmi berbasis jarak.',
        'accent': ORANGE,
    },
])

flagged = int(t.flagged_fact_rows.sum())
st.info(
    f'Kualitas data durasi: terdapat **{flagged} kombinasi catatan waktu** yang ditandai anomali pada periode terpilih. '
    'Data asli tetap dipertahankan; pemeriksaan detail tersedia di halaman **Penumpang & Kapasitas → Kualitas Durasi**.'
)

explain(
    'Apa arti indikator di Ringkasan Kinerja?',
    'Ketepatan kedatangan (On-time): persentase kedatangan yang terlambat kurang dari 15 menit pada penerbangan yang dapat dinilai (eligible, yaitu tidak dibatalkan dan tidak dialihkan). '
    'Tingkat pembatalan & pengalihan dihitung terhadap seluruh catatan OTP. Rata-rata terlambat mempertahankan nilai negatif untuk pesawat yang tiba lebih cepat. '
    'Sementara itu, angka penumpang, kursi, dan keberangkatan terlaksana berasal dari sumber T-100 yang terpisah dari OTP. Daftar istilah lengkap tersedia di halaman Panduan & Glosarium.',
)

with st.expander('Tabel KPI bulanan & ekspor CSV', expanded=False):
    view = m[['month_key', 'flight_records', 'eligible_arrivals', 'on_time_arrivals', 'on_time_pct', 'cancellation_pct', 'diversion_pct', 'avg_arrival_delay_signed_min']].copy()
    view['on_time_pct'] = view['on_time_pct'].round(2)
    view['cancellation_pct'] = view['cancellation_pct'].round(2)
    view['diversion_pct'] = view['diversion_pct'].round(2)
    view['avg_arrival_delay_signed_min'] = view['avg_arrival_delay_signed_min'].round(2)
    view.columns = ['Periode', 'Penerbangan', 'Kedatangan eligible', 'Tepat waktu', 'Ketepatan (%)', 'Pembatalan (%)', 'Pengalihan (%)', 'Rata-rata delay (menit)']
    view['Periode'] = view['Periode'].map(month_label)
    visible_cols = dataframe_with_controls(view, key_prefix='overview_table')
    download_csv(view, 'reinusa_executive_kpi.csv', key='dl_overview', visible_columns=visible_cols)
