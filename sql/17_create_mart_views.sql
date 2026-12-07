-- ReiNusa Airlines | Fase 5.2 — Data Mart views, v1
-- PostgreSQL database: reinusa_bi
-- Prasyarat: dw.fact_flight, dw.fact_delay, dw.fact_traffic sudah dimuat.
-- Tidak menghapus/mengubah fakta atau staging. CREATE OR REPLACE VIEW memperbarui definisi view.
-- Catatan: KPI agregat harus dihitung dari SUM(numerator)/SUM(denominator),
-- jangan memakai AVG(persentase per baris) pada dashboard.
-- Aturan anomali: raw dan DWH tetap utuh; gunakan filter has_time_anomaly untuk
-- metrik durasi T-100. Volume penumpang/kursi/kargo tidak dibuang otomatis.

BEGIN;
CREATE SCHEMA IF NOT EXISTS mart;

-- 1. OTP per bulan: angka dasar dan rasio auditabel.
CREATE OR REPLACE VIEW mart.v_otp_monthly AS
WITH a AS (
 SELECT f.month_key,
   COUNT(*)::bigint AS flight_records,
   COUNT(*) FILTER (WHERE f.cancelled)::bigint AS cancelled_records,
   COUNT(*) FILTER (WHERE f.diverted)::bigint AS diverted_records,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                     AND f.arrival_delay_minutes IS NOT NULL)::bigint AS eligible_arrivals,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                     AND f.arrival_delay_minutes <= 14)::bigint AS on_time_arrivals,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                     AND f.arrival_delay_minutes >= 15)::bigint AS delayed_15_arrivals,
   COALESCE(SUM(f.arrival_delay_minutes) FILTER (
     WHERE NOT f.cancelled AND NOT f.diverted
       AND f.arrival_delay_minutes IS NOT NULL),0)::numeric AS sum_arr_delay_signed_minutes,
   COUNT(f.arrival_delay_minutes) FILTER (
     WHERE NOT f.cancelled AND NOT f.diverted)::bigint AS count_arr_delay,
   COALESCE(SUM(f.arrival_delay_positive_minutes) FILTER (
     WHERE NOT f.cancelled AND NOT f.diverted
       AND f.arrival_delay_positive_minutes IS NOT NULL),0)::numeric AS sum_positive_arr_delay_minutes,
   COUNT(f.arrival_delay_positive_minutes) FILTER (
     WHERE NOT f.cancelled AND NOT f.diverted)::bigint AS count_positive_arr_delay
 FROM dw.fact_flight f GROUP BY f.month_key
)
SELECT a.*,
 ROUND(100.0*a.on_time_arrivals/NULLIF(a.eligible_arrivals,0),2) AS on_time_pct,
 ROUND(100.0*a.delayed_15_arrivals/NULLIF(a.eligible_arrivals,0),2) AS delayed_15_pct,
 ROUND(100.0*a.cancelled_records/NULLIF(a.flight_records,0),2) AS cancellation_pct,
 ROUND(100.0*a.diverted_records/NULLIF(a.flight_records,0),2) AS diversion_pct,
 ROUND(a.sum_arr_delay_signed_minutes/NULLIF(a.count_arr_delay,0),2) AS avg_arrival_delay_signed_min,
 ROUND(a.sum_positive_arr_delay_minutes/NULLIF(a.count_positive_arr_delay,0),2) AS avg_positive_delay_min
FROM a;

-- 2. OTP per tanggal. Tanggal diambil dari DIM_DATE agar filter kalender dapat dipakai.
CREATE OR REPLACE VIEW mart.v_otp_daily AS
WITH a AS (
 SELECT f.flight_date_key, f.month_key,
   COUNT(*)::bigint AS flight_records,
   COUNT(*) FILTER (WHERE f.cancelled)::bigint AS cancelled_records,
   COUNT(*) FILTER (WHERE f.diverted)::bigint AS diverted_records,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                      AND f.arrival_delay_minutes IS NOT NULL)::bigint AS eligible_arrivals,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                      AND f.arrival_delay_minutes <= 14)::bigint AS on_time_arrivals,
   COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                      AND f.arrival_delay_minutes >= 15)::bigint AS delayed_15_arrivals,
   COALESCE(SUM(f.arrival_delay_minutes) FILTER (
      WHERE NOT f.cancelled AND NOT f.diverted
        AND f.arrival_delay_minutes IS NOT NULL),0)::numeric AS sum_arr_delay_signed_minutes,
   COUNT(f.arrival_delay_minutes) FILTER (
      WHERE NOT f.cancelled AND NOT f.diverted)::bigint AS count_arr_delay
 FROM dw.fact_flight f GROUP BY f.flight_date_key, f.month_key
)
SELECT a.*, d.full_date, d.day_of_week_iso, d.is_weekend,
 ROUND(100.0*a.on_time_arrivals/NULLIF(a.eligible_arrivals,0),2) AS on_time_pct,
 ROUND(100.0*a.cancelled_records/NULLIF(a.flight_records,0),2) AS cancellation_pct,
 ROUND(100.0*a.diverted_records/NULLIF(a.flight_records,0),2) AS diversion_pct,
 ROUND(a.sum_arr_delay_signed_minutes/NULLIF(a.count_arr_delay,0),2) AS avg_arrival_delay_signed_min
FROM a JOIN dw.dim_date d ON d.date_key=a.flight_date_key;

-- 3. Penyebab keterlambatan; agregasi per bulan, maskapai, kategori.
-- PENTING: SUM(flights_with_positive_cause) lintas kategori tidak menghitung
-- penerbangan unik; gunakan fact_delay COUNT(DISTINCT flight_key) bila perlu.
CREATE OR REPLACE VIEW mart.v_delay_cause_monthly AS
SELECT f.month_key, f.airline_key, d.delay_type_key,
       dt.delay_code, dt.delay_name,
       COUNT(*)::bigint AS cause_rows,
       COUNT(DISTINCT d.flight_key)::bigint AS flights_with_positive_cause,
       SUM(d.delay_minutes)::numeric AS total_cause_minutes
FROM dw.fact_delay d
JOIN dw.fact_flight f ON f.flight_key=d.flight_key
JOIN dw.dim_delay_type dt ON dt.delay_type_key=d.delay_type_key
GROUP BY f.month_key,f.airline_key,d.delay_type_key,dt.delay_code,dt.delay_name;

-- 4. Traffic bulanan semua kelas; anomali hanya memengaruhi metrik waktu
-- bila user memilih versi clean. Kolom durasi mentah tetap disediakan untuk audit.
CREATE OR REPLACE VIEW mart.v_traffic_monthly AS
SELECT month_key,
 COUNT(*)::bigint AS fact_rows,
 SUM(source_row_count)::bigint AS source_rows_represented,
 SUM(departures_scheduled)::numeric AS departures_scheduled,
 SUM(departures_performed)::numeric AS departures_performed,
 SUM(seats)::numeric AS seats,
 SUM(passengers)::numeric AS passengers,
 SUM(freight)::numeric AS freight,
 SUM(ramp_to_ramp_minutes)::numeric AS ramp_minutes_raw,
 SUM(air_time_minutes)::numeric AS air_minutes_raw,
 COUNT(*) FILTER (WHERE has_time_anomaly)::bigint AS flagged_fact_rows,
 SUM(source_row_count) FILTER (WHERE has_time_anomaly)::bigint AS flagged_source_rows,
 SUM(ramp_to_ramp_minutes) FILTER (WHERE NOT has_time_anomaly)::numeric AS ramp_minutes_unflagged,
 SUM(air_time_minutes) FILTER (WHERE NOT has_time_anomaly)::numeric AS air_minutes_unflagged,
 SUM(departures_performed) FILTER (WHERE NOT has_time_anomaly)::numeric AS departures_performed_unflagged
FROM dw.fact_traffic GROUP BY month_key;

-- 5. Passenger capacity proxy: kelas F/L + seats>0, tidak termasuk all-cargo.
-- Catat baris yang passengers>seats untuk peringatan Data Quality.
CREATE OR REPLACE VIEW mart.v_traffic_passenger_monthly AS
WITH a AS (
 SELECT t.month_key,
  COUNT(*)::bigint AS eligible_fact_rows,
  SUM(t.passengers)::numeric AS passenger_total,
  SUM(t.seats)::numeric AS seat_total,
  COUNT(*) FILTER (WHERE t.passengers > t.seats)::bigint AS rows_passengers_exceed_seats,
  COUNT(*) FILTER (WHERE t.has_time_anomaly)::bigint AS flagged_time_rows
 FROM dw.fact_traffic t
 JOIN dw.dim_service_class sc ON sc.service_class_key=t.service_class_key
 WHERE sc.class_code IN ('F','L') AND t.seats>0
 GROUP BY t.month_key
)
SELECT a.*,ROUND(100.0*a.passenger_total/NULLIF(a.seat_total,0),2) AS passenger_load_factor_proxy_pct
FROM a;

-- 6. OTP route / airline / month; satu penerbangan dihitung sekali.
CREATE OR REPLACE VIEW mart.v_airline_route_monthly_otp AS
WITH a AS (
 SELECT f.month_key,f.airline_key,f.route_key,
  COUNT(*)::bigint AS flight_records,
  COUNT(*) FILTER (WHERE f.cancelled)::bigint AS cancelled_records,
  COUNT(*) FILTER (WHERE f.diverted)::bigint AS diverted_records,
  COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
    AND f.arrival_delay_minutes IS NOT NULL)::bigint AS eligible_arrivals,
  COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
    AND f.arrival_delay_minutes <=14)::bigint AS on_time_arrivals,
  COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
    AND f.arrival_delay_minutes >=15)::bigint AS delayed_15_arrivals
 FROM dw.fact_flight f GROUP BY f.month_key,f.airline_key,f.route_key
)
SELECT a.*, ar.airline_code, r.route_code,
       ao.airport_code AS origin_airport_code,
       ad.airport_code AS dest_airport_code,
       ROUND(100.0*a.on_time_arrivals/NULLIF(a.eligible_arrivals,0),2) AS on_time_pct,
       ROUND(100.0*a.cancelled_records/NULLIF(a.flight_records,0),2) AS cancellation_pct
FROM a
JOIN dw.dim_airline ar ON ar.airline_key=a.airline_key
JOIN dw.dim_route r ON r.route_key=a.route_key
JOIN dw.dim_airport ao ON ao.airport_key=r.origin_airport_key
JOIN dw.dim_airport ad ON ad.airport_key=r.dest_airport_key;

-- 7. T-100 route / airline / month; jangan JOIN langsung dengan fact_flight.
CREATE OR REPLACE VIEW mart.v_airline_route_monthly_traffic AS
SELECT t.month_key,t.airline_key,t.route_key,ar.airline_code,r.route_code,
 ao.airport_code AS origin_airport_code,
 ad.airport_code AS dest_airport_code,
 COUNT(*)::bigint AS traffic_fact_rows,
 SUM(t.source_row_count)::bigint AS source_rows_represented,
 SUM(t.departures_performed)::numeric AS departures_performed,
 SUM(t.seats)::numeric AS seats,
 SUM(t.passengers)::numeric AS passengers,
 SUM(t.freight)::numeric AS freight,
 COUNT(*) FILTER (WHERE t.has_time_anomaly)::bigint AS flagged_fact_rows
FROM dw.fact_traffic t
JOIN dw.dim_airline ar ON ar.airline_key=t.airline_key
JOIN dw.dim_route r ON r.route_key=t.route_key
JOIN dw.dim_airport ao ON ao.airport_key=r.origin_airport_key
JOIN dw.dim_airport ad ON ad.airport_key=r.dest_airport_key
GROUP BY t.month_key,t.airline_key,t.route_key,ar.airline_code,r.route_code,
         ao.airport_code,ad.airport_code;

COMMIT;

-- Query objek view, aman dieksekusi bersama definisi di atas.
SELECT table_name FROM information_schema.views
WHERE table_schema='mart' ORDER BY table_name;
