# ReiNusa Airlines — KPI Dictionary dan Perencanaan Data Mart (v1)

**Fase:** 5.1 — Business Intelligence Analytics  
**Periode cakupan:** Januari–Maret 2025  
**Lingkungan:** PostgreSQL `reinusa_bi` (schema `dw` dan `mart`)  
**Metode evaluasi dashboard:** System Usability Scale (SUS)  
**Status:** Rancangan definisi KPI; hasil nilai belum dihitung/diuji melalui SQL preflight KPI.

## 1. Tujuan dan batasan

Dashboard bertujuan membantu ReiNusa Airlines sebagai **organisasi studi kasus** menganalisis *benchmark* industri penerbangan domestik AS. Data OTP dan T-100 berasal dari BTS, **bukan** data operasional internal ReiNusa. Jangan menyebut angka sumber sebagai kinerja operasional aktual ReiNusa.

Data Warehouse sudah divalidasi pada tahap sebelumnya: `dw.fact_flight` **1.645.503**, `dw.fact_delay` **501.698**, dan `dw.fact_traffic` **108.499** baris; `etl.traffic_source_link` **108.598** hubungan sumber. Validasi pada Fase 5 wajib memeriksa definisi *KPI*, bukan hanya jumlah baris fakta.

**Prinsip penting:** OTP dan T-100 memiliki cakupan serta granularitas berbeda. Analisis lintas sumber hanya membandingkan hasil agregasi pada dimensi yang sepadan (misalnya bulan + maskapai/rute), **bukan** menjumlahkan penerbangan dari kedua fakta atau membagi `PASSENGERS` T-100 dengan jumlah penerbangan OTP.

## 2. Konvensi perhitungan

- Persentase = 100 × pembilang / denominator, dengan `NULLIF(denominator,0)`; jika denominator nol, hasil `NULL` (bukan 0%).
- Untuk persentase, simpan pembilang dan denominator pada mart sehingga filter dashboard tetap menghitung **rasio dari total**, bukan `AVG(persentase)`.
- OTP *eligible arrival* = `cancelled = FALSE AND diverted = FALSE AND arrival_delay_minutes IS NOT NULL`. Penerbangan diverted dikeluarkan dari KPI ketepatan kedatangan tujuan yang dijadwalkan; dapat dilaporkan dalam KPI tersendiri.
- `arrival_delay_minutes <= 14` berarti tepat waktu menurut ambang 15 menit (termasuk penerbangan tiba lebih awal/bernilai negatif). Ambang ini konsisten dengan indikator keterlambatan ≥15 menit yang digunakan sumber; bandingkan juga dengan `arrival_delay_15_flag` sebelum finalisasi.
- Rata-rata keterlambatan kedatangan *signed* (`AVG(arrival_delay_minutes)`) bisa negatif; berbeda dari rata-rata **menit terlambat positif** (`AVG(arrival_delay_positive_minutes)`). Jangan menukar kedua indikator.
- `fact_delay` memiliki grain satu sebab positif per penerbangan; jumlah barisnya bukan jumlah penerbangan terlambat. Untuk penerbangan unik gunakan `COUNT(DISTINCT flight_key)`.
- `fact_traffic.has_time_anomaly` menandai kombinasi yang mengandung anomali investigasi ABX Februari 2025. Nilainya tetap dipertahankan pada sumber dan fakta. KPI berbasis durasi dari T-100 memerlukan opsi pengecualian eksplisit atau tampilkan peringatan, **bukan** penghapusan otomatis.
- `dw.dim_service_class`: `F` dan `L` adalah kelas yang melayani penumpang; `G` dan `P` adalah all-cargo. Tinjau definisi resmi sebelum publikasi. Passenger Load Factor hanya relevan bagi kelompok kursi >0 di kelas F/L, dan perlu pemeriksaan `PASSENGERS > SEATS` serta anomali lain.
- Satuan `distance_miles` = mil; `air_time_minutes` dan `ramp_to_ramp_minutes` = menit. Satuan `FREIGHT` perlu dikonfirmasi terhadap dokumentasi BTS sebelum dicantumkan di kartu KPI.

## 3. KPI Dictionary

| ID | Nama tampilan | Sumber | Numerator / ekspresi | Denominator & filter | Format / catatan |
|---|---|---|---|---|---|
| O01 | Scheduled flight records | `dw.fact_flight` | `COUNT(*)` | — | Jumlah catatan penerbangan yang tercakup dalam OTP, **bukan** jumlah unik penerbangan T-100 |
| O02 | On-Time Arrival Rate | `dw.fact_flight` | `COUNT(*) FILTER (WHERE arrival_delay_minutes <= 14 AND eligible)` | `COUNT(*) FILTER (WHERE eligible)` | %, penerbangan cancelled/diverted/arrival NULL dikecualikan |
| O03 | Arrival Delay ≥15 min Rate | `dw.fact_flight` | `COUNT(*) FILTER (WHERE arrival_delay_minutes >= 15 AND eligible)` | Total `eligible` | %, saling melengkapi O02 untuk data numerik yang valid |
| O04 | Cancellation Rate | `dw.fact_flight` | `COUNT(*) FILTER (WHERE cancelled)` | `COUNT(*)` | % dari catatan OTP |
| O05 | Diversion Rate | `dw.fact_flight` | `COUNT(*) FILTER (WHERE diverted)` | `COUNT(*)` | % dari catatan OTP; tampilkan definisi ini pada tooltip |
| O06 | Average Arrival Delay (signed) | `dw.fact_flight` | `SUM(arrival_delay_minutes)` / `COUNT(arrival_delay_minutes)` untuk eligible | eligible yang mempunyai nilai arrival delay | Menit; dapat negatif |
| O07 | Average Positive Arrival Delay | `dw.fact_flight` | `SUM(arrival_delay_positive_minutes)` / `COUNT(arrival_delay_positive_minutes)` untuk eligible | eligible dengan nilai positif-delay non-NULL | Menit; termasuk 0 pada penerbangan eligible yang mempunyai nilai 0; jelaskan interpretasi |
| O08 | Delay-Cause Minutes | `dw.fact_delay` | `SUM(delay_minutes)` | — | Menit, bisa dipecah lima jenis sebab |
| O09 | Flights With Reported Positive Causes | `dw.fact_delay` | `COUNT(DISTINCT flight_key)` | — | Jangan samakan dengan O03 |
| T01 | Departures Performed | `dw.fact_traffic` | `SUM(departures_performed)` | — | Jumlah keberangkatan terlaksana T-100 |
| T02 | Seats Offered | `dw.fact_traffic` | `SUM(seats)` | — | Kursi kapasitas, filter berdasarkan kelas layanan |
| T03 | Passengers Carried | `dw.fact_traffic` | `SUM(passengers)` | — | Penumpang T-100 |
| T04 | Passenger Load Factor (segment proxy) | `dw.fact_traffic` + `dw.dim_service_class` | `SUM(passengers)` pada F/L dan `seats > 0` | `SUM(seats)` pada baris yang sama | %; rasio penumpang/kursi tingkat segmen, **bukan** revenue passenger miles/available seat miles |
| T05 | Freight Volume | `dw.fact_traffic` | `SUM(freight)` | — | Satuan sumber harus dipastikan; pisahkan analisis kargo bila relevan |
| T06 | Traffic Source Rows Represented | `dw.fact_traffic` | `SUM(source_row_count)` | — | QA/lineage, bukan KPI bisnis utama |
| Q01 | T-100 Flagged Traffic Combinations | `dw.fact_traffic` | `COUNT(*) FILTER (WHERE has_time_anomaly)` | — | Data quality: flag investigasi ABX, bukan fakta telah salah |

**Tidak dipakai sebagai KPI inti saat ini:** “flight capacity utilization” yang tidak didefinisikan jelas; “average flight duration T-100” tanpa perlakuan anomali; rasio T-100/OTP langsung; metrik berbasis tanggal harian T-100 (sumber hanya bulanan).

## 4. Dimensi filter, drill-down, dan batasan grain

| Analisis | Grain minimal data mart | Filter / drill-down aman |
|---|---|---|
| Executive OTP | Bulan / harian | bulan → tanggal; maskapai; bandara asal/tujuan; status penerbangan |
| Delay | Bulan × maskapai × kategori sebab | bulan; maskapai; penyebab; rincian penerbangan melalui relasi `fact_delay.flight_key` |
| Route & airport | Bulan × maskapai × rute | maskapai; kode bandara asal–tujuan; *directed route* |
| Capacity / traffic | Bulan × maskapai × rute × kelas | bulan; maskapai; rute; kelas layanan; tipe pesawat |
| Quality monitor | Bulan × sumber / metrik | tanda anomali ABX; cek pengayaan dimensi; lineage |

**Catatan:** Jangan menggabungkan tabel fakta ke fakta pada tingkat baris. Perbandingan OTP vs T-100 harus dilakukan setelah agregasi masing-masing pada *shared dimensions* dengan label cakupan data.

## 5. Rancangan objek mart (usulan, belum dibuat)

1. `mart.v_otp_monthly`: hitungan OTP, `eligible_arrivals`, `on_time_arrivals`, `delayed_15_arrivals`, `cancelled_flights`, `diverted_flights`, `sum_arr_delay`, `count_arr_delay`. Digunakan untuk kartu KPI bulanan dan tren.
2. `mart.v_otp_daily`: indikator yang sama per `flight_date_key` untuk tren harian / kalender.
3. `mart.v_delay_cause_monthly`: `month_key`, `airline_key`, `delay_type_key`, `COUNT(*)`, `SUM(delay_minutes)`, dan `COUNT(DISTINCT flight_key)`; tidak boleh dijumlahkan lintas kategori untuk memperoleh jumlah penerbangan unik.
4. `mart.v_traffic_monthly`: agregat T-100 per bulan (semua kelas), jumlah keberangkatan/seat/passenger/freight, total flag dan jejak sumber. **Tidak** otomatis digunakan untuk menghitung load factor jika mencakup all-cargo.
5. `mart.v_traffic_passenger_monthly`: hanya kelas F/L dengan `seats > 0`, beserta `SUM(passengers)` dan `SUM(seats)` untuk rasio proxy.
6. `mart.v_airline_route_monthly_otp` dan `mart.v_airline_route_monthly_traffic`: masing-masing dibuat terpisah. Dapat dibandingkan pada level bulan–maskapai–rute **dengan catatan cakupan**; bukan FULL JOIN baris sumber.

**Strategi awal:** PostgreSQL `VIEW` untuk menjaga definisi konsisten dan sederhana. Ukur waktu respons Metabase untuk filter/populer; baru pertimbangkan `MATERIALIZED VIEW`/indeks dan strategi refresh bila diperlukan. Jangan membuat materialized view yang menyembunyikan perubahan data sebelum refresh.

## 6. Rancangan UI dashboard “WOW” yang tetap usable

- Halaman utama: ringkasan KPI + tren bulanan/harian + status kualitas data yang jelas.
- Halaman Reliability: keterlambatan dan pembatalan dengan filter maskapai, bulan, bandara serta drill-down.
- Halaman Network: rute dan bandara; peta hanya bila lokasi/koordinat telah tersedia dan tervalidasi, jika tidak gunakan matriks/ranking rute.
- Halaman Capacity: keberangkatan, kursi, penumpang, load factor proxy, kargo; filter kelas layanan.
- Filter global konsisten, tombol reset, tooltip definisi KPI, label satuan, placeholder yang menyatakan “tidak ada data” vs nilai nol.
- Untuk SUS: rancang skenario tugas nyata (memfilter maskapai, membandingkan dua bulan, menemukan rute, menjelaskan denominator); survei SUS 10 butir setelah pengujian. Jangan mengarang responden atau hasil skor.
- Metabase tetap kandidat pertama; evaluasi kemampuan kustomisasi dan interaksi lebih jauh sebelum keputusan final platform tampilan.

## 7. Gerbang validasi sebelum membuat view

Jalankan `16_preflight_kpi_mart.sql` (read-only) dan periksa:

1. Hitungan eligible, on-time, delayed 15, cancelled dan diverted per bulan; `eligible = on_time + delayed_15` jika keterlambatan numerik adalah bilangan menit yang terklasifikasikan pada ambang yang sama.
2. Kesesuaian `arrival_delay_15_flag` vs nilai numerik untuk kelompok eligible; catat ketidaksesuaian bila ada.
3. Jumlah T-100 untuk kelas F/L dengan kursi positif, nilai anomali `passengers > seats`, dan `seats = 0` pada kelas penumpang.
4. Total T-100 menurut kelas layanan dan flag anomali; hindari menampilkan PLF tanpa cakupan jelas.
5. Kardinalitas dan denominator nol pada tiap periode.

**Status:** Semua nilai KPI di dashboard masih menunggu eksekusi preflight serta validasi `Source → DWH → Mart → Dashboard`. Jangan mengklaim hasil analisis bisnis sebelum ada output aktual.
