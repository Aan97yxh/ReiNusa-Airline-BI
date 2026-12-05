import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from airline_compare import show_airline_comparison
from data import (
    get_airport_coordinates,
    period_label,
    plot_config,
    ratio,
    read_dim_airline,
    read_dim_airport,
    read_mart,
    selected_months,
    style_plot,
)
from route_network import render_route_map
from ui import (
    BLUE,
    NAVY,
    ORANGE,
    TEAL,
    dataframe_with_controls,
    download_csv,
    explain,
    filter_bar_header,
    fmt_int,
    format_airline_option,
    hero,
    insight_panel,
    render_flip_kpi_row,
    section,
    val,
)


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


months = selected_months()
active_period = period_label(months)

hero(
    '03 / Analisis Jaringan Penerbangan',
    'Eksplorasi Rute & Maskapai',
    'Telusuri rute tersibuk, sorot jalur pada peta jaringan, atau bandingkan dua maskapai pada rute dan bulan yang sama.',
    period=active_period,
)

d = read_mart('v_airline_route_monthly_otp')
d = d[d.month_key.isin(months)].copy()
if d.empty:
    st.info('Tidak ada data rute pada periode ini.')
    st.stop()

airline_dim = read_dim_airline()[['airline_key', 'airline_code', 'airline_name']].drop_duplicates()
d = d.merge(airline_dim, on='airline_key', how='left', suffixes=('', '_dim'))
d['airline_display'] = d.apply(lambda r: format_airline_option(r.get('airline_code'), r.get('airline_name')), axis=1)
carrier_options = sorted(d.airline_display.dropna().unique().tolist())

# Consistent Pill Tabs matching Analisis Keterlambatan & Penumpang & Kapasitas!
tab_explore, tab_compare = st.tabs([
    ':material/map: Jelajahi Rute',
    ':material/compare_arrows: Bandingkan Maskapai',
])

with tab_explore:
    with st.container(border=True):
        filter_bar_header('Filter Eksplorasi Rute', active_period)
        control_row_1 = st.columns([1.5, 1, 1.15], gap='medium')
        with control_row_1[0]:
            carrier_display = st.selectbox('Maskapai', carrier_options, key='route_carrier')
        with control_row_1[1]:
            limit = st.slider('Jumlah rute ditampilkan', 5, 30, 12, 1)
        with control_row_1[2]:
            metric = st.selectbox(
                'Urutkan berdasarkan',
                ['Volume penerbangan', 'Ketepatan kedatangan (%)'],
                help='Ketepatan kedatangan menggunakan denominator kedatangan eligible.',
            )

        control_row_2 = st.columns([1.25, 1.15, 1], gap='medium')
        with control_row_2[0]:
            route_query = st.text_input(
                'Cari bandara atau rute',
                placeholder='Misal: DFW, LAX, atau DFW → LAX',
                help='Ketik kode bandara (misal DFW) untuk menampilkan semua rute yang melewati bandara tersebut.',
            )
        with control_row_2[1]:
            min_flights = st.slider('Minimal volume penerbangan', 10, 500, 50, 10)
        with control_row_2[2]:
            map_limit = st.slider('Jumlah rute di peta', 5, 20, 12, 1)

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
    if metric == 'Ketepatan kedatangan (%)':
        rank_df = rank_df[(rank_df.flights >= min_flights) & (rank_df.eligible > 0)].sort_values(['on_time_pct', 'flights'], ascending=[False, False])
    else:
        rank_df = rank_df[rank_df.flights >= min_flights].sort_values(['flights', 'on_time_pct'], ascending=[False, False])
    rank_df = rank_df.head(limit).copy()

    if rank_df.empty:
        st.info('Tidak ada rute yang memenuhi kombinasi filter saat ini. Coba turunkan batas minimal volume atau ubah kata pencarian.')
    else:
        selected_code = carrier_display.split(' — ')[0]
        selected_name = carrier_display.split(' — ', 1)[1] if ' — ' in carrier_display else carrier_display
        route_ot = f'{ratio(rank_df.on_time.sum(), rank_df.eligible.sum()):.2f}%' if rank_df.eligible.sum() else 'N/A'

        render_flip_kpi_row([
            {
                'label': 'Maskapai dipilih',
                'value': selected_code,
                'explanation': f'Maskapai aktif: {selected_name}. Ganti maskapai pada kotak Filter Eksplorasi Rute di atas.',
                'accent': NAVY,
                'sub': selected_name[:30],
            },
            {
                'label': 'Rute ditampilkan',
                'value': str(len(rank_df)),
                'explanation': 'Jumlah rute berarah (A → B terpisah dari B → A) yang lolos batas minimal volume dan filter pencarian.',
                'accent': BLUE,
            },
            {
                'label': 'Ketepatan rute terpilih',
                'value': route_ot,
                'explanation': 'Total kedatangan tepat waktu ÷ total kedatangan eligible dari seluruh rute yang tampil pada peringkat saat ini.',
                'accent': TEAL,
            },
        ])

        highest = rank_df.loc[rank_df.flights.idxmax()]
        insight_panel(
            'Ringkasan Rute Terpilih',
            [(
                'Rute dengan volume terbesar',
                f'Rute {val(highest.route)} mencatat volume tertinggi dengan {val(f"{fmt_int(highest.flights)} penerbangan")} '
                f'dan ketepatan kedatangan {val(f"{highest.on_time_pct:.2f}%" if pd.notna(highest.on_time_pct) else "N/A")}.',
            )],
            footer='Rute bersifat berarah (A → B berbeda dengan B → A). Panjang batang menunjukkan volume; warna & label ujung menunjukkan ketepatan (%).',
        )

        section('Peringkat rute', 'Perbandingan performa rute')
        sort_col = 'on_time_pct' if metric == 'Ketepatan kedatangan (%)' else 'flights'
        plot_df = rank_df.sort_values(sort_col).copy()
        max_fl = float(plot_df['flights'].max()) if not plot_df.empty else 1.0
        bar_texts = [f' {v:.1f}%' if pd.notna(v) else ' N/A' for v in plot_df['on_time_pct']]

        route_scale = [
            [0.0, '#F26A21'],
            [0.5, '#38BDF8'],
            [1.0, '#0D9488'],
        ]

        f = go.Figure(go.Bar(
            x=plot_df['flights'],
            y=plot_df['route'],
            orientation='h',
            text=bar_texts,
            textposition='outside',
            textfont=dict(color='#0B2545', size=11, family='Manrope, sans-serif'),
            cliponaxis=False,
            marker=dict(
                color=plot_df['on_time_pct'],
                colorscale=route_scale,
                cmin=60,
                cmax=95,
                colorbar=dict(
                    title=dict(text='Ketepatan (%)', side='top', font=dict(color='#334155', size=11)),
                    tickfont=dict(color='#475569', size=11),
                    thickness=13,
                    len=0.78,
                    x=1.01,
                ),
            ),
            customdata=plot_df[['on_time_pct', 'cancelled']].to_numpy(),
            hovertemplate='<b>%{y}</b><br>Penerbangan: <b>%{x:,}</b><br>Ketepatan: <b>%{customdata[0]:.2f}%</b><br>Dibatalkan: %{customdata[1]:,.0f}<extra></extra>',
        ))
        f.update_layout(bargap=0.30, showlegend=False)
        f.update_xaxes(title='Jumlah penerbangan', range=[0, max_fl * 1.18])
        f.update_yaxes(title='', automargin=True)
        chart_h = max(410, len(plot_df) * 34 + 120)
        f = style_plot(f, chart_h)
        # Generous right margin so 'Ketepatan (%)' colorbar title never clips!
        f.update_layout(margin=dict(l=24, r=128, t=28, b=52))
        st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_route_leaderboard'))

        section(
            'Peta jaringan rute',
            'Visualisasi koneksi rute interaktif',
            'Pilih rute untuk menyorot jalurnya. Efek cahaya hanya ilustrasi arah koneksi, bukan posisi pesawat atau lintasan GPS.',
        )
        airport_dim = read_dim_airport()
        coord_df = get_airport_coordinates()
        map_source = build_route_map_dataframe(rank_df.head(map_limit), airport_dim, coord_df)

        if map_source.empty:
            st.warning('Koordinat bandara tidak tersedia pada rute ini. Grafik peringkat dan tabel tetap dapat digunakan.')
        else:
            def airport_label(code, airport_name, city_name):
                location = str(city_name).strip() if pd.notna(city_name) else ''
                airport = str(airport_name).strip() if pd.notna(airport_name) else ''
                place = location or airport
                return f'{code} ({place})' if place else str(code)

            map_source = map_source.copy()
            map_source['route_label'] = map_source.apply(
                lambda x: f"{airport_label(x.origin_airport_code, x.origin_airport_name, x.origin_city_name)} → "
                          f"{airport_label(x.dest_airport_code, x.dest_airport_name, x.dest_city_name)}",
                axis=1,
            )
            choices = map_source['route_label'].tolist()

            with st.container(border=True):
                m_left, m_right = st.columns([2.2, 1], vertical_alignment='bottom')
                with m_left:
                    chosen = st.selectbox(
                        'Sorot rute pada peta',
                        choices,
                        key='route_highlight',
                        help='Pilih pasangan bandara asal–tujuan untuk melihat sorotan jalur dan statistik spesifiknya.',
                    )
                with m_right:
                    moving = st.toggle(
                        'Efek cahaya jalur',
                        value=True,
                        help='Animasi garis bergerak sepanjang rute terpilih. Dapat dimatikan kapan saja.',
                    )

            target = map_source[map_source.route_label == chosen].iloc[0]
            render_flip_kpi_row([
                {
                    'label': 'Penerbangan pada rute',
                    'value': fmt_int(target.flights),
                    'explanation': 'Total catatan penerbangan OTP untuk rute sorotan ini pada periode terpilih.',
                    'accent': NAVY,
                },
                {
                    'label': 'Ketepatan kedatangan',
                    'value': f'{target.on_time_pct:.2f}%' if pd.notna(target.on_time_pct) else 'N/A',
                    'explanation': 'Persentase kedatangan tepat waktu (≤ 14 menit) dari kedatangan eligible di rute ini.',
                    'accent': TEAL,
                },
                {
                    'label': 'Pembatalan',
                    'value': fmt_int(target.cancelled),
                    'explanation': 'Jumlah penerbangan yang dibatalkan pada rute sorotan selama periode aktif.',
                    'accent': ORANGE,
                },
            ], compact=True)

            render_route_map(map_source, chosen, motion=moving)

        explain(
            'Apa arti kedatangan eligible dan rute berarah?',
            'Kedatangan eligible (eligible arrivals) adalah penerbangan yang tidak dibatalkan, tidak dialihkan, dan memiliki nilai keterlambatan kedatangan yang dapat dinilai. '
            'Rute bersifat berarah artinya penerbangan DFW → LAX dihitung terpisah dari LAX → DFW.',
        )

        with st.expander('Tabel rincian rute & ekspor CSV', expanded=False):
            result = rank_df[['route', 'flights', 'eligible', 'on_time', 'on_time_pct', 'cancelled', 'cancel_pct']].copy()
            result.columns = ['Rute', 'Penerbangan', 'Kedatangan eligible', 'Tepat waktu', 'Ketepatan (%)', 'Dibatalkan', 'Pembatalan (%)']
            result['Ketepatan (%)'] = result['Ketepatan (%)'].round(2)
            result['Pembatalan (%)'] = result['Pembatalan (%)'].round(2)
            visible_cols = dataframe_with_controls(result, key_prefix='routes_table')
            download_csv(result, f'reinusa_routes_{selected_code}.csv', key='dl_routes', visible_columns=visible_cols)
            st.caption('Sumber: mart.v_airline_route_monthly_otp · Koordinat peta: lookup offline airportsdata.')

with tab_compare:
    show_airline_comparison(d, airline_dim)
