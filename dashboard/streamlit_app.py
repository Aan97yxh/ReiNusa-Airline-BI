from pathlib import Path

import streamlit as st

from data import FULL_MONTHS, period_label, read_dim_airline, read_mart
from ui import CSS, empty_period_state

st.set_page_config(
    page_title='ReiNusa | Aviation Intelligence',
    page_icon='✈️',
    layout='wide',
    initial_sidebar_state='expanded',
)
st.markdown(CSS, unsafe_allow_html=True)

assets_dir = Path(__file__).resolve().parent / 'assets'
logo_path = assets_dir / 'reinusa_wordmark_light.png'
if not logo_path.exists():
    logo_path = assets_dir / 'reinusa_wordmark.png'
st.logo(str(logo_path), size='large')

pages = [
    st.Page('pages/overview.py', title='Ringkasan Kinerja', icon=':material/monitoring:', default=True),
    st.Page('pages/delays.py', title='Analisis Keterlambatan', icon=':material/schedule:'),
    st.Page('pages/routes.py', title='Eksplorasi Rute', icon=':material/flight_takeoff:'),
    st.Page('pages/capacity.py', title='Penumpang & Kapasitas', icon=':material/airline_seat_recline_normal:'),
    st.Page('pages/glossary.py', title='Panduan & Glosarium', icon=':material/menu_book:'),
]

pg = st.navigation(pages)

with st.sidebar:
    try:
        m = read_mart('v_otp_monthly')
        _airline = read_dim_airline()
        available = sorted(m.month_key.astype(int).tolist())
    except Exception as exc:
        st.error('Koneksi PostgreSQL/Data Mart gagal. Periksa file .env dan akses schema mart/dw.')
        st.caption(f'{type(exc).__name__}: {exc}')
        st.stop()

    st.session_state['available_months'] = available

    def reset_month_filter():
        st.session_state['selected_months'] = available.copy()

    st.markdown('<div class="rn-sb-label">Filter Periode Global</div>', unsafe_allow_html=True)
    st.caption(f'Cakupan data: {period_label(available)}')

    st.multiselect(
        'Periode analisis',
        options=available,
        default=available,
        format_func=lambda x: FULL_MONTHS.get(x, str(x)),
        key='selected_months',
        placeholder='Pilih minimal satu bulan...',
        help='Filter ini berlaku serentak untuk seluruh halaman analisis.',
    )

    c_reset, c_refresh = st.columns(2, gap='small')
    with c_reset:
        st.button(
            'Reset',
            icon=':material/restart_alt:',
            on_click=reset_month_filter,
            use_container_width=True,
            help='Kembalikan pilihan ke seluruh bulan tersedia.',
        )
    with c_refresh:
        if st.button(
            'Segarkan',
            icon=':material/refresh:',
            use_container_width=True,
            help='Muat ulang cache data dari PostgreSQL Data Mart.',
        ):
            read_mart.clear()
            read_dim_airline.clear()
            st.rerun()

    st.divider()
    st.caption('BTS TranStats → PostgreSQL → Data Mart')
    st.caption('Studi kasus ReiNusa Airlines · Data historis publik.')

if not st.session_state.get('selected_months') and pg.title != 'Panduan & Glosarium':
    empty_period_state(reset_month_filter)
    st.stop()

pg.run()
