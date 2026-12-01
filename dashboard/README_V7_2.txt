REINUSA AVIATION INTELLIGENCE — DASHBOARD v7.2
================================================
Basis: Dashboard v7.1 yang telah dijalankan di Windows pengguna.
Fokus: Visual clarity & information enhancement. Tidak ada perubahan ETL/Data Mart.

INSTALASI KE PROYEK BI_Airline
1. Hentikan proses Streamlit (Ctrl + C pada terminal).
2. Backup folder dashboard v7.1, misalnya dashboard_v7_1_backup.
3. Ekstrak ReiNusa_Dashboard_v7.2.zip.
4. Salin isi folder ReiNusa_Dashboard_v7_2/dashboard ke folder BI_Airline/dashboard.
   Sebaiknya ganti folder dashboard lama setelah melakukan backup agar file
   lama tidak tersisa dan bertabrakan dengan file versi baru.
5. Jangan mengubah BI_Airline/.env, folder sql, database, tabel fakta, staging, atau ETL.
6. Dari root proyek dengan environment (.venv) aktif, jalankan:
   python -m pip install -r dashboard/requirements-dashboard.txt
   python -m streamlit run dashboard/streamlit_app.py

PENINGKATAN V7.2
- Wordmark sidebar baru: ikon lebih jelas dan teks dua baris, tampil di posisi
  logo native Streamlit sebelum daftar halaman.
- Tooltip grafik pembatalan/pengalihan, penumpang/kursi, dan durasi dibuat
  ringkas dan menghilangkan kotak label kedua berwarna terang dari Plotly.
- Angka tooltip batang ditulis utuh, tidak hanya dalam angka pecahan jutaan.
- Donut chart diperkecil, dipusatkan, dan menggunakan legenda terpisah.
  Tooltip donut bawaan Plotly dinonaktifkan agar tidak menembus batas chart;
  porsi kategori ada pada legenda dan total menit ada pada tabel.
- Penjelasan interaktif kelima kategori penyebab keterlambatan BTS ditambahkan
  di halaman Analisis Keterlambatan (expand 'Kenali 5 penyebab keterlambatan').
- Peta jalur animasi SVG, kalender harian/jam, KPI, Data Mart,
  dan kontrol ekspor sesuai kolom tetap dipertahankan dari v7.1.

REFERENSI KATEGORI KETERLAMBATAN
Bureau of Transportation Statistics (BTS):
https://www.bts.gov/topics/airlines-and-airports/understanding-reporting-causes-flight-delays-and-cancellations

CEK SETELAH INSTALASI
A. Logo berada di atas navigasi, lebih besar daripada v7.1.
B. Hover di grafik Ringkasan Kinerja dan Penumpang & Kapasitas:
   satu kotak tooltip gelap, nilai jelas, tanpa dua label warna bentrok.
C. Donut bulat utuh, lima kategori terlihat di legenda tanpa tooltip keluar.
D. Expand 'Kenali 5 penyebab keterlambatan' dapat dibuka.
E. Kalender heatmap, filter, peta SVG, ekspor tabel, reset periode berfungsi.

CATATAN UJI
- Sintaks Python dan integritas ZIP diperiksa pada lingkungan pembuatan.
- Tampilan browser pada Windows pengguna dan sambungan PostgreSQL setempat
  tetap perlu diuji; hasil pengujian lokal belum menggantikannya.
- Jika ukuran logo masih kecil karena rendering Streamlit/layar,
  penyesuaian CSS terpusat ada pada dashboard/ui.py: stSidebarHeader img.

TAHAP BERIKUTNYA: REQUIREMENTS GAP UTS
1. Perbandingan antarmaskapai pada periode/rute yang setara.
2. Pendalaman penumpang/kursi/kapasitas berdasarkan kelas layanan dan tipe pesawat.
Keduanya membutuhkan verifikasi pemetaan dimensi dan agregasi mart terlebih dahulu.
