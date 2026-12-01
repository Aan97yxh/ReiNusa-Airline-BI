import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import period_label, plot_config, ratio, read_mart, selected_months, style_plot
from ui import explain, insight, dataframe_with_controls, download_csv, fmt_int, hero, month_label, note, section

hero('01 / Ringkasan operasional', 'Ringkasan Kinerja Penerbangan', f'Keandalan operasional dan kapasitas penerbangan Amerika Serikat · {period_label(selected_months())}')
months = selected_months()
m = read_mart('v_otp_monthly')
m = m[m.month_key.isin(months)].sort_values('month_key')
d = read_mart('v_otp_daily')
d = d[d.month_key.isin(months)].sort_values('full_date').copy()
t = read_mart('v_traffic_monthly')
t = t[t.month_key.isin(months)]
p = read_mart('v_traffic_passenger_monthly')
p = p[p.month_key.isin(months)]
if m.empty:
    st.info('Tidak ada data untuk filter ini.')
    st.stop()

flights = int(m.flight_records.sum())
eligible = int(m.eligible_arrivals.sum())
on = ratio(m.on_time_arrivals.sum(), eligible)
cancel = ratio(m.cancelled_records.sum(), flights)
divert = ratio(m.diverted_records.sum(), flights)
avg = float(m.sum_arr_delay_signed_minutes.sum() / m.count_arr_delay.sum()) if m.count_arr_delay.sum() else None
k = st.columns(5)
k[0].metric('Jumlah penerbangan', fmt_int(flights), help='Jumlah record pada FACT_FLIGHT')
k[1].metric('Ketepatan kedatangan', f'{on:.2f}%' if on is not None else 'N/A', help='ArrDelay ≤14, kedatangan eligible')
k[2].metric('Tingkat pembatalan', f'{cancel:.2f}%', help='Proporsi record penerbangan yang dibatalkan dari seluruh record OTP pada periode terpilih.')
k[3].metric('Tingkat pengalihan', f'{divert:.2f}%', help='Proporsi record yang dialihkan ke bandara lain dari seluruh record OTP pada periode terpilih.')
k[4].metric('Rata-rata terlambat', f'{avg:.2f} mnt' if avg is not None else 'N/A', help='Rata-rata signed arrival delay pada kedatangan eligible')

note('Rasio gabungan dihitung dari total numerator ÷ total denominator (bukan rata-rata persentase bulanan). Angka operasional dan kapasitas berasal dari dua cakupan pelaporan yang berbeda.')

with st.expander('💡 Insight otomatis periode terpilih', expanded=True):
    # Every conclusion is recomputed from the filtered monthly mart.
    if len(m) > 1:
        first = m.iloc[0]
        last = m.iloc[-1]
        delta = float(last.on_time_pct) - float(first.on_time_pct)
        direction = 'meningkat' if delta > 0 else 'menurun' if delta < 0 else 'tetap'
        insight('Perubahan ketepatan kedatangan',
                f"Antara {month_label(first.month_key)} dan {month_label(last.month_key)}, On-time Arrival {direction} {abs(delta):.2f} poin persentase (dari {float(first.on_time_pct):.2f}% menjadi {float(last.on_time_pct):.2f}%).")
        worst = m.loc[m.on_time_pct.astype(float).idxmin()]
        insight('Bulan dengan ketepatan kedatangan terendah',
                f"{month_label(worst.month_key)} memiliki On-time Arrival {float(worst.on_time_pct):.2f}% dari periode terpilih.")
    else:
        only = m.iloc[0]
        insight('Ringkasan bulan terpilih', f"{month_label(only.month_key)}: On-time Arrival {float(only.on_time_pct):.2f}% dan {fmt_int(only.flight_records)} record penerbangan OTP.")
    st.caption('Insight bersifat deskriptif, bukan penjelasan sebab-akibat. Angka berubah sesuai filter bulan.')

section('Operational pulse', 'Tren dan reliabilitas')
left, right = st.columns([1.6, 1], gap='medium')
with left:
    d['full_date'] = pd.to_datetime(d.full_date)
    f = go.Figure()
    f.add_trace(
        go.Scatter(
            x=d.full_date,
            y=d.on_time_pct.astype(float),
            name='Tepat waktu',
            mode='lines+markers',
            line=dict(color='#39DDD1', width=3),
            marker=dict(size=5),
            hovertemplate='%{x|%d %b %Y}<br>On-time: %{y:.2f}%<extra></extra>',
        )
    )
    f.update_yaxes(title='Kedatangan tepat waktu (%)', range=[0, 100])
    st.plotly_chart(style_plot(f, 360), use_container_width=True, config=plot_config('reinusa_daily_otp'))
with right:
    f = go.Figure()
    f.add_bar(
        x=m.month_key.map(month_label), y=m.cancellation_pct.astype(float),
        name='Pembatalan', marker_color='#F69B88',
        customdata=[f'{int(v):,}' for v in m.cancelled_records],
        hovertemplate='<b>Tingkat pembatalan</b><br>%{x}: %{y:.2f}%<br>%{customdata} penerbangan<extra></extra>',
    )
    f.add_bar(
        x=m.month_key.map(month_label), y=m.diversion_pct.astype(float),
        name='Pengalihan', marker_color='#83A9FF',
        customdata=[f'{int(v):,}' for v in m.diverted_records],
        hovertemplate='<b>Tingkat pengalihan</b><br>%{x}: %{y:.2f}%<br>%{customdata} penerbangan<extra></extra>',
    )
    f.update_layout(barmode='group', hovermode='x unified', margin=dict(l=40, r=28, t=35, b=45))
    f.update_yaxes(title='Persentase (%)')
    st.plotly_chart(style_plot(f, 360), use_container_width=True, config=plot_config('reinusa_reliability'))

section('Permintaan dan kapasitas', 'Ringkasan Penumpang & Kapasitas')
c = st.columns(4)
c[0].metric('Keberangkatan terlaksana', fmt_int(t.departures_performed.sum()), help='DEPARTURES_PERFORMED dari T-100. Bukan jumlah record OTP dan tidak dapat dijumlahkan ke penerbangan OTP.')
c[1].metric('Penumpang', fmt_int(t.passengers.sum()), help='Total penumpang yang dilaporkan pada data T-100 di periode terpilih.')
c[2].metric('Kapasitas kursi', fmt_int(t.seats.sum()), help='Total kapasitas kursi yang dilaporkan dalam T-100. Berbeda dari jumlah penumpang terangkut.')
lf = ratio(p.passenger_total.sum(), p.seat_total.sum()) if not p.empty else None
c[3].metric('Rasio penumpang/kursi', f'{lf:.2f}%' if lf is not None else 'N/A', help='Jumlah penumpang dibagi kursi kelas F dan L dengan seats>0; bukan passenger-mile load factor')
flagged = int(t.flagged_fact_rows.sum())
st.info(f'Kualitas data: {flagged} kelompok catatan waktu perlu perhatian pada periode terpilih. Data asli tetap tersedia; lihat pilihan durasi di halaman Kapasitas.')

explain('Apa arti indikator Executive Overview?', 'On-time: kedatangan yang terlambat kurang dari 15 menit pada penerbangan eligible. Cancellation: pembatalan / seluruh record OTP. Diversion: dialihkan / seluruh record OTP. Rata-rata arrival delay mempertahankan nilai negatif. T-100 adalah sumber bulanan berbeda dari OTP. Passenger/Seat Proxy bukan passenger-mile load factor.')
with st.expander('Lihat metodologi & tabel KPI bulanan'):
    view = m[['month_key', 'flight_records', 'eligible_arrivals', 'on_time_arrivals', 'on_time_pct', 'cancellation_pct', 'diversion_pct', 'avg_arrival_delay_signed_min']].copy()
    view.columns = ['Periode', 'Penerbangan', 'Kedatangan eligible', 'Tepat waktu', 'On-time (%)', 'Cancellation (%)', 'Diversion (%)', 'Avg delay (menit)']
    view['Periode'] = view['Periode'].map(month_label)
    visible_cols = dataframe_with_controls(view, key_prefix='overview_table')
    download_csv(view, 'reinusa_executive_kpi.csv', key='dl_overview', visible_columns=visible_cols)
