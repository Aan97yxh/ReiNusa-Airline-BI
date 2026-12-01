import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data import plot_config, read_dim_airline, read_mart, selected_months, style_plot
from ui import insight, dataframe_with_controls, download_csv, fmt_int, format_airline_option, hero, month_label, note, section
from flight_calendar import show_calendar

# Deskripsi ringkas tiap kategori BTS; informasi bantu, bukan penetapan penyebab baru.
# Referensi: https://www.bts.gov/topics/airlines-and-airports/understanding-reporting-causes-flight-delays-and-cancellations
DELAY_HELP = {
    'Late Aircraft Delay': (
        'Pesawat sebelumnya terlambat',
        'Pesawat yang dipakai penerbangan ini tiba terlambat dari penerbangan sebelumnya, sehingga keberangkatan berikutnya ikut tertunda.'
    ),
    'Carrier Delay': (
        'Operasional maskapai',
        'Keterlambatan terkait kegiatan dalam kendali maskapai, misalnya penanganan kru, pemeliharaan pesawat, bagasi, atau persiapan penerbangan.'
    ),
    'National Aviation System Delay': (
        'Sistem dan lalu lintas udara',
        'Keterlambatan terkait sistem penerbangan nasional, misalnya kepadatan lalu lintas, pengaturan penerbangan, atau kondisi operasi bandara.'
    ),
    'Weather Delay': (
        'Cuaca',
        'Keterlambatan karena kondisi cuaca signifikan yang menghambat atau membatasi operasi penerbangan.'
    ),
    'Security Delay': (
        'Keamanan',
        'Keterlambatan karena prosedur atau kejadian keamanan yang memengaruhi operasi penerbangan.'
    ),
}

hero('02 / Analisis keterlambatan', 'Analisis Keterlambatan', 'Apa yang paling sering berkontribusi pada durasi keterlambatan penerbangan?')
d = read_mart('v_delay_cause_monthly')
d = d[d.month_key.isin(selected_months())].copy()
if d.empty:
    st.info('Tidak ada data pada periode ini.')
    st.stop()

airline_dim = read_dim_airline()[['airline_key', 'airline_code', 'airline_name']].drop_duplicates()
d = d.merge(airline_dim, on='airline_key', how='left')
d['airline_display'] = d.apply(lambda r: format_airline_option(r.get('airline_code'), r.get('airline_name')), axis=1)

options = ['Semua maskapai'] + sorted(d.airline_display.dropna().unique().tolist())
chosen = st.selectbox('Filter maskapai', options)
if chosen != 'Semua maskapai':
    d = d[d.airline_display == chosen]
if d.empty:
    st.info('Tidak ada catatan penyebab positif pada filter ini.')
    st.stop()

a = d.groupby(['delay_code', 'delay_name'], as_index=False).agg(cause_rows=('cause_rows', 'sum'), minutes=('total_cause_minutes', 'sum'))
a['minutes'] = a.minutes.astype(float)
minutes = float(a.minutes.sum())
rows = int(a.cause_rows.sum())
k = st.columns(3)
k[0].metric('Baris penyebab positif', fmt_int(rows), help='Jumlah pasangan penerbangan–kategori penyebab yang memiliki durasi positif. Tidak sama dengan jumlah penerbangan unik.')
k[1].metric('Total menit penyebab', fmt_int(minutes), help='Penjumlahan durasi dari lima kategori penyebab positif BTS. Bukan total ArrDelay secara langsung.')
k[2].metric('Kategori aktif', f'{len(a)}/5', help='Jumlah kategori penyebab dengan catatan positif pada filter saat ini; maksimum lima kategori.')
note('Baris penyebab ≠ jumlah penerbangan unik: satu penerbangan dapat memiliki beberapa jenis penyebab. Total menit penyebab juga tidak otomatis sama dengan arrival delay.')

with st.expander('💡 Insight penyebab keterlambatan', expanded=True):
    leader = a.loc[a.minutes.idxmax()]
    share = (float(leader.minutes) / minutes * 100) if minutes else 0.0
    insight('Kontribusi durasi terbesar', f"{leader.delay_name} memiliki {fmt_int(leader.minutes)} menit atau {share:.1f}% dari total menit kategori positif pada pilihan saat ini.")
    st.caption('Dominan menurut jumlah menit, bukan jumlah penerbangan unik; ini tidak membuktikan penyebab operasional lain.')
section('Penyebab keterlambatan', 'Penyebab yang paling dominan')
left, right = st.columns([1.6, 1], gap='medium')
with left:
    z = a.sort_values('minutes').copy()
    z['nama_ringkas'] = z.delay_name.map(lambda name: DELAY_HELP.get(name, (name, ''))[0])
    z['angka_formatted'] = z.minutes.map(lambda x: f'{float(x):,.0f}'.replace(',', '.'))
    f = px.bar(z, x='minutes', y='nama_ringkas', orientation='h', color='minutes',
               color_continuous_scale=['#246381', '#38D3CA'])
    f.update_layout(coloraxis_showscale=False, hovermode='closest')
    f.update_traces(
        customdata=z[['angka_formatted', 'delay_name']].to_numpy(),
        hovertemplate='<b>%{y}</b><br>%{customdata[0]} menit<extra></extra>',
    )
    f.update_xaxes(title='Total menit keterlambatan')
    f.update_yaxes(title='', automargin=True)
    st.plotly_chart(style_plot(f, 390), use_container_width=True, config=plot_config('reinusa_delay_dominant'))
with right:
    # Five separate BTS categories. Compact native Plotly hover (no bright extra label).
    # Keep names short inside small panel; full category names remain in the legend
    # and explanations below the chart.
    pie_palette = ['#39D5CB', '#83A9FF', '#FFAC83', '#76B6D2', '#8D8AFF']
    plot_a = a.sort_values('minutes', ascending=False).reset_index(drop=True)
    short_hover = {
        'Late Aircraft Delay': 'Pesawat terlambat',
        'Carrier Delay': 'Operasional maskapai',
        'National Aviation System Delay': 'Lalu lintas udara',
        'Weather Delay': 'Cuaca',
        'Security Delay': 'Keamanan',
    }
    hover_names = plot_a.delay_name.map(lambda x: short_hover.get(x, x)).tolist()
    tooltip_numbers = [f'{float(v):,.0f}'.replace(',', '.') for v in plot_a.minutes]
    f = go.Figure(go.Pie(
        labels=hover_names,
        values=plot_a.minutes,
        customdata=tooltip_numbers,
        hole=.72,
        textinfo='none',
        hovertemplate='<b>%{label}</b><br>%{customdata} menit<br>Porsi: %{percent}<extra></extra>',
        hoverlabel=dict(bgcolor='#10273F', bordercolor='#39D5CB',
                        font=dict(color='#FFFFFF', size=11)),
        sort=False,
        showlegend=False,
        domain=dict(x=[0.16, 0.84], y=[0.08, 0.92]),
        marker=dict(colors=pie_palette, line=dict(color='#112740', width=2)),
    ))
    f.update_layout(
        showlegend=False,
        hovermode='closest',
        annotations=[dict(text='Porsi<br>menit', showarrow=False, font=dict(color='#EAF4FF', size=16))],
    )
    f = style_plot(f, 270)
    f.update_layout(margin=dict(l=22, r=22, t=16, b=16), showlegend=False, dragmode=False)
    st.plotly_chart(f, use_container_width=True, config=plot_config('reinusa_delay_share'))
    legend_rows = []
    for i, item in plot_a.iterrows():
        share_pct = float(item.minutes) / minutes * 100 if minutes else 0.0
        simple = DELAY_HELP.get(item.delay_name, (item.delay_name, ''))[0]
        tooltip = f'{item.delay_name}: {float(item.minutes):,.0f} menit'
        legend_rows.append(
            f'<div class="rn-donut-legend-row" title="{html.escape(tooltip, quote=True)}">'
            f'<span class="rn-donut-key" style="background:{pie_palette[i]}"></span>'
            f'<span>{html.escape(simple)}</span><b>{share_pct:.1f}%</b></div>'
        )
    st.markdown('<div class="rn-donut-legend">' + ''.join(legend_rows) + '</div>', unsafe_allow_html=True)
    st.caption('Persentase menunjukkan porsi total menit, bukan persentase penerbangan.')

with st.expander('ⓘ Kenali 5 penyebab keterlambatan', expanded=False):
    st.caption('Klik bagian ini untuk memahami arti setiap kategori. Semua kategori merupakan laporan BTS, bukan diagnosis dari dashboard.')
    for category, (simple, description) in DELAY_HELP.items():
        st.markdown(
            '<div class="rn-delay-meaning"><div class="rn-delay-meaning-title">'
            + html.escape(simple) + '</div><div class="rn-delay-meaning-sub">'
            + html.escape(category) + '</div><div class="rn-delay-meaning-description">'
            + html.escape(description) + '</div></div>',
            unsafe_allow_html=True,
        )
    st.caption('Sumber definisi: [Bureau of Transportation Statistics (BTS)](https://www.bts.gov/topics/airlines-and-airports/understanding-reporting-causes-flight-delays-and-cancellations).')

section('Monthly breakdown', 'Perubahan antarbulan')
month_data = d.groupby(['month_key', 'delay_name'], as_index=False).agg(minutes=('total_cause_minutes', 'sum'))
month_data['Bulan'] = month_data.month_key.map(month_label)
f = px.bar(month_data, x='Bulan', y='minutes', color='delay_name', barmode='stack', color_discrete_sequence=['#39DDD1', '#83A9FF', '#FFAC83', '#9E99FF', '#6FB5CB'])
f.update_traces(hovertemplate='<b>%{fullData.name}</b><br>%{x}<br>%{y:,.0f} menit<extra></extra>')
f.update_layout(hovermode='x unified')
f.update_yaxes(title='Menit penyebab')
f.update_layout(legend_title_text='Kategori')
st.plotly_chart(style_plot(f, 350), use_container_width=True, config=plot_config('reinusa_delay_monthly'))

# Interactive monthly calendar with per-day and per-hour exploration.
show_calendar(None if chosen == 'Semua maskapai' else chosen.split(' — ')[0], airline_dim)

result = a.rename(columns={'delay_name': 'Penyebab', 'cause_rows': 'Baris penyebab', 'minutes': 'Total menit'})[['Penyebab', 'Baris penyebab', 'Total menit']].sort_values('Total menit', ascending=False)
visible_cols = dataframe_with_controls(result, key_prefix='delay_table')
download_csv(result, 'reinusa_delay_causes.csv', key='dl_delay', visible_columns=visible_cols)
