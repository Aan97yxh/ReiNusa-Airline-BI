"""Flight activity calendar and selected-day hourly detail (Aviation Daylight v2.3)."""
from __future__ import annotations

import calendar
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data import ID_MONTH_NAMES as MONTH_NAMES
from data import period_label, plot_config, ratio, read_mart, selected_months, style_plot
from ui import BLUE, NAVY, ORANGE, TEAL, dataframe_with_controls, download_csv, filter_bar_header, render_flip_kpi_row, section

DAY_NAMES = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']
METRICS = {
    'Jumlah penerbangan': ('flight_records', 'Penerbangan', 'cyan'),
    'Ketepatan kedatangan (%)': ('on_time_pct', 'On-time (%)', 'green_good'),
    'Rata-rata delay keberangkatan (menit)': ('dep_delay_avg', 'Delay (mnt)', 'red_bad'),
    'Tingkat pembatalan (%)': ('cancel_pct', 'Batal (%)', 'red_bad'),
}

COLORS = {
    'cyan': [[0, '#E6F4FA'], [.25, '#BDE3F5'], [.5, '#86CCF0'], [.75, '#56B2E3'], [1, '#3898D0']],
    'green_good': [[0, '#FCA5A5'], [.25, '#FDBA74'], [.5, '#FDE68A'], [.75, '#A7F3D0'], [1, '#5EEAD4']],
    'red_bad': [[0, '#5EEAD4'], [.25, '#A7F3D0'], [.5, '#FDE68A'], [.75, '#FDBA74'], [1, '#FCA5A5']],
}


def _aggregate(df, keys):
    fields = ['flight_records', 'cancelled_records', 'eligible_arrivals', 'on_time_arrivals', 'sum_dep_delay_signed', 'count_dep_delay']
    g = df.groupby(keys, as_index=False)[fields].sum()
    g['on_time_pct'] = [ratio(a, b) for a, b in zip(g.on_time_arrivals, g.eligible_arrivals)]
    g['cancel_pct'] = [ratio(a, b) for a, b in zip(g.cancelled_records, g.flight_records)]
    g['dep_delay_avg'] = [float(a) / float(b) if b else None for a, b in zip(g.sum_dep_delay_signed, g.count_dep_delay)]
    return g


def show_calendar(chosen_airline_code: str | None, airline_dim: pd.DataFrame):
    section(
        'Kalender aktivitas penerbangan',
        'Pola harian dan sebaran per jam',
        'Warna menunjukkan intensitas indikator harian, bukan penyebab keterlambatan. Pilih tanggal di bawah kalender untuk melihat pola keberangkatan per jam.',
    )
    try:
        daily = read_mart('v_otp_calendar_airline').copy()
        hourly = read_mart('v_otp_hourly_airline').copy()
    except Exception as exc:
        st.error('Data Mart kalender belum tersedia. Jalankan sql/19_create_temporal_mart.sql sekali di PostgreSQL, lalu klik Segarkan di sidebar.')
        with st.expander('Rincian teknis'):
            st.code(str(exc))
        return

    if chosen_airline_code:
        airline_map = airline_dim[['airline_key', 'airline_code']].drop_duplicates()
        matching = airline_map[airline_map.airline_code == chosen_airline_code]
        if matching.empty:
            st.info('Maskapai tidak ditemukan dalam dimensi.')
            return
        active_keys = set(matching.airline_key.astype(int).tolist())
        daily = daily[daily.airline_key.astype(int).isin(active_keys)]
        hourly = hourly[hourly.airline_key.astype(int).isin(active_keys)]

    allowed = sorted(int(m) for m in selected_months())
    with st.container(border=True):
        filter_bar_header('Pengaturan Kalender', period_label(allowed))
        left, right = st.columns([1, 1.5], gap='medium')
        with left:
            month_key = st.selectbox(
                'Bulan pada kalender',
                allowed,
                format_func=lambda m: f'{MONTH_NAMES[m % 100]} {m // 100}',
                key='calendar_month',
            )
        with right:
            metric_name = st.selectbox(
                'Warna berdasarkan indikator',
                list(METRICS),
                key='calendar_metric',
                help='Volume tinggi tidak selalu buruk. Skala warna mengikuti arah baik/buruk indikator.',
            )

    field, unit, palette = METRICS[metric_name]
    month_daily = daily[daily.month_key.astype(int) == month_key].copy()
    if month_daily.empty:
        st.info('Tidak ada penerbangan pada bulan dan maskapai terpilih.')
        return

    month_daily['full_date'] = pd.to_datetime(month_daily['full_date'])
    by_date = _aggregate(month_daily, ['full_date']).set_index('full_date')
    year, month = divmod(month_key, 100)
    days = calendar.monthrange(year, month)[1]
    week_grid = calendar.monthcalendar(year, month)
    while len(week_grid) < 6:
        week_grid.append([0] * 7)

    z, text, h, valid_values = [], [], [], []
    for week in week_grid:
        row, rowtext, rowhover = [], [], []
        for day in week:
            when = pd.Timestamp(date(year, month, day)) if day else None
            if when is not None and when in by_date.index:
                item = by_date.loc[when]
                val_num = item[field]
                if pd.notna(val_num):
                    valid_values.append(float(val_num))
                row.append(float(val_num) if pd.notna(val_num) else None)
                rowtext.append(
                    f'<b>{day}</b><br>{int(val_num):,}' if field == 'flight_records'
                    else f'<b>{day}</b><br>{float(val_num):.1f}' if pd.notna(val_num)
                    else f'<b>{day}</b><br>—'
                )
                rowhover.append(
                    f'<b>{when:%d %b %Y}</b><br>{metric_name}: <b>{val_num:,.2f}</b>' if pd.notna(val_num)
                    else f'<b>{when:%d %b %Y}</b><br>Data tidak cukup'
                )
            else:
                row.append(None)
                rowtext.append('')
                rowhover.append('')
        z.append(row)
        text.append(rowtext)
        h.append(rowhover)

    if not valid_values:
        st.info('Tidak ada data cukup untuk menghitung metrik ini. Coba indikator lain.')
        return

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

    fig = go.Figure(go.Heatmap(
        z=z,
        x=DAY_NAMES,
        y=[f'Pekan {i + 1}' for i in range(len(week_grid))],
        text=text,
        texttemplate='%{text}',
        textfont=dict(size=13, color='#0F172A', family='DM Sans, sans-serif'),
        customdata=h,
        hovertemplate='%{customdata}<extra></extra>',
        colorscale=COLORS[palette],
        zmin=lo,
        zmax=hi,
        xgap=6,
        ygap=6,
        colorbar=dict(
            title=dict(text=unit, side='top', font=dict(color='#334155', size=11)),
            tickfont=dict(color='#475569', size=11),
            thickness=13,
            len=0.72,
            y=0.5,
            x=1.01,
        ),
        hoverongaps=False,
    ))
    fig.update_yaxes(autorange='reversed', title='', showgrid=False)
    fig.update_xaxes(title='', side='top', showgrid=False)
    fig = style_plot(fig, 480)
    fig.update_layout(height=480, margin=dict(l=16, r=128, t=34, b=16), autosize=True)
    fig.update_yaxes(range=[5.5, -0.5], fixedrange=True, dtick=1)
    fig.update_xaxes(fixedrange=True)
    st.plotly_chart(fig, use_container_width=True, config=plot_config())
    st.caption('Skala warna dijaga tetap antarbulan dalam periode terpilih agar perbandingan konsisten. Sel kosong menandakan tanggal di luar bulan.')

    section('Detail per jam', 'Pola keberangkatan pada tanggal terpilih')
    with st.container(border=True):
        day_choices = list(range(1, days + 1))
        selected_day = st.selectbox(
            'Pilih tanggal untuk detail per jam',
            day_choices,
            format_func=lambda d: f'{DAY_NAMES[date(year, month, d).weekday()]}, {d} {MONTH_NAMES[month]} {year}',
            key=f'calendar_day_{month_key}',
        )

    chosen_date = date(year, month, selected_day)
    detail_key = year * 10000 + month * 100 + selected_day
    today = by_date.loc[pd.Timestamp(chosen_date)] if pd.Timestamp(chosen_date) in by_date.index else None
    if today is not None:
        render_flip_kpi_row([
            {
                'label': 'Penerbangan',
                'value': f'{int(today.flight_records):,}',
                'explanation': 'Total catatan penerbangan OTP pada tanggal terpilih sesuai filter maskapai aktif.',
                'accent': NAVY,
            },
            {
                'label': 'Ketepatan kedatangan',
                'value': f'{today.on_time_pct:.2f}%' if pd.notna(today.on_time_pct) else 'N/A',
                'explanation': 'Persentase kedatangan tepat waktu (≤ 14 menit) dari seluruh kedatangan eligible pada tanggal ini.',
                'accent': TEAL,
            },
            {
                'label': 'Rata-rata delay berangkat',
                'value': f'{today.dep_delay_avg:.2f} mnt' if pd.notna(today.dep_delay_avg) else 'N/A',
                'explanation': 'Rata-rata selisih waktu keberangkatan (signed departure delay) di tanggal terpilih.',
                'accent': ORANGE,
            },
            {
                'label': 'Dibatalkan',
                'value': f'{int(today.cancelled_records):,}',
                'explanation': 'Jumlah penerbangan yang dibatalkan pada tanggal terpilih.',
                'accent': BLUE,
            },
        ], compact=True)

    day_hour = hourly[hourly.flight_date_key.astype(int) == detail_key].copy()
    if day_hour.empty:
        st.info('Tidak ada data per jam pada tanggal tersebut.')
        return

    hour_aggr = _aggregate(day_hour, ['scheduled_hour']).set_index('scheduled_hour').reindex(range(24))
    hdf = hour_aggr.reset_index().rename(columns={'index': 'scheduled_hour'})
    hdf['Pukul'] = hdf.scheduled_hour.map(lambda x: f'{int(x):02d}:00')
    hdf['Penerbangan'] = hdf.flight_records.fillna(0).astype(int)
    hdf['Ketepatan (%)'] = pd.to_numeric(hdf.on_time_pct, errors='coerce')
    hdf['Delay rata-rata (menit)'] = pd.to_numeric(hdf.dep_delay_avg, errors='coerce')

    a, b = st.columns([1.45, 1], gap='medium')
    with a:
        st.markdown('**Jumlah penerbangan menurut jam keberangkatan terjadwal**')
        chart = go.Figure(go.Bar(
            x=hdf['Pukul'],
            y=hdf['Penerbangan'],
            marker_color='#0D9488',
            hovertemplate='<b>Pukul %{x}</b><br>%{y:,} penerbangan<extra></extra>',
        ))
        chart.update_layout(bargap=0.28)
        chart.update_xaxes(tickangle=-45)
        chart.update_yaxes(title='Penerbangan')
        st.plotly_chart(style_plot(chart, 335), use_container_width=True, config=plot_config())
    with b:
        st.markdown('**Rata-rata keterlambatan keberangkatan**')
        chart = go.Figure(go.Scatter(
            x=hdf['Pukul'],
            y=hdf['Delay rata-rata (menit)'],
            mode='lines+markers',
            line=dict(color='#F26A21', width=2.5),
            marker=dict(size=6, color='#F26A21'),
            connectgaps=False,
            hovertemplate='<b>Pukul %{x}</b><br>%{y:.2f} menit<extra></extra>',
        ))
        chart.update_xaxes(tickangle=-45)
        chart.update_yaxes(title='Menit')
        st.plotly_chart(style_plot(chart, 335), use_container_width=True, config=plot_config())

    unknown = int(day_hour.loc[day_hour.scheduled_hour == -1, 'flight_records'].sum())
    if unknown:
        st.caption(f'{unknown:,} penerbangan tidak memiliki jam terjadwal yang terpetakan; tetap masuk hitungan harian namun tidak ditempatkan pada grafik jam.')
    st.caption('Jam mengikuti waktu keberangkatan terjadwal setempat di masing-masing bandara.')

    with st.expander('Tabel ringkasan harian & ekspor CSV', expanded=False):
        view = by_date.reset_index()[['full_date', 'flight_records', 'on_time_pct', 'dep_delay_avg', 'cancel_pct']].copy()
        view['full_date'] = view['full_date'].dt.strftime('%Y-%m-%d')
        view['on_time_pct'] = view['on_time_pct'].round(2)
        view['dep_delay_avg'] = view['dep_delay_avg'].round(2)
        view['cancel_pct'] = view['cancel_pct'].round(2)
        view.columns = ['Tanggal', 'Penerbangan', 'Ketepatan (%)', 'Rata-rata delay berangkat (menit)', 'Pembatalan (%)']
        visible = dataframe_with_controls(view, key_prefix=f'flight_calendar_{chosen_airline_code or "all"}')
        download_csv(view, f'reinusa_calendar_{month_key}.csv', visible_columns=visible, key='dl_calendar')
