# ReiNusa Aviation Intelligence

Business Intelligence System for U.S. Airline Performance and Operational Analysis

![ReiNusa Aviation Intelligence — Dashboard V2](docs/evidence/end_to_end_dashboard_v2.png)

[Open Live Dashboard V2](https://reinusa-airline-bi-v2.streamlit.app/)

## 1. Project Overview

ReiNusa Aviation Intelligence merupakan proyek Kecerdasan Bisnis yang mengintegrasikan data penerbangan untuk mendukung analisis kinerja operasional, ketepatan waktu, keterlambatan, pembatalan, rute penerbangan, serta kapasitas penumpang.

Proyek ini dikembangkan sebagai bagian dari Ujian Akhir Semester (UAS) mata kuliah Kecerdasan Bisnis.

Periode analisis: Januari–Maret 2025.

## Architecture at a Glance

```mermaid
flowchart TD
    A[BTS TranStats CSV] --> B[Python Ingestion]
    B --> C[PostgreSQL Staging]
    C --> D[SQL Transformation]
    D --> E[Data Warehouse]
    E --> F[Data Mart]
    F --> G[Quality Gate]
    G --> H[Serving Snapshot]
    H --> I[Neon PostgreSQL]
    I --> J[Streamlit Dashboard]
    G --> K[Local Dashboard]
    L[Windows Task Scheduler] --> B
    B -.-> M[Audit Trail and Logging]
    D -.-> M
    G -.-> M
    E --> N[Database Backup]
```


## 2. Business Objectives

- Memantau ketepatan waktu penerbangan.
- Mengidentifikasi pola dan kategori penyebab keterlambatan.
- Membandingkan kinerja maskapai dan rute penerbangan.
- Menganalisis volume penumpang dan kapasitas kursi.
- Menghasilkan business insight dan actionable recommendation untuk mendukung pengambilan keputusan.

## 3. Live Dashboard

| Version | Dashboard | Git Branch |
|---|---|---|
| V1 — Baseline | [Open Dashboard V1](https://reinusa-airline-bi.streamlit.app/) | main |
| V2 — Final | [Open Dashboard V2](https://reinusa-airline-bi-v2.streamlit.app/) | dashboard-v2 |

Dashboard V2 merupakan versi akhir yang dikembangkan melalui evaluasi usability menggunakan metode System Usability Scale (SUS).

## 4. Dataset and Data Sources

Sumber data berasal dari **Bureau of Transportation Statistics (BTS), U.S. Department of Transportation**, melalui portal TranStats.

- Portal BTS TranStats: https://www.transtats.bts.gov/
- [Reporting Carrier On-Time Performance (1987-present) — Download](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=b0-gvzr&gnoyr_VQ=FGJ)
- [T-100 Domestic Segment (U.S. Carriers) — Download](https://transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4+Pn44vr45&gnoyr_VQ=FIM)
- [TranStats download guide](https://transtats.bts.gov/gettingstarted.htm)

### Dataset scope

| Dataset | Period | Source records | Downloaded files |
|---|---|---:|---:|
| Reporting Carrier On-Time Performance | Jan–Mar 2025 | 1,645,503 | 3 monthly CSV files |
| T-100 Domestic Segment — U.S. Carriers Only | Jan–Mar 2025 | 108,598 | 3 monthly CSV files |
| **Total** | | **1,754,101** | **6 CSV files** |

The two datasets have different grains: On-Time Performance contains individual flight records, while T-100 contains aggregated domestic segment traffic records. They must not be joined row-by-row as if they had the same grain.

### Fields to select

#### A. Reporting Carrier On-Time Performance

On the BTS download page:

- Select **Year = 2025**.
- Select **Period = January**, download the file, then repeat for **February** and **March**.
- Select **Select all fields**. This matches the full source extract used by the project; do not select only the KPI fields.
- Leave the geography filter at its default/all applicable setting. Do not restrict the extract to a single airport or state.

The project extract contains the following important analytical fields (the complete extract contains additional BTS fields used for source preservation and lineage):

| Analysis area | Important CSV fields |
|---|---|
| Date and flight identity | `FlightDate`, `Reporting_Airline`, `DOT_ID_Reporting_Airline`, `Flight_Number_Reporting_Airline`, `Tail_Number` |
| Origin and destination | `OriginAirportID`, `Origin`, `OriginCityName`, `OriginState`, `DestAirportID`, `Dest`, `DestCityName`, `DestState` |
| Scheduled and actual times | `CRSDepTime`, `DepTime`, `CRSArrTime`, `ArrTime`, `CRSElapsedTime`, `ActualElapsedTime` |
| Delay and OTP | `DepDelay`, `DepDelayMinutes`, `DepDel15`, `ArrDelay`, `ArrDelayMinutes`, `ArrDel15` |
| Flight status | `Cancelled`, `CancellationCode`, `Diverted`, `Flights` |
| Distance and duration | `AirTime`, `Distance` |
| Delay causes | `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay` |

BTS currently lists 109 fields for this table. The CSV extracts used during this project were observed with 110 columns because they also contained an extra `Unnamed: 109` column. That extra column was completely empty and is excluded from ETL; do not create or populate it manually.

#### B. T-100 Domestic Segment (U.S. Carriers Only)

On the BTS download page, select **Year = 2025** and download January, February, and March separately. Select the following 19 fields. The left column shows the field label presented by TranStats; the right column shows the CSV header expected by this project.

| TranStats field label | Expected CSV header |
|---|---|
| DepScheduled | `DEPARTURES_SCHEDULED` |
| DepPerformed | `DEPARTURES_PERFORMED` |
| Seats Available | `SEATS` |
| Passengers | `PASSENGERS` |
| Freight | `FREIGHT` |
| Distance | `DISTANCE` |
| RampTime | `RAMP_TO_RAMP` |
| AirTime | `AIR_TIME` |
| UniqueCarrier | `UNIQUE_CARRIER` |
| AirlineID | `AIRLINE_ID` |
| UniqueCarrierName | `UNIQUE_CARRIER_NAME` |
| OriginAirportID | `ORIGIN_AIRPORT_ID` |
| Origin | `ORIGIN` |
| DestAirportID | `DEST_AIRPORT_ID` |
| Dest | `DEST` |
| AircraftType | `AIRCRAFT_TYPE` |
| Year | `YEAR` |
| Month | `MONTH` |
| Class | `CLASS` |

Do not filter out service classes at download time. Keep the `CLASS` field and its source values so the ETL can retain the T-100 service-class coverage. Cross-dataset comparisons with On-Time Performance are restricted to the compatible scheduled-passenger class where applicable.

### How to download from BTS TranStats

Repeat these steps for each dataset and month:

1. Open the relevant BTS download link above.
2. In **Filter Year**, choose `2025`.
3. In **Filter Period**, choose one month: `January`, `February`, or `March`.
4. Select the fields specified in the sections above. For T-100, use the 19-field mapping table.
5. Keep the geography filter at its default/all applicable setting unless the project scope explicitly requires otherwise.
6. Click **Download** and save the comma-delimited file as CSV. If the browser downloads a ZIP archive, extract the CSV from it.
7. Repeat until all three months have been downloaded for both datasets.
8. Rename the six CSV files exactly as shown below and place them in the repository's `data/` directory.

TranStats supports filtering by year and period and selecting individual fields before downloading. Its download instructions also explain the **Select all fields** option and the CSV download process.

### Expected filenames and row-count checks

```text
data/
├── On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_1.csv
├── On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_2.csv
├── On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_3.csv
├── T_T100D_SEGMENT_US_CARRIER_ONLY_1.csv
├── T_T100D_SEGMENT_US_CARRIER_ONLY_2.csv
└── T_T100D_SEGMENT_US_CARRIER_ONLY_3.csv
```

Use the following row counts as a reproduction check. Minor differences may occur if BTS revises historical records after the original extraction.

| Dataset | Month | Expected rows |
|---|---|---:|
| OTP | January 2025 | 539,747 |
| OTP | February 2025 | 504,884 |
| OTP | March 2025 | 600,872 |
| **OTP total** | | **1,645,503** |
| T-100 | January 2025 | 35,895 |
| T-100 | February 2025 | 34,810 |
| T-100 | March 2025 | 37,893 |
| **T-100 total** | | **108,598** |

The raw CSV files are intentionally not committed to this repository because of their size. Download them directly from BTS and keep them in `data/`; the repository's `.gitignore` excludes that directory.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas |
| Local Database | PostgreSQL 18 |
| Cloud Serving Database | Neon PostgreSQL |
| Data Transformation | Python and SQL |
| Dashboard | Streamlit |
| Data Visualization | Plotly |
| Scheduling | Windows Task Scheduler |
| Containerization | Docker and Docker Compose |
| Version Control | Git and GitHub |
| Usability Evaluation | System Usability Scale (SUS) |

## 6. Architecture Notes

Diagram end-to-end ditampilkan pada bagian awal README agar alur sistem dapat terlihat sejak pembaca membuka halaman proyek.

PostgreSQL lokal berfungsi sebagai pusat pemrosesan dan penyimpanan data warehouse, sedangkan Neon PostgreSQL menyediakan serving layer untuk dashboard yang diakses secara publik.

Sinkronisasi serving snapshot ke Neon dilakukan secara terpisah dari pipeline ETL lokal.

## 7. Data Warehouse and Data Mart

Data warehouse menggunakan pendekatan dimensional modeling dengan beberapa fact table dan shared dimensions.

### Fact Tables

| Table | Records |
|---|---:|
| dw.fact_flight | 1,645,503 |
| dw.fact_delay | 501,698 |
| dw.fact_traffic | 108,499 |

Fact traffic dibentuk melalui agregasi data T-100 berdasarkan grain yang telah ditetapkan.

Data mart menyediakan data terstruktur untuk kebutuhan analisis KPI, tren bulanan, pola keterlambatan, perbandingan maskapai, eksplorasi rute, serta kapasitas penumpang.

## 8. Repository Structure

```text
ReiNusa-Airline-BI/
├── dashboard/
│   ├── assets/
│   ├── pages/
│   ├── streamlit_app.py
│   ├── data.py
│   └── requirements.txt
├── deploy/
├── docs/
│   └── evidence/
├── reports/
├── scripts/
│   ├── ingest_staging.py
│   ├── run_pipeline.py
│   ├── backup_database.py
│   └── validate_rbac.py
├── sql/
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── test_connection.py
└── README.md
```

## 9. Installation and Local Reproduction

### Prerequisites

- Windows operating system.
- Python 3.13 (development version: 3.13.13).
- PostgreSQL 18.
- PostgreSQL command-line utilities: psql, pg_dump, and pg_restore.
- Git.
- BTS dataset for January–March 2025.

### Clone Repository

```powershell
git clone -b dashboard-v2 https://github.com/Aan97yxh/ReiNusa-Airline-BI.git
cd ReiNusa-Airline-BI
```

### Create Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Configure Environment

```powershell
Copy-Item .env.example .env
```

Sesuaikan konfigurasi pada file `.env` dengan database dan lokasi dataset lokal.

Buat database PostgreSQL bernama `reinusa_bi` sebelum menjalankan pipeline.

Pastikan lokasi executable PostgreSQL pada script pipeline dan backup sesuai dengan instalasi PostgreSQL pada komputer pengguna.

### Prepare Dataset

Buat folder `data/` dan tempatkan keenam file CSV sesuai nama yang tercantum pada bagian Dataset and Data Sources.

### Test Database Connection

```powershell
python test_connection.py
```

### Preview ETL Pipeline

```powershell
python scripts/run_pipeline.py --dry-run
```

### Execute ETL Pipeline

```powershell
python scripts/run_pipeline.py
```

Pipeline mencakup pembuatan schema, ingestion, staging validation, dimensional transformation, fact loading, data mart, dan quality gate.

### Run Local Dashboard

Pastikan `REINUSA_DB_MODE=local` pada file `.env`.

```powershell
python -m streamlit run dashboard/streamlit_app.py
```

Dashboard dapat diakses melalui:

http://localhost:8501

## 10. Cloud Deployment and Docker

Dashboard mendukung koneksi ke Neon PostgreSQL melalui mode `neon`.

Cloud serving menggunakan snapshot data mart dan dimension table yang diperlukan oleh dashboard.

Konfigurasi dan script deployment tersedia pada folder `deploy/`.

Untuk menjalankan dashboard melalui Docker, siapkan database serving dan atur `NEON_READONLY_URL` pada environment.

```powershell
docker compose up --build -d
```

Untuk menghentikan container:

```powershell
docker compose down
```

Kredensial database tidak disertakan dalam repository.

## 11. Dashboard Features

Dashboard V2 menyediakan lima halaman utama:

- Ringkasan Kinerja
- Analisis Keterlambatan
- Eksplorasi Rute
- Penumpang & Kapasitas
- Panduan & Glosarium

Dashboard mendukung filter periode, filter maskapai, eksplorasi rute, visualisasi interaktif, perbandingan kinerja, dan penjelasan metodologi KPI.

Screenshot Dashboard V2 ditampilkan pada bagian awal README. Bukti visual lainnya tersedia pada folder `docs/evidence/`.

## 12. Data Governance and Security

Implementasi data governance dan security mencakup:

- Data ownership dan pembagian tanggung jawab pengelolaan data.
- Data quality validation.
- Metadata dan KPI dictionary.
- Data lineage dari source menuju fact table.
- Ingestion audit trail.
- File checksum menggunakan SHA-256.
- Role-Based Access Control (RBAC) pada cloud serving database.
- Read-only database access untuk dashboard publik.
- Pengelolaan kredensial melalui environment variables.
- Perlindungan data responden usability evaluation.

## 13. Scheduling, Logging, and Reliability

Pipeline ETL dijadwalkan setiap hari Senin pukul 02.00 menggunakan Windows Task Scheduler.

Mekanisme reliability meliputi:

- Pipeline execution logging.
- Error handling dan exit code validation.
- Retry melalui Task Scheduler.
- Pencegahan eksekusi pipeline secara bersamaan.
- Ingestion tracking untuk menghindari pemuatan ulang file yang tidak berubah.
- Quality gate sebelum pipeline dinyatakan berhasil.

Pipeline lokal menggunakan dataset periode Januari–Maret 2025 dan tidak melakukan pengunduhan dataset baru secara otomatis.

## 14. Backup and Disaster Recovery

Database backup menggunakan PostgreSQL pg_dump dengan custom archive format.

```powershell
python scripts/backup_database.py
```

Recovery diuji menggunakan pg_restore pada database pengujian yang terpisah.

| Recovery Indicator | Result |
|---|---|
| Backup execution | Successful |
| Restore execution | Successful |
| Recovery validation | 10/10 checks passed |
| Target RPO | 7 days |
| Target RTO | 15 minutes |
| Observed restore duration | Approximately 2 minutes 33 seconds |

RPO dan RTO merupakan target rancangan. Durasi restore yang diamati bukan pengukuran keseluruhan waktu disaster recovery.

## 15. System Validation

| Validation Component | Result |
|---|---|
| ETL Quality Gates | 9/9 passed |
| Cloud RBAC Validation | 6/6 passed |
| Disaster Recovery Validation | 10/10 passed |
| Local–Neon Row Count Reconciliation | 12/12 passed |
| Dashboard KPI Reconciliation | 9/9 passed |

Validasi dilakukan melalui pemeriksaan bertahap terhadap source, staging, data warehouse, data mart, cloud serving, dan dashboard.

Hasil tersebut merepresentasikan cakupan pengujian yang dilakukan, bukan jaminan bahwa seluruh kemungkinan kesalahan telah dieliminasi.

## 16. Usability Evaluation

Evaluasi usability dilakukan menggunakan System Usability Scale (SUS) dengan membandingkan dashboard V1 dan V2.

Analisis menggunakan 25 responden berpasangan.

Hasil evaluasi digunakan sebagai dasar perbaikan antarmuka, navigasi, keterbacaan visualisasi, dan pengalaman penggunaan dashboard.

Data individual responden tidak dipublikasikan dalam repository untuk menjaga privasi.

## 17. Key Business Insights

| Indicator | Result |
|---|---:|
| Total Flight Records | 1,645,503 |
| On-Time Performance | 80.31% |
| Cancellation Rate | 1.86% |
| Diversion Rate | 0.23% |
| Average Signed Arrival Delay | 4.98 minutes |
| T-100 Departures Performed | 2,102,725 |
| Total Passengers | 192,307,505 |
| Total Seats | 251,643,833 |
| Passenger Load Factor Proxy | 76.42% |

Beberapa temuan utama:

- On-Time Performance terendah terjadi pada Februari 2025.
- Late Aircraft merupakan kategori penyebab dengan kontribusi menit keterlambatan terbesar.
- Cancellation rate menurun dari Januari hingga Maret 2025.
- Prioritas penanganan keterlambatan perlu mempertimbangkan tingkat keterlambatan dan volume penerbangan.
- Passenger Load Factor Proxy meningkat selama periode analisis.

Rekomendasi diarahkan pada evaluasi rotasi pesawat, turnaround time, penjadwalan penerbangan, prioritas rute, serta kesesuaian kapasitas dengan permintaan.

## 18. Technical Documentation

Dokumentasi pendukung tersedia pada folder `docs/`.

| Documentation | Link |
|---|---|
| ETL Mapping Specification | [Open](docs/ETL_Mapping_Specification_ReiNusa_v1.md) |
| KPI Dictionary and Data Mart | [Open](docs/KPI_Dictionary_Data_Mart_ReiNusa_v1.md) |
| Data Governance | [Open](docs/Data_Governance_ReiNusa.md) |
| Data Security and RBAC | [Open](docs/Data_Security_RBAC_ReiNusa.md) |
| Data Lineage and Audit Trail | [Open](docs/Data_Lineage_Audit_Trail_ReiNusa.md) |
| Scheduling, Error Handling and Logging | [Open](docs/Scheduling_Error_Handling_Logging_ReiNusa.md) |
| Backup and Disaster Recovery | [Open](docs/Backup_Disaster_Recovery_ReiNusa.md) |
| Business Insight and Actionable Recommendation | [Open](docs/Business_Insight_Actionable_Recommendation_ReiNusa.md) |
| End-to-End Validation | [Open](docs/End_to_End_Validation_ReiNusa.md) |
| Validation Evidence | [Open](docs/evidence/) |

## 19. Project Limitations

- Analisis terbatas pada Januari–Maret 2025.
- Dataset OTP dan T-100 memiliki grain dan cakupan operasional yang berbeda.
- Business insight bersifat deskriptif dan tidak membuktikan hubungan kausal.
- Passenger Load Factor merupakan proxy berdasarkan rasio penumpang terhadap kursi.
- Anomali kualitas data tertentu dipertahankan dan ditandai untuk kebutuhan transparansi analisis.
- Cloud serving menggunakan snapshot dan belum tersinkronisasi secara otomatis dengan pipeline lokal.
- Pipeline ETL lokal masih bergantung pada lingkungan Windows.
- Backup dan recovery telah diuji secara lokal, tetapi belum mencakup skenario kehilangan seluruh perangkat.

## 20. Academic Purpose

ReiNusa Aviation Intelligence dikembangkan untuk keperluan akademik sebagai implementasi end-to-end Business Intelligence System, mulai dari data source, data engineering, data warehouse, data governance, system reliability, hingga dashboard dan business insight.

Data penerbangan bersumber dari Bureau of Transportation Statistics (BTS), U.S. Department of Transportation.

---

**ReiNusa Aviation Intelligence**

From Aviation Data to Actionable Intelligence.