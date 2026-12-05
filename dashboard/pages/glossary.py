import html

import streamlit as st

from ui import filter_bar_header, hero, section

GLOSSARY_TERMS = [
    (
        'Operasional & OTP',
        'Ketepatan Kedatangan (On-time Arrival)',
        'On-time Rate · ArrDelay ≤ 14 menit',
        'Persentase penerbangan yang tiba tepat waktu atau terlambat kurang dari 15 menit (≤ 14 menit). Dihitung hanya dari penerbangan yang dapat dinilai (kedatangan eligible), bukan seluruh jadwal.',
    ),
    (
        'Operasional & OTP',
        'Kedatangan Eligible (Eligible Arrivals)',
        'Denominator ketepatan kedatangan',
        'Penerbangan yang benar-benar selesai mendarat di bandara tujuan (tidak dibatalkan, tidak dialihkan) dan memiliki catatan selisih waktu tiba yang lengkap.',
    ),
    (
        'Operasional & OTP',
        'Rata-rata Terlambat (Signed Arrival Delay)',
        'Avg Arrival Delay (menit)',
        'Rata-rata selisih waktu tiba dibandingkan jadwal. Nilai negatif berarti pesawat tiba lebih awal; nilai positif berarti terlambat. Nilai negatif tetap dipertahankan agar gambaran tidak bias.',
    ),
    (
        'Operasional & OTP',
        'Tingkat Pembatalan & Pengalihan',
        'Cancellation Rate · Diversion Rate',
        'Pembatalan adalah proporsi penerbangan yang batal terbang; pengalihan (diversion) adalah penerbangan yang dialihkan mendarat ke bandara lain. Keduanya dibagi seluruh catatan OTP.',
    ),
    (
        'Keterlambatan (BTS)',
        'Pesawat Sebelumnya Terlambat',
        'Late Aircraft Delay (BTS)',
        'Keterlambatan karena pesawat yang akan digunakan tiba terlambat dari rute sebelumnya, sehingga jadwal keberangkatan berikutnya ikut mundur.',
    ),
    (
        'Keterlambatan (BTS)',
        'Operasional Maskapai',
        'Carrier Delay (BTS)',
        'Keterlambatan akibat kendala dalam kendali maskapai, seperti pergantian kru, perawatan pesawat, pemuatan bagasi, atau persiapan kabin.',
    ),
    (
        'Keterlambatan (BTS)',
        'Sistem & Lalu Lintas Udara',
        'National Aviation System (NAS) Delay',
        'Keterlambatan terkait kepadatan ruang udara, pengaturan kontrol lalu lintas udara (ATC), kapasitas landasan, atau kondisi operasional bandara.',
    ),
    (
        'Keterlambatan (BTS)',
        'Cuaca & Keamanan',
        'Weather Delay · Security Delay (BTS)',
        'Cuaca mencakup kondisi cuaca ekstrem yang membatasi operasi terbang. Keamanan mencakup keterlambatan akibat prosedur atau insiden keamanan bandara/pesawat.',
    ),
    (
        'Keterlambatan (BTS)',
        'Baris Penyebab vs Penerbangan Unik',
        'Cause Rows ≠ Unique Flights',
        'Satu penerbangan yang terlambat dapat memiliki lebih dari satu penyebab sekaligus (misal 20 menit cuaca + 15 menit operasional). Karena itu, jumlah baris penyebab tidak sama dengan jumlah penerbangan unik.',
    ),
    (
        'Rute & Perbandingan',
        'Rute Berarah (Directional Route)',
        'A → B berbeda dengan B → A',
        'Arah penerbangan dihitung terpisah. Misalnya rute DFW → LAX dianalisis terpisah dari LAX → DFW karena kondisi jadwal, angin, dan kepadatan bandara asal/tujuan berbeda.',
    ),
    (
        'Rute & Perbandingan',
        'Perbandingan Setara (Matched Route-Month)',
        'Mode Bandingkan Maskapai',
        'Dua maskapai hanya dibandingkan pada pasangan rute berarah dan bulan yang sama-sama mereka layani, sehingga perbandingan lebih adil dan tidak mencampur rute yang tidak saling bersinggungan.',
    ),
    (
        'Kapasitas & T-100',
        'Sumber OTP vs Sumber T-100',
        'Dua cakupan data berbeda',
        'OTP (On-Time Performance) mencatat keandalan ketepatan tiap penerbangan domestik utama. T-100 mencatat agregat bulanan penumpang, kursi, kargo, kelas layanan, dan tipe pesawat. Keduanya sengaja tidak digabung per penerbangan.',
    ),
    (
        'Kapasitas & T-100',
        'Rasio Penumpang/Kursi (Passenger/Seat Proxy)',
        'SUM(Penumpang) ÷ SUM(Kursi)',
        'Perbandingan total penumpang terhadap total kursi yang tersedia khusus layanan penumpang (kelas F dan L) dengan kursi > 0. Ini adalah proxy agregat, bukan load factor resmi berbasis jarak (passenger-miles).',
    ),
    (
        'Kapasitas & T-100',
        'Kelas Layanan T-100 (F, G, L, P)',
        'Terjadwal vs Nonjadwal · Penumpang vs Kargo',
        'F = Penumpang/kargo terjadwal; G = Kargo terjadwal (all-cargo); L = Penumpang/kargo nonjadwal (charter); P = Kargo nonjadwal. Jumlah kursi 0 pada kelas G/P adalah hal normal.',
    ),
    (
        'Kapasitas & T-100',
        'Terjadwal vs Terlaksana (T-100)',
        'Scheduled vs Performed ≠ Pembatalan',
        'Pada T-100, jumlah keberangkatan terlaksana bisa lebih besar dari terjadwal karena adanya penerbangan tambahan di luar jadwal. Selisihnya tidak boleh ditafsirkan sebagai tingkat pembatalan.',
    ),
    (
        'Kualitas Data',
        'Kombinasi Ter-flag (Anomali Durasi)',
        'Mode Tanpa Anomali vs Mentah',
        'Beberapa kombinasi agregat T-100 memiliki nilai durasi terbang/pintu-ke-pintu yang mencurigakan sehingga diberi tanda (flag). Saat mode tersaring dipilih, durasinya dikecualikan tanpa menghapus jumlah penumpang, kursi, atau kargo.',
    ),
]

hero(
    '05 / Bantuan & Referensi',
    'Panduan & Glosarium',
    'Panduan ringkas cara membaca dashboard dan kamus istilah penerbangan yang tertata rapi per kategori.',
)

tab_guide, tab_terms = st.tabs([
    ':material/rocket_launch: Panduan & Peta Halaman',
    ':material/menu_book: Kamus Istilah (16)',
])

with tab_guide:
    section('Mulai cepat', '3 langkah menggunakan dashboard')
    s1, s2, s3 = st.columns(3, gap='medium')
    steps = [
        (
            'Langkah 01',
            'Atur Periode Global di Sidebar',
            'Pilih satu atau beberapa bulan pada filter Periode analisis di sebelah kiri. Pilihan ini otomatis diterapkan ke semua halaman.',
        ),
        (
            'Langkah 02',
            'Klik Kartu KPI untuk Membaliknya',
            'Setiap kartu KPI dapat diklik (animasi balik 3D) untuk membaca arti indikatornya langsung tanpa perlu berpindah halaman.',
        ),
        (
            'Langkah 03',
            'Gunakan Tab & Unduh Data',
            'Pilih tombol tab untuk berpindah fokus analisis. Tabel rincian dan ekspor CSV tersedia rapi di bagian bawah tiap halaman.',
        ),
    ]
    for col, (step_no, title, body) in zip([s1, s2, s3], steps):
        with col:
            st.markdown(
                f'<div class="rn-guide-card">'
                f'<div class="rn-guide-step">{html.escape(step_no)}</div>'
                f'<div class="rn-guide-title">{html.escape(title)}</div>'
                f'<p class="rn-guide-body">{html.escape(body)}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )

    section('Peta halaman', 'Apa yang bisa dicari di setiap halaman?')
    p1, p2, p3, p4 = st.columns(4, gap='medium')
    page_cards = [
        (
            '01 / Ringkasan',
            'Ringkasan Kinerja',
            'Pantau angka utama operasional (jumlah penerbangan, ketepatan, pembatalan, pengalihan) dan tren harian.',
            'pages/overview.py',
            ':material/monitoring:',
        ),
        (
            '02 / Keterlambatan',
            'Analisis Keterlambatan',
            'Lihat penyebab keterlambatan paling dominan (5 kategori BTS), tren bulanan, kalender harian, dan pola per jam.',
            'pages/delays.py',
            ':material/schedule:',
        ),
        (
            '03 / Rute',
            'Eksplorasi Rute',
            'Jelajahi rute tersibuk satu maskapai di peta interaktif, atau bandingkan dua maskapai pada rute & bulan yang sama.',
            'pages/routes.py',
            ':material/flight_takeoff:',
        ),
        (
            '04 / Kapasitas',
            'Penumpang & Kapasitas',
            'Cek jumlah penumpang vs kursi, kualitas data durasi (anomali), serta rincian kelas layanan dan tipe pesawat.',
            'pages/capacity.py',
            ':material/airline_seat_recline_normal:',
        ),
    ]
    for col, (kicker, title, desc, target, ico) in zip([p1, p2, p3, p4], page_cards):
        with col:
            st.markdown(
                f'<div class="rn-guide-card">'
                f'<div class="rn-guide-step">{html.escape(kicker)}</div>'
                f'<div class="rn-guide-title">{html.escape(title)}</div>'
                f'<p class="rn-guide-body">{html.escape(desc)}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.page_link(target, label=f'Buka {title}', icon=ico, use_container_width=True)

    section('Transparansi metodologi', 'Prinsip perhitungan dan sumber data')
    with st.expander('Ringkasan aturan bisnis Data Warehouse & Data Mart', expanded=False):
        st.markdown("""
- **Sumber Data:** Dataset publik Bureau of Transportation Statistics (BTS TranStats) Amerika Serikat yang diolah ke Data Warehouse PostgreSQL dan disajikan lewat view `mart.*`.
- **Perhitungan Rasio Agregat:** Semua persentase gabungan dihitung dari `SUM(pembilang) / SUM(penyebut)`, bukan rata-rata sederhana dari persentase bulanan atau per rute.
- **Pemisahan Grain:** Data operasional per penerbangan (OTP) tidak digabung langsung dengan data kapasitas bulanan (T-100) untuk menghindari duplikasi hitungan.
- **Sifat Analisis:** Seluruh insight pada dashboard bersifat deskriptif berdasarkan filter aktif dan tidak mengklaim hubungan sebab-akibat kausal.
""")

with tab_terms:
    categories = [
        'Operasional & OTP',
        'Keterlambatan (BTS)',
        'Rute & Perbandingan',
        'Kapasitas & T-100',
        'Kualitas Data',
        'Semua (16)',
    ]
    with st.container(border=True):
        filter_bar_header('Cari & Saring Istilah', f'{len(GLOSSARY_TERMS)} istilah · ketik untuk mencari lintas kategori', badge_prefix='')
        query = st.text_input(
            'Cari istilah atau kata kunci',
            placeholder='Misal: eligible, T-100, kelas F, anomali, late aircraft...',
            key='glossary_search',
        )
        chosen_cat = st.segmented_control(
            'Pilih kategori istilah',
            options=categories,
            default='Operasional & OTP',
            selection_mode='single',
            key='glossary_cat_seg',
        )
        if not chosen_cat:
            chosen_cat = 'Operasional & OTP'

    q_clean = query.strip().lower()
    if q_clean:
        # Searching searches across ALL 16 terms immediately so users never miss a match!
        filtered_terms = [
            item for item in GLOSSARY_TERMS
            if q_clean in item[1].lower() or q_clean in item[2].lower() or q_clean in item[3].lower()
        ]
        st.caption(f'Menampilkan **{len(filtered_terms)}** hasil pencarian di seluruh kategori untuk kata kunci *"{query.strip()}"*.')
    elif chosen_cat == 'Semua (16)':
        filtered_terms = GLOSSARY_TERMS
    else:
        filtered_terms = [item for item in GLOSSARY_TERMS if item[0] == chosen_cat]

    if not filtered_terms:
        st.info('Tidak ada istilah yang cocok dengan kata kunci tersebut. Coba kata kunci lain atau hapus pencarian.')
    else:
        left_col, right_col = st.columns(2, gap='medium')
        for idx, (cat, term, alias, definition) in enumerate(filtered_terms):
            target_col = left_col if idx % 2 == 0 else right_col
            with target_col:
                st.markdown(
                    f'<div class="rn-glossary-card">'
                    f'<div class="rn-glossary-cat">{html.escape(cat)}</div>'
                    f'<div class="rn-glossary-term">{html.escape(term)}</div>'
                    f'<div class="rn-glossary-alias">{html.escape(alias)}</div>'
                    f'<p class="rn-glossary-def">{html.escape(definition)}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
