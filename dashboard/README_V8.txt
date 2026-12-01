REINUSA AVIATION INTELLIGENCE — DASHBOARD v8
=============================================
Basis: Dashboard v7.2 yang telah dijalankan pengguna pada Windows.
Fokus: Perbandingan antarmaskapai pada pasangan RUTE-BULAN yang sama;
perbaikan tooltip donut pada Analisis Keterlambatan.

INSTALASI
1. Hentikan Streamlit dengan Ctrl+C di terminal.
2. Backup folder BI_Airline/dashboard yang lama.
3. Ekstrak ReiNusa_Dashboard_v8.zip.
4. Salin folder "dashboard" dari hasil ekstraksi ke BI_Airline/dashboard.
   Ganti folder lama setelah melakukan backup supaya tidak ada file tersisa.
5. JANGAN menimpa file BI_Airline/.env atau mengubah SQL, staging, fakta, ETL.
6. Di root BI_Airline dengan (.venv) aktif:
   python -m pip install -r dashboard/requirements-dashboard.txt
   python -m streamlit run dashboard/streamlit_app.py

APA YANG BARU?
- Halaman Eksplorasi Rute sekarang punya dua mode: Jelajahi Rute dan
  Bandingkan Maskapai. Peta SVG animasi dari v7.2 tetap ada di mode pertama.
- Perbandingan menggunakan dua maskapai dengan pasangan (MONTH_KEY, ROUTE_KEY)
  yang sama dan ROUTE_KEY bersifat berarah (A -> B tidak sama dengan B -> A).
- Pilihan Satu rute yang sama ATAU Semua rute bersama.
- Batas minimal volume masing-masing maskapai per pasangan rute-bulan.
- Angka ketepatan waktu dan pembatalan selalu dari SUM pembilang/SUM penyebut
  untuk tiap maskapai, bukan AVG(persentase) per bulan/per rute.
- Jumlah penerbangan, grafik perbandingan, insight selisih dalam poin
  persentase, detail audit per rute-bulan, dan ekspor CSV terfilter.
- Ketika tidak ada pasangan bersama, dashboard menampilkan pesan yang jelas.
- Hover donut sekarang menampilkan nama ringkas, total menit, dan porsi,
  tanpa label terpisah berwarna terang; legenda dan informasi 5 kategori tetap.

PENTING TENTANG KEADILAN PERBANDINGAN
- Keduanya harus beroperasi pada pasangan bulan dan rute yang sama.
- Meski demikian, jam penerbangan, armada, kondisi dan komposisi volume
  tidak otomatis sama. Selisih adalah deskriptif, bukan sebab-akibat.
- Mode Semua rute bersama masih memiliki potensi perbedaan mix volume antar-rute.
- Perbandingan tidak mencampur FACT_FLIGHT OTP dengan FACT_TRAFFIC T-100.
- Satu pasangan rute-bulan = agregat banyak penerbangan, bukan penerbangan unik.

SQL DAN VALIDASI
- Tidak ada DDL, ETL, atau Data Mart baru yang harus dijalankan.
- File sql/20_validate_airline_comparison.sql hanya query audit opsional.
- Cara memeriksa tes unit tanpa PostgreSQL (butuh pandas):
    python -m unittest discover -s tests -v
- Tes memeriksa pasangan rute-bulan, denominator, threshold volume, rute
  berarah, data tidak valid, dan ekspor ringkasan per rute.

UJI DI WINDOWS
1. Buka Eksplorasi Rute > Bandingkan Maskapai.
2. Pilih misal AA dan DL, lalu Satu rute yang sama.
3. Ganti rute, lalu coba mode Semua rute bersama.
4. Ubah periode global, pastikan hasil dan jumlah pasangan berubah.
5. Ubah threshold (0, 10, 30, 50, 100); perhatikan hasil yang tidak tersedia.
6. Sembunyikan kolom audit dan ekspor; cek CSV berisi hanya kolom tampil.
7. Kembali ke Jelajahi Rute: peta dan garis cahaya harus tetap berjalan.
8. Di Analisis Keterlambatan, arahkan kursor ke donut; tooltip ringkas muncul.

CATATAN
- Tidak bisa menguji database PostgreSQL milik pengguna dari lingkungan ini.
- Tes sintaks, unit logic dan struktur ZIP dilakukan sebelum paket dikirim.
- Sesudah v8 teruji, tahapan berikutnya adalah analisis kapasitas lanjutan
  menurut kelas layanan & jenis pesawat (kebutuhan UTS yang belum lengkap).
