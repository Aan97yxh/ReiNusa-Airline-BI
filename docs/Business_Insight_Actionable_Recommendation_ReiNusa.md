# Business Insight dan Actionable Recommendation
## ReiNusa Aviation Intelligence

## 1. Tujuan Analisis

Analisis Business Insight bertujuan untuk mengubah data historis penerbangan menjadi informasi yang mendukung pengambilan keputusan operasional berbasis data.

Analisis menggunakan dataset Bureau of Transportation Statistics (BTS) periode Januari–Maret 2025 yang telah diproses melalui Data Warehouse dan Data Mart ReiNusa Aviation Intelligence.

## 2. Kesinambungan Rancangan UTS dan Implementasi UAS

Pada tahap UTS, proyek berfokus pada perancangan Data Warehouse dan identifikasi potensi analisis. Pada tahap UAS, rancangan tersebut direalisasikan melalui implementasi ETL, Data Warehouse, Data Mart, dan Dashboard Business Intelligence.

| Potensi Analisis UTS | Realisasi Analisis UAS |
|---|---|
| On-time rate | Evaluasi ketepatan waktu kedatangan |
| Tren keterlambatan | Analisis bulanan dan pola per jam |
| Pembatalan | Evaluasi tren cancellation rate |
| Penyebab delay | Identifikasi kontribusi penyebab keterlambatan |
| Volume dan load factor | Analisis volume dan utilisasi kapasitas |
| Perbandingan pola | Perbandingan maskapai dan rute |

Pertanyaan analitis utama pada tahap UTS adalah:

> Pada jam keberangkatan atau rute mana keterlambatan paling menonjol dan bagaimana dibandingkan volume penerbangan?

Pertanyaan tersebut dijawab melalui analisis temporal dan pemeringkatan rute berdasarkan tingkat serta jumlah keterlambatan.

## 3. Metodologi Analisis

Analisis menggunakan Data Mart yang telah tersedia pada schema `mart`.

| Data Mart | Kegunaan |
|---|---|
| v_otp_monthly | Kinerja penerbangan bulanan |
| v_delay_cause_monthly | Penyebab keterlambatan |
| v_otp_hourly_airline | Pola keterlambatan berdasarkan jam |
| v_airline_route_monthly_otp | Analisis rute dan maskapai |
| v_airline_route_monthly_traffic | Analisis volume dan kapasitas |
| v_traffic_monthly | Kinerja traffic bulanan |
| v_traffic_passenger_monthly | Rasio penumpang terhadap kursi |

Persentase dihitung berdasarkan agregasi pembilang dan penyebut, bukan rata-rata sederhana dari persentase masing-masing kelompok.

Seluruh analisis menggunakan periode Januari–Maret 2025.

## 4. Business Insight Utama

### 4.1 Insight 01 — Penurunan Ketepatan Waktu pada Februari

**Temuan aktual**

Overall On-Time Arrival Rate selama Q1 2025 adalah 80,31%.

| Bulan | Flight Records | On-Time Rate | Delay Rate |
|---|---:|---:|---:|
| Januari | 539747 | 81,21% | 18,79% |
| Februari | 504884 | 79,23% | 20,77% |
| Maret | 600872 | 80,41% | 19,59% |

Februari memiliki tingkat ketepatan waktu terendah, dengan penurunan sebesar 1,98 poin persentase dibandingkan Januari.

**Dampak bisnis**

Penurunan ketepatan waktu berpotensi mengganggu kesinambungan jadwal, koneksi penerbangan, dan pengalaman penumpang.

**Actionable Recommendation**

- Mengidentifikasi maskapai, rute, dan jam operasional dengan kontribusi keterlambatan terbesar pada Februari.
- Mengevaluasi kesiapan sumber daya operasional pada kelompok penerbangan yang memiliki tingkat keterlambatan tinggi.
- Melakukan pemantauan KPI ketepatan waktu secara berkala.

**Stakeholder:** Flight Operations Manager.

**KPI evaluasi:** On-Time Arrival Rate dan Arrival Delay Rate.

### 4.2 Insight 02 — Dominasi Late Aircraft Delay

**Temuan aktual**

| Indikator | Nilai |
|---|---:|
| Total durasi penyebab keterlambatan tercatat | 22733373 menit |
| Late Aircraft Delay | 8427350 menit |
| Kontribusi Late Aircraft Delay | 37,1% |

Late Aircraft merupakan kategori penyebab keterlambatan dengan kontribusi durasi terbesar.

**Dampak bisnis**

Keterlambatan kedatangan pesawat dari penerbangan sebelumnya berpotensi mengganggu jadwal penerbangan berikutnya dan meningkatkan risiko keterlambatan berantai.

**Actionable Recommendation**

- Mengevaluasi rotasi pesawat.
- Meninjau kecukupan turnaround time.
- Mengevaluasi buffer antarjadwal penerbangan.
- Memprioritaskan pemeriksaan rotasi dengan kontribusi Late Aircraft Delay yang tinggi.

**Stakeholder:** Airline Operations Manager.

**KPI evaluasi:** Total Late Aircraft Delay Minutes dan kontribusinya terhadap durasi penyebab keterlambatan tercatat.

### 4.3 Insight 03 — Penurunan Tingkat Pembatalan Penerbangan

**Temuan aktual**

| Bulan | Cancelled Records | Cancellation Rate |
|---|---:|---:|
| Januari | 16312 | 3,02% |
| Februari | 7405 | 1,47% |
| Maret | 6923 | 1,15% |

Cancellation rate menurun sebesar 1,87 poin persentase dari Januari hingga Maret.

**Dampak bisnis**

Penurunan pembatalan menunjukkan peningkatan proporsi penerbangan yang tidak dibatalkan dan berpotensi mengurangi gangguan perjalanan penumpang.

**Actionable Recommendation**

- Mengidentifikasi kondisi operasional yang berkaitan dengan penurunan pembatalan.
- Mengevaluasi maskapai dan rute yang masih memiliki cancellation rate tinggi.
- Mempertahankan pemantauan risiko pembatalan pada periode berikutnya.

**Stakeholder:** Operations Control Center.

**KPI evaluasi:** Cancellation Rate dan Cancelled Flight Count.

### 4.4 Insight 04 — Prioritas Keterlambatan Berdasarkan Jam, Rute, dan Volume

#### A. Analisis berdasarkan jam keberangkatan

| Jam Keberangkatan | Total Penerbangan | Kedatangan Terlambat | Delay Rate |
|---|---:|---:|---:|
| 02.00–02.59 | 653 | 441 | 68,16% |
| 08.00–08.59 | 104557 | 13598 | 13,04% |
| 17.00–17.59 | 99361 | 22782 | 23,00% |
| 18.00–18.59 | 97089 | 24336 | 25,15% |
| 19.00–19.59 | 84692 | 22526 | 26,68% |
| 20.00–20.59 | 75924 | 21811 | 28,83% |
| 23.00–23.59 | 17677 | 8092 | 45,95% |

Jam 02.00 memiliki tingkat keterlambatan tertinggi, tetapi volume penerbangannya relatif rendah.

Jam 18.00 memiliki jumlah kedatangan terlambat terbanyak, yaitu 24336 penerbangan.

Rentang keberangkatan terjadwal pukul 17.00–20.59 menghasilkan total 91455 kedatangan terlambat.

Dengan demikian, kelompok waktu tersebut merupakan kandidat prioritas perbaikan berdasarkan besarnya jumlah penerbangan terdampak.

#### B. Validasi cakupan analisis temporal

| Indikator | Jumlah |
|---|---:|
| Total flight records | 1645503 |
| Flight records dengan jam valid 0–23 | 1615943 |
| Flight records dengan scheduled_hour -1 | 29560 |
| Eligible arrivals keseluruhan | 1611046 |
| Eligible arrivals dalam analisis per jam | 1611046 |
| Cakupan eligible arrivals | 100% |

Seluruh 29560 penerbangan yang tidak disertakan dalam analisis per jam merupakan penerbangan yang dibatalkan dan memiliki scheduled_hour -1.

Tidak terdapat kehilangan populasi eligible arrivals akibat pengecualian tersebut.

#### C. Analisis berdasarkan rute

Distribusi volume menunjukkan terdapat 5914 rute berarah, dengan median 166 eligible arrivals dan persentil ke-75 sebesar 352.

Batas minimum 500 eligible arrivals digunakan untuk pemeringkatan berdasarkan delay rate. Sebanyak 948 rute memenuhi batas tersebut.

| Rute | Total Penerbangan | Kedatangan Terlambat | Delay Rate |
|---|---:|---:|---:|
| BOS–PBI | 730 | 276 | 38,60% |
| ORD–LGA | 2757 | 618 | 22,80% |
| ATL–DCA | 1708 | 535 | 32,90% |

BOS–PBI memiliki tingkat keterlambatan tertinggi dalam kelompok rute dengan minimal 500 eligible arrivals.

ORD–LGA memiliki jumlah kedatangan terlambat terbanyak.

ATL–DCA merupakan kandidat prioritas perbaikan karena muncul dalam kelompok sepuluh rute teratas berdasarkan tingkat maupun jumlah keterlambatan.

#### D. Analisis pendukung antar-maskapai

| Maskapai | Total Penerbangan | On-Time Rate | Cancellation Rate |
|---|---:|---:|---:|
| HA | 19514 | 84,02% | 1,37% |
| WN | 327938 | 83,51% | 1,40% |
| OH | 62583 | 71,31% | 7,60% |

HA memiliki tingkat ketepatan waktu tertinggi dalam cakupan analisis.

WN memiliki volume penerbangan tertinggi dengan tingkat ketepatan waktu di atas nilai agregat keseluruhan.

OH memiliki tingkat ketepatan waktu terendah dan cancellation rate tertinggi.

Perbedaan karakteristik jaringan rute dan kondisi operasional perlu diperhitungkan sebelum melakukan benchmarking lebih lanjut.

**Dampak bisnis**

Pemeringkatan berdasarkan persentase saja berpotensi mengabaikan kelompok penerbangan dengan jumlah keterlambatan absolut yang besar.

Penggunaan indikator tingkat keterlambatan dan volume secara bersamaan membantu menentukan prioritas investigasi operasional.

**Actionable Recommendation**

- Memprioritaskan evaluasi operasional pada kelompok jadwal keberangkatan pukul 17.00–20.59.
- Mengevaluasi ORD–LGA berdasarkan besarnya jumlah penerbangan terlambat.
- Mengevaluasi BOS–PBI berdasarkan tingginya tingkat keterlambatan.
- Mempertimbangkan ATL–DCA sebagai kandidat prioritas gabungan.
- Melakukan benchmarking antar-maskapai dengan mempertimbangkan karakteristik rute dan volume.

**Stakeholder:** Airline Operations Manager dan Network Planner.

**KPI evaluasi:** Arrival Delay Rate, Delayed Arrival Count, dan Flight Volume.

### 4.5 Insight 05 — Peningkatan Utilisasi Kapasitas Penumpang

**Temuan aktual**

| Bulan | Passenger Load Factor Proxy |
|---|---:|
| Januari | 74,82% |
| Februari | 75,64% |
| Maret | 78,48% |
| Q1 2025 | 76,42% |

Rasio penumpang terhadap kursi meningkat sebesar 3,66 poin persentase dari Januari hingga Maret.

**Dampak bisnis**

Peningkatan rasio menunjukkan bahwa proporsi kapasitas kursi yang digunakan penumpang semakin tinggi pada periode pengamatan.

**Actionable Recommendation**

- Mengevaluasi kesesuaian kapasitas kursi dengan volume penumpang pada masing-masing rute.
- Mengidentifikasi rute dengan utilisasi tinggi sebagai kandidat evaluasi penambahan kapasitas.
- Mengidentifikasi rute dengan utilisasi rendah sebagai kandidat evaluasi frekuensi atau kapasitas.
- Mempertimbangkan biaya, pendapatan, dan karakteristik permintaan sebelum mengambil keputusan perubahan kapasitas.

**Stakeholder:** Network and Capacity Planner.

**KPI evaluasi:** Passenger Load Factor Proxy, Passenger Volume, dan Seat Capacity.

## 5. Ringkasan Insight, Impact, dan Recommendation

| Insight | Impact | Recommendation |
|---|---|---|
| OTP Februari terendah, 79,23% | Risiko gangguan jadwal dan layanan | Evaluasi kelompok penerbangan dengan keterlambatan tinggi |
| Late Aircraft Delay mendominasi 37,1% | Risiko keterlambatan berantai | Evaluasi rotasi pesawat dan turnaround time |
| Cancellation rate turun dari 3,02% menjadi 1,15% | Potensi penurunan gangguan perjalanan | Identifikasi faktor pendukung dan pertahankan pemantauan |
| Jam 18.00 mencatat 24336 kedatangan terlambat; ATL–DCA memiliki risiko dan dampak tinggi | Kebutuhan prioritas operasional berdasarkan volume dan tingkat keterlambatan | Prioritaskan kelompok jam dan rute terdampak |
| Load Factor Proxy Maret mencapai 78,48% | Peningkatan utilisasi kapasitas | Evaluasi kapasitas dan frekuensi berdasarkan permintaan |

## 6. Data Quality Insight

Selain insight bisnis, implementasi menghasilkan temuan kualitas data sebagai berikut.

| Temuan | Jumlah | Rekomendasi |
|---|---:|---|
| Anomali durasi agregat T100 | 50 | Investigasi sumber data yang ditandai |
| Baris penumpang melebihi kursi | 6 | Evaluasi konsistensi data sumber |
| Kode tipe pesawat belum terverifikasi | 119 | Lengkapi referensi pemetaan tipe pesawat |

Temuan tersebut digunakan untuk mendukung Data Governance dan Data Quality, bukan sebagai kesimpulan langsung mengenai kinerja operasional maskapai.

## 7. Reproduksi Analisis

Query analisis didokumentasikan dalam:

`sql/26_business_insight_analysis.sql`

Bukti hasil query tersedia pada direktori `docs/evidence/`.

Dashboard V2 digunakan sebagai media penyajian dan eksplorasi informasi bisnis. Analisis SQL tambahan digunakan untuk memperdalam temuan dan menjawab pertanyaan analitis UTS.

## 8. Keterbatasan Analisis

1. Dataset terbatas pada Januari–Maret 2025.
2. Analisis bersifat deskriptif dan tidak membuktikan hubungan sebab-akibat.
3. Analisis temporal mengukur keterlambatan kedatangan berdasarkan jam keberangkatan terjadwal.
4. Batas minimum 500 eligible arrivals merupakan keputusan analitis, bukan standar resmi industri.
5. Perbandingan maskapai belum mengendalikan perbedaan jaringan rute dan kondisi operasional.
6. Passenger Load Factor Proxy merupakan rasio penumpang terhadap kursi, bukan load factor resmi berbasis RPM/ASM.
7. Dataset OTP dan T100 memiliki cakupan dan grain berbeda sehingga volume keduanya tidak dapat disamakan secara langsung.
8. Dampak finansial dan peningkatan kinerja setelah penerapan rekomendasi belum diukur.
9. Rekomendasi merupakan usulan tindakan berdasarkan temuan aktual, bukan tindakan yang telah diterapkan oleh maskapai.
10. Query individual telah digunakan dalam analisis, tetapi script SQL 26 secara keseluruhan belum diuji ulang.

## 9. Kesimpulan

ReiNusa Aviation Intelligence berhasil merealisasikan potensi analisis yang dirancang pada tahap UTS menjadi informasi bisnis berdasarkan data aktual.

Pertanyaan mengenai jam dan rute dengan keterlambatan paling menonjol berhasil dijawab melalui kombinasi indikator delay rate, jumlah keterlambatan, dan volume penerbangan.

Implementasi Data Warehouse dan Business Intelligence mendukung evaluasi ketepatan waktu, penyebab keterlambatan, pembatalan, perbandingan kinerja, serta utilisasi kapasitas penumpang.

Hasil tersebut dapat digunakan sebagai dasar pendukung pengambilan keputusan operasional dan penentuan prioritas investigasi berbasis data.