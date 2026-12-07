-- ReiNusa Airlines | Fase 4.3a | Preflight sebelum ETL fakta
-- READ ONLY. Jalankan di pgAdmin -> database reinusa_bi.
-- Tiap SELECT dapat dijalankan tersendiri agar hasil terlihat jelas.
-- Tidak ada INSERT, UPDATE, DELETE ataupun perubahan staging.

-- A. Cakupan ID maskapai, bandara dan rute OTP.
-- Target setiap missing_* = 0 (identitas sumber tidak boleh masuk Unknown tanpa alasan).
WITH source_pairs AS (
    SELECT DISTINCT "OriginAirportID"::INTEGER AS origin_id,
                    "DestAirportID"::INTEGER AS dest_id
    FROM stg.otp_raw
)
SELECT
    (SELECT COUNT(*) FROM stg.otp_raw) AS otp_rows,
    (SELECT COUNT(*) FROM (SELECT DISTINCT "DOT_ID_Reporting_Airline" FROM stg.otp_raw) s
     LEFT JOIN dw.dim_airline a ON a.airline_id = s."DOT_ID_Reporting_Airline"::INTEGER
     WHERE a.airline_key IS NULL OR a.airline_key=-1) AS missing_airline_ids,
    (SELECT COUNT(*) FROM (SELECT DISTINCT airport_id FROM (
       SELECT "OriginAirportID"::INTEGER AS airport_id FROM stg.otp_raw
       UNION SELECT "DestAirportID"::INTEGER FROM stg.otp_raw
     ) s) a
     LEFT JOIN dw.dim_airport d ON d.airport_id=a.airport_id
     WHERE d.airport_key IS NULL OR d.airport_key=-1) AS missing_airport_ids,
    (SELECT COUNT(*) FROM source_pairs s
     LEFT JOIN dw.dim_airport o ON o.airport_id=s.origin_id
     LEFT JOIN dw.dim_airport d ON d.airport_id=s.dest_id
     LEFT JOIN dw.dim_route r ON r.origin_airport_key=o.airport_key
                             AND r.dest_airport_key=d.airport_key
     WHERE r.route_key IS NULL OR r.route_key=-1) AS missing_route_pairs;

-- B. Cakupan identitas T-100 termasuk aircraft dan service class.
WITH src AS (
    SELECT DISTINCT "AIRLINE_ID"::INTEGER AS airline_id,
           "ORIGIN_AIRPORT_ID"::INTEGER AS origin_id,
           "DEST_AIRPORT_ID"::INTEGER AS dest_id,
           "AIRCRAFT_TYPE"::INTEGER AS aircraft_type,
           "CLASS" AS service_class
    FROM stg.t100_raw
)
SELECT COUNT(*) AS source_combinations,
       COUNT(*) FILTER (WHERE a.airline_key IS NULL OR a.airline_key=-1) AS missing_airline,
       COUNT(*) FILTER (WHERE o.airport_key IS NULL OR d.airport_key IS NULL
                         OR o.airport_key=-1 OR d.airport_key=-1) AS missing_airport,
       COUNT(*) FILTER (WHERE r.route_key IS NULL OR r.route_key=-1) AS missing_route,
       COUNT(*) FILTER (WHERE ac.aircraft_key IS NULL OR ac.aircraft_key=-1) AS missing_aircraft,
       COUNT(*) FILTER (WHERE sc.service_class_key IS NULL OR sc.service_class_key=-1) AS missing_service_class
FROM src s
LEFT JOIN dw.dim_airline a ON a.airline_id=s.airline_id
LEFT JOIN dw.dim_airport o ON o.airport_id=s.origin_id
LEFT JOIN dw.dim_airport d ON d.airport_id=s.dest_id
LEFT JOIN dw.dim_route r ON r.origin_airport_key=o.airport_key
                        AND r.dest_airport_key=d.airport_key
LEFT JOIN dw.dim_aircraft ac ON ac.aircraft_type_code=s.aircraft_type
LEFT JOIN dw.dim_service_class sc ON sc.class_code=s.service_class;

-- C. Format jam OTP. Input jam berupa HHMM (atau HHMM.0), termasuk 2400.
-- Kolom jadwal CRS perlu terisi; waktu aktual boleh NULL untuk cancellation/diversion.
-- Hasil invalid_* seharusnya 0; 2400 dihitung terpisah untuk aturan normalisasi.
WITH hours AS (
  SELECT "CRSDepTime" AS crs_dep, "CRSArrTime" AS crs_arr,
         "DepTime" AS actual_dep, "ArrTime" AS actual_arr
  FROM stg.otp_raw
), normalized AS (
  SELECT *,
    CASE WHEN crs_dep ~ '^[0-9]{1,4}(\.0+)?$' THEN regexp_replace(crs_dep,'\.0+$','')::INTEGER END AS cd,
    CASE WHEN crs_arr ~ '^[0-9]{1,4}(\.0+)?$' THEN regexp_replace(crs_arr,'\.0+$','')::INTEGER END AS ca,
    CASE WHEN actual_dep ~ '^[0-9]{1,4}(\.0+)?$' THEN regexp_replace(actual_dep,'\.0+$','')::INTEGER END AS ad,
    CASE WHEN actual_arr ~ '^[0-9]{1,4}(\.0+)?$' THEN regexp_replace(actual_arr,'\.0+$','')::INTEGER END AS aa
  FROM hours
)
SELECT COUNT(*) AS otp_rows,
 COUNT(*) FILTER (WHERE cd IS NULL OR NOT ((cd BETWEEN 0 AND 2359 AND cd%100 < 60) OR cd=2400)) AS invalid_crs_dep,
 COUNT(*) FILTER (WHERE ca IS NULL OR NOT ((ca BETWEEN 0 AND 2359 AND ca%100 < 60) OR ca=2400)) AS invalid_crs_arr,
 COUNT(*) FILTER (WHERE actual_dep IS NOT NULL AND (ad IS NULL OR NOT ((ad BETWEEN 0 AND 2359 AND ad%100 < 60) OR ad=2400))) AS invalid_actual_dep,
 COUNT(*) FILTER (WHERE actual_arr IS NOT NULL AND (aa IS NULL OR NOT ((aa BETWEEN 0 AND 2359 AND aa%100 < 60) OR aa=2400))) AS invalid_actual_arr,
 COUNT(*) FILTER (WHERE cd=2400) AS crs_dep_2400,
 COUNT(*) FILTER (WHERE ca=2400) AS crs_arr_2400,
 COUNT(*) FILTER (WHERE ad=2400) AS actual_dep_2400,
 COUNT(*) FILTER (WHERE aa=2400) AS actual_arr_2400
FROM normalized;

-- D. Status dan numeric OTP (ringkasan; NULL berbeda dari 0).
-- invalid_* harus 0; missing delay diperbolehkan dan ditampilkan untuk analisis ETL.
SELECT COUNT(*) AS otp_rows,
 COUNT(*) FILTER (WHERE "Cancelled" NOT IN ('0','0.0','1','1.0') OR "Cancelled" IS NULL) AS invalid_cancelled,
 COUNT(*) FILTER (WHERE "Diverted" NOT IN ('0','0.0','1','1.0') OR "Diverted" IS NULL) AS invalid_diverted,
 COUNT(*) FILTER (WHERE "DepDelay" IS NOT NULL AND "DepDelay" !~ '^-?[0-9]+(\.[0-9]+)?$') AS invalid_dep_delay,
 COUNT(*) FILTER (WHERE "ArrDelay" IS NOT NULL AND "ArrDelay" !~ '^-?[0-9]+(\.[0-9]+)?$') AS invalid_arr_delay,
 COUNT(*) FILTER (WHERE "DepDelay" IS NULL) AS missing_dep_delay,
 COUNT(*) FILTER (WHERE "ArrDelay" IS NULL) AS missing_arr_delay,
 COUNT(*) FILTER (WHERE "Cancelled" IN ('1','1.0') AND "CancellationCode" IS NULL) AS missing_cancel_code_when_cancelled
FROM stg.otp_raw;

-- E. Kunci kalender dan cakupan tabel fakta sebelum load.
SELECT 'fact_flight' AS table_name, COUNT(*) AS current_rows FROM dw.fact_flight
UNION ALL SELECT 'fact_delay', COUNT(*) FROM dw.fact_delay
UNION ALL SELECT 'fact_traffic', COUNT(*) FROM dw.fact_traffic
ORDER BY table_name;
