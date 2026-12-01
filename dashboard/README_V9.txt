REINUSA AVIATION INTELLIGENCE — DASHBOARD v9
==============================================
Basis: Dashboard v8 (Airline Comparison).
Fokus baru: Advanced Capacity Analytics pada sumber T-100.
Tetap empat halaman utama. SQL Data Mart baru hanya view agregasi, tanpa mengubah
fact, staging, file sumber, atau ETL.

PENTING - URUTAN INSTALASI
1. Backup BI_Airline/dashboard lama.
2. Buka sql/21_create_capacity_mart.sql pada pgAdmin 4, database reinusa_bi,
   kemudian jalankan sebagai query SQL (F5). Ini membuat view:
   mart.v_traffic_capacity_breakdown
3. Jalankan sql/22_validate_capacity_mart.sql, cek hasil A, B dan C:
   - Semua *_diff per bulan harus = 0.
   - duplicate_grain = 0.
   - negative_measure_rows = 0, missing_identity_rows = 0.
   Baseline Jan-Mar 2025: 108.499 baris fakta T-100, 108.598 baris sumber,
   50 kombinasi waktu ber-flag (BUKAN 50 sumber yang dihapus).
   Keluaran akhir D/E adalah analisis informatif, bukan uji lulus/gagal.
4. Ekstrak ZIP; ganti hanya folder BI_Airline/dashboard dengan folder dashboard/
   dalam ZIP. JANGAN timpa BI_Airline/.env. Jangan jalankan ulang ETL.
5. Di folder root BI_Airline (venv sudah aktif):
   python -m pip install -r dashboard/requirements-dashboard.txt
   python -m streamlit run dashboard/streamlit_app.py
6. Klik Segarkan data jika aplikasi sudah berjalan sebelum view SQL dibuat.

YANG BARU
- Pada halaman Penumpang & Kapasitas, bagian Analitik lanjutan T-100.
- Filter maskapai dan kelas layanan F/G/L/P.
- Tab Kelas Layanan: grafik aktivitas dan perbandingan terjadwal vs terlaksana
  KHUSUS F/G (kelas terjadwal), tabel dan ekspor CSV.
- Tab Tipe Pesawat: peringkat tipe pesawat berdasarkan indikator terpilih,
  pemilihan tipe untuk rincian kapasitas, penumpang, dan kargo per kelas.
- Kode pesawat yang belum terverifikasi diberi label kode, bukan model tebakan.
- Rincian audit bulanan × maskapai × kelas × tipe, dengan kolom pilih/reset,
  ekspor kolom tampil maupun seluruh kolom terfilter.
- Periode dinamis mengikuti bulan di Data Warehouse.
- Jika view v9 belum dibuat, dashboard lama tetap dapat dibaca; bagian baru
  menampilkan peringatan dan tidak memutus seluruh halaman.

ATURAN BISNIS (WAJIB DIJELASKAN SAAT UAS)
- DEPARTURES_SCHEDULED dan DEPARTURES_PERFORMED di sumber T-100 adalah ukuran
  berbeda. Perform > scheduled tidak otomatis salah; tidak boleh menganggap
  selisihnya sebagai penerbangan yang dibatalkan.
- Hanya layanan terjadwal F/G dibandingkan pada grafik jadwal/realisasi.
  Kelas L/P adalah aktivitas NONJADWAL dan tetap masuk grafik volume.
- F/L adalah layanan penumpang/kargo, G/P adalah all-cargo.
- Rasio penumpang/kursi = SUM(PASSENGERS) / SUM(SEATS) untuk F/L dengan
  SEATS>0. Ini proxy agregat, BUKAN load factor resmi passenger-miles.
- Freight tetap dalam satuan sumber BTS; tidak dikonversi tanpa aturan sumber.
- 50 kombinasi ABX Februari hanya di-flag pada durasi; penumpang, kursi,
  kargo, keberangkatan, sumber, dan lineage tetap dipertahankan.
- T-100 berbeda grain dengan OTP; jangan JOIN kedua fact per penerbangan.
- Beberapa tipe pesawat belum memiliki nama model terverifikasi; kode tetap
  ditampilkan sehingga tidak menyesatkan.

PENGUJIAN CEPAT
1. Jalankan SQL 21 & 22 terlebih dahulu dan kirim hasil A/B/C bila ada selisih.
2. Masuk Penumpang & Kapasitas, gulir ke Analitik lanjutan.
3. Filter: Semua maskapai; Kelas F/G/L/P; bulan Jan-Mar: cocokkan total
   view v9 dengan mart.v_traffic_monthly dan proxy v_traffic_passenger_monthly.
4. Uji filter satu maskapai dan hanya kelas G/P: rasio penumpang/kursi tidak
   boleh dihitung untuk all-cargo.
5. Uji tab tipe, pilih kode pesawat, ubah metrik, pastikan tabel sesuai.
6. Pilih kelas L/P: grafik jadwal/realisasi F/G menampilkan info, tidak
   menyatakan kegagalan jadwal.
7. Sembunyikan satu kolom pada tabel audit, ekspor kolom tampak, bandingkan.
8. Kembali ke Route Explorer, mode perbandingan v8 dan peta harus tetap normal.
9. Cek kalender, hover donut, dan menu sidebar tetap stabil.

PENGUJIAN INTERNAL
python -m unittest discover -s tests -v
Seluruh tes memakai data sintetis; bukan pengganti pengujian PostgreSQL lokal.
