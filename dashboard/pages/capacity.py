import html

import plotly.graph_objects as go
import streamlit as st

from data import plot_config, ratio, read_mart, selected_months, style_plot, period_label
from ui import explain, insight, dataframe_with_controls, download_csv, fmt_int, hero, month_label, note, section

hero('04 / Penumpang & kapasitas', 'Penumpang & Kapasitas', 'Permintaan penumpang, kapasitas kursi, aktivitas kargo, dan kendali anomali durasi')
m = read_mart('v_traffic_monthly')
m = m[m.month_key.isin(selected_months())].sort_values('month_key')
p = read_mart('v_traffic_passenger_monthly')
p = p[p.month_key.isin(selected_months())]
if m.empty:
    st.info('Tidak ada data.')
    st.stop()
lf = ratio(p.passenger_total.sum(), p.seat_total.sum()) if not p.empty else None
k = st.columns(4)
k[0].metric('Keberangkatan terlaksana', fmt_int(m.departures_performed.sum()), help='Total keberangkatan yang benar-benar terlaksana pada T-100. Tidak sama dengan jumlah record OTP.')
k[1].metric('Penumpang', fmt_int(m.passengers.sum()), help='Total penumpang yang dilaporkan T-100 pada periode yang dipilih.')
k[2].metric('Kargo · satuan BTS', fmt_int(m.freight.sum()), help='Total volume barang yang dilaporkan T-100 menggunakan satuan pada sumber BTS. Tidak dijumlahkan dengan penumpang/kursi.')
k[3].metric('Rasio penumpang/kursi', f'{lf:.2f}%' if lf is not None else 'N/A', help='Total penumpang dibagi total kursi untuk kelas F/L dengan SEATS > 0. Indikator perkiraan, bukan load factor berbasis passenger-miles.')
note('Rasio penumpang/kursi adalah perbandingan jumlah penumpang terhadap kursi pada layanan F/L dengan kapasitas positif. Bukan ukuran resmi berbasis passenger-miles. Freight memakai satuan sumber BTS.')

with st.expander('💡 Insight kapasitas periode terpilih', expanded=True):
    if not p.empty:
        rows = p.sort_values('month_key').copy()
        rows = rows[rows.seat_total.astype(float) > 0]
        if not rows.empty:
            scores = rows.assign(proxy=rows.passenger_total.astype(float) / rows.seat_total.astype(float) * 100)
            top = scores.loc[scores.proxy.idxmax()]
            insight('Rasio penumpang/kursi tertinggi', f"{month_label(top.month_key)} mencapai {float(top.proxy):.2f}% pada bulan yang dipilih.")
    flagged = int(m.flagged_fact_rows.sum())
    insight('Kualitas durasi', f'{flagged} kombinasi T-100 ditandai anomali waktu pada periode ini. Penanda hanya memengaruhi durasi tersaring, bukan jumlah penumpang atau kursi.', kind='warning' if flagged else 'neutral')
    st.caption('Angka adalah ringkasan deskriptif dari Data Mart yang sudah mengikuti filter periode.')
explain('Bagaimana rasio penumpang/kursi dan anomali dihitung?', 'Passenger/Seat Proxy membandingkan penumpang dengan kursi untuk kelas layanan penumpang berkapasitas positif. Berbeda dari load factor resmi berbasis passenger-miles. Anomali waktu berarti kombinasi fakta T-100 memiliki durasi yang mencurigakan; data mentah tetap dipertahankan dan dapat dilihat dengan tombol mode waktu.')

section('Pemanfaatan kapasitas', 'Penumpang dan kursi per bulan')
left, right = st.columns([1.6, 1], gap='medium')
with left:
    f = go.Figure()
    f.add_bar(
        x=m.month_key.map(month_label), y=m.passengers.astype(float),
        name='Penumpang', marker_color='#39D5CB',
        customdata=[f'{int(v):,}' for v in m.passengers],
        hovertemplate='<b>Penumpang</b><br>%{x}<br>%{customdata} orang<extra></extra>',
    )
    f.add_bar(
        x=m.month_key.map(month_label), y=m.seats.astype(float),
        name='Kursi', marker_color='#83A9FF',
        customdata=[f'{int(v):,}' for v in m.seats],
        hovertemplate='<b>Kapasitas kursi</b><br>%{x}<br>%{customdata} kursi<extra></extra>',
    )
    f.update_layout(barmode='group', hovermode='x unified')
    f.update_yaxes(title='Jumlah')
    st.plotly_chart(style_plot(f, 350), use_container_width=True, config=plot_config('reinusa_capacity_passenger_seat'))
with right:
    if lf is None:
        st.info('Rasio belum tersedia karena jumlah kursi yang memenuhi kriteria adalah nol.')
    else:
        # Show meaning instead of an ungrounded good/bad gauge threshold.
        pct = max(0.0, min(100.0, float(lf)))
        value_text = f'{lf:.2f}%'
        approx = round(lf)
        chosen_period = period_label(selected_months())
        st.markdown(f"""
        <div class="rn-ratio-card" role="group" aria-label="Rasio penumpang terhadap kursi">
          <div class="rn-ratio-title">Rasio Penumpang terhadap Kursi</div>
          <div class="rn-ratio-number">{value_text}</div>
          <div class="rn-ratio-track" role="progressbar" aria-valuenow="{pct:.1f}" aria-valuemin="0" aria-valuemax="100">
            <div class="rn-ratio-fill" style="width:{pct:.2f}%"></div>
          </div>
          <p class="rn-ratio-explain">Sekitar <strong>{approx} penumpang per 100 kursi</strong> pada layanan yang memenuhi kriteria.</p>
          <p class="rn-ratio-foot">Periode: {html.escape(chosen_period)} · Rasio agregat, bukan target kinerja.</p>
        </div>
        """, unsafe_allow_html=True)
    st.caption('Perhitungan teknis: SUM(PASSENGERS) / SUM(SEATS) × 100 untuk layanan penumpang F/L dengan SEATS > 0. Bukan passenger-mile load factor dan bukan keterisian setiap penerbangan.')

section('Kualitas data', 'Durasi: mentah vs tanpa flag')
mode = st.radio('Mode waktu', ('Tanpa kombinasi anomali', 'Seluruh nilai mentah'), horizontal=True, help='Flag pada kombinasi T-100 mengecualikan seluruh baris fakta tersebut dari metrik durasi tersaring.')
clean = mode == 'Tanpa kombinasi anomali'
air = 'air_minutes_unflagged' if clean else 'air_minutes_raw'
ramp = 'ramp_minutes_unflagged' if clean else 'ramp_minutes_raw'
f = go.Figure()
f.add_bar(
    x=m.month_key.map(month_label), y=m[air].astype(float),
    name='Durasi terbang', marker_color='#39D5CB',
    customdata=[f'{int(v):,}' for v in m[air]],
    hovertemplate='<b>Durasi terbang</b><br>%{x}<br>%{customdata} menit<extra></extra>',
)
f.add_bar(
    x=m.month_key.map(month_label), y=m[ramp].astype(float),
    name='Durasi pintu-ke-pintu', marker_color='#FFAC83',
    customdata=[f'{int(v):,}' for v in m[ramp]],
    hovertemplate='<b>Ramp-to-ramp</b><br>%{x}<br>%{customdata} menit<extra></extra>',
)
f.update_layout(barmode='group', hovermode='x unified')
f.update_yaxes(title='Total menit')
st.plotly_chart(style_plot(f, 355), use_container_width=True, config=plot_config('reinusa_duration_quality'))
st.warning(f'{int(m.flagged_fact_rows.sum())} kombinasi bertanda anomali pada periode terpilih. Dalam mode tersaring, durasinya dikecualikan; ukuran kursi, penumpang, dan kargo tetap memakai seluruh data. Jangan membagi durasi tersaring dengan keberangkatan mentah.')

detail = m[['month_key', 'source_rows_represented', 'flagged_fact_rows', 'air_minutes_raw', 'air_minutes_unflagged']].copy()
detail.columns = ['Bulan', 'Baris sumber terwakili', 'Kombinasi ter-flag', 'Air minutes mentah', 'Air minutes tanpa flag']
detail['Bulan'] = detail['Bulan'].map(month_label)
visible_cols = dataframe_with_controls(detail, key_prefix='capacity_table')
download_csv(detail, 'reinusa_capacity_quality.csv', key='dl_capacity', visible_columns=visible_cols)


# V9 capacity analytics uses the separate aggregated T-100 mart.
from advanced_capacity import render_advanced_capacity
render_advanced_capacity()
