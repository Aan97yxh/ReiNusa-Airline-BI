# ETL Mapping Specification — ReiNusa Airlines

**Versi:** 1.0 — Fase 4.1, rancangan implementasi (belum dieksekusi)  
**Periode:** Januari–Maret 2025  
**Sumber teknis:** `stg.otp_raw` (109 atribut sumber), `stg.t100_raw` (19 atribut sumber); DDL `05_create_dimensions.sql` dan `06_create_facts.sql`.  
**Status:** aturan terverifikasi dari profiling ditandai **TERUJI**; keputusan pemodelan yang masih perlu pembuktian ditandai **USULAN** atau **PERLU VERIFIKASI**.

## 1. Tujuan dan ruang lingkup

Mendefinisikan pemetaan dari data staging tekstual ke sepuluh tabel dimensi dan tiga tabel fakta PostgreSQL dalam schema `dw`. Tidak mengubah data mentah. `source_file` dan `source_row_number` mempertahankan *lineage*. Semua transformasi harus dapat dijalankan ulang dengan aman; pemuatan ke tabel fakta dilakukan setelah referensi dimensinya lengkap.

**Alur:** `stg.otp_raw` + `stg.t100_raw` → normalisasi terkontrol → validasi/pemetaan natural key → `dw.dim_*` → `dw.fact_*` → `mart` (fase selanjutnya).

## 2. Konvensi transformasi bersama

| Masalah | Aturan | Status |
|---|---|---|
| Nilai teks kosong | `NULLIF(BTRIM(value), '')`; *jangan* ubah semua NULL menjadi 0 | TERUJI (pola NULL OTP) |
| Konversi angka | Validasi pola/tipe lebih dahulu, lalu cast; catat dan karantina baris invalid tanpa menimpa staging | USULAN |
| Kunci unik sumber | `(source_file, source_row_number)` dari staging, dimulai baris 2 | TERUJI (struktur DDL dan ingestion) |
| Periode | Batasi data ke 2025-01 s.d. 2025-03, cocokkan dengan nama file | TERUJI (profiling) |
| Pemetaan dimensi | Prioritaskan BTS/DOT ID; mapping ambigu/berkonflik **gagal atau dikarantina**, bukan diam-diam masuk `-1` | USULAN |
| Nilai tidak diketahui | `-1` hanya ketika identitas **memang kosong/tidak tersedia**, disertai log dan alasan. Jangan gabungkan beberapa ID valid yang gagal dipetakan | USULAN |
| Waktu OTP HHMM | Pertahankan kode waktu asli; parsing jam: 0000–2359 valid dengan menit 00–59; nilai `2400` di waktu aktual butuh perlakuan khusus dan **tidak** dipaksa menjadi jam 24 | TERUJI (temuan 2400), kebijakan USULAN |
| Ketepatan waktu | `DepDelay`/`ArrDelay` signed (negatif diperbolehkan); `DepDelayMinutes`/`ArrDelayMinutes` nonnegatif; `DepDel15`/`ArrDel15` hanya valid saat definisi dan NULL-nya sesuai | TERUJI |
| Keterlambatan sebab | Lima kolom sebab tidak boleh dipaksa menjadi nol saat NULL | TERUJI |
| Penyimpanan log | Catat `batch_id`, sumber, mulai/selesai, jumlah baca/muat/tolak, status, dan informasi error; buat rancangan log sebelum produksi | USULAN |

**Keputusan penting:** karena staging mempertahankan teks, pembuktian hasil agregasi numerik adalah kewajiban saat load, bukan alasan untuk memperbaiki data mentah. Jangan gunakan `ON CONFLICT DO NOTHING` tanpa memeriksa apakah ada perbedaan nilai dari muatan sebelumnya.

## 3. Pemetaan 10 tabel dimensi

| Tujuan (kolom kunci/atribut) | Sumber staging | Transformasi | Validasi/aturan khusus |
|---|---|---|---|
| `dw.dim_month` (`month_key`, `year_num`, `month_num`, `quarter_num`, `month_start_date`) | OTP `Year`,`Month`; T-100 `YEAR`,`MONTH` | `month_key=year*100+month`; awal bulan = `make_date(year,month,1)` | `has_ontime_data` dan `has_t100_data` ditandai sesuai file yang berhasil dimuat, bukan asumsi |
| `dw.dim_date` (`date_key`, `full_date`, `month_key`, `day_of_week_iso`, `is_weekend`) | OTP `FlightDate` | Parse tanggal ketat; `YYYYMMDD`; ISO Senin=1..Minggu=7; weekend Sabtu/Minggu | Cocokkan `Year`/`Month`/`DayofMonth` dan `DayOfWeek` dari OTP; `is_us_federal_holiday=NULL` sampai tersedia lookup resmi |
| `dw.dim_airline` (`airline_id`, `airline_code`, `airline_name`) | OTP `DOT_ID_Reporting_Airline`,`Reporting_Airline`; T-100 `AIRLINE_ID`,`UNIQUE_CARRIER`,`UNIQUE_CARRIER_NAME` | Gabungkan berdasarkan DOT/BTS airline ID; pilih kode/nama yang tidak kontradiktif; `in_ontime`, `in_t100` | Tidak boleh menyamakan dua ID hanya berdasarkan kode; konflik label perlu laporan |
| `dw.dim_airport` (`airport_id`, `airport_code`, kota/negara bagian) | OTP `OriginAirportID`,`Origin`,`OriginCityName`,`OriginState`,`OriginStateName`; `Dest*` analog; T-100 `ORIGIN_AIRPORT_ID`,`ORIGIN`,`DEST_AIRPORT_ID`,`DEST` | Gabungkan bandara asal/tujuan ke satu dimensi via `airport_id` | Nama bandara sebenarnya (`airport_name`) NULL sampai lookup tervalidasi; kode dan ID konflik jangan dipilih secara acak |
| `dw.dim_route` (`origin_airport_key`, `dest_airport_key`,`route_code`) | OTP pasangan ID asal–tujuan; T-100 pasangan `ORIGIN_AIRPORT_ID`,`DEST_AIRPORT_ID` | Satu rute berarah per pasangan surrogate bandara; `A→B` berbeda dari `B→A` | Jangan set `reference_distance_miles` dari agregat tanpa validasi beda jarak; rute self-loop tidak otomatis dibuang |
| `dw.dim_time_of_day` | Sudah di-*seed* jam 0..23 melalui `05_create_dimensions.sql` | Petakan `CRSDepTime` dan `CRSArrTime` (atau actual, jika eksplisit) ke jam sesuai KPI | Nilai `2400`, NULL, atau waktu tidak sah → `NULL` dan log; tidak memetakan ke 24 |
| `dw.dim_delay_type` | Sudah di-*seed* 5 kategori; OTP `CarrierDelay`,`WeatherDelay`,`NASDelay`,`SecurityDelay`,`LateAircraftDelay` | Tidak perlu membuat kategori baru; *unpivot* pada `fact_delay` | Kategori positif saja dimuat ke fakta |
| `dw.dim_cancel_reason` | Sudah di-*seed* A/B/C/D, Not Cancelled, Unknown; OTP `Cancelled`,`CancellationCode` | Bila `Cancelled=0`, gunakan key 0; jika `Cancelled=1`, map kode A..D; nilai di luar aturan → Unknown dan flag | `CancellationCode` NULL bagi non-cancelled bukan error |
| `dw.dim_aircraft` | T-100 `AIRCRAFT_TYPE` | `aircraft_type_code` integer distinct | `manufacturer` dan `aircraft_model` tetap NULL tanpa lookup resmi; `AIRCRAFT_CONFIG` tidak ada |
| `dw.dim_service_class` | T-100 `CLASS`; seed F/G/L/P | Map berdasarkan `class_code` | Periksa kode yang tidak termuat seed, hentikan/flag sebelum fakta; deskripsi kode perlu cocok dengan metadata BTS |

### Urutan dimensi yang disarankan

1. `dim_month` → `dim_date`; 2. `dim_airline` + `dim_airport`; 3. `dim_route`; 4. `dim_aircraft`; 5. cek referensi statis (`dim_time_of_day`, `dim_delay_type`, `dim_cancel_reason`, `dim_service_class`).

Sebelum memuat `dim_airline`, lakukan cek apakah satu `airline_id` dipasangkan dengan beberapa kode/nama. Sebelum memuat `dim_airport`, cek apakah satu ID dipasangkan dengan kode berbeda. **Aturan pemilihan atribut hanya boleh ditentukan setelah hasil cek terlihat.**

## 4. Pemetaan tiga tabel fakta

### 4.1 `dw.fact_flight` — baris individual OTP

**Grain:** satu record sumber `stg.otp_raw`, unik `(source_file, source_row_number)`; jumlah dasar yang ditargetkan **1.645.503** (tanpa penyaringan dan jika seluruh baris valid). Pada exception yang perlu karantina, jumlah fakta bisa lebih sedikit dan harus direkonsiliasi secara eksplisit.

| Kolom target | Kolom OTP | Aturan |
|---|---|---|
| `source_file`,`source_row_number` | metadata staging | copy 1:1 untuk audit dan idempotensi |
| `reporting_airline_code`,`flight_number`,`tail_number` | `Reporting_Airline`,`Flight_Number_Reporting_Airline`,`Tail_Number` | trim, simpan sebagai teks |
| `flight_date_key`,`month_key` | `FlightDate` | key `YYYYMMDD` dan `YYYYMM` dari tanggal tervalidasi |
| `airline_key` | `DOT_ID_Reporting_Airline` | lookup `dim_airline.airline_id` |
| `origin_airport_key`,`dest_airport_key`,`route_key` | `OriginAirportID`,`DestAirportID` | lookup airport ID lalu pasangan rute berarah |
| `dep_time_of_day_key`,`arr_time_of_day_key` | `CRSDepTime`,`CRSArrTime` | bucket jam terjadwal (pilihan eksplisit), NULL untuk invalid; jangan gunakan actual tanpa dokumentasi perubahan |
| `scheduled_departure_hhmm`,`scheduled_arrival_hhmm` | `CRSDepTime`,`CRSArrTime` | string HHMM, simpan kode sumber |
| `actual_departure_hhmm`,`actual_arrival_hhmm` | `DepTime`,`ArrTime` | simpan asli, termasuk representasi `2400` jika ada |
| `departure_delay_minutes`,`arrival_delay_minutes` | `DepDelay`,`ArrDelay` | signed numeric / nullable |
| `departure_delay_positive_minutes`,`arrival_delay_positive_minutes` | `DepDelayMinutes`,`ArrDelayMinutes` | numeric nonnegatif / nullable; jangan dihitung dari signed jika source berbeda |
| `departure_delay_15_flag`,`arrival_delay_15_flag` | `DepDel15`,`ArrDel15` | 0/1→boolean; NULL tetap NULL |
| `cancelled`,`diverted` | `Cancelled`,`Diverted` | validasi 0/1, non-null wajib |
| `cancel_reason_key` | `Cancelled`,`CancellationCode` | lookup seperti tabel dimensi; FK nullable namun noncancel gunakan 0 |
| `distance_miles` | `Distance` | numeric ≥0 nullable |
| `scheduled_elapsed_minutes`,`actual_elapsed_minutes`,`air_time_minutes` | `CRSElapsedTime`,`ActualElapsedTime`,`AirTime` | numeric / nullable |
| `flights_count` | `Flights` | numeric bilangan bulat 0..32767; cek sebelum cast ke SMALLINT; perlu aturan bila source NULL |
| `data_quality_status` | cek validasi | `VALID` untuk sukses, `FLAGGED` jika ada anomaly tertoleransi, belum pasti sampai aturan ditetapkan |

**Catatan:** code `Diverted=0` disertai informasi pengalihan tidak otomatis salah (temuan *air return*). Jangan menghapus record ini.

### 4.2 `dw.fact_delay` — kategori positif per penerbangan

**Grain:** satu `(flight_key, delay_type_key)` untuk nilai penyebab >0. Sumber `stg.otp_raw` dihubungkan ke `fact_flight` via `(source_file,source_row_number)`. Lakukan *unpivot* dari lima kolom penyebab, mapping ke `dim_delay_type.source_column`; `NULL` dibiarkan tidak menjadi baris. Validasi tidak ada duplikat pasangan dan `delay_minutes>0`. **Jangan menyamakan jumlah lima sebab secara otomatis dengan `ArrDelay`**; perbedaan definisi dan cakupan harus dijelaskan.

### 4.3 `dw.fact_traffic` — agregasi T-100 per grain

**Grain:** satu `(month_key, airline_key, route_key, aircraft_key, service_class_key)`.

| Kolom target | Sumber T-100 | Aturan |
|---|---|---|
| Dimensional keys | `YEAR`,`MONTH`,`AIRLINE_ID`,`ORIGIN_AIRPORT_ID`,`DEST_AIRPORT_ID`,`AIRCRAFT_TYPE`,`CLASS` | validasi/mapping ID→surrogate terlebih dahulu; **jangan** agregasi berdasarkan key `-1` ketika source ID tersedia tetapi mapping gagal |
| `departures_scheduled` | `DEPARTURES_SCHEDULED` | SUM setelah konversi bilangan bulat |
| `departures_performed` | `DEPARTURES_PERFORMED` | SUM |
| `seats` | `SEATS` | SUM |
| `passengers` | `PASSENGERS` | SUM |
| `freight` | `FREIGHT` | SUM (satuan tetap mengikuti sumber; jangan dikonversi tanpa justifikasi) |
| `ramp_to_ramp_minutes` | `RAMP_TO_RAMP` | SUM dengan penanda anomali |
| `air_time_minutes` | `AIR_TIME` | SUM dengan penanda anomali |
| `distance_miles` | `DISTANCE` | nilai tunggal hanya bila konsisten dalam grup; **bukan SUM** |
| `source_row_count` | metadata sumber | COUNT(*) per kelompok |
| `has_time_anomaly`,`anomaly_reason` | hasil pemeriksaan ABX | cek baris dengan `AIR_TIME/DEPARTURES_PERFORMED >1000` dan `DEPARTURES_PERFORMED>0`; flag group jika salah satu anggotanya flag; ambang proyek, bukan aturan BTS |

**TERUJI sebelumnya:** 108.598 baris T-100 → 108.499 kombinasi; 98 kelompok berulang (197 baris), 99 baris tergabung; DISTANCE konsisten; selisih total 7 measure = 0 pada agregasi berdasarkan natural key. **BELUM TERUJI di DWH:** apakah mapping surrogate key mempertahankan 108.499 kombinasi; ini wajib dibuktikan kembali sebelum INSERT final.

**Anomali ABX Februari:** sumber tetap, jangan koreksi/dihapus. 50 catatan di atas ambang proyek, nilai rata-rata AIR/RAMP dapat menyesatkan apabila tidak memberi konteks/flag. Jangan menggabungkan time anomaly ke KPI yang dianggap bersih tanpa menyebutkan statusnya.

## 5. Gate validasi sebelum dan sesudah load

| Gate | Syarat kelulusan |
|---|---|
| G1 — Staging | OTP = 1.645.503, T-100 = 108.598; log ingestion cocok per file (sudah diverifikasi berdasarkan output pengguna) |
| G2 — Natural-key mapping | tidak ada pasangan ID→kode yang konflik tanpa keputusan; semua ID valid bisa ditelusuri; aturan unknown dicatat |
| G3 — Integritas dimensi | key unik; semua `route_key` mengacu pasangan bandara benar; tiga bulan tercatat |
| G4 — Fact flight | row count + quarantined/rejected = source count; unique source; flags/NULL konsisten |
| G5 — Fact delay | setiap `(flight_key,delay_type_key)` unik; semua durasi >0; rekonsiliasi lima penyebab |
| G6 — Fact traffic | target 108.499 hanya jika mapping tidak mengubah grain; `SUM(source_row_count)=108598`, 7 measure total cocok persis |
| G7 — Re-run | tidak menggandakan baris fakta dan log batch jelas |
| G8 — Dashboard | setiap angka agregat diverifikasi Source → Staging → DWH → Mart → Dashboard pada fase lanjut |

## 6. Risiko dan keputusan terbuka

1. **Konflik ID/kode maskapai-bandara**: belum diperiksa dalam staging; perlu SQL preflight (disertakan sebagai `07_preflight_etl_mapping.sql`).
2. **Unknown member**: tanggal/waktu `dim_date` tidak memiliki unknown key dan `fact_flight.flight_date_key` wajib valid; kasus tanggal invalid harus ditolak/ditinjau, tidak asal mengisi key.
3. **Kelas layanan T-100 F/G/L/P**: pastikan kode sumber berada dalam daftar seed dan deskripsi sesuai dokumentasi resmi.
4. **Airline code OTP**: `Reporting_Airline` dan T-100 `UNIQUE_CARRIER` dapat berbeda; natural ID DOT/BTS jadi poros pemetaan, bukan string kode.
5. **DISTANCE**: 0 dan rute asal=tujuan tidak otomatis dihapus. Nilai jarak dalam `dim_route` tidak harus sama dengan nilai `fact_traffic` apabila ada perbedaan antar-sumber.
6. **Audit lineage many-to-one**: `source_row_count` saja tidak cukup untuk menelusuri *setiap* sumber yang tergabung; di fase load traffic harus ditambah mekanisme tabel pemetaan (mis. `etl.traffic_source_link`) atau query deterministik tersimpan.
7. **Perubahan rerun**: harus eksplisit apakah full refresh atau incremental/upsert per file; rancangan operasi final belum disahkan.
8. **Metode MTI**: **SUS**, pengujian setelah dashboard berfungsi dengan responden dan instrumen asli; bukan bagian transformasi dataset.

## 7. Urutan implementasi setelah dokumen ini

1. Jalankan SQL preflight **hanya baca**.
2. Tinjau hasil mapping konflik/invalid dan aturan NULL sebelum ada SQL INSERT.
3. Tulis `08_load_dimensions.sql`/Python ETL dengan transaksi, audit, validasi, dan re-run.
4. Validasi dimensi; baru lakukan ETL 3 fakta.
5. Data Mart/dashboard interaktif dan pengujian SUS.

**Penting:** dokumen ini adalah rancangan kerja, bukan bukti bahwa load dimensi/fakta sudah dijalankan atau tervalidasi.
