-- ReiNusa | 07_preflight_etl_mapping.sql
-- READ ONLY, tidak membuat/mengubah tabel dan tidak memuat fakta.
-- Jalankan di Query Tool database reinusa_bi. Setiap SELECT menghasilkan tab hasil tersendiri.

-- A. Total staging dan jumlah file.
SELECT 'OTP' AS dataset, COUNT(*) AS rows_total, COUNT(DISTINCT source_file) AS files
FROM stg.otp_raw
UNION ALL
SELECT 'T100', COUNT(*), COUNT(DISTINCT source_file) FROM stg.t100_raw;

-- B. Identitas maskapai: satu airline ID punya lebih dari satu kode dalam OTP atau T-100?
WITH mappings AS (
    SELECT NULLIF(BTRIM("DOT_ID_Reporting_Airline"), '') AS airline_id,
           NULLIF(BTRIM("Reporting_Airline"), '') AS code
    FROM stg.otp_raw
    UNION ALL
    SELECT NULLIF(BTRIM("AIRLINE_ID"), ''), NULLIF(BTRIM("UNIQUE_CARRIER"), '')
    FROM stg.t100_raw
), per_id AS (
    SELECT airline_id, COUNT(DISTINCT code) AS code_variants,
           STRING_AGG(DISTINCT code, ', ' ORDER BY code) AS codes
    FROM mappings WHERE airline_id IS NOT NULL GROUP BY airline_id
)
SELECT * FROM per_id WHERE code_variants > 1
ORDER BY code_variants DESC, airline_id LIMIT 40;

-- C. Identitas bandara: satu Airport ID punya lebih dari satu kode?
WITH airports AS (
 SELECT NULLIF(BTRIM("OriginAirportID"), '') AS airport_id,
        NULLIF(BTRIM("Origin"), '') AS code FROM stg.otp_raw
 UNION ALL
 SELECT NULLIF(BTRIM("DestAirportID"), ''), NULLIF(BTRIM("Dest"), '') FROM stg.otp_raw
 UNION ALL
 SELECT NULLIF(BTRIM("ORIGIN_AIRPORT_ID"), ''), NULLIF(BTRIM("ORIGIN"), '') FROM stg.t100_raw
 UNION ALL
 SELECT NULLIF(BTRIM("DEST_AIRPORT_ID"), ''), NULLIF(BTRIM("DEST"), '') FROM stg.t100_raw
), per_id AS (
 SELECT airport_id, COUNT(DISTINCT code) AS code_variants,
        STRING_AGG(DISTINCT code, ', ' ORDER BY code) AS codes
 FROM airports WHERE airport_id IS NOT NULL GROUP BY airport_id
)
SELECT * FROM per_id WHERE code_variants > 1
ORDER BY code_variants DESC, airport_id LIMIT 40;

-- D. Kelas T-100 yang tidak ada dalam seed dimensi.
SELECT t."CLASS" AS source_class, COUNT(*) AS source_rows
FROM stg.t100_raw t
LEFT JOIN dw.dim_service_class d ON d.class_code = NULLIF(BTRIM(t."CLASS"), '')
WHERE d.service_class_key IS NULL
GROUP BY t."CLASS" ORDER BY source_rows DESC;

-- E. Status/flags OTP (berisi kode kosong/tidak umum?).
SELECT 'Cancelled' AS field_name, "Cancelled" AS source_value, COUNT(*) AS rows_total
FROM stg.otp_raw GROUP BY "Cancelled"
UNION ALL
SELECT 'Diverted', "Diverted", COUNT(*) FROM stg.otp_raw GROUP BY "Diverted"
ORDER BY field_name, rows_total DESC;

-- F. Format nilai waktu dan tanggal OTP yang perlu ditinjau sebelum parsing.
SELECT
  COUNT(*) FILTER (WHERE "FlightDate" IS NULL OR BTRIM("FlightDate") = '') AS empty_flight_date,
  COUNT(*) FILTER (WHERE "CRSDepTime" IS NULL OR BTRIM("CRSDepTime") = '') AS empty_crs_dep,
  COUNT(*) FILTER (WHERE "CRSArrTime" IS NULL OR BTRIM("CRSArrTime") = '') AS empty_crs_arr,
  COUNT(*) FILTER (WHERE "DepTime" IS NOT NULL AND BTRIM("DepTime") IN ('2400','2400.0')) AS dep_time_2400,
  COUNT(*) FILTER (WHERE "ArrTime" IS NOT NULL AND BTRIM("ArrTime") IN ('2400','2400.0')) AS arr_time_2400,
  COUNT(*) FILTER (WHERE "CRSDepTime" IS NOT NULL AND BTRIM("CRSDepTime") IN ('2400','2400.0')) AS crs_dep_2400,
  COUNT(*) FILTER (WHERE "CRSArrTime" IS NOT NULL AND BTRIM("CRSArrTime") IN ('2400','2400.0')) AS crs_arr_2400
FROM stg.otp_raw;

-- G. Cakupan natural keys penting yang kosong, sebelum lookup dimensi.
SELECT 'OTP' AS dataset,
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("DOT_ID_Reporting_Airline"),'') IS NULL) AS missing_airline_id,
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("OriginAirportID"),'') IS NULL) AS missing_origin_id,
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("DestAirportID"),'') IS NULL) AS missing_dest_id
FROM stg.otp_raw
UNION ALL
SELECT 'T100',
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("AIRLINE_ID"),'') IS NULL),
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("ORIGIN_AIRPORT_ID"),'') IS NULL),
 COUNT(*) FILTER (WHERE NULLIF(BTRIM("DEST_AIRPORT_ID"),'') IS NULL)
FROM stg.t100_raw;

-- H. Komposisi bulan dan tahun unik (mendeteksi data di luar batas periode)
SELECT 'OTP' AS dataset, "Year" AS year_text, "Month" AS month_text, COUNT(*) AS rows_total
FROM stg.otp_raw GROUP BY "Year", "Month"
UNION ALL
SELECT 'T100', "YEAR", "MONTH", COUNT(*)
FROM stg.t100_raw GROUP BY "YEAR", "MONTH"
ORDER BY dataset, year_text, month_text;
