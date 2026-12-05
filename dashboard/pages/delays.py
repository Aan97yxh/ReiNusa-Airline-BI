import html

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data import period_label, plot_config, read_dim_airline, read_mart, selected_months, style_plot
from flight_calendar import show_calendar
from ui import (
    DELAY_HELP,
    DELAY_ORDER_COLORS,
    NAVY,
    ORANGE,
    TEAL,
    dataframe_with_controls,
    delay_label_id,
    download_csv,
    filter_bar_header,
    fmt_compact,
    fmt_int,
    format_airline_option,
    hero,
    insight_panel,
    month_label,
    note,
    render_flip_kpi_row,
    section,
    val,
)

months = selected_months()
active_period = period_label(months)

hero(
    '02 / Analisis Keterlambatan',
    'Analisis Keterlambatan',
    'Kenali kategori yang paling banyak menyumbang durasi keterlambatan serta pola harian dan jam keberangkatan.',
    period=active_period,
)

d = read_mart('v_delay_cause_monthly')
d = d[d.month_key.isin(months)].copy()
if d.empty:
    st.info('Tidak ada data keterlambatan pada periode ini.')
    st.stop()

airline_dim = read_dim_airline()[['airline_key', 'airline_code', 'airline_name']].drop_duplicates()
d = d.merge(airline_dim, on='airline_key', how='left')
d['airline_display'] = d.apply(lambda r: format_airline_option(r.get('airline_code'), r.get('airline_name')), axis=1)
options = ['Semua maskapai'] + sorted(d.airline_display.dropna().unique().tolist())

with st.container(border=True):
    filter_bar_header('Filter Analisis Keterlambatan', active_period)
    chosen = st.selectbox(
        'Pilih maskapai',
        options,
        key='delays_airline_filter',
        help='Saring penyebab keterlambatan dan kalender aktivitas untuk satu maskapai tertentu atau seluruh maskapai.',
    )

if chosen != 'Semua maskapai':
    d = d[d.airline_display == chosen]
if d.empty:
    st.info('Tidak ada catatan penyebab keterlambatan positif pada filter ini.')
    st.stop()

d['delay_label_id'] = d.delay_name.map(delay_label_id)

a = d.groupby(['delay_code', 'delay_name', 'delay_label_id'], as_index=False).agg(
    cause_rows=('cause_rows', 'sum'),
    minutes=('total_cause_minutes', 'sum'),
)
a['minutes'] = a.minutes.astype(float)
minutes = float(a.minutes.sum())
rows = int(a.cause_rows.sum())

render_flip_kpi_row([
    {
        'label': 'Baris penyebab positif',
        'value': fmt_int(rows),
        'explanation': 'Jumlah pasangan penerbangan–kategori penyebab dengan durasi > 0. Satu penerbangan bisa tercatat di lebih dari satu kategori.',
        'accent': NAVY,
    },
    {
        'label': 'Total menit penyebab',
        'value': fmt_int(minutes),
        'explanation': 'Jumlah seluruh menit dari 5 kategori penyebab keterlambatan BTS pada filter aktif. Tidak otomatis sama dengan arrival delay.',
        'accent': TEAL,
    },
    {
        'label': 'Kategori aktif',
        'value': f'{len(a)}/5',
        'explanation': 'Jumlah kategori penyebab keterlambatan BTS yang tercatat aktif pada pilihan periode dan maskapai saat ini.',
        'accent': ORANGE,
    },
])

leader = a.loc[a.minutes.idxmax()]
share = (float(leader.minutes) / minutes * 100) if minutes else 0.0
insight_panel(
    'Ringkasan Penyebab Keterlambatan',
    [(
        'Kontribusi durasi terbesar',
        f'Kategori {val(leader.delay_label_id)} menyumbang {val(f"{fmt_int(leader.minutes)} menit")} '
        f'atau {val(f"{share:.1f}%")} dari total menit penyebab pada pilihan saat ini '
        f'(istilah BTS: <em>{html.escape(str(leader.delay_name))}</em>).',
    )],
    footer='Dominan berdasarkan total menit, bukan jumlah penerbangan unik. Pilih tab di bawah untuk berpindah ke Kalender & Pola per Jam.',
)

tab_causes, tab_calendar = st.tabs([
    ':material/bar_chart: Penyebab & Tren Bulanan',
    ':material/calendar_month: Kalender & Pola per Jam',
])

with tab_causes:
    section(
        'Penyebab & tren keterlambatan',
        'Kategori paling dominan dan komposisi per bulan',
        'Bandingkan kontribusi total tiap kategori (kiri) bersama perubahan komposisinya antarbulan (kanan).',
    )

    left, right = st.columns([1.15, 1], gap='medium')
    with left:
        st.markdown('**Kategori yang paling dominan**')
        z = a.sort_values('minutes').copy()
        z['angka_formatted'] = z.minutes.map(lambda x: f'{float(x):,.0f}'.replace(',', '.'))
        z['share_pct'] = z.minutes.map(lambda x: (float(x) / minutes * 100.0) if minutes else 0.0)
        z['share_text'] = z['share_pct'].map(lambda p: f'{p:.1f}%')
        z['bar_label'] = [f' {fmt_compact(m)} ({p:.1f}%)' for m, p in zip(z['minutes'], z['share_pct'])]
        max_min = float(z['minutes'].max()) if not z.empty else 1.0
        bar_colors = [DELAY_ORDER_COLORS.get(lbl, '#0D9488') for lbl in z['delay_label_id']]

        f_dom = go.Figure(go.Bar(
            x=z['minutes'],
            y=z['delay_label_id'],
            orientation='h',
            marker_color=bar_colors,
            text=z['bar_label'],
            textposition='outside',
            textfont=dict(color='#0B2545', size=11, family='Manrope, sans-serif'),
            cliponaxis=False,
            customdata=z[['angka_formatted', 'delay_name', 'share_text']].to_numpy(),
            hovertemplate='<b>%{y}</b><br>BTS: %{customdata[1]}<br><b>%{customdata[0]} menit</b> (%{customdata[2]})<extra></extra>',
        ))
        f_dom.update_layout(showlegend=False, hovermode='closest', bargap=0.36)
        f_dom.update_xaxes(title='Total menit keterlambatan', range=[0, max_min * 1.42])
        f_dom.update_yaxes(title='', automargin=True)
        f_dom = style_plot(f_dom, 410)
        f_dom.update_layout(margin=dict(l=18, r=76, t=28, b=52))
        st.plotly_chart(f_dom, use_container_width=True, config=plot_config('reinusa_delay_dominant'))

    with right:
        st.markdown('**Komposisi menit keterlambatan per bulan**')
        month_data = d.groupby(['month_key', 'delay_label_id'], as_index=False).agg(minutes=('total_cause_minutes', 'sum'))
        month_data['Bulan'] = month_data.month_key.map(month_label)
        ordered_labels = [lbl for lbl in DELAY_ORDER_COLORS if lbl in set(month_data['delay_label_id'])]

        f_mon = px.bar(
            month_data,
            x='Bulan',
            y='minutes',
            color='delay_label_id',
            barmode='stack',
            category_orders={'delay_label_id': ordered_labels},
            color_discrete_map=DELAY_ORDER_COLORS,
        )
        f_mon.update_traces(hovertemplate='%{fullData.name}: <b>%{y:,.0f} mnt</b><extra></extra>')
        f_mon.update_layout(hovermode='x unified', bargap=0.46, legend_title_text='')
        f_mon.update_yaxes(title='Menit penyebab')
        f_mon.update_xaxes(title='Bulan')
        f_mon = style_plot(f_mon, 410)
        f_mon.update_layout(
            margin=dict(l=52, r=18, t=76, b=52),
            legend=dict(
                orientation='h',
                y=1.03,
                yanchor='bottom',
                x=0,
                font=dict(size=11, color='#334155'),
                bgcolor='rgba(0,0,0,0)',
                tracegroupgap=4,
            ),
        )
        st.plotly_chart(f_mon, use_container_width=True, config=plot_config('reinusa_delay_monthly'))

    note('Baris penyebab ≠ jumlah penerbangan unik: satu penerbangan dapat memiliki beberapa jenis penyebab, dan total menit penyebab tidak otomatis sama dengan arrival delay. Persentase di ujung batang kiri menunjukkan porsi total menit.')

    with st.expander('ⓘ  Kenali 5 kategori penyebab keterlambatan (BTS)', expanded=False):
        st.caption('Definisi berikut mengacu pada kategori resmi Bureau of Transportation Statistics (BTS).')
        for category, (simple, description) in DELAY_HELP.items():
            st.markdown(
                '<div class="rn-delay-meaning">'
                f'<div class="rn-delay-meaning-title">{html.escape(simple)}</div>'
                f'<div class="rn-delay-meaning-sub">Istilah BTS: {html.escape(category)}</div>'
                f'<div class="rn-delay-meaning-description">{html.escape(description)}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

    with st.expander('Tabel rincian penyebab & ekspor CSV', expanded=False):
        result = a[['delay_label_id', 'delay_name', 'cause_rows', 'minutes']].sort_values('minutes', ascending=False).copy()
        result['Porsi (%)'] = (result['minutes'] / minutes * 100.0).round(2) if minutes else 0.0
        result.columns = ['Penyebab', 'Istilah BTS', 'Baris penyebab', 'Total menit', 'Porsi (%)']
        visible_cols = dataframe_with_controls(
            result,
            key_prefix='delay_table',
            default_columns=['Penyebab', 'Baris penyebab', 'Total menit', 'Porsi (%)'],
        )
        download_csv(result, 'reinusa_delay_causes.csv', key='dl_delay', visible_columns=visible_cols)

with tab_calendar:
    show_calendar(None if chosen == 'Semua maskapai' else chosen.split(' — ')[0], airline_dim)
