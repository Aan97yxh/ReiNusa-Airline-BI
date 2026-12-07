# End-to-End Validation
## ReiNusa Aviation Intelligence

## 1. Tujuan

Validasi End-to-End bertujuan untuk memastikan konsistensi data dan indikator bisnis sepanjang alur pemrosesan, mulai dari dataset sumber hingga Dashboard Business Intelligence.

## 2. Alur Validasi

BTS Source Dataset → Staging → Data Warehouse → Data Mart → Neon Serving Database → Streamlit Dashboard V2.

Validasi menggunakan dataset OTP dan T100 periode Januari–Maret 2025.

## 3. Validasi Source, Staging, dan Data Warehouse

| Komponen | Hasil Aktual | Status |
|---|---:|---|
| File sumber | 6 | PASS |
| Staging OTP | 1645503 | PASS |
| Staging T100 | 108598 | PASS |
| Fact Flight | 1645503 | PASS |
| Fact Delay | 501698 | PASS |
| Fact Traffic | 108499 | PASS |
| Traffic Source Link | 108598 | PASS |
| Ingestion File Log | 6 | PASS |

Perbedaan jumlah baris antara staging T100 dan Fact Traffic merupakan hasil agregasi sesuai grain tabel fakta.

Seluruh 108598 baris sumber T100 memiliki keterkaitan dengan Fact Traffic melalui mekanisme data lineage.

## 4. Validasi Data Quality Gate

Validasi kualitas data dilakukan melalui `sql/23_quality_gate.sql`.

| Quality Gate | Status |
|---|---|
| QG-01 Kelengkapan dataset dan periode | PASS |
| QG-02 Rekonsiliasi OTP Source ke DWH | PASS |
| QG-03 Rekonsiliasi T100 Source ke DWH | PASS |
| QG-04 Integritas fakta dan dimensi | PASS |
| QG-05 Lineage dan audit trail | PASS |
| QG-06 Ketersediaan Data Mart | PASS |
| QG-07 Rekonsiliasi KPI Data Mart | PASS |
| QG-08 Integritas Airline Comparison | PASS |
| QG-09 Integritas Capacity Mart | PASS |

Seluruh sembilan Quality Gate berhasil dilewati pada eksekusi pipeline tanggal 7 Desember 2026.

## 5. Rekonsiliasi Data Mart Lokal dan Neon

Pengujian dilakukan melalui koneksi read-only terhadap database PostgreSQL lokal dan Neon Serving Database.

| Objek | Lokal | Neon | Status |
|---|---:|---:|---|
| mart.v_otp_monthly | 3 | 3 | PASS |
| mart.v_otp_daily | 90 | 90 | PASS |
| mart.v_delay_cause_monthly | 206 | 206 | PASS |
| mart.v_traffic_monthly | 3 | 3 | PASS |
| mart.v_traffic_passenger_monthly | 3 | 3 | PASS |
| mart.v_airline_route_monthly_otp | 28081 | 28081 | PASS |
| mart.v_airline_route_monthly_traffic | 60640 | 60640 | PASS |
| mart.v_otp_calendar_airline | 1260 | 1260 | PASS |
| mart.v_otp_hourly_airline | 27662 | 27662 | PASS |
| mart.v_traffic_capacity_breakdown | 1342 | 1342 | PASS |
| dw.dim_airline | 103 | 103 | PASS |
| dw.dim_airport | 987 | 987 | PASS |
| **Total** | **120380** | **120380** | **PASS** |

Hasil pengujian menunjukkan bahwa seluruh 12 objek serving memiliki jumlah baris yang konsisten.

## 6. Validasi KPI Dashboard V2

Validasi dilakukan pada halaman Ringkasan Kinerja dengan filter Januari–Maret 2025.

| KPI | Expected | Dashboard V2 | Status |
|---|---:|---:|---|
| Total penerbangan OTP | 1645503 | 1645503 | PASS |
| On-Time Arrival Rate | 80,31% | 80,31% | PASS |
| Cancellation Rate | 1,86% | 1,86% | PASS |
| Diversion Rate | 0,23% | 0,23% | PASS |
| Average Arrival Delay | 4,98 menit | 4,98 menit | PASS |
| Departures Performed T100 | 2102725 | 2102725 | PASS |
| Total penumpang T100 | 192307505 | 192307505 | PASS |
| Total kursi T100 | 251643833 | 251643833 | PASS |
| Passenger Load Factor Proxy | 76,42% | 76,42% | PASS |

Seluruh sembilan KPI utama menunjukkan kesesuaian dengan nilai pembanding Data Mart pada tingkat presisi yang ditampilkan dashboard.

## 7. Ringkasan Hasil Validasi

| Jalur Validasi | Status |
|---|---|
| Source → Staging | PASS |
| Staging → Data Warehouse | PASS |
| Data Warehouse → Data Mart | PASS |
| Data Mart → Neon | PASS |
| Kesesuaian KPI Data Mart lokal dengan Dashboard V2 | PASS |

## 8. Bukti Pengujian

| File | Keterangan |
|---|---|
| sql/23_quality_gate.sql | Mekanisme validasi kualitas data |
| sql/24_validate_lineage_audit.sql | Validasi lineage dan audit trail |
| docs/evidence/scheduled_pipeline_success.txt | Bukti keberhasilan pipeline dan Quality Gate |
| docs/evidence/end_to_end_neon_validation.txt | Rekonsiliasi 12 objek serving |
| docs/evidence/end_to_end_dashboard_v2.png | Validasi visual sembilan KPI dashboard |

## 9. Keterbatasan Validasi

1. Rekonsiliasi lokal dan Neon menggunakan jumlah baris, bukan perbandingan seluruh nilai pada setiap baris dan kolom.
2. Validasi dashboard berfokus pada sembilan KPI utama untuk periode Januari–Maret 2025.
3. Neon menggunakan pendekatan serving snapshot.
4. Sinkronisasi otomatis dari pipeline lokal menuju Neon belum diterapkan.
5. Dataset OTP dan T100 memiliki cakupan dan grain yang berbeda.
6. Keberhasilan validasi tidak berarti seluruh anomali data sumber telah dihilangkan.
7. Pengujian menggunakan kombinasi bukti dari tahapan sebelumnya dan pemeriksaan akhir, bukan satu eksekusi pengujian otomatis secara menyeluruh.

## 10. Kesimpulan

Implementasi ReiNusa Aviation Intelligence telah memenuhi cakupan pengujian End-to-End dari dataset sumber hingga Dashboard Business Intelligence.

Seluruh sembilan Quality Gate berhasil dilewati, seluruh 12 objek serving memiliki jumlah baris yang konsisten, dan seluruh sembilan KPI utama dashboard sesuai dengan nilai pembanding.

Hasil tersebut mendukung konsistensi, keterlacakan, dan keandalan informasi bisnis yang disajikan dalam ruang lingkup pengujian proyek.