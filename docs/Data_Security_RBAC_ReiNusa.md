
# Data Security dan RBAC — ReiNusa Aviation Intelligence

## 1. Tujuan Keamanan

Keamanan data pada ReiNusa Aviation Intelligence bertujuan
melindungi credential, menjaga integritas data, membatasi
hak akses, dan mencegah perubahan data tanpa otorisasi.

Pengamanan diterapkan dengan prinsip:

- Least Privilege.
- Role-Based Access Control (RBAC).
- Authentication dan Authorization.
- Credential Protection.
- Separation of Environment.
- Secure Database Connection.

## 2. Arsitektur Keamanan

ReiNusa menggunakan dua lingkungan database:

### 2.1. PostgreSQL Lokal

PostgreSQL lokal digunakan sebagai lingkungan utama untuk:

- Penyimpanan staging data.
- Proses ingestion.
- ETL dan Data Warehouse.
- Pembentukan Data Mart.
- Validasi kualitas data.
- Backup dan recovery.

Database lokal tidak digunakan secara langsung oleh
dashboard yang dipublikasikan melalui Streamlit Cloud.

### 2.2. Neon PostgreSQL

Neon PostgreSQL digunakan sebagai serving database
untuk menyediakan data kepada dashboard publik.

Data yang disimpan merupakan serving snapshot dari
Data Warehouse dan Data Mart PostgreSQL lokal.

Pemisahan tersebut membatasi keterpaparan database utama
terhadap akses aplikasi publik.

### 2.3. Alur Akses

PostgreSQL Lokal
    -> Export Serving Snapshot
    -> Neon PostgreSQL
    -> Read-only Database Connection
    -> Streamlit Community Cloud
    -> Dashboard Users

Pengguna dashboard tidak menerima credential database
dan tidak memiliki akses langsung terhadap PostgreSQL.

## 3. Role-Based Access Control (RBAC)

RBAC digunakan untuk membatasi hak akses berdasarkan
peran dan kebutuhan operasional masing-masing komponen.

### 3.1. Role Database

| Role | Lingkungan | Fungsi |
|---|---|---|
| postgres | Lokal | Administrasi dan pengelolaan database |
| neondb_owner | Neon | Administrasi serving database |
| reinusa_dashboard | Neon | Pembacaan data untuk dashboard |

Role reinusa_dashboard digunakan oleh aplikasi Streamlit
untuk mengakses data tanpa memerlukan hak administrasi.

### 3.2. Matriks Hak Akses

Matriks berikut menunjukkan pembagian akses yang
dimaksudkan dalam arsitektur proyek.

| Hak Akses | Administrator | Dashboard Role |
|---|---|---|
| CONNECT | Ya | Ya |
| USAGE pada schema serving | Ya | Ya |
| SELECT pada tabel serving | Ya | Ya |
| INSERT pada tabel serving | Ya | Tidak |
| UPDATE pada tabel serving | Ya | Tidak |
| DELETE pada tabel serving | Ya | Tidak |
| Pengelolaan struktur tabel serving | Ya | Tidak |
| Administrasi serving database | Ya | Tidak |

Pengujian aktual terhadap hak akses role dashboard
didokumentasikan secara terpisah sebagai bukti RBAC.

## 4. Prinsip Least Privilege

Prinsip Least Privilege diterapkan dengan memberikan
hak akses sesuai kebutuhan minimum aplikasi.

Dashboard hanya membutuhkan akses pembacaan data
untuk menampilkan KPI, grafik, filter, dan tabel.

Role reinusa_dashboard diberikan akses terhadap:

- Database serving.
- Schema dw.
- Schema mart.
- Tabel serving yang diperlukan aplikasi.

Dashboard tidak membutuhkan hak akses untuk
menambah, memperbarui, atau menghapus data operasional.

Konfigurasi pemberian hak akses tersedia pada:

deploy/grant_read_only.sql

## 5. Authentication dan Authorization

### 5.1. Authentication

Koneksi database menggunakan autentikasi PostgreSQL
berdasarkan username dan password.

Dashboard publik menggunakan connection string
milik role reinusa_dashboard.

Credential database hanya digunakan oleh aplikasi
pada sisi server.

### 5.2. Authorization

Authorization pada Neon PostgreSQL dilakukan melalui
role dan database privileges.

Hak akses database membatasi operasi yang dapat
dilakukan oleh role dashboard.

Pada tingkat aplikasi, dashboard juga menggunakan
allowlist untuk menentukan Data Mart yang dapat dibaca.

Dashboard publik belum menerapkan autentikasi pengguna
karena dirancang sebagai media analisis data publik
dan evaluasi usability akademik.

## 6. Credential Protection

Credential database tidak ditulis secara langsung
dalam source code aplikasi.

### 6.1. Lingkungan Lokal

Konfigurasi koneksi disimpan melalui file .env
dan environment variable.

Variabel konfigurasi meliputi:

- PGHOST
- PGPORT
- PGDATABASE
- PGUSER
- PGPASSWORD
- REINUSA_DB_MODE
- NEON_DATABASE_URL
- NEON_READONLY_URL

NEON_DATABASE_URL digunakan untuk kebutuhan
administrasi dan pemuatan serving data.

NEON_READONLY_URL digunakan untuk koneksi dashboard.

Nilai aktual credential tidak disertakan dalam
dokumentasi maupun repository publik.

### 6.2. Streamlit Community Cloud

Dashboard V1 dan V2 menggunakan Streamlit Secrets
untuk menyimpan konfigurasi koneksi database.

Konfigurasi yang diperlukan:

REINUSA_DB_MODE = "neon"
NEON_READONLY_URL = "<READONLY_CONNECTION_STRING>"

Dashboard publik tidak menggunakan credential
administrator Neon.

### 6.3. Git Repository Protection

File yang mengandung credential dikecualikan
melalui konfigurasi .gitignore.

File dan folder yang dilindungi meliputi:

- .env
- .env.*
- .streamlit/secrets.toml
- .venv/
- logs/
- File database backup.
- Data mentah evaluasi SUS.

File konfigurasi contoh dapat disertakan apabila
hanya berisi placeholder dan tidak memuat credential
aktual.

Pemeriksaan credential dilakukan sebelum deployment
dashboard V2 ke GitHub.

Hasil pemeriksaan awal:

| Pemeriksaan | Hasil |
|---|---|
| Credential aktif yang diperiksa | 3 |
| Jumlah file yang diperiksa | 96 |
| Kecocokan credential aktual | 0 |
| Status | PASS |

Pemeriksaan tersebut menggunakan pencocokan nilai
credential aktif secara persis.

Hasil PASS tidak menjamin bahwa seluruh kemungkinan
kebocoran credential telah terdeteksi, termasuk
credential lama atau riwayat Git sebelumnya.

## 7. Secure Database Connection

Koneksi dashboard terhadap Neon PostgreSQL
menggunakan konfigurasi SSL pada connection string.

SSL digunakan untuk mengenkripsi komunikasi antara
aplikasi dan database selama proses transmisi data.

Parameter sslmode=require digunakan pada koneksi Neon.

Credential dan connection string aktual tidak
ditampilkan dalam dokumentasi publik.

## 8. Application-Level Security

Pengamanan tambahan diterapkan pada file:

dashboard/data.py

### 8.1. Read-only Transaction

Setiap transaksi pembacaan data menggunakan:

SET TRANSACTION READ ONLY;

Mekanisme tersebut memberikan lapisan perlindungan
tambahan terhadap perubahan data melalui transaksi
yang digunakan oleh dashboard.

### 8.2. Data Mart Allowlist

Dashboard hanya mengizinkan pembacaan terhadap
Data Mart yang terdaftar dalam allowlist berikut:

1. v_otp_monthly
2. v_otp_daily
3. v_delay_cause_monthly
4. v_traffic_monthly
5. v_traffic_passenger_monthly
6. v_airline_route_monthly_otp
7. v_airline_route_monthly_traffic
8. v_otp_calendar_airline
9. v_otp_hourly_airline
10. v_traffic_capacity_breakdown

Aplikasi akan menolak nama Data Mart yang tidak
terdaftar dalam allowlist.

Dashboard juga membaca dua tabel dimensi melalui
query yang telah ditentukan:

- dw.dim_airline
- dw.dim_airport

Allowlist merupakan kontrol pada tingkat aplikasi
dan bukan pengganti pengaturan privilege database.

### 8.3. Connection Timeout

Koneksi database menggunakan timeout 15 detik
untuk membatasi waktu pembentukan koneksi apabila
database tidak dapat dihubungi.

### 8.4. Data Caching

Data Mart dan tabel dimensi menggunakan caching
dengan Time to Live (TTL) 180 detik.

Caching digunakan untuk mengurangi pembacaan
berulang terhadap database serving.

Caching dan connection timeout mendukung
ketersediaan serta efisiensi aplikasi, tetapi
bukan mekanisme authorization.

## 9. Pengujian Keamanan

Pengujian keamanan mencakup:

- Verifikasi identitas role database dashboard.
- Pemeriksaan privilege SELECT.
- Pemeriksaan privilege INSERT.
- Pemeriksaan privilege UPDATE.
- Pemeriksaan privilege DELETE.
- Verifikasi koneksi SSL.
- Pemeriksaan perlindungan credential.
- Pengujian dashboard menggunakan Neon read-only.

Pengujian privilege sebelumnya menunjukkan bahwa
role dashboard tidak memiliki hak INSERT, UPDATE,
dan DELETE pada tabel serving yang diperiksa.

Dashboard V1 dan V2 juga telah berhasil dijalankan
menggunakan koneksi Neon read-only.

Pengujian privilege akan diverifikasi kembali
untuk menyediakan bukti aktual bagi dokumentasi UAS.

### 9.1. Hasil Verifikasi Aktual RBAC

Pengujian dilakukan menggunakan scripts/validate_rbac.py
dengan koneksi role reinusa_dashboard pada Neon PostgreSQL.

Hasil pengujian:

- Identitas role sesuai.
- Koneksi client menggunakan SSL/TLS.
- SSL mode: require.
- Hak akses database sesuai.
- Hak akses schema sesuai.
- Seluruh 12 objek serving memiliki hak SELECT.
- Seluruh 12 objek serving tidak memiliki hak INSERT,
  UPDATE, DELETE, dan TRUNCATE.
- Seluruh enam kelompok pemeriksaan dinyatakan PASS.
- Exit code: 0.

Bukti pengujian tersedia pada:

docs/evidence/rbac_validation.txt

Verifikasi SSL/TLS dilakukan dari sisi client Psycopg
menggunakan conn.pgconn.ssl_in_use.

Pengujian dilakukan melalui pemeriksaan metadata privilege
tanpa mengubah data pada serving database.

Hasil tersebut membuktikan penerapan hak akses read-only
pada objek serving yang diperiksa, tetapi tidak merupakan
audit keamanan database secara menyeluruh.

## 10. Perlindungan Data Evaluasi SUS

Data evaluasi usability dipisahkan dari data
operasional penerbangan.

Kontrol yang diterapkan meliputi:

- Penggunaan kode responden.
- Pembatasan akses terhadap workbook evaluasi.
- Pemisahan data penelitian dari serving database.
- Pengecualian folder penelitian dari Git.
- Publikasi hasil evaluasi dalam bentuk agregat.

Workbook evaluasi yang memuat respons mentah
tidak digunakan oleh dashboard publik.

## 11. Risiko dan Mitigasi

| Risiko | Mitigasi |
|---|---|
| Kebocoran credential | Environment variable, Secrets, dan Git ignore |
| Perubahan data oleh dashboard | Database role dan transaksi read-only |
| Akses database utama dari aplikasi publik | Pemisahan database lokal dan Neon |
| Query Data Mart yang tidak diizinkan | Application-level allowlist |
| Gangguan koneksi database | Connection timeout |
| Beban pembacaan database berulang | Data caching |
| Kehilangan data lokal | Backup dan pengujian restore |
| Publikasi data responden | Pemisahan data penelitian dan repository publik |

Mitigasi tersebut mengurangi risiko, tetapi tidak
menghilangkan seluruh kemungkinan insiden keamanan.

## 12. Keterbatasan dan Rekomendasi

Implementasi keamanan disesuaikan dengan kebutuhan
proyek Business Intelligence akademik.

Keterbatasan yang masih tersedia meliputi:

- Pemisahan seluruh role PostgreSQL lokal belum
  diterapkan secara penuh.
- Dashboard publik belum menggunakan autentikasi
  dan authorization pada tingkat pengguna.
- Belum tersedia monitoring keamanan terpusat.
- Belum diterapkan rotasi credential otomatis.
- Belum tersedia audit keamanan database yang
  mencakup seluruh aktivitas pengguna.
- Belum dilakukan penetration testing formal.
- Belum dilakukan pemindaian menyeluruh terhadap
  seluruh riwayat Git.

Rekomendasi pengembangan selanjutnya mencakup:

- Pemisahan role ETL dan administrator lokal.
- Peninjauan privilege secara berkala.
- Penerapan credential rotation.
- Implementasi centralized security monitoring.
- Pengujian keamanan aplikasi secara berkala.
- Penguatan perlindungan credential dan backup.

## 13. Kesimpulan

Data Security pada ReiNusa Aviation Intelligence
diterapkan melalui pemisahan lingkungan database,
Role-Based Access Control, Least Privilege,
perlindungan credential, koneksi SSL, dan
kontrol pembacaan data pada tingkat aplikasi.

Penggunaan role read-only pada Neon memungkinkan
dashboard publik menyediakan informasi Business
Intelligence tanpa membutuhkan hak perubahan
terhadap data operasional.

Implementasi tersebut mendukung perlindungan
credential, integritas data, dan pembatasan akses
sesuai ruang lingkup proyek akademik.
