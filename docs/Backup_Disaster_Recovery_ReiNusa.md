# Backup, Disaster Recovery, RPO, dan RTO
## ReiNusa Aviation Intelligence

## 1. Tujuan

Implementasi Backup dan Disaster Recovery bertujuan untuk melindungi aset data, mengurangi risiko kehilangan data, menjaga keberlangsungan proses Business Intelligence, serta memastikan database dapat dipulihkan dan divalidasi setelah terjadi kegagalan.

## 2. Ruang Lingkup

Backup mencakup empat schema utama pada database PostgreSQL `reinusa_bi`.

| Schema | Cakupan |
|---|---|
| stg | Staging dan raw data |
| dw | Dimension dan fact tables |
| mart | Data Mart dan indikator bisnis |
| etl | Ingestion log dan data lineage |

Backup dilakukan menggunakan pendekatan full logical backup.

## 3. Komponen Implementasi

| Komponen | Implementasi |
|---|---|
| Database Management System | PostgreSQL 18.6 |
| Backup script | `scripts/backup_database.py` |
| Backup utility | pg_dump |
| Recovery utility | pg_restore |
| Backup format | Custom compressed (.dump) |
| Backup verification | pg_restore --list |
| Recovery database | reinusa_recovery_test |
| Recovery validation | `sql/25_validate_disaster_recovery.sql` |
| Logging | Python logging |

## 4. Strategi Backup

### 4.1 Mekanisme Backup

Proses backup dilaksanakan melalui tahapan berikut:

1. Memvalidasi konfigurasi database lokal.
2. Memastikan direktori penyimpanan backup tersedia.
3. Menjalankan pg_dump dengan format custom compressed.
4. Menyimpan hasil sementara menggunakan ekstensi .partial.
5. Memastikan proses backup berhasil dan file tidak kosong.
6. Memeriksa daftar objek backup menggunakan pg_restore --list.
7. Mengubah nama file menjadi .dump setelah pemeriksaan berhasil.
8. Mencatat hasil, ukuran file, dan durasi backup.

Penggunaan file sementara bertujuan untuk menghindari penggunaan file backup yang belum selesai sebagai arsip pemulihan.

Pemeriksaan pg_restore --list memverifikasi keterbacaan daftar objek arsip, tetapi tidak menggantikan pengujian restore secara langsung.

### 4.2 Lokasi Penyimpanan

Backup disimpan pada direktori:

`%USERPROFILE%\ReiNusa_Backups\`

Direktori tersebut berada di luar direktori proyek dan tidak disertakan dalam repository GitHub.

### 4.3 Eksekusi Backup

Backup dapat dijalankan melalui PowerShell dari root directory proyek dengan virtual environment aktif.

```powershell
python .\scripts\backup_database.py
```

## 5. Hasil Pengujian Backup

Pengujian backup dilaksanakan pada tanggal 4 Desember 2026.

| Parameter | Hasil Aktual |
|---|---|
| Database | reinusa_bi |
| Backup file | reinusa_bi_20261204_233708_633255.dump |
| Creation time | 4 Desember 2026, 23.37.08 |
| Last write time | 4 Desember 2026, 23.37.40 |
| Backup size | 158,50 MiB |
| pg_dump duration | 31,77 detik |
| Total backup duration | 31,80 detik |
| Archive TOC entries | 136 |
| Backup status | SUCCESS |

Keberadaan file backup diperiksa kembali pada tanggal 7 Desember 2026 dan menunjukkan ukuran yang konsisten sebesar 158,50 MiB.

## 6. Disaster Recovery

### 6.1 Strategi Pemulihan

Pengujian Disaster Recovery menggunakan database terpisah untuk menghindari perubahan terhadap database utama.

| Database | Fungsi |
|---|---|
| reinusa_bi | Database utama |
| reinusa_recovery_test | Database pengujian pemulihan |

Pemulihan dilakukan menggunakan arsip backup yang telah dihasilkan sebelumnya.

### 6.2 Prosedur Pemulihan

1. Mengidentifikasi file backup yang akan digunakan.
2. Memastikan PostgreSQL tersedia.
3. Membuat database recovery yang kosong.
4. Menjalankan pg_restore.
5. Memeriksa return code dan keluaran pemulihan.
6. Memvalidasi jumlah baris tabel.
7. Memvalidasi indikator bisnis pada Data Mart.
8. Mendokumentasikan hasil pemulihan.

Contoh perintah pembuatan database recovery baru:

```powershell
createdb -h localhost -p 5432 -U postgres -W reinusa_recovery_test
```

Contoh perintah restore:

```powershell
pg_restore -h localhost -p 5432 -U postgres -W `
    -d reinusa_recovery_test `
    --exit-on-error --verbose `
    "$env:USERPROFILE\ReiNusa_Backups\reinusa_bi_20261204_233708_633255.dump"
```

Perintah tersebut merupakan dokumentasi reproduksi pengujian. Database tujuan harus kosong sebelum proses restore dilakukan.

Database recovery yang sudah tersedia tidak perlu dibuat atau dipulihkan ulang untuk menjalankan validasi.

### 6.3 Hasil Pengujian Restore

| Parameter | Hasil Aktual |
|---|---|
| Recovery database | reinusa_recovery_test |
| Restore utility | pg_restore |
| Exit code | 0 |
| Observed restore duration | 153,21 detik |
| Durasi dalam menit | 2 menit 33,21 detik |
| Restore status | SUCCESS |

Durasi tersebut merupakan waktu pengujian restore yang terukur, termasuk interaksi pada proses autentikasi, dan bukan durasi pemulihan layanan BI secara menyeluruh.

## 7. Validasi Hasil Recovery

### 7.1 Rekonsiliasi Jumlah Baris

| Tabel | Expected | Actual | Status |
|---|---:|---:|---|
| dw.fact_delay | 501698 | 501698 | PASS |
| dw.fact_flight | 1645503 | 1645503 | PASS |
| dw.fact_traffic | 108499 | 108499 | PASS |
| etl.ingestion_file_log | 6 | 6 | PASS |
| etl.traffic_source_link | 108598 | 108598 | PASS |
| stg.otp_raw | 1645503 | 1645503 | PASS |
| stg.t100_raw | 108598 | 108598 | PASS |

Seluruh tujuh tabel menunjukkan jumlah baris yang konsisten dengan baseline sebelum pemulihan.

### 7.2 Validasi Data Mart OTP Monthly

| Indikator | Januari | Februari | Maret |
|---|---:|---:|---:|
| Flight records | 539747 | 504884 | 600872 |
| On-time arrivals | 424139 | 393374 | 476267 |
| Delayed arrivals | 98130 | 103102 | 116034 |
| On-time percentage | 81,21% | 79,23% | 80,41% |
| Cancellation rate | 3,02% | 1,47% | 1,15% |
| Diversion rate | 0,22% | 0,20% | 0,27% |

Status: PASS.

### 7.3 Validasi Data Mart Traffic Monthly

| Indikator | Januari | Februari | Maret |
|---|---:|---:|---:|
| Fact rows | 35862 | 34781 | 37856 |
| Source rows represented | 35895 | 34810 | 37893 |
| Departures performed | 682693 | 651533 | 768499 |
| Passengers | 60827672 | 58651485 | 72828348 |
| Seats | 81298472 | 77539982 | 92805379 |
| Flagged fact rows | 0 | 50 | 0 |

Status: PASS.

### 7.4 Validasi Data Mart Traffic Passenger Monthly

| Indikator | Januari | Februari | Maret |
|---|---:|---:|---:|
| Eligible fact rows | 32043 | 31204 | 34574 |
| Passenger total | 60827672 | 58651484 | 72828347 |
| Seat total | 81295338 | 77538430 | 92803028 |
| Passenger load factor proxy | 74,82% | 75,64% | 78,48% |
| Rows passengers exceed seats | 1 | 3 | 2 |

Status: PASS.

### 7.5 Ringkasan Validasi

| Kelompok Pengujian | Jumlah | Berhasil |
|---|---:|---:|
| Rekonsiliasi tabel | 7 | 7 |
| Validasi Data Mart | 3 | 3 |
| Total | 10 | 10 |

Tingkat keberhasilan validasi adalah 100% terhadap sepuluh objek yang diuji.

Hasil tersebut menunjukkan konsistensi jumlah baris dan indikator agregat, tetapi tidak membuktikan kesamaan seluruh isi database secara individual.

### 7.6 Reproduksi Validasi

Query validasi Disaster Recovery didokumentasikan pada:

`sql/25_validate_disaster_recovery.sql`

Script tersebut digunakan secara terpisah dari master pipeline dan bersifat read-only.

Query dasar telah diuji secara langsung. Mekanisme rekonsiliasi otomatis tambahan dalam script gabungan belum diuji secara terpisah.

## 8. Recovery Point Objective (RPO)

### 8.1 Target RPO

Target RPO ReiNusa Aviation Intelligence ditetapkan sebesar 7 hari.

Target tersebut merupakan batas kehilangan data yang dapat ditoleransi, dengan mempertimbangkan:

- Karakteristik dataset historis Januari–Maret 2025.
- Frekuensi pemrosesan pipeline mingguan.
- Ketersediaan sumber data BTS untuk pemrosesan ulang.
- Kebutuhan pemulihan yang sesuai dengan skala proyek akademik.

### 8.2 Status Pencapaian RPO

Backup mingguan otomatis belum diterapkan.

Oleh karena itu, RPO 7 hari merupakan target kebijakan dan belum dapat dinyatakan tercapai secara operasional.

## 9. Recovery Time Objective (RTO)

### 9.1 Target RTO

Target RTO ditetapkan sebesar 15 menit untuk pemulihan database lokal pada lingkungan PostgreSQL yang tersedia.

Target tersebut mencakup:

1. Identifikasi file backup.
2. Persiapan database recovery.
3. Eksekusi restore.
4. Validasi hasil pemulihan.

### 9.2 Evaluasi Durasi Pemulihan

| Parameter | Durasi |
|---|---:|
| Target RTO | 900 detik |
| Observed restore duration | 153,21 detik |
| Sisa alokasi waktu | 746,79 detik |
| Proporsi waktu restore terhadap target | 17,02% |

Durasi restore yang terukur berada di bawah target RTO.

Namun, pencapaian RTO secara keseluruhan belum terverifikasi karena seluruh tahapan pemulihan belum diukur sebagai satu proses end-to-end.

Target RTO ini tidak mencakup pembangunan ulang perangkat fisik, pemulihan Neon Cloud Database, maupun pemulihan layanan Streamlit secara menyeluruh.

## 10. Kebijakan Backup dan Retensi

| Parameter | Target Kebijakan | Status |
|---|---|---|
| Backup method | Full logical backup | Terimplementasi |
| Backup frequency | Mingguan | Belum otomatis |
| Backup retention | Empat backup mingguan | Belum diterapkan |
| Backup format | Custom compressed | Terimplementasi |
| Primary storage | Direktori lokal di luar proyek | Terimplementasi |
| Secondary storage | Off-site backup | Rekomendasi |
| Recovery method | pg_restore | Teruji |
| RPO | 7 hari | Target kebijakan |
| RTO | 15 menit | Target kebijakan |
| Recovery validation | 7 tabel dan 3 Data Mart | Teruji |
| Recovery testing | Setelah perubahan signifikan | Rekomendasi kebijakan |

## 11. Bukti Pengujian

| File | Keterangan |
|---|---|
| `docs/evidence/backup_file_validation.txt` | Metadata file backup |
| `docs/evidence/backup_execution.txt` | Log eksekusi backup |
| `docs/evidence/recovery_table_validation.png` | Rekonsiliasi tujuh tabel |
| `docs/evidence/recovery_otp_monthly_01.png` | Validasi OTP bagian pertama |
| `docs/evidence/recovery_otp_monthly_02.png` | Validasi OTP bagian kedua |
| `docs/evidence/recovery_traffic_monthly_01.png` | Validasi Traffic bagian pertama |
| `docs/evidence/recovery_traffic_monthly_02.png` | Validasi Traffic bagian kedua |
| `docs/evidence/recovery_traffic_passenger_monthly.png` | Validasi Passenger Load Factor Proxy |

File backup asli tidak dipublikasikan melalui repository GitHub.

## 12. Keterbatasan Implementasi

1. Backup masih disimpan pada perangkat fisik yang sama dengan database utama.
2. Backup belum dijalankan secara otomatis.
3. Kebijakan retensi empat backup mingguan belum diterapkan.
4. Off-site backup belum tersedia.
5. Pengujian recovery menggunakan server PostgreSQL yang sama.
6. Backup logical database tidak mencakup seluruh global objects PostgreSQL, seperti global roles.
7. Pengujian belum mencakup kehilangan perangkat fisik secara menyeluruh.
8. RPO dan RTO masih berupa target kebijakan.
9. Pemulihan Neon dan Streamlit belum termasuk dalam pengujian Disaster Recovery.
10. Validasi belum mencakup perbandingan seluruh baris dan kolom database.
11. Bukti restore yang tersedia belum berupa log lengkap eksekusi pg_restore yang terpisah.

## 13. Rekomendasi Pengembangan

- Menjadwalkan backup otomatis setiap minggu setelah pipeline berhasil.
- Menerapkan retensi empat backup mingguan.
- Menyediakan salinan backup pada media penyimpanan terpisah.
- Melaksanakan pengujian restore secara berkala.
- Mengukur durasi pemulihan secara end-to-end.
- Mengembangkan prosedur pemulihan serving database dan layanan dashboard.

## 14. Kesimpulan

Implementasi Backup dan Disaster Recovery pada ReiNusa Aviation Intelligence telah berhasil menghasilkan backup database berukuran 158,50 MiB dengan durasi 31,80 detik.

Pengujian restore berhasil diselesaikan dalam waktu 153,21 detik dengan exit code 0. Seluruh sepuluh objek yang diperiksa menunjukkan hasil rekonsiliasi yang konsisten.

Target RPO 7 hari dan RTO 15 menit ditetapkan sebagai dasar kebijakan pemulihan sesuai karakteristik sistem.

Implementasi ini mendukung aspek data reliability, recoverability, dan business continuity dalam sistem Business Intelligence ReiNusa Aviation Intelligence, dengan tetap mempertimbangkan keterbatasan lingkungan pengembangan lokal.