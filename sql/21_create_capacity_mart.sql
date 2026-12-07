-- ReiNusa | V9 - Mart kapasitas menurut bulan, maskapai, kelas dan tipe pesawat.
-- Jalankan pada database reinusa_bi setelah 17_create_mart_views.sql.
-- AMAN: tidak mengubah dw.fact_traffic, dimensi, staging, atau hasil ETL.
-- Grain view: (month_key, airline_key, service_class_key, aircraft_key).
-- Sumber: T-100 saja. Jangan JOIN mart ini langsung ke penerbangan individu OTP.

BEGIN;
CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE VIEW mart.v_traffic_capacity_breakdown AS
SELECT
    t.month_key,
    t.airline_key,
    a.airline_code,
    a.airline_name,
    t.service_class_key,
    sc.class_code,
    sc.class_name,
    t.aircraft_key,
    ac.aircraft_type_code,
    ac.manufacturer,
    ac.aircraft_model,
    ac.mapping_status AS aircraft_mapping_status,
    COUNT(*)::bigint AS fact_rows,
    SUM(t.source_row_count)::bigint AS source_rows_represented,
    SUM(t.departures_scheduled)::numeric AS departures_scheduled,
    SUM(t.departures_performed)::numeric AS departures_performed,
    SUM(t.seats)::numeric AS seats,
    SUM(t.passengers)::numeric AS passengers,
    SUM(t.freight)::numeric AS freight,
    COUNT(*) FILTER (WHERE t.has_time_anomaly)::bigint AS flagged_fact_rows,
    COALESCE(SUM(t.source_row_count) FILTER (WHERE t.has_time_anomaly),0)::bigint AS flagged_source_rows,
    -- Proxy hanya untuk kelas penumpang F/L dengan seats > 0.
    COALESCE(SUM(t.passengers) FILTER (
        WHERE sc.class_code IN ('F','L') AND t.seats > 0),0)::numeric AS eligible_passengers,
    COALESCE(SUM(t.seats) FILTER (
        WHERE sc.class_code IN ('F','L') AND t.seats > 0),0)::numeric AS eligible_seats,
    COUNT(*) FILTER (
        WHERE sc.class_code IN ('F','L') AND t.seats > 0)::bigint AS eligible_passenger_fact_rows,
    COUNT(*) FILTER (
        WHERE sc.class_code IN ('F','L') AND t.seats > 0
          AND t.passengers > t.seats)::bigint AS rows_passengers_exceed_seats
FROM dw.fact_traffic AS t
JOIN dw.dim_airline AS a ON a.airline_key = t.airline_key
JOIN dw.dim_service_class AS sc ON sc.service_class_key = t.service_class_key
JOIN dw.dim_aircraft AS ac ON ac.aircraft_key = t.aircraft_key
GROUP BY
    t.month_key, t.airline_key, a.airline_code, a.airline_name,
    t.service_class_key, sc.class_code, sc.class_name,
    t.aircraft_key, ac.aircraft_type_code,
    ac.manufacturer, ac.aircraft_model, ac.mapping_status;

COMMENT ON VIEW mart.v_traffic_capacity_breakdown IS
'T-100 bulanan menurut maskapai, kelas layanan, dan kode tipe pesawat. Scheduled vs performed hanya relevan sebagai perbandingan operasional pada kelas F/G; performed T-100 dapat mencakup keberangkatan di luar jadwal. Proxy penumpang/kursi dibatasi F/L dan SEATS>0. Anomali waktu hanya ditandai, ukuran volume tetap dipertahankan.';

COMMIT;

SELECT COUNT(*) AS rows_in_capacity_mart,
       COUNT(DISTINCT (month_key, airline_key, service_class_key, aircraft_key)) AS unique_grain
FROM mart.v_traffic_capacity_breakdown;
