"""Flight activity calendar and selected-day hourly detail for available months."""
from __future__ import annotations

import calendar
from datetime import date

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import read_mart, plot_config, selected_months, style_plot, ratio
from ui import section, download_csv, dataframe_with_controls

DAY_NAMES = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']
from data import ID_MONTH_NAMES as MONTH_NAMES
METRICS = {
    'Jumlah penerbangan': ('flight_records', 'Penerbangan', 'cyan'),
    'Ketepatan kedatangan (%)': ('on_time_pct', 'On-time (%)', 'green_good'),
    'Rata-rata delay keberangkatan (menit)': ('dep_delay_avg', 'Delay rata-rata (menit)', 'red_bad'),
    'Tingkat pembatalan (%)': ('cancel_pct', 'Pembatalan (%)', 'red_bad'),
}

COLORS = {
    'cyan': [[0,'#153149'],[.25,'#205775'],[.5,'#1D86A5'],[.75,'#1AB3C3'],[1,'#4BE3D5']],
    'green_good': [[0,'#D95A5F'],[.25,'#E79A59'],[.5,'#E5C75B'],[.75,'#95D18C'],[1,'#2FBF95']],
    'red_bad': [[0,'#2FBF95'],[.25,'#91CE8E'],[.5,'#E5C75B'],[.75,'#E89559'],[1,'#DB5C5E']],
}


def _aggregate(df, keys):
    fields = ['flight_records','cancelled_records','eligible_arrivals','on_time_arrivals', 'sum_dep_delay_signed','count_dep_delay']
    g = df.groupby(keys, as_index=False)[fields].sum()
    g['on_time_pct'] = [ratio(a,b) for a,b in zip(g.on_time_arrivals,g.eligible_arrivals)]
    g['cancel_pct'] = [ratio(a,b) for a,b in zip(g.cancelled_records,g.flight_records)]
    g['dep_delay_avg'] = [float(a)/float(b) if b else None for a,b in zip(g.sum_dep_delay_signed,g.count_dep_delay)]
    return g


def show_calendar(chosen_airline_code: str | None, airline_dim: pd.DataFrame):
    section('Flight activity calendar', 'Kalender aktivitas dan keterlambatan')
    st.caption('Warna menunjukkan besar kecilnya indikator, bukan penyebab keterlambatan. Klik pemilih tanggal di bawah kalender untuk melihat pola keberangkatan per jam.')
    try:
        daily = read_mart('v_otp_calendar_airline').copy()
        hourly = read_mart('v_otp_hourly_airline').copy()
    except Exception as exc:
        st.error('Data Mart kalender belum tersedia. Jalankan sql/19_create_temporal_mart.sql sekali di PostgreSQL, lalu klik Segarkan data.')
        with st.expander('Rincian teknis'):
            st.code(str(exc))
        return

    # Filter exact airline identifier (numeric surrogate), not a matching code substring.
    if chosen_airline_code:
        airline_map = airline_dim[['airline_key','airline_code']].drop_duplicates()
        matching = airline_map[airline_map.airline_code == chosen_airline_code]
        if matching.empty:
            st.info('Maskapai tidak ditemukan dalam dimensi.')
            return
        active_keys = set(matching.airline_key.astype(int).tolist())
        daily = daily[daily.airline_key.astype(int).isin(active_keys)]
        hourly = hourly[hourly.airline_key.astype(int).isin(active_keys)]

    allowed = sorted(int(m) for m in selected_months())
    left,right = st.columns([1,1.5])
    with left:
        month_key = st.selectbox('Bulan pada kalender',allowed,format_func=lambda m: f'{MONTH_NAMES[m%100]} {m//100}',key='calendar_month')
    with right:
        metric_name = st.selectbox('Warna berdasarkan indikator',list(METRICS),key='calendar_metric',help='Volume tinggi tidak selalu buruk. Skala warna mengikuti arah baik/buruk dari indikator.')
    field,unit,palette = METRICS[metric_name]
    month_daily = daily[daily.month_key.astype(int)==month_key].copy()
    if month_daily.empty:
        st.info('Tidak ada penerbangan pada bulan dan maskapai terpilih.')
        return
    month_daily['full_date'] = pd.to_datetime(month_daily['full_date'])
    by_date = _aggregate(month_daily,['full_date']).set_index('full_date')
    year,month = divmod(month_key,100)
    days = calendar.monthrange(year,month)[1]
    week_grid = calendar.monthcalendar(year,month)
    # Use exactly six rows for all months; chart does not jump when switching.
    while len(week_grid) < 6:
        week_grid.append([0] * 7)
    z = []
    text = []
    h = []
    valid_values=[]
    for week in week_grid:
        row=[]; rowtext=[]; rowhover=[]
        for day in week:
            when=pd.Timestamp(date(year,month,day)) if day else None
            if when is not None and when in by_date.index:
                item=by_date.loc[when]
                val=item[field]
                if pd.notna(val): valid_values.append(float(val))
                row.append(float(val) if pd.notna(val) else None)
                rowtext.append(f'<b>{day}</b><br>{int(val):,}' if field=='flight_records' else f'<b>{day}</b><br>{float(val):.1f}' if pd.notna(val) else f'<b>{day}</b><br>—')
                rowhover.append(f'{when:%d %b %Y}<br>{metric_name}: {val:.2f}' if pd.notna(val) else f'{when:%d %b %Y}<br>Data tidak cukup')
            else:
                row.append(None);rowtext.append('');rowhover.append('')
        z.append(row);text.append(rowtext);h.append(rowhover)
    if not valid_values:
        st.info('Tidak ada data cukup untuk menghitung metrik ini. Coba indikator lain.')
        return
    # Hold the color scale fixed across all months available in the selected
    # period and airline, rather than re-normalizing at every month switch.
    # This makes identical values visually comparable between months.
    scale_df = _aggregate(daily[daily.month_key.astype(int).isin(allowed)], ['full_date'])
    scale_values = pd.to_numeric(scale_df[field], errors='coerce').dropna()
    if scale_values.empty:
        lo, hi = min(valid_values), max(valid_values)
    else:
        lo, hi = float(scale_values.min()), float(scale_values.max())
    if lo == hi:
        hi = lo + 1
    if palette in ('red_bad', 'green_good'):
        if field in ('on_time_pct', 'cancel_pct'):
            lo = min(0.0, lo)
            hi = max(100.0 if field == 'on_time_pct' else hi, hi)

    fig=go.Figure(go.Heatmap(
        z=z, x=DAY_NAMES, y=[f'Pekan {i+1}' for i in range(len(week_grid))],
        text=text, texttemplate='%{text}',textfont=dict(size=13,color='#F3FBFF'),
        customdata=h, hovertemplate='%{customdata}<extra></extra>',
        colorscale=COLORS[palette], zmin=lo,zmax=hi,
        xgap=5,ygap=5,
        colorbar=dict(title=dict(text=unit,side='top'), thickness=13,len=.70, y=0.5, x=1.005),
        hoverongaps=False,
    ))
    fig.update_yaxes(autorange='reversed',title='',showgrid=False)
    fig.update_xaxes(title='',side='top',showgrid=False)
    fig = style_plot(fig, 500)
    fig.update_layout(
        height=500,
        margin=dict(l=12, r=105, t=32, b=16),
        autosize=True,
    )
    fig.update_yaxes(range=[5.5, -0.5], fixedrange=True, dtick=1)
    fig.update_xaxes(fixedrange=True)
    st.plotly_chart(fig, use_container_width=True, config=plot_config())
    st.caption('Skala warna tetap untuk bulan-bulan terpilih agar dapat dibandingkan. Kotak kosong = tanggal di luar bulan. Tanpa data yang memenuhi denominator, sel dapat tidak memiliki angka. Angka pada setiap kotak dihitung dari seluruh penerbangan yang lolos filter.')

    with st.container():
        day_choices=list(range(1,days+1))
        selected_day=st.selectbox('Pilih tanggal untuk detail per jam',day_choices,
            format_func=lambda d: f'{DAY_NAMES[date(year,month,d).weekday()]}, {d} {MONTH_NAMES[month]} {year}',
            key=f'calendar_day_{month_key}')
        chosen_date=date(year,month,selected_day)
        detail_key=year*10000+month*100+selected_day
        today=by_date.loc[pd.Timestamp(chosen_date)] if pd.Timestamp(chosen_date) in by_date.index else None
        if today is not None:
            cards=st.columns(4)
            cards[0].metric('Penerbangan',f"{int(today.flight_records):,}")
            cards[1].metric('Ketepatan kedatangan',f"{today.on_time_pct:.2f}%" if pd.notna(today.on_time_pct) else 'N/A')
            cards[2].metric('Rata-rata delay berangkat',f"{today.dep_delay_avg:.2f} mnt" if pd.notna(today.dep_delay_avg) else 'N/A')
            cards[3].metric('Dibatalkan',f"{int(today.cancelled_records):,}")
        day_hour=hourly[hourly.flight_date_key.astype(int)==detail_key].copy()
        if day_hour.empty:
            st.info('Tidak ada data per jam pada tanggal tersebut.')
            return
        hour_aggr=_aggregate(day_hour,['scheduled_hour']).set_index('scheduled_hour').reindex(range(24))
        hdf=hour_aggr.reset_index().rename(columns={'index':'scheduled_hour'})
        hdf['Pukul']=hdf.scheduled_hour.map(lambda x:f'{int(x):02d}:00')
        hdf['Penerbangan']=hdf.flight_records.fillna(0).astype(int)
        hdf['Ketepatan (%)']=pd.to_numeric(hdf.on_time_pct,errors='coerce')
        hdf['Delay rata-rata (menit)']=pd.to_numeric(hdf.dep_delay_avg,errors='coerce')
        a,b=st.columns([1.5,1])
        with a:
            st.markdown('**Jumlah penerbangan menurut jam keberangkatan terjadwal**')
            chart=go.Figure(go.Bar(x=hdf['Pukul'],y=hdf['Penerbangan'],marker_color='#39DDD1',hovertemplate='Pukul %{x}<br>%{y:,} penerbangan<extra></extra>'))
            chart.update_xaxes(tickangle=-45)
            st.plotly_chart(style_plot(chart,330),use_container_width=True,config=plot_config())
        with b:
            st.markdown('**Rata-rata keterlambatan keberangkatan**')
            chart=go.Figure(go.Scatter(x=hdf['Pukul'],y=hdf['Delay rata-rata (menit)'],mode='lines+markers',line=dict(color='#F4A261',width=2),marker=dict(size=5),connectgaps=False,hovertemplate='Pukul %{x}<br>%{y:.2f} menit<extra></extra>'))
            chart.update_xaxes(tickangle=-45)
            st.plotly_chart(style_plot(chart,330),use_container_width=True,config=plot_config())
        unknown=int(day_hour.loc[day_hour.scheduled_hour==-1,'flight_records'].sum())
        if unknown:
            st.caption(f'{unknown:,} penerbangan tidak memiliki jam terjadwal yang terpetakan; tetap dihitung dalam kalender harian tetapi tidak ditempatkan pada grafik jam.')
        st.caption('Jam menggunakan waktu keberangkatan terjadwal setempat pada masing-masing bandara, bukan satu zona waktu nasional. Karena itu perbandingan antarwilayah menunjukkan pola jam lokal.')
        view=by_date.reset_index()[['full_date','flight_records','on_time_pct','dep_delay_avg','cancel_pct']].copy()
        view.columns=['Tanggal','Penerbangan','Ketepatan (%)','Rata-rata delay keberangkatan (menit)','Pembatalan (%)']
        visible=dataframe_with_controls(view,key_prefix=f'flight_calendar_{chosen_airline_code or "all"}')
        download_csv(view,f'reinusa_calendar_{month_key}.csv',visible_columns=visible,key='dl_calendar')
