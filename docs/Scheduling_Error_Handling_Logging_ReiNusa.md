# Scheduling, Error Handling, dan Logging
## ReiNusa Aviation Intelligence

## 1. Tujuan

Implementasi scheduling, error handling, dan logging bertujuan untuk meningkatkan keandalan proses ETL, mengurangi kebutuhan eksekusi manual, mendeteksi kegagalan pemrosesan, serta menyediakan bukti historis pelaksanaan pipeline.

## 2. Komponen Implementasi

| Komponen | Teknologi atau File |
|---|---|
| Scheduling | Windows Task Scheduler |
| Master Pipeline | `scripts/run_pipeline.py` |
| Data Ingestion | `scripts/ingest_staging.py` |
| Database | PostgreSQL |
| Error Handling | Python Exception Handling |
| SQL Fail-fast | PostgreSQL ON_ERROR_STOP |
| Pipeline Locking | Python msvcrt |
| Logging | Python logging |
| Quality Gate | `sql/23_quality_gate.sql` |

## 3. Scheduling

### 3.1 Konfigurasi Task Scheduler

| Parameter | Konfigurasi |
|---|---|
| Task Name | ReiNusa ETL Pipeline |
| Frekuensi | Mingguan |
| Hari | Senin |
| Waktu | 02.00 waktu lokal |
| Tanggal mulai | 7 Desember 2026 |
| Program | Python Virtual Environment |
| Script | scripts/run_pipeline.py |
| Working Directory | Root directory proyek |
| Run whether user is logged on or not | Enabled |
| Run task on demand | Enabled |
| Run missed task when available | Enabled |
| Wake computer to run task | Enabled |
| Restart interval | 10 menit |
| Maximum restart attempts | 2 kali |
| Execution time limit | 1 jam |
| Multiple instances | Do not start a new instance |

### 3.2 Alur Eksekusi

1. Windows Task Scheduler memicu master pipeline.
2. Pipeline memvalidasi konfigurasi lingkungan.
3. Pipeline memperoleh exclusive lock.
4. Pipeline memeriksa koneksi PostgreSQL.
5. Pipeline menjalankan persiapan schema dan tabel.
6. Pipeline menjalankan data ingestion.
7. Pipeline menjalankan transformasi dan pemuatan Data Warehouse.
8. Pipeline membangun dan memvalidasi Data Mart.
9. Pipeline menjalankan Quality Gate.
10. Pipeline mencatat hasil eksekusi dan melepaskan lock.

### 3.3 Strategi Pemrosesan

Pipeline dijalankan secara berkala terhadap dataset Januari–Maret 2025.

Mekanisme ingestion menggunakan SHA-256 dan tabel `etl.ingestion_file_log` untuk mengidentifikasi file yang telah dimuat dan tidak mengalami perubahan.

File sumber yang tidak berubah tidak dimuat ulang ke staging. Namun, tahapan transformasi dan validasi tetap dijalankan.

## 4. Error Handling

### 4.1 Mekanisme Penanganan Kesalahan

| Mekanisme | Fungsi |
|---|---|
| Configuration validation | Memastikan konfigurasi dan direktori tersedia |
| Database connection check | Memastikan database dapat diakses |
| Try-except | Menangkap kesalahan selama eksekusi |
| Subprocess return code | Mendeteksi kegagalan script |
| ON_ERROR_STOP=1 | Menghentikan eksekusi SQL ketika terjadi kesalahan |
| Transaction handling | Menjaga konsistensi pada lingkup transaksi |
| Quality Gate | Mendeteksi pelanggaran kualitas data |
| Pipeline locking | Mencegah eksekusi pipeline secara bersamaan |
| Finally block | Memastikan lock dilepaskan setelah eksekusi |
| Scheduler retry | Mengulang eksekusi ketika terjadi kegagalan yang terdeteksi scheduler |

### 4.2 Exit Code

| Exit Code | Keterangan |
|---|---|
| 0 | Pipeline berhasil diselesaikan |
| 1 | Pipeline mengalami kegagalan |

Jika suatu tahapan menghasilkan return code bukan nol, master pipeline menghentikan tahapan berikutnya dan mencatat informasi kegagalan.

### 4.3 Pipeline Locking

Pipeline menggunakan mekanisme exclusive file locking melalui modul `msvcrt`.

File lock disimpan pada:

`logs/pipeline.lock`

Apabila terdapat instance pipeline yang sedang berjalan, instance berikutnya ditolak untuk menghindari konflik pemrosesan data.

Lock dilepaskan melalui blok finally setelah eksekusi berakhir.

### 4.4 Pengujian Error Handling

Pengujian dilakukan dengan mensimulasikan pelanggaran Quality Gate melalui PostgreSQL RAISE EXCEPTION.

| Parameter | Hasil |
|---|---|
| Simulasi SQL exception | Berhasil |
| Deteksi subprocess failure | Berhasil |
| Pencatatan status FAILED | Berhasil |
| Python RuntimeError | Terdeteksi |
| Exit code | 1 |
| Status pengujian | PASS |

Pengujian tersebut memverifikasi mekanisme fail-fast pada fungsi eksekusi pipeline, bukan simulasi kegagalan keseluruhan pipeline produksi.

Pengujian pipeline locking juga dilakukan dengan menjalankan instance kedua ketika lock masih digunakan. Instance kedua berhasil ditolak.

## 5. Logging

### 5.1 Implementasi Logging

Logging menggunakan modul logging pada Python dengan keluaran menuju terminal dan file log.

Direktori penyimpanan:

`logs/`

Format nama file:

`pipeline_YYYYMMDD_HHMMSS_microseconds.log`

Setiap eksekusi menghasilkan file log tersendiri sehingga riwayat pemrosesan dapat ditelusuri.

### 5.2 Informasi Logging

| Informasi | Keterangan |
|---|---|
| Timestamp | Waktu terjadinya aktivitas |
| Log level | Tingkat informasi atau kesalahan |
| START | Awal eksekusi tahapan |
| OUTPUT | Keluaran script atau query |
| SUCCESS | Tahapan berhasil |
| FAILED | Tahapan mengalami kegagalan |
| PIPELINE SUCCESS | Seluruh pipeline berhasil |
| LOCK RELEASED | Pipeline lock dilepaskan |
| Total durasi | Waktu keseluruhan eksekusi |

### 5.3 Keamanan Logging

File log operasional disimpan secara lokal dan tidak dipublikasikan secara langsung pada repository GitHub.

Bukti pengujian yang relevan disalin ke direktori `docs/evidence/` dengan penyamaran informasi identitas pengguna dan direktori lokal.

## 6. Quality Gate

Quality Gate merupakan tahapan validasi akhir sebelum pipeline dinyatakan berhasil.

Script:

`sql/23_quality_gate.sql`

| ID | Pemeriksaan | Hasil |
|---|---|---|
| QG-01 | Kelengkapan dataset dan periode | PASS |
| QG-02 | Rekonsiliasi OTP Source ke DWH | PASS |
| QG-03 | Rekonsiliasi T100 Source ke DWH | PASS |
| QG-04 | Integritas fakta dan dimensi | PASS |
| QG-05 | Lineage dan audit trail | PASS |
| QG-06 | Ketersediaan Data Mart | PASS |
| QG-07 | Rekonsiliasi KPI Data Mart | PASS |
| QG-08 | Integritas Airline Comparison | PASS |
| QG-09 | Integritas Capacity Mart | PASS |

Seluruh sembilan kelompok pemeriksaan berhasil pada eksekusi otomatis tanggal 7 Desember 2026.

## 7. Hasil Pengujian Aktual

### 7.1 Pengujian Eksekusi Pipeline

| Pengujian | Tanggal | Durasi | Hasil |
|---|---|---|---|
| Manual melalui terminal | 5 Desember 2026 | 312,78 detik | PASS |
| Manual melalui Task Scheduler | 5 Desember 2026 | 347,05 detik | PASS |
| Automatic catch-up scheduling | 7 Desember 2026 | 443,01 detik | PASS |

### 7.2 Hasil Eksekusi Otomatis

| Parameter | Hasil Aktual |
|---|---|
| Scheduled Time | 7 Desember 2026, 02.00 |
| Actual Start Time | 7 Desember 2026, 13.11.47 |
| Actual Finish Time | 7 Desember 2026, 13.19.11 |
| Pipeline Duration | 443,01 detik |
| Quality Gate Duration | 41,49 detik |
| Quality Gate Passed | 9 dari 9 |
| Last Task Result | 0 |
| Number of Missed Runs | 0 saat pemeriksaan |
| Pipeline Lock | Released |
| Next Run Time | 14 Desember 2026, 02.00 |
| Final Status | PIPELINE SUCCESS |

### 7.3 Validasi Windows Event History

| Event ID | Keterangan |
|---|---|
| 114 | Task dijalankan otomatis setelah jadwal terlewat |
| 129 | Proses task diluncurkan |
| 100 | Task dimulai |
| 200 | Action dijalankan |
| 201 | Action selesai dengan return code 0 |
| 102 | Task berhasil diselesaikan |

Event ID 114 membuktikan bahwa mekanisme automatic catch-up berhasil dijalankan.

Pipeline tidak berjalan tepat pada jadwal utama pukul 02.00, tetapi berhasil dijalankan secara otomatis pada pukul 13.11.47 ketika kondisi eksekusi tersedia.

Penyebab spesifik ketidaktersediaan pada jadwal utama tidak dikonfirmasi.

## 8. Bukti Pengujian

| File | Keterangan |
|---|---|
| `docs/evidence/scheduler_status.txt` | Status aktual Task Scheduler |
| `docs/evidence/scheduler_execution_history.txt` | Riwayat pemicu dan penyelesaian task |
| `docs/evidence/scheduled_pipeline_success.txt` | Bukti keberhasilan pipeline dan Quality Gate |

### 8.1 Reproduksi Pengujian

Komponen implementasi dan validasi dapat ditinjau melalui:

- `scripts/run_pipeline.py`
- `scripts/ingest_staging.py`
- `sql/23_quality_gate.sql`

Status scheduling dapat diperiksa menggunakan PowerShell:

```powershell
Get-ScheduledTaskInfo -TaskName "ReiNusa ETL Pipeline" |
    Format-List LastRunTime, LastTaskResult,
    NextRunTime, NumberOfMissedRuns
```

## 9. Keterbatasan Implementasi

1. Scheduling bergantung pada ketersediaan komputer lokal.
2. Dataset masih terbatas pada periode Januari–Maret 2025.
3. Deteksi periode baru dan pengunduhan dataset belum dilakukan secara otomatis.
4. Pipeline belum melakukan sinkronisasi otomatis ke Neon Cloud Database.
5. Logging belum menggunakan centralized monitoring dan notifikasi otomatis.
6. Transaksi dijalankan pada lingkup tahapan terkait, bukan satu transaksi global untuk seluruh pipeline.
7. Kegagalan Quality Gate tidak otomatis membatalkan perubahan yang telah di-commit oleh tahapan sebelumnya.
8. Mekanisme retry telah dikonfigurasi, tetapi belum diuji melalui kegagalan task terjadwal.
9. Pipeline locking hanya melindungi proses yang menggunakan mekanisme lock yang sama.
10. Keberhasilan eksekusi tepat pada pukul 02.00 belum terverifikasi.

Implementasi menggunakan Windows Task Scheduler sebagai alternatif Cron yang direncanakan pada rancangan awal proyek, dengan mempertimbangkan lingkungan pengembangan berbasis Windows.

## 10. Kesimpulan

Implementasi scheduling, error handling, dan logging pada ReiNusa Aviation Intelligence berhasil mendukung proses ETL yang terotomatisasi, terpantau, dan dapat ditelusuri.

Pengujian aktual menunjukkan keberhasilan eksekusi otomatis setelah jadwal terlewat, penyelesaian sembilan kelompok Quality Gate, return code 0, serta pelepasan pipeline lock.

Implementasi ini mendukung aspek reliability, maintainability, traceability, dan data quality dalam sistem Business Intelligence ReiNusa Aviation Intelligence.