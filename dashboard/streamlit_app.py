from pathlib import Path

import streamlit as st

from data import FULL_MONTHS, period_label, read_dim_airline, read_mart
from ui import CSS, format_airline_option

st.set_page_config(
    page_title='ReiNusa | Aviation Intelligence',
    page_icon='✈️',
    layout='wide',
    initial_sidebar_state='expanded',
)
st.markdown(CSS, unsafe_allow_html=True)

# Native Streamlit logo occupies the top-left sidebar slot, ABOVE page navigation.
st.logo(str(Path(__file__).resolve().parent / 'assets' / 'reinusa_wordmark.png'), size='large')

with st.sidebar:
    try:
        m = read_mart('v_otp_monthly')
        _airline = read_dim_airline()
        available = sorted(m.month_key.astype(int).tolist())
    except Exception as exc:
        st.error('Koneksi PostgreSQL/Data Mart gagal. Periksa file .env dan akses schema mart/dw.')
        st.caption(f'{type(exc).__name__}: {exc}')
        st.stop()

    st.caption(f'Data tersedia: {period_label(available)}')

    def reset_month_filter():
        st.session_state['selected_months'] = available.copy()

    st.multiselect(
        'Periode analisis',
        options=available,
        default=available,
        format_func=lambda x: FULL_MONTHS.get(x, str(x)),
        key='selected_months',
        help='Filter ini berlaku pada seluruh halaman dashboard.',
    )
    st.button('↺ Reset periode (semua bulan)', on_click=reset_month_filter, use_container_width=True,
              help='Mengembalikan filter ke seluruh bulan yang saat ini tersedia di Data Mart.')
    if not st.session_state.selected_months:
        st.warning('Pilih minimal satu bulan untuk melihat data.')
        st.stop()

    with st.expander('Panduan cepat', expanded=False):
        st.write(
            '1) Pilih bulan di sidebar.\n'
            '2) Buka halaman Executive, Delay, Route, atau Capacity.\n'
            '3) Gunakan filter maskapai/rute pada halaman terkait.\n'
            '4) Untuk tabel, atur **Kolom ditampilkan** lalu gunakan **Reset kolom** bila perlu.\n'
            '5) Gunakan tombol ekspor untuk mengunduh CSV.'
        )

    with st.expander('Mulai di sini · panduan 4 halaman', expanded=False):
        st.markdown(
            '**1. Ringkasan Kinerja:** lihat kinerja penerbangan.\n\n'
            '**2. Analisis Keterlambatan:** cari kategori keterlambatan yang paling dominan.\n\n'
            '**3. Eksplorasi Rute:** pilih maskapai dan amati sorotan rute pada peta.\n\n'
            '**4. Penumpang & Kapasitas:** bandingkan penumpang, kursi, kelas layanan, dan tipe pesawat.\n\n'
            'Tanda **ⓘ** menjelaskan istilah. Saat mengunduh, tombol *Ekspor kolom tampil* mengikuti pilihan kolom tabel.'
        )

    if st.button('↻ Segarkan data', use_container_width=True):
        read_mart.clear()
        read_dim_airline.clear()
        st.rerun()

    st.divider()
    st.caption('BTS TranStats → PostgreSQL → Data Mart')
    st.caption(f'Studi kasus ReiNusa; **bukan** data internal maskapai. Data tersedia: {period_label(available)}.')

pages = [
    st.Page('pages/overview.py', title='Ringkasan Kinerja', icon='📊', default=True),
    st.Page('pages/delays.py', title='Analisis Keterlambatan', icon='⏱️'),
    st.Page('pages/routes.py', title='Eksplorasi Rute', icon='🛫'),
    st.Page('pages/capacity.py', title='Penumpang & Kapasitas', icon='🧳'),
]
st.navigation(pages).run()
