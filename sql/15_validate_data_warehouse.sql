-- ReiNusa Airlines | 15_validate_data_warehouse.sql
-- Fase 4.6: rekonsiliasi end-to-end Source (staging) -> DWH
-- READ ONLY: hanya SELECT; tidak mengubah data.
-- Jalankan di database reinusa_bi setelah 14_load_fact_traffic.sql.
-- pgAdmin mungkin hanya menampilkan Data Output SELECT terakhir;
-- untuk memeriksa bagian A-F, sorot masing-masing SELECT dan tekan F5.

-- A. Jumlah staging, fakta dan lineage; perbedaan FACT_DELAY wajar
-- karena grain-nya penyebab keterlambatan positif per penerbangan.
SELECT 'stg.otp_raw' AS table_name, COUNT(*) AS rows FROM stg.otp_raw
UNION ALL SELECT 'stg.t100_raw', COUNT(*) FROM stg.t100_raw
UNION ALL SELECT 'dw.fact_flight', COUNT(*) FROM dw.fact_flight
UNION ALL SELECT 'dw.fact_delay', COUNT(*) FROM dw.fact_delay
UNION ALL SELECT 'dw.fact_traffic', COUNT(*) FROM dw.fact_traffic
UNION ALL SELECT 'etl.traffic_source_link', COUNT(*) FROM etl.traffic_source_link
ORDER BY table_name;

-- B. Cakupan sumber OTP: semua baris staging ada dalam fakta,
-- dan tidak ada fakta ekstra tanpa sumber.
SELECT
  (SELECT COUNT(*) FROM stg.otp_raw s
   LEFT JOIN dw.fact_flight f
     ON f.source_file=s.source_file AND f.source_row_number=s.source_row_number
   WHERE f.flight_key IS NULL) AS otp_missing_in_fact,
  (SELECT COUNT(*) FROM dw.fact_flight f
   LEFT JOIN stg.otp_raw s
     ON s.source_file=f.source_file AND s.source_row_number=f.source_row_number
   WHERE s.staging_id IS NULL) AS flight_without_source;

-- C. Status dan NULL delay yang divalidasi terhadap staging.
SELECT
  (SELECT COUNT(*) FROM stg.otp_raw WHERE "Cancelled"::NUMERIC = 1) AS source_cancelled,
  (SELECT COUNT(*) FROM dw.fact_flight WHERE cancelled) AS fact_cancelled,
  (SELECT COUNT(*) FROM stg.otp_raw WHERE "Diverted"::NUMERIC = 1) AS source_diverted,
  (SELECT COUNT(*) FROM dw.fact_flight WHERE diverted) AS fact_diverted,
  (SELECT COUNT(*) FROM stg.otp_raw WHERE "DepDelay" IS NULL) AS source_dep_delay_null,
  (SELECT COUNT(*) FROM dw.fact_flight WHERE departure_delay_minutes IS NULL) AS fact_dep_delay_null,
  (SELECT COUNT(*) FROM stg.otp_raw WHERE "ArrDelay" IS NULL) AS source_arr_delay_null,
  (SELECT COUNT(*) FROM dw.fact_flight WHERE arrival_delay_minutes IS NULL) AS fact_arr_delay_null;

-- D. Ringkasan keterlambatan dan pemeriksaan duplikasi kunci fakta.
SELECT
  (SELECT COUNT(*) FROM dw.fact_delay) AS delay_rows,
  (SELECT COUNT(DISTINCT flight_key) FROM dw.fact_delay) AS flights_with_positive_cause,
  (SELECT SUM(delay_minutes) FROM dw.fact_delay) AS total_cause_minutes,
  (SELECT COUNT(*) FROM (
     SELECT flight_key, delay_type_key FROM dw.fact_delay
     GROUP BY flight_key, delay_type_key HAVING COUNT(*) > 1
   ) x) AS duplicate_delay_pairs;

-- E. Rekonsiliasi T-100 berdasarkan bulan. Selisih setiap measure wajib nol.
WITH source_by_month AS (
  SELECT ("YEAR"::INTEGER*100 + "MONTH"::INTEGER) AS month_key,
      COUNT(*) AS source_rows,
      SUM("DEPARTURES_SCHEDULED"::NUMERIC) AS departures_scheduled,
      SUM("DEPARTURES_PERFORMED"::NUMERIC) AS departures_performed,
      SUM("SEATS"::NUMERIC) AS seats,
      SUM("PASSENGERS"::NUMERIC) AS passengers,
      SUM("FREIGHT"::NUMERIC) AS freight,
      SUM("RAMP_TO_RAMP"::NUMERIC) AS ramp_to_ramp_minutes,
      SUM("AIR_TIME"::NUMERIC) AS air_time_minutes
  FROM stg.t100_raw GROUP BY 1
), fact_by_month AS (
  SELECT month_key, COUNT(*) AS fact_rows,
     SUM(source_row_count) AS represented_rows,
     SUM(departures_scheduled) AS departures_scheduled,
     SUM(departures_performed) AS departures_performed,
     SUM(seats) AS seats, SUM(passengers) AS passengers,
     SUM(freight) AS freight,
     SUM(ramp_to_ramp_minutes) AS ramp_to_ramp_minutes,
     SUM(air_time_minutes) AS air_time_minutes,
     COUNT(*) FILTER (WHERE has_time_anomaly) AS flagged_rows
  FROM dw.fact_traffic GROUP BY month_key
)
SELECT s.month_key, s.source_rows, f.fact_rows, f.represented_rows,
  (f.represented_rows-s.source_rows) AS rows_diff,
  (f.departures_scheduled-s.departures_scheduled) AS scheduled_diff,
  (f.departures_performed-s.departures_performed) AS performed_diff,
  (f.seats-s.seats) AS seats_diff,
  (f.passengers-s.passengers) AS passengers_diff,
  (f.freight-s.freight) AS freight_diff,
  (f.ramp_to_ramp_minutes-s.ramp_to_ramp_minutes) AS ramp_diff,
  (f.air_time_minutes-s.air_time_minutes) AS airtime_diff,
  f.flagged_rows
FROM source_by_month s
FULL OUTER JOIN fact_by_month f USING (month_key)
ORDER BY s.month_key;

-- F. Audit lineage: setiap baris sumber T-100 harus tepat sekali
-- ditautkan ke fakta dengan grain yang sesuai.
SELECT
  (SELECT COUNT(*) FROM stg.t100_raw s
   LEFT JOIN etl.traffic_source_link l
     ON l.source_file=s.source_file AND l.source_row_number=s.source_row_number
   WHERE l.traffic_key IS NULL) AS t100_source_without_link,
  (SELECT COUNT(*) FROM etl.traffic_source_link l
   LEFT JOIN stg.t100_raw s
     ON s.source_file=l.source_file AND s.source_row_number=l.source_row_number
   WHERE s.staging_id IS NULL) AS link_without_source,
  (SELECT COUNT(*) FROM etl.traffic_source_link l
   LEFT JOIN dw.fact_traffic f ON f.traffic_key=l.traffic_key
   WHERE f.traffic_key IS NULL) AS link_without_fact,
  (SELECT COUNT(*) FROM dw.fact_traffic f
   LEFT JOIN (SELECT traffic_key, COUNT(*) AS n
              FROM etl.traffic_source_link GROUP BY traffic_key) l
     ON l.traffic_key=f.traffic_key
   WHERE l.traffic_key IS NULL OR l.n<>f.source_row_count
  ) AS fact_with_wrong_lineage_count;

-- G. Dimensi Unknown yang tidak sengaja digunakan pada fakta.
SELECT
 (SELECT COUNT(*) FROM dw.fact_flight
    WHERE airline_key=-1 OR origin_airport_key=-1 OR dest_airport_key=-1 OR route_key=-1) AS flight_unknown_identity,
 (SELECT COUNT(*) FROM dw.fact_traffic
    WHERE airline_key=-1 OR route_key=-1 OR aircraft_key=-1 OR service_class_key=-1) AS traffic_unknown_identity;
