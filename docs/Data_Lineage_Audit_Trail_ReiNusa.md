
# Data Lineage dan Audit Trail — ReiNusa Aviation Intelligence

## 1. Tujuan

Data Lineage dan Audit Trail diterapkan untuk memastikan
bahwa data hasil pengolahan dapat ditelusuri kembali ke
sumbernya serta aktivitas pemuatan dan transformasi data
memiliki catatan yang dapat diperiksa.

Implementasi mencakup dataset OTP dan T100 periode
Januari–Maret 2025.

## 2. Arsitektur Data Lineage

Alur pengolahan data ReiNusa:

BTS TranStats
    -> Raw CSV Dataset
    -> Staging Area
    -> ETL
    -> Data Warehouse
    -> Data Mart
    -> Neon Serving Database
    -> Streamlit Dashboard

Penelusuran data dilakukan melalui identitas file,
nomor baris sumber, surrogate key, tabel penghubung,
metadata ingestion, dan dokumentasi transformasi.

## 3. Mekanisme Data Lineage

### 3.1. File-Level Lineage

Setiap file sumber yang berhasil dimuat memiliki
catatan pada tabel:

etl.ingestion_file_log

Metadata yang disimpan meliputi:

- ingestion_id
- dataset_type
- source_file
- source_sha256
- loaded_rows
- loaded_at

SHA-256 digunakan untuk mengidentifikasi perubahan
isi file sumber dan mendukung mekanisme ingestion
yang tidak memuat ulang file yang tidak berubah.

### 3.2. Row-Level Lineage OTP

Dataset OTP menggunakan mekanisme direct row-level
lineage.

Identitas sumber dipertahankan pada:

- stg.otp_raw
- dw.fact_flight

Kolom source_file dan source_row_number digunakan
untuk menghubungkan fakta penerbangan dengan
baris sumber pada staging area.

Setiap fakta penerbangan memiliki flight_key
sebagai surrogate key.

### 3.3. Aggregation Lineage T100

Dataset T100 memiliki mekanisme agregasi berdasarkan
grain Data Warehouse yang telah ditentukan.

Grain fact_traffic mencakup:

- month_key
- airline_key
- route_key
- aircraft_key
- service_class_key

Beberapa baris sumber dapat menghasilkan satu
baris fakta apabila memiliki grain yang sama.

Hubungan tersebut dipertahankan melalui:

etl.traffic_source_link

Tabel penghubung menyimpan:

- source_file
- source_row_number
- traffic_key
- linked_at

Kolom source_row_count pada dw.fact_traffic
menunjukkan jumlah baris sumber yang membentuk
fakta hasil agregasi.

### 3.4. Data Mart dan KPI Lineage

Penelusuran definisi KPI dilakukan melalui:

- SQL pembentukan Data Mart.
- ETL Mapping Specification.
- KPI Dictionary.
- Query pembacaan Data Mart pada dashboard/data.py.

Dokumentasi pendukung:

docs/ETL_Mapping_Specification_ReiNusa_v1.md

docs/KPI_Dictionary_Data_Mart_ReiNusa_v1.md

Neon PostgreSQL menyimpan serving snapshot yang
berasal dari Data Warehouse dan Data Mart lokal.

Penelusuran pada tingkat baris sumber dilakukan
melalui PostgreSQL lokal, bukan melalui dashboard
publik secara langsung.

## 4. Hasil Validasi Data Lineage

### 4.1. Validasi OTP

| Indikator | Hasil |
|---|---:|
| Total fact rows | 1.645.503 |
| Valid lineage rows | 1.645.503 |
| Missing or invalid lineage | 0 |
| Unique source rows | 1.645.503 |
| Duplicate source rows | 0 |
| Kelengkapan identitas lineage | 100% |

Seluruh fakta OTP memiliki identitas sumber
yang valid dan unik.

### 4.2. Validasi T100

| Indikator | Hasil |
|---|---:|
| Total fact rows | 108.499 |
| Facts with lineage | 108.499 |
| Facts without lineage | 0 |
| Expected source rows | 108.598 |
| Actual source links | 108.598 |
| Source count mismatch | 0 |
| Kelengkapan lineage fakta | 100% |

Selisih 99 antara jumlah baris sumber dan jumlah
fakta merupakan hasil proses agregasi.

Seluruh hubungan baris sumber dengan fakta
hasil agregasi tetap tercatat.

### 4.3. Validasi Integritas Lineage

| Pemeriksaan | Pelanggaran |
|---|---:|
| OTP fact without staging source | 0 |
| OTP staging without fact | 0 |
| T100 link without staging source | 0 |
| T100 staging without lineage link | 0 |
| T100 orphan traffic link | 0 |

Tidak ditemukan hubungan lineage yang kehilangan
referensi pada staging maupun fact table.

## 5. Audit Trail

Audit Trail digunakan untuk mendokumentasikan
aktivitas ingestion, transformasi, validasi,
dan eksekusi pipeline.

### 5.1. Mekanisme Audit Trail

| Mekanisme | Fungsi |
|---|---|
| ingestion_file_log | Pencatatan file sumber yang berhasil dimuat |
| source_sha256 | Identifikasi isi file sumber |
| loaded_rows | Jumlah baris yang dimuat |
| loaded_at | Waktu pemuatan data |
| linked_at | Waktu pembentukan hubungan lineage T100 |
| Pipeline log | Tahapan, durasi, status, dan kesalahan pipeline |
| Quality Gate | Hasil pemeriksaan kualitas data |
| Task Scheduler History | Riwayat eksekusi pipeline terjadwal |
| Git version control | Riwayat perubahan source code |

### 5.2. Validasi Ingestion Audit

| Dataset | Periode | Loaded rows | Staging rows | Status |
|---|---|---:|---:|---|
| OTP | Januari | 539.747 | 539.747 | PASS |
| OTP | Februari | 504.884 | 504.884 | PASS |
| OTP | Maret | 600.872 | 600.872 | PASS |
| T100 | Januari | 35.895 | 35.895 | PASS |
| T100 | Februari | 34.810 | 34.810 | PASS |
| T100 | Maret | 37.893 | 37.893 | PASS |
| Total | Q1 2025 | 1.754.101 | 1.754.101 | PASS |

Hasil pemeriksaan menunjukkan:

- Seluruh enam file memiliki catatan ingestion.
- Jumlah baris ingestion sesuai dengan staging.
- Selisih jumlah baris setiap file adalah nol.
- Seluruh SHA-256 memiliki format hexadecimal
  sepanjang 64 karakter.
- Seluruh file memiliki ingestion timestamp.

Pemeriksaan SHA-256 pada tahap ini memvalidasi
format hash yang tersimpan, bukan menghitung
ulang hash file CSV asli.

## 6. Contoh Penelusuran Data Aktual

### 6.1. Contoh Lineage OTP

Sampel menggunakan lima fakta penerbangan
American Airlines (AA) pada Januari 2025.

| Flight key | Arrival delay (menit) | Source row | Staging row | Ingestion ID |
|---:|---:|---:|---:|---:|
| 173417 | -7 | 2 | 2 | 4 |
| 173418 | 2 | 3 | 3 | 4 |
| 173419 | -17 | 4 | 4 | 4 |
| 173420 | -10 | 5 | 5 | 4 |
| 173421 | -7 | 6 | 6 | 4 |

File sumber:

On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_1.csv

Seluruh sampel memiliki pasangan identitas
baris pada staging dan catatan ingestion.

Informasi SHA-256, ingestion timestamp, dan
fact loaded timestamp tersedia melalui query
penelusuran.

### 6.2. Contoh Aggregation Lineage T100

Sampel menggunakan fakta dengan traffic_key 22859.

| Atribut | Nilai |
|---|---:|
| traffic_key | 22859 |
| month_key | 202501 |
| airline_key | 60 |
| route_key | 5250 |
| aircraft_key | 40 |
| service_class_key | 1 |
| source_row_count | 3 |
| passengers | 30.909 |
| seats | 35.592 |
| ingestion_id | 1 |

File sumber:

T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv

Hubungan baris sumber:

| Source row | Staging row | Traffic key |
|---:|---:|---:|
| 4303 | 4303 | 22859 |
| 4305 | 4305 | 22859 |
| 35415 | 35415 | 22859 |

Ketiga baris sumber memiliki pasangan pada
staging dan terhubung dengan satu fakta
hasil agregasi.

Contoh tersebut membuktikan mekanisme
many-to-one lineage pada dataset T100.

Nilai penumpang dan kursi merupakan nilai
fakta hasil agregasi yang ditampilkan,
bukan hasil penghitungan ulang pada query
penelusuran ini.

## 7. Integrasi dengan Quality Gate

Validasi lineage dan audit trail terintegrasi
dengan master pipeline melalui:

sql/23_quality_gate.sql

Pemeriksaan terkait lineage dan audit trail
terdapat pada QG-05.

Apabila pemeriksaan Quality Gate gagal,
pipeline menghasilkan status kegagalan dan
mencatat informasi kesalahan dalam log.

Quality Gate tidak melakukan rollback
terhadap seluruh transaksi ETL sebelumnya.

## 8. Bukti Pengujian

Bukti pengujian disimpan pada docs/evidence/.

| File | Keterangan |
|---|---|
| otp_lineage_validation.png | Validasi kelengkapan lineage OTP |
| t100_lineage_validation.png | Validasi kelengkapan lineage T100 |
| lineage_integrity_validation.png | Validasi staging dan orphan links |
| ingestion_audit_validation.png | Rekonsiliasi ingestion audit |
| otp_lineage_sample_01.png | Contoh penelusuran fakta OTP |
| otp_lineage_sample_02.png | Metadata sumber dan ingestion OTP |
| t100_lineage_sample_01.png | Contoh fakta agregasi T100 |
| t100_lineage_sample_02.png | Hubungan baris sumber T100 |

Bukti pengujian harus diperiksa sebelum
dipublikasikan untuk memastikan tidak
mengandung credential atau informasi sensitif.

Seluruh query pengujian dapat direproduksi menggunakan:

sql/24_validate_lineage_audit.sql

## 9. Keterbatasan

- Belum menggunakan platform Data Lineage
  atau Data Catalog terpusat.
- Belum tersedia visualisasi lineage otomatis
  pada tingkat kolom.
- Penelusuran data dilakukan melalui SQL
  dan dokumentasi transformasi.
- Dashboard publik belum memiliki fitur
  drill-through hingga baris CSV sumber.
- Audit Trail berfokus pada aktivitas
  ingestion dan pipeline, bukan seluruh
  aktivitas pengguna database.
- Serving snapshot Neon belum diperbarui
  secara otomatis oleh pipeline lokal.
- Validasi identitas sumber tidak menggantikan
  rekonsiliasi seluruh nilai hasil transformasi.

## 10. Kesimpulan

ReiNusa Aviation Intelligence telah menerapkan
file-level lineage, row-level lineage,
aggregation lineage, dan ingestion audit trail.

Hasil pengujian menunjukkan:

- 1.645.503 fakta OTP memiliki identitas
  sumber yang valid dan unik.
- 108.499 fakta T100 memiliki hubungan lineage.
- 108.598 hubungan baris sumber T100 tercatat.
- Tidak ditemukan orphan links maupun
  kehilangan referensi staging.
- Seluruh enam file sumber berhasil
  direkonsiliasi dengan staging.
- Sebanyak 1.754.101 baris sumber tercatat
  dalam ingestion audit.

Implementasi tersebut mendukung transparansi,
keterlacakan, dan akuntabilitas pengolahan
data pada sistem Business Intelligence ReiNusa.
