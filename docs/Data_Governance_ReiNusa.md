
# Data Governance — ReiNusa Aviation Intelligence

## 1. Tujuan dan Ruang Lingkup

Data Governance pada proyek ReiNusa Aviation Intelligence
bertujuan memastikan data dikelola secara konsisten, akurat,
aman, terdokumentasi, dan dapat ditelusuri sepanjang siklus
pengolahan data.

Ruang lingkup tata kelola mencakup:

- Dataset penerbangan BTS periode Januari–Maret 2025.
- Proses ingestion dan preprocessing.
- Staging Area.
- ETL dan Data Warehouse.
- Data Mart.
- PostgreSQL lokal dan Neon PostgreSQL.
- Dashboard Business Intelligence.
- Data evaluasi usability menggunakan metode SUS.

## 2. Peran dan Tanggung Jawab

Proyek ReiNusa dikembangkan secara individu. Oleh karena itu,
beberapa peran pengelolaan data dijalankan oleh mahasiswa
sebagai pengembang dan peneliti.

| Peran | Pelaksana | Tanggung Jawab |
|---|---|---|
| Data Owner (sumber) | Bureau of Transportation Statistics (BTS) | Pengelolaan dan publikasi dataset sumber |
| Data Owner (aset proyek) | Pengembang ReiNusa | Menentukan penggunaan dan pengelolaan aset data proyek |
| Data Steward | Pengembang ReiNusa | Menjaga definisi, standar, metadata, dan kualitas data |
| Data Engineer | Pengembang ReiNusa | Mengembangkan ingestion, ETL, pipeline, dan Data Warehouse |
| Data Analyst | Pengembang ReiNusa | Mengembangkan KPI, visualisasi, insight, dan rekomendasi |
| Database Administrator | Pengembang ReiNusa | Mengelola database, hak akses, backup, dan recovery |
| Data Consumer | Pengguna dashboard | Menggunakan informasi untuk kebutuhan analisis |

Pembagian peran tersebut merupakan struktur tanggung jawab
fungsional dalam proyek akademik, bukan struktur organisasi
resmi Bureau of Transportation Statistics.

## 3. Standar dan Kebijakan Data

### 3.1. Standar Sumber Data

- Dataset berasal dari BTS TranStats.
- Periode analisis dibatasi pada Januari–Maret 2025.
- Dataset sumber dipertahankan sebagai referensi pengolahan.
- Perubahan data dilakukan melalui proses ETL.
- Definisi atribut mengikuti dokumentasi sumber data.

### 3.2. Standar Penamaan

| Objek | Standar |
|---|---|
| Staging Schema | stg |
| Data Warehouse Schema | dw |
| Data Mart Schema | mart |
| ETL dan Audit Schema | etl |
| Dimension Table | dim_* |
| Fact Table | fact_* |
| Data Mart View | v_* |
| Primary dan Surrogate Key | *_key |

### 3.3. Standar Metadata

Dokumentasi metadata proyek tersedia melalui:

- ETL_Mapping_Specification_ReiNusa_v1.md
- KPI_Dictionary_Data_Mart_ReiNusa_v1.md
- SQL schema dan definisi tabel.
- Dokumentasi dataset sumber.

Definisi KPI pada dashboard harus konsisten dengan
perhitungan pada Data Mart.

## 4. Data Quality Management

Pengelolaan kualitas data dilakukan melalui beberapa tahapan:

1. Data profiling.
2. Pemeriksaan struktur dataset.
3. Pemeriksaan tipe data.
4. Pemeriksaan missing values.
5. Pemeriksaan duplikasi.
6. Pemeriksaan anomali.
7. Validasi integritas dimensional model.
8. Rekonsiliasi Source, Data Warehouse, dan Data Mart.
9. Quality Gate pada akhir pipeline.

### 4.1. Dimensi Kualitas Data

| Dimensi | Mekanisme Pengendalian |
|---|---|
| Completeness | Pemeriksaan kelengkapan dataset dan periode |
| Validity | Pemeriksaan tipe data, format, dan rentang nilai |
| Uniqueness | Pemeriksaan duplikasi dan unique constraint |
| Consistency | Rekonsiliasi data antar-layer |
| Integrity | Pemeriksaan key dan relationship |
| Accuracy | Rekonsiliasi nilai hasil transformasi terhadap sumber |

Accuracy pada proyek ini dibatasi pada kesesuaian hasil
pengolahan terhadap dataset sumber, bukan verifikasi
independen terhadap kejadian penerbangan sebenarnya.

### 4.2. Quality Gate

Quality Gate diimplementasikan melalui:

sql/23_quality_gate.sql

| ID | Pemeriksaan |
|---|---|
| QG-01 | Kelengkapan dataset dan periode |
| QG-02 | Rekonsiliasi OTP Source ke DWH |
| QG-03 | Rekonsiliasi T100 Source ke DWH |
| QG-04 | Integritas fakta dan dimensi |
| QG-05 | Lineage dan audit trail |
| QG-06 | Ketersediaan Data Mart |
| QG-07 | Rekonsiliasi KPI Data Mart |
| QG-08 | Integritas Airline Comparison |
| QG-09 | Integritas Capacity Mart |

Quality Gate dijalankan pada akhir master pipeline.

Apabila pemeriksaan gagal, pipeline menghasilkan status
kegagalan dan informasi kesalahan dicatat dalam log.

Quality Gate tidak melakukan rollback terhadap seluruh
transaksi ETL yang telah berhasil diselesaikan sebelumnya.

### 4.3. Penanganan Anomali

Anomali pada dataset tidak selalu menunjukkan bahwa data
harus dihapus.

Pada dataset T100, anomali durasi ditangani melalui mekanisme
flagging agar nilai mentah tetap dapat ditelusuri dan
dibandingkan dengan hasil analisis tanpa anomali.

Pendekatan ini mendukung transparansi pengolahan data.

## 5. Data Lineage

Data Lineage digunakan untuk menelusuri asal data dan
transformasinya sepanjang proses pengolahan.

Alur lineage proyek:

BTS TranStats
    -> Raw Dataset
    -> Staging Area
    -> ETL
    -> Data Warehouse
    -> Data Mart
    -> Neon Serving Database
    -> Streamlit Dashboard

Mekanisme lineage yang digunakan meliputi:

- Identitas file sumber.
- Nomor baris pada file sumber.
- Informasi periode dataset.
- Mapping antara source dan target.
- Relasi fact dan dimension table.
- Definisi SQL Data Mart.
- Dokumentasi definisi KPI.

Untuk data OTP, identitas file dan nomor baris sumber
digunakan sebagai bagian dari penelusuran fakta penerbangan.

Untuk data T100, tabel etl.traffic_source_link digunakan
untuk menghubungkan data sumber dengan fakta hasil agregasi.

Data pada Neon merupakan serving snapshot yang berasal
dari Data Warehouse dan Data Mart PostgreSQL lokal.

## 6. Audit Trail

Audit Trail digunakan untuk mendokumentasikan aktivitas
pengolahan dan menyediakan bukti pelaksanaan pipeline.

| Mekanisme | Fungsi |
|---|---|
| etl.ingestion_file_log | Pencatatan file yang telah di-ingest |
| SHA-256 | Identifikasi perubahan isi file sumber |
| Source row number | Penelusuran baris sumber |
| etl.traffic_source_link | Penelusuran agregasi T100 |
| Pipeline log | Pencatatan tahapan, status, durasi, dan kesalahan |
| Quality Gate | Pencatatan hasil pemeriksaan kualitas |
| Task Scheduler History | Riwayat eksekusi penjadwalan |
| Git version control | Riwayat perubahan source code |

Log operasional disimpan secara lokal. Bukti log yang
dipublikasikan pada repository harus diperiksa dan
disanitasi terlebih dahulu.

Audit Trail yang diterapkan berfokus pada proses ingestion,
ETL, validasi, dan eksekusi pipeline. Sistem belum memiliki
audit terpusat untuk seluruh aktivitas pengguna database.

## 7. Data Security dan RBAC

Pengamanan data diterapkan menggunakan prinsip least
privilege dan pemisahan akses database.

### 7.1. Kontrol Keamanan

- Credential disimpan melalui environment variable.
- Streamlit Cloud menggunakan Secrets.
- File credential dikecualikan dari Git.
- Koneksi Neon menggunakan SSL.
- Dashboard menggunakan role database read-only.
- Dashboard menjalankan transaksi read-only.
- Akses Data Mart dibatasi melalui allowlist aplikasi.
- Database lokal tidak digunakan langsung oleh dashboard
  publik.

### 7.2. Pembagian Akses

| Pengguna atau Komponen | Hak Akses |
|---|---|
| Administrator lokal | Administrasi PostgreSQL lokal |
| ETL Pipeline | Pengolahan dan pemuatan data lokal |
| Neon Administrator | Pengelolaan serving database |
| reinusa_dashboard | Pembacaan tabel serving yang diizinkan |
| Pengguna dashboard | Interaksi dengan dashboard tanpa credential database |

Pemisahan hak akses khusus untuk setiap fungsi internal
pada PostgreSQL lokal belum diterapkan secara penuh.

Penerapan least privilege terutama dilakukan pada akses
dashboard publik terhadap Neon PostgreSQL.

## 8. Pengelolaan Siklus Hidup Data

| Tahapan | Pengelolaan |
|---|---|
| Acquisition | Pengumpulan dataset sumber dari BTS |
| Storage | Penyimpanan dataset dan staging |
| Processing | Preprocessing dan ETL |
| Validation | Quality Gate dan rekonsiliasi |
| Serving | Penyediaan Data Mart dan Neon snapshot |
| Consumption | Dashboard Business Intelligence |
| Protection | Pengamanan credential dan akses database |
| Recovery | Database backup dan pengujian restore |
| Documentation | Metadata, log, dan version control |

Kebijakan retensi backup dan penyimpanan salinan off-site
perlu didokumentasikan lebih lanjut dalam strategi Disaster
Recovery.

## 9. Tata Kelola Data Evaluasi SUS

Data evaluasi usability dikelola secara terpisah dari
dataset operasional penerbangan.

Kebijakan pengelolaan data SUS meliputi:

- Menggunakan kode responden sebagai identifikasi.
- Mencocokkan respons V1 dan V2 berdasarkan kode responden.
- Tidak memublikasikan respons mentah pada GitHub publik.
- Menggunakan hasil agregat untuk laporan dan presentasi.
- Membatasi akses workbook evaluasi kepada peneliti dan
  pihak akademik yang berwenang.
- Mempertahankan respons asli untuk verifikasi hasil.

Kode responden merupakan bentuk pseudonimisasi apabila
peneliti masih memiliki informasi penghubung antara kode
dan identitas responden.

Dashboard V2 ditetapkan sebagai versi final berdasarkan
hasil evaluasi SUS terhadap 25 responden berpasangan.

## 10. Monitoring dan Pengendalian

Monitoring dilakukan melalui:

- Pemeriksaan hasil pipeline log.
- Pemeriksaan hasil Quality Gate.
- Pemeriksaan riwayat Task Scheduler.
- Rekonsiliasi Data Warehouse dan Data Mart.
- Pengujian backup dan restore.
- Pengujian akses dashboard.
- Evaluasi usability menggunakan SUS.

Pengembang bertanggung jawab meninjau hasil pemeriksaan
dan melakukan tindakan korektif apabila ditemukan masalah.

## 11. Keterbatasan dan Rekomendasi

Tata kelola proyek disesuaikan dengan ruang lingkup
pengembangan sistem Business Intelligence akademik.

Keterbatasan dan rekomendasi pengembangan meliputi:

- Belum menggunakan platform Data Catalog terpusat.
- Belum memiliki sistem monitoring dan alerting terpusat.
- Belum menerapkan pemisahan seluruh role database lokal.
- Belum memiliki audit aktivitas pengguna secara menyeluruh.
- Pembaruan serving snapshot Neon belum terintegrasi
  secara otomatis dengan pipeline lokal.
- Kebijakan retensi dan backup off-site perlu diperkuat.
- Dataset masih terbatas pada Januari–Maret 2025.

Keterbatasan tersebut menjadi rekomendasi pengembangan
selanjutnya dan tidak dinyatakan sebagai fitur yang telah
diimplementasikan.

## 12. Kesimpulan

Data Governance pada ReiNusa Aviation Intelligence
diterapkan melalui pembagian tanggung jawab, standardisasi
data, dokumentasi metadata, pengendalian kualitas,
Data Lineage, Audit Trail, pengamanan akses, dan mekanisme
backup serta recovery.

Pendekatan tersebut mendukung penyediaan informasi Business
Intelligence yang konsisten, transparan, dapat ditelusuri,
dan dapat dipertanggungjawabkan untuk kebutuhan analisis.
