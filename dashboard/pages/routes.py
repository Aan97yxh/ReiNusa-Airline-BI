import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data import (
    get_airport_coordinates,
    plot_config,
    ratio,
    read_dim_airline,
    read_dim_airport,
    read_mart,
    selected_months,
    style_plot,
)
from ui import explain, insight, dataframe_with_controls, download_csv, fmt_int, format_airline_option, hero, note, section
from route_network import render_route_map
from airline_compare import show_airline_comparison


def _cancel_pct(cancelled, flights):
    return 100.0 * float(cancelled) / float(flights) if float(flights) else 0.0


def build_route_map_dataframe(s: pd.DataFrame, airport_dim: pd.DataFrame, coord_df: pd.DataFrame) -> pd.DataFrame:
    origin_cols = airport_dim[['airport_code', 'airport_name', 'city_name', 'state_code']].drop_duplicates().rename(
        columns={'airport_code': 'origin_airport_code', 'airport_name': 'origin_airport_name', 'city_name': 'origin_city_name', 'state_code': 'origin_state_code'}
    )
    dest_cols = airport_dim[['airport_code', 'airport_name', 'city_name', 'state_code']].drop_duplicates().rename(
        columns={'airport_code': 'dest_airport_code', 'airport_name': 'dest_airport_name', 'city_name': 'dest_city_name', 'state_code': 'dest_state_code'}
    )
    origin_coords = coord_df.rename(columns={'airport_code': 'origin_airport_code', 'lat': 'origin_lat', 'lon': 'origin_lon'})
    dest_coords = coord_df.rename(columns={'airport_code': 'dest_airport_code', 'lat': 'dest_lat', 'lon': 'dest_lon'})

    merged = s.merge(origin_cols, on='origin_airport_code', how='left')
    merged = merged.merge(dest_cols, on='dest_airport_code', how='left')
    merged = merged.merge(origin_coords[['origin_airport_code', 'origin_lat', 'origin_lon']], on='origin_airport_code', how='left')
    merged = merged.merge(dest_coords[['dest_airport_code', 'dest_lat', 'dest_lon']], on='dest_airport_code', how='left')
    merged = merged.dropna(subset=['origin_lat', 'origin_lon', 'dest_lat', 'dest_lon']).copy()
    return merged


hero('03 / Analisis jaringan penerbangan', 'Eksplorasi Rute & Maskapai', 'Jelajahi rute paling sibuk, sorot jalur penerbangan, atau bandingkan kinerja dua maskapai pada rute yang sama')
d = read_mart('v_airline_route_monthly_otp')
d = d[d.month_key.isin(selected_months())].copy()
if d.empty:
    st.info('Tidak ada data.')
    st.stop()

airline_dim = read_dim_airline()[['airline_key', 'airline_code', 'airline_name']].drop_duplicates()
d = d.merge(airline_dim, on='airline_key', how='left', suffixes=('', '_dim'))
d['airline_display'] = d.apply(lambda r: format_airline_option(r.get('airline_code'), r.get('airline_name')), axis=1)
carrier_options = sorted(d.airline_display.dropna().unique().tolist())

mode = st.radio('Mode eksplorasi', ['Jelajahi Rute', 'Bandingkan Maskapai'],
                horizontal=True, key='route_mode',
                help='Jelajahi jaringan rute satu maskapai atau bandingkan dua maskapai pada rute dan bulan yang sama.')
if mode == 'Bandingkan Maskapai':
    show_airline_comparison(d, airline_dim)
    st.stop()


# Route controls
control_row_1 = st.columns([1.5, 1, 1.15])
with control_row_1[0]:
    carrier_display = st.selectbox('Maskapai', carrier_options)
with control_row_1[1]:
    limit = st.slider('Jumlah rute', 5, 30, 12, 1)
with control_row_1[2]:
    metric = st.selectbox('Urutkan berdasarkan', ['Volume penerbangan', 'On-time rate'], help='On-time rate memakai denominator eligible arrivals')

control_row_2 = st.columns([1.2, 1.2, 1])
with control_row_2[0]:
    route_query = st.text_input('Cari bandara atau rute', placeholder='Misal: DFW, LAX, atau DFW → LAX', help='Pencarian ini menyaring pasangan bandara berdasarkan kode asal/tujuan. Masukkan DFW untuk semua rute melalui bandara tersebut.')
with control_row_2[1]:
    min_flights = st.slider('Minimal volume penerbangan', 10, 500, 50, 10)
with control_row_2[2]:
    map_limit = st.slider('Rute pada peta', 5, 20, 12, 1)

filtered = d[d.airline_display == carrier_display].copy()
filtered = filtered.groupby(
    ['route_key', 'origin_airport_code', 'dest_airport_code', 'airline_display'],
    dropna=False,
    as_index=False,
).agg(
    flights=('flight_records', 'sum'),
    eligible=('eligible_arrivals', 'sum'),
    on_time=('on_time_arrivals', 'sum'),
    cancelled=('cancelled_records', 'sum'),
)
filtered = filtered[filtered.flights > 0].copy()
filtered['route'] = filtered.origin_airport_code.fillna('?') + ' → ' + filtered.dest_airport_code.fillna('?')
filtered['on_time_pct'] = [ratio(o, e) for o, e in zip(filtered.on_time, filtered.eligible)]
filtered['cancel_pct'] = [_cancel_pct(c, f) for c, f in zip(filtered.cancelled, filtered.flights)]

if route_query:
    q = route_query.strip().upper()
    filtered = filtered[filtered['route'].str.upper().str.contains(q, na=False)]

rank_df = filtered.copy()
if metric == 'On-time rate':
    rank_df = rank_df[(rank_df.flights >= min_flights) & (rank_df.eligible > 0)].sort_values(['on_time_pct', 'flights'], ascending=[False, False])
else:
    rank_df = rank_df[rank_df.flights >= min_flights].sort_values(['flights', 'on_time_pct'], ascending=[False, False])
rank_df = rank_df.head(limit).copy()

if rank_df.empty:
    st.info('Tidak ada rute memenuhi pilihan filter.')
    st.stop()

# KPI row
selected_code = carrier_display.split(' — ')[0]
k = st.columns(3)
k[0].metric('Maskapai dipilih', selected_code, help='Kode maskapai yang sedang difilter. Nama lengkap tersedia pada dropdown Maskapai.')
k[1].metric('Rute ditampilkan', len(rank_df), help='Jumlah rute berarah yang lolos filter dan batas ranking saat ini.')
k[2].metric('Ketepatan rute terpilih', f'{ratio(rank_df.on_time.sum(), rank_df.eligible.sum()):.2f}%' if rank_df.eligible.sum() else 'N/A', help='Total kedatangan tepat waktu pada rute terpilih dibagi total kedatangan eligible pada rute tersebut.')
note('Rute bersifat berarah (A → B berbeda dari B → A). Persentase gabungan dihitung dari jumlah pembilang dan penyebut, bukan rata-rata antar-rute.')

with st.expander('💡 Insight dan panduan rute', expanded=True):
    highest = rank_df.loc[rank_df.flights.idxmax()]
    insight('Rute dengan volume paling besar pada pilihan saat ini', f"{highest.route} memiliki {fmt_int(highest.flights)} record OTP. Pilih rute pada peta untuk menyorot jalurnya.")
    st.caption('Cara membaca: panjang batang = volume penerbangan; warna = persentase On-time. Rute A → B berbeda dari B → A.')
explain('Apa itu eligible arrivals?', 'Penerbangan yang tidak dibatalkan, tidak dialihkan, dan memiliki nilai arrival delay yang dapat dievaluasi. Rasio On-time memakai denominator ini, bukan seluruh penerbangan.')

section('Route leaderboard', 'Perbandingan performa rute')
f = px.bar(
    rank_df.sort_values('flights'),
    x='flights', y='route', color='on_time_pct', orientation='h', range_color=[0, 100],
    color_continuous_scale=['#FF947B', '#F5D28B', '#39DDD1'],
    labels={'flights': 'Jumlah penerbangan', 'route': 'Rute', 'on_time_pct': 'On-time (%)'},
)
f.update_traces(
    hovertemplate='%{y}<br>Penerbangan: %{x:,}<br>On-time: %{marker.color:.2f}%<br>Cancelled: %{customdata[0]:,.0f}<extra></extra>',
    customdata=rank_df.sort_values('flights')[['cancelled']].to_numpy(),
)
st.plotly_chart(style_plot(f, max(390, limit * 30 + 150)), use_container_width=True, config=plot_config('reinusa_route_leaderboard'))

section('Network view', 'Peta jaringan rute interaktif')
st.caption('Pilih rute untuk menyorot jalurnya. Efek cahaya bergerak otomatis sepanjang koneksi terpilih; ini bukan rekaman posisi pesawat atau durasi perjalanan.')
airport_dim = read_dim_airport()
coord_df = get_airport_coordinates()
map_source = build_route_map_dataframe(rank_df.head(map_limit), airport_dim, coord_df)
if map_source.empty:
    st.warning('Koordinat bandara tidak tersedia pada rute ini. Peringkat dan tabel tetap bisa digunakan.')
else:
    def airport_label(code, airport_name, city_name):
        import pandas as pd
        location = str(city_name).strip() if pd.notna(city_name) else ''
        airport = str(airport_name).strip() if pd.notna(airport_name) else ''
        place = location or airport
        return f'{code} ({place})' if place else str(code)

    map_source = map_source.copy()
    map_source['route_label'] = map_source.apply(lambda x:
        f"{airport_label(x.origin_airport_code,x.origin_airport_name,x.origin_city_name)} → "
        f"{airport_label(x.dest_airport_code,x.dest_airport_name,x.dest_city_name)}",axis=1)
    choices=map_source['route_label'].tolist()
    chosen=st.selectbox('Sorot rute pada peta',choices,key='route_highlight',help='Pilih pasangan asal–tujuan. Nama bandara berasal dari dimensi dan lookup koordinat yang tersedia.')
    moving=st.toggle('Efek cahaya pada jalur terpilih',value=True,help='Animasi garis bergerak otomatis. Matikan untuk menghentikan gerakan. Efek tidak menunjukkan lokasi pesawat nyata.')
    target=map_source[map_source.route_label==chosen].iloc[0]
    c1,c2,c3=st.columns(3)
    c1.metric('Penerbangan pada rute',fmt_int(target.flights))
    c2.metric('Ketepatan kedatangan',f'{target.on_time_pct:.2f}%' if pd.notna(target.on_time_pct) else 'N/A')
    c3.metric('Pembatalan',fmt_int(target.cancelled))

    # Native inline SVG map keeps route glow aligned with the airport coordinates.
    # Unlike Plotly frame animations, the light automatically flows without Play/Pause.
    render_route_map(map_source, chosen, motion=moving)
    st.caption('Jalur lain dibuat redup. Efek dapat dimatikan kapan saja dan otomatis berhenti jika perangkat meminta reduced motion. Lokasi bandara berasal dari koordinat lookup; garis merupakan ilustrasi koneksi langsung, bukan lintasan GPS.')

result = rank_df[['route', 'flights', 'eligible', 'on_time', 'on_time_pct', 'cancelled', 'cancel_pct']].copy()
result.columns = ['Rute', 'Penerbangan', 'Eligible arrivals', 'Tepat waktu', 'On-time (%)', 'Dibatalkan', 'Cancellation (%)']
result['On-time (%)'] = result['On-time (%)'].round(2)
result['Cancellation (%)'] = result['Cancellation (%)'].round(2)
visible_cols = dataframe_with_controls(result, key_prefix='routes_table')
download_csv(result, f'reinusa_routes_{selected_code}.csv', key='dl_routes', visible_columns=visible_cols)
st.caption('Sumber analisis adalah mart.v_airline_route_monthly_otp. Koordinat peta berasal dari lookup offline airportsdata; efek jalur hanyalah ilustrasi koneksi.')
