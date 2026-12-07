-- ReiNusa Aviation Intelligence
-- 25: Validasi Disaster Recovery (PostgreSQL)
-- Jalankan pada reinusa_recovery_test setelah restore.
-- Baseline: backup 4 Desember 2026, dataset Januari-Maret 2025.
-- Read-only; tidak melakukan restore atau perubahan data.
BEGIN TRANSACTION READ ONLY;

-- 01. Identitas database
SELECT current_database() AS database_name;

-- 02. Rekonsiliasi jumlah baris terhadap baseline
WITH actual AS (
    SELECT 'stg.otp_raw' AS table_name, COUNT(*) AS total_rows FROM stg.otp_raw
    UNION ALL SELECT 'stg.t100_raw', COUNT(*) FROM stg.t100_raw
    UNION ALL SELECT 'dw.fact_flight', COUNT(*) FROM dw.fact_flight
    UNION ALL SELECT 'dw.fact_delay', COUNT(*) FROM dw.fact_delay
    UNION ALL SELECT 'dw.fact_traffic', COUNT(*) FROM dw.fact_traffic
    UNION ALL SELECT 'etl.ingestion_file_log', COUNT(*) FROM etl.ingestion_file_log
    UNION ALL SELECT 'etl.traffic_source_link', COUNT(*) FROM etl.traffic_source_link
), expected(table_name, expected_rows) AS (
    VALUES ('stg.otp_raw', 1645503), ('stg.t100_raw', 108598),
           ('dw.fact_flight', 1645503), ('dw.fact_delay', 501698),
           ('dw.fact_traffic', 108499), ('etl.ingestion_file_log', 6),
           ('etl.traffic_source_link', 108598)
)
SELECT a.table_name, e.expected_rows, a.total_rows,
       a.total_rows - e.expected_rows AS difference,
       CASE WHEN a.total_rows = e.expected_rows THEN 'PASS' ELSE 'FAIL' END AS status
FROM actual a JOIN expected e USING (table_name)
ORDER BY a.table_name;

-- 03. OTP Monthly: hasil lengkap untuk bukti visual
SELECT * FROM mart.v_otp_monthly ORDER BY month_key;

-- 04. Traffic Monthly: hasil lengkap untuk bukti visual
SELECT * FROM mart.v_traffic_monthly ORDER BY month_key;

-- 05. Traffic Passenger Monthly: hasil lengkap untuk bukti visual
SELECT * FROM mart.v_traffic_passenger_monthly ORDER BY month_key;

-- 06. Rekonsiliasi otomatis indikator utama tiga Data Mart.
-- EXCEPT ALL dua arah mendeteksi baris hilang, tambahan, atau berbeda.
WITH expected_otp(month_key, flight_records, on_time_arrivals, on_time_pct, cancellation_pct, diversion_pct) AS (
    VALUES (202501,539747,424139,81.21,3.02,0.22),
           (202502,504884,393374,79.23,1.47,0.20),
           (202503,600872,476267,80.41,1.15,0.27)
), actual_otp AS (
    SELECT month_key, flight_records, on_time_arrivals, on_time_pct, cancellation_pct, diversion_pct
    FROM mart.v_otp_monthly
), expected_traffic(month_key, fact_rows, source_rows_represented, departures_performed, seats, passengers, flagged_fact_rows) AS (
    VALUES (202501,35862,35895,682693,81298472,60827672,0),
           (202502,34781,34810,651533,77539982,58651485,50),
           (202503,37856,37893,768499,92805379,72828348,0)
), actual_traffic AS (
    SELECT month_key, fact_rows, source_rows_represented, departures_performed, seats, passengers, flagged_fact_rows
    FROM mart.v_traffic_monthly
), expected_passenger(month_key, eligible_fact_rows, passenger_total, seat_total, rows_passengers_exceed_seats, flagged_time_rows, passenger_load_factor_proxy_pct) AS (
    VALUES (202501,32043,60827672,81295338,1,0,74.82),
           (202502,31204,58651484,77538430,3,0,75.64),
           (202503,34574,72828347,92803028,2,0,78.48)
), actual_passenger AS (
    SELECT month_key, eligible_fact_rows, passenger_total, seat_total, rows_passengers_exceed_seats, flagged_time_rows, passenger_load_factor_proxy_pct
    FROM mart.v_traffic_passenger_monthly
), differences AS (
    SELECT 'mart.v_otp_monthly' AS object_name, COUNT(*) AS mismatch_rows FROM (
        (SELECT * FROM actual_otp EXCEPT ALL SELECT * FROM expected_otp)
        UNION ALL (SELECT * FROM expected_otp EXCEPT ALL SELECT * FROM actual_otp)
    ) d
    UNION ALL
    SELECT 'mart.v_traffic_monthly', COUNT(*) FROM (
        (SELECT * FROM actual_traffic EXCEPT ALL SELECT * FROM expected_traffic)
        UNION ALL (SELECT * FROM expected_traffic EXCEPT ALL SELECT * FROM actual_traffic)
    ) d
    UNION ALL
    SELECT 'mart.v_traffic_passenger_monthly', COUNT(*) FROM (
        (SELECT * FROM actual_passenger EXCEPT ALL SELECT * FROM expected_passenger)
        UNION ALL (SELECT * FROM expected_passenger EXCEPT ALL SELECT * FROM actual_passenger)
    ) d
)
SELECT object_name, mismatch_rows,
       CASE WHEN mismatch_rows = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM differences ORDER BY object_name;

COMMIT;
-- PASS terbatas pada jumlah baris dan indikator agregat yang diperiksa.
-- Bukan checksum seluruh database atau validasi pemulihan layanan BI.
-- Status FAIL ditampilkan sebagai hasil query, bukan exception/exit code.
