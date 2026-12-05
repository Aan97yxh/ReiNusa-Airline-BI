import plotly.graph_objects as go
import streamlit as st

from advanced_capacity import render_advanced_capacity
from data import period_label, plot_config, ratio, read_mart, selected_months, style_plot
from ui import (
    NAVY,
    ORANGE,
    TEAL,
    dataframe_with_controls,
    download_csv,
    explain,
    fmt_compact,
    fmt_int,
    hero,
    insight_panel,
    month_label,
    render_flip_kpi_row,
    render_radiant_kpi,
    section,
    val,
)

months = selected_months()
active_period = period_label(months)

hero(
    '04 / Penumpang & Kapasitas',
    'Penumpang & Kapasitas',
    'Permintaan penumpang, kapasitas kursi, kargo, kendali anomali durasi, serta rincian kelas layanan dan tipe pesawat (T-100).',
    period=active_period,
)

m = read_mart('v_traffic_monthly')
m = m[m.month_key.isin(months)].sort_values('month_key')
p = read_mart('v_traffic_passenger_monthly')
p = p[p.month_key.isin(months)]

if m.empty:
    st.info('Tidak ada data kapasitas pada periode ini.')
    st.stop()

lf = ratio(p.passenger_total.sum(), p.seat_total.sum()) if not p.empty else None

render_flip_kpi_row([
    {
        'label': 'Keberangkatan terlaksana',
        'value': fmt_int(m.departures_performed.sum()),
        'explanation': 'Total keberangkatan terlaksana pada data T-100. Tidak sama dengan jumlah penerbangan OTP dan berasal dari sumber pelaporan berbeda.',
        'accent': NAVY,
    },
    {
        'label': 'Penumpang',
        'value': fmt_int(m.passengers.sum()),
        'explanation': 'Total penumpang yang dilaporkan pada data kapasitas T-100 selama periode terpilih.',
        'accent': TEAL,
    },
    {
        'label': 'Kargo (satuan BTS)',
        'value': fmt_int(m.freight.sum()),
        'explanation': 'Total volume barang/kargo sesuai satuan asli BTS. Tidak dijumlahkan dengan penumpang maupun kapasitas kursi.',
        'accent': ORANGE,
    },
])

insight_items = []
if not p.empty:
    rows = p.sort_values('month_key').copy()
    rows = rows[rows.seat_total.astype(float) > 0]
    if not rows.empty:
        scores = rows.assign(proxy=rows.passenger_total.astype(float) / rows.seat_total.astype(float) * 100)
        top = scores.loc[scores.proxy.idxmax()]
        insight_items.append((
            'Rasio penumpang/kursi tertinggi',
            f'{val(month_label(top.month_key))} mencapai rasio tertinggi sebesar {val(f"{float(top.proxy):.2f}%")} pada periode terpilih.',
        ))
flagged = int(m.flagged_fact_rows.sum())
insight_items.append((
    'Kualitas data durasi',
    f'Terdapat {val(f"{flagged} kombinasi T-100")} bertanda anomali waktu. Penanda hanya memengaruhi durasi tersaring, bukan jumlah penumpang atau kursi.',
))

insight_panel(
    'Ringkasan Kapasitas Periode Terpilih',
    insight_items,
    footer='Pilih salah satu tab di bawah untuk melihat Ringkasan & Rasio, Kualitas Durasi, atau Kelas Layanan & Tipe Pesawat.',
)

tab_overview, tab_quality, tab_advanced = st.tabs([
    ':material/groups: Ringkasan & Rasio',
    ':material/verified_user: Kualitas Durasi (Anomali)',
    ':material/category: Kelas Layanan & Tipe Pesawat',
])

with tab_overview:
    section('Pemanfaatan kapasitas', 'Penumpang dan kapasitas kursi per bulan')
    left, right = st.columns([1.5, 1.05], gap='large', vertical_alignment='center')
    with left:
        max_cap = max(float(m.passengers.max()), float(m.seats.max()), 1.0)
        f = go.Figure()
        f.add_bar(
            x=m.month_key.map(month_label),
            y=m.passengers.astype(float),
            name='Penumpang',
            marker_color='#0D9488',
            text=[fmt_compact(v) for v in m.passengers],
            textposition='outside',
            textfont=dict(color='#0F766E', size=11, family='Manrope, sans-serif'),
            cliponaxis=False,
            customdata=[f'{int(v):,}' for v in m.passengers],
            hovertemplate='Penumpang: <b>%{customdata} orang</b><extra></extra>',
        )
        f.add_bar(
            x=m.month_key.map(month_label),
            y=m.seats.astype(float),
            name='Kapasitas kursi',
            marker_color='#2563EB',
            text=[fmt_compact(v) for v in m.seats],
            textposition='outside',
            textfont=dict(color='#1D4ED8', size=11, family='Manrope, sans-serif'),
            cliponaxis=False,
            customdata=[f'{int(v):,}' for v in m.seats],
            hovertemplate='Kursi: <b>%{customdata} kursi</b><extra></extra>',
        )
        f.update_layout(barmode='group', bargap=0.42, bargroupgap=0.14, hovermode='x unified')
        f.update_yaxes(title='Jumlah', range=[0, max_cap * 1.22])
        f = style_plot(f, 365)
        f.update_layout(margin=dict(l=52, r=20, t=44, b=52))
        st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_capacity_passenger_seat'))

    with right:
        if lf is None:
            st.info('Rasio belum tersedia karena jumlah kursi yang memenuhi kriteria adalah nol.')
        else:
            approx = round(lf)
            render_radiant_kpi(
                'Rasio Penumpang / Kursi',
                f'{lf:.2f}%',
                f'Sekitar {approx} penumpang per 100 kursi · {active_period}',
                'Dihitung dari SUM(PASSENGERS) ÷ SUM(SEATS) × 100 khusus layanan penumpang (kelas F & L) dengan kursi > 0. Ini adalah proxy agregat, bukan load factor resmi berbasis jarak (passenger-miles).',
                progress_pct=lf,
            )

    explain(
        'Bagaimana rasio penumpang/kursi dihitung?',
        'Rasio penumpang/kursi (Passenger/Seat Proxy) dihitung dari SUM(PASSENGERS) ÷ SUM(SEATS) × 100 khusus untuk layanan penumpang (kelas F dan L) dengan kapasitas kursi > 0. '
        'Ini adalah ukuran perkiraan agregat, berbeda dari load factor resmi berbasis jarak (passenger-miles).',
    )

with tab_quality:
    section(
        'Kualitas data durasi',
        'Perbandingan durasi mentah vs tersaring (tanpa flag)',
        'Bandingkan total durasi terbang dan pintu-ke-pintu saat kombinasi anomali dikecualikan atau tetap disertakan.',
    )
    with st.container(border=True):
        mode = st.segmented_control(
            'Mode tampilan waktu',
            options=['Tanpa kombinasi anomali', 'Seluruh nilai mentah'],
            default='Tanpa kombinasi anomali',
            selection_mode='single',
            key='cap_duration_mode',
            help='Dalam mode tersaring, kombinasi T-100 yang ditandai anomali durasi dikecualikan dari grafik durasi tanpa menghapus data penumpang/kursi.',
        )
        if not mode:
            mode = 'Tanpa kombinasi anomali'

    clean = mode == 'Tanpa kombinasi anomali'
    air = 'air_minutes_unflagged' if clean else 'air_minutes_raw'
    ramp = 'ramp_minutes_unflagged' if clean else 'ramp_minutes_raw'
    max_dur = max(float(m[air].max()), float(m[ramp].max()), 1.0)
    f = go.Figure()
    f.add_bar(
        x=m.month_key.map(month_label),
        y=m[air].astype(float),
        name='Durasi terbang',
        marker_color='#0D9488',
        text=[fmt_compact(v) for v in m[air]],
        textposition='outside',
        textfont=dict(color='#0F766E', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[f'{int(v):,}' for v in m[air]],
        hovertemplate='Durasi terbang: <b>%{customdata} menit</b><extra></extra>',
    )
    f.add_bar(
        x=m.month_key.map(month_label),
        y=m[ramp].astype(float),
        name='Durasi pintu-ke-pintu',
        marker_color='#F26A21',
        text=[fmt_compact(v) for v in m[ramp]],
        textposition='outside',
        textfont=dict(color='#9A3412', size=11, family='Manrope, sans-serif'),
        cliponaxis=False,
        customdata=[f'{int(v):,}' for v in m[ramp]],
        hovertemplate='Pintu-ke-pintu: <b>%{customdata} menit</b><extra></extra>',
    )
    f.update_layout(barmode='group', bargap=0.42, bargroupgap=0.14, hovermode='x unified')
    f.update_yaxes(title='Total menit', range=[0, max_dur * 1.22])
    f = style_plot(f, 365)
    f.update_layout(margin=dict(l=52, r=20, t=44, b=52))
    st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_duration_quality'))

    st.warning(
        f'Terdapat **{flagged} kombinasi bertanda anomali** pada periode terpilih. '
        'Saat mode tersaring aktif, durasinya dikecualikan; sementara angka kursi, penumpang, dan kargo tetap menggunakan seluruh data. '
        'Jangan membagi durasi tersaring dengan jumlah keberangkatan mentah.'
    )

    with st.expander('Tabel audit durasi bulanan & ekspor CSV', expanded=False):
        detail = m[['month_key', 'source_rows_represented', 'flagged_fact_rows', 'air_minutes_raw', 'air_minutes_unflagged']].copy()
        detail.columns = ['Bulan', 'Baris sumber terwakili', 'Kombinasi ter-flag', 'Durasi terbang mentah', 'Durasi terbang tanpa flag']
        detail['Bulan'] = detail['Bulan'].map(month_label)
        visible_cols = dataframe_with_controls(detail, key_prefix='capacity_table')
        download_csv(detail, 'reinusa_capacity_quality.csv', key='dl_capacity', visible_columns=visible_cols)

with tab_advanced:
    render_advanced_capacity()
