-- ReiNusa Aviation Intelligence | Q1 2025
-- Analisis deskriptif; jalankan pada reinusa_bi. Tidak mengubah data.
BEGIN TRANSACTION READ ONLY;
SELECT current_database() AS database_name;
-- 01. Tren OTP, pembatalan, dan kapasitas (rasio proxy, bukan RPM/ASM).
SELECT * FROM mart.v_otp_monthly WHERE month_key BETWEEN 202501 AND 202503 ORDER BY month_key;
SELECT * FROM mart.v_traffic_monthly WHERE month_key BETWEEN 202501 AND 202503 ORDER BY month_key;
SELECT * FROM mart.v_traffic_passenger_monthly WHERE month_key BETWEEN 202501 AND 202503 ORDER BY month_key;
-- Detail penyebab delay: tampilkan data mart tanpa mengasumsikan nama kolom penyebab.
SELECT * FROM mart.v_delay_cause_monthly WHERE month_key BETWEEN 202501 AND 202503;
-- 02. Pola kedatangan terlambat berdasarkan jam keberangkatan terjadwal.
SELECT scheduled_hour, SUM(flight_records) AS total_flights,
 SUM(eligible_arrivals) AS eligible_arrivals, SUM(on_time_arrivals) AS on_time_arrivals,
 SUM(eligible_arrivals)-SUM(on_time_arrivals) AS delayed_arrivals,
 ROUND(100.0*SUM(on_time_arrivals)/NULLIF(SUM(eligible_arrivals),0),2) AS on_time_pct,
 ROUND(100.0*(SUM(eligible_arrivals)-SUM(on_time_arrivals))/NULLIF(SUM(eligible_arrivals),0),2) AS delay_pct,
 ROUND(100.0*SUM(flight_records)/NULLIF(SUM(SUM(flight_records)) OVER (),0),2) AS flight_volume_share_pct
FROM mart.v_otp_hourly_airline
WHERE month_key BETWEEN 202501 AND 202503 AND scheduled_hour BETWEEN 0 AND 23
GROUP BY scheduled_hour ORDER BY scheduled_hour;
-- 03. Rekonsiliasi cakupan temporal.
SELECT pg_get_viewdef('mart.v_otp_hourly_airline'::regclass,true) AS view_definition;
WITH monthly AS (
 SELECT month_key,SUM(flight_records) AS monthly_flights,SUM(eligible_arrivals) AS monthly_eligible
 FROM mart.v_otp_monthly WHERE month_key BETWEEN 202501 AND 202503 GROUP BY month_key
), hourly AS (
 SELECT month_key,SUM(flight_records) AS hourly_flights,SUM(eligible_arrivals) AS hourly_eligible
 FROM mart.v_otp_hourly_airline WHERE month_key BETWEEN 202501 AND 202503 AND scheduled_hour BETWEEN 0 AND 23 GROUP BY month_key
)
SELECT m.month_key,monthly_flights,hourly_flights,monthly_flights-hourly_flights AS flight_difference,
 monthly_eligible,hourly_eligible,monthly_eligible-hourly_eligible AS eligible_difference,
 ROUND(100.0*hourly_flights/NULLIF(monthly_flights,0),2) AS coverage_pct
FROM monthly m LEFT JOIN hourly h USING(month_key) ORDER BY m.month_key;
SELECT month_key,scheduled_hour,SUM(flight_records) AS total_flights,
 SUM(cancelled_records) AS cancelled_records,SUM(eligible_arrivals) AS eligible_arrivals
FROM mart.v_otp_hourly_airline WHERE month_key BETWEEN 202501 AND 202503
 AND (scheduled_hour NOT BETWEEN 0 AND 23 OR scheduled_hour IS NULL)
GROUP BY month_key,scheduled_hour ORDER BY month_key,scheduled_hour;
-- 04. Distribusi volume rute; ambang eksploratif, bukan standar industri.
WITH route_summary AS (
 SELECT route_key,route_code,SUM(flight_records) AS total_flights,SUM(eligible_arrivals) AS eligible_arrivals
 FROM mart.v_airline_route_monthly_otp WHERE month_key BETWEEN 202501 AND 202503 GROUP BY route_key,route_code
)
SELECT COUNT(*) AS total_routes,MIN(eligible_arrivals) AS min_volume,ROUND(AVG(eligible_arrivals),2) AS avg_volume,
 PERCENTILE_CONT(0.25) WITHIN GROUP(ORDER BY eligible_arrivals) AS p25_volume,
 PERCENTILE_CONT(0.50) WITHIN GROUP(ORDER BY eligible_arrivals) AS median_volume,
 PERCENTILE_CONT(0.75) WITHIN GROUP(ORDER BY eligible_arrivals) AS p75_volume,
 MAX(eligible_arrivals) AS max_volume,
 COUNT(*) FILTER(WHERE eligible_arrivals>=100) AS routes_min_100,
 COUNT(*) FILTER(WHERE eligible_arrivals>=500) AS routes_min_500,
 COUNT(*) FILTER(WHERE eligible_arrivals>=1000) AS routes_min_1000 FROM route_summary;
-- 05. Top 10 rute: delay rate, minimum 500 eligible arrivals.
WITH route_summary AS (
 SELECT route_key,route_code,SUM(flight_records) AS total_flights,
 SUM(eligible_arrivals) AS eligible_arrivals,SUM(on_time_arrivals) AS on_time_arrivals,
 SUM(delayed_15_arrivals) AS delayed_arrivals
 FROM mart.v_airline_route_monthly_otp WHERE month_key BETWEEN 202501 AND 202503 GROUP BY route_key,route_code
)
SELECT route_code,total_flights,eligible_arrivals,on_time_arrivals,delayed_arrivals,
 ROUND(100.0*on_time_arrivals/NULLIF(eligible_arrivals,0),2) AS on_time_pct,
 ROUND(100.0*delayed_arrivals/NULLIF(eligible_arrivals,0),2) AS delay_pct
FROM route_summary WHERE eligible_arrivals >= 500 ORDER BY delayed_arrivals / NULLIF(eligible_arrivals,0) DESC, delayed_arrivals DESC, route_key LIMIT 10;
-- 06. Top 10 rute: delay count, tanpa ambang minimum 500.
WITH route_summary AS (
 SELECT route_key,route_code,SUM(flight_records) AS total_flights,
 SUM(eligible_arrivals) AS eligible_arrivals,SUM(on_time_arrivals) AS on_time_arrivals,
 SUM(delayed_15_arrivals) AS delayed_arrivals
 FROM mart.v_airline_route_monthly_otp WHERE month_key BETWEEN 202501 AND 202503 GROUP BY route_key,route_code
)
SELECT route_code,total_flights,eligible_arrivals,on_time_arrivals,delayed_arrivals,
 ROUND(100.0*on_time_arrivals/NULLIF(eligible_arrivals,0),2) AS on_time_pct,
 ROUND(100.0*delayed_arrivals/NULLIF(eligible_arrivals,0),2) AS delay_pct
FROM route_summary WHERE eligible_arrivals > 0 ORDER BY delayed_arrivals DESC, eligible_arrivals DESC, route_key LIMIT 10;
-- 07. Perbandingan maskapai; deskriptif, tanpa penyesuaian karakteristik rute.
WITH airline_summary AS (
 SELECT airline_code,SUM(flight_records) AS total_flights,SUM(eligible_arrivals) AS eligible_arrivals,
 SUM(on_time_arrivals) AS on_time_arrivals,SUM(delayed_15_arrivals) AS delayed_arrivals,
 SUM(cancelled_records) AS cancelled_records
 FROM mart.v_airline_route_monthly_otp WHERE month_key BETWEEN 202501 AND 202503 GROUP BY airline_code
)
SELECT airline_code,total_flights,eligible_arrivals,delayed_arrivals,
 ROUND(100.0*on_time_arrivals/NULLIF(eligible_arrivals,0),2) AS on_time_pct,
 ROUND(100.0*delayed_arrivals/NULLIF(eligible_arrivals,0),2) AS delay_pct,
 ROUND(100.0*cancelled_records/NULLIF(total_flights,0),2) AS cancellation_pct
FROM airline_summary WHERE eligible_arrivals>0
ORDER BY on_time_arrivals/NULLIF(eligible_arrivals,0) DESC,total_flights DESC;
COMMIT;
