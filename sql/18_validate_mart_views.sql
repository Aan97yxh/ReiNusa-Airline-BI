-- ReiNusa Airlines | Fase 5.2 — Validasi MART vs DW
-- Read-only. Semua hasil selisih seharusnya nol.

-- A. Rekonsiliasi jumlah record OTP dan komposisi eligible.
SELECT m.month_key,m.flight_records,
       s.fact_rows,m.flight_records-s.fact_rows AS flight_diff,
       m.eligible_arrivals-m.on_time_arrivals-m.delayed_15_arrivals AS unclassified_arrivals,
       m.on_time_pct,m.cancellation_pct,m.diversion_pct,
       m.avg_arrival_delay_signed_min
FROM mart.v_otp_monthly m
JOIN (SELECT month_key,COUNT(*) AS fact_rows
      FROM dw.fact_flight GROUP BY month_key) s USING(month_key)
ORDER BY m.month_key;

-- B. Agregasi harian harus sama dengan bulanan untuk semua hitungan dasar.
SELECT m.month_key,
       m.flight_records-SUM(d.flight_records) AS flight_diff,
       m.eligible_arrivals-SUM(d.eligible_arrivals) AS eligible_diff,
       m.on_time_arrivals-SUM(d.on_time_arrivals) AS ontime_diff,
       m.cancelled_records-SUM(d.cancelled_records) AS cancelled_diff,
       m.diverted_records-SUM(d.diverted_records) AS diverted_diff
FROM mart.v_otp_monthly m JOIN mart.v_otp_daily d USING(month_key)
GROUP BY m.month_key,m.flight_records,m.eligible_arrivals,m.on_time_arrivals,
         m.cancelled_records,m.diverted_records ORDER BY m.month_key;

-- C. Penyebab delay: jumlah + menit per bulan; bukan SUM penerbangan unik.
SELECT x.month_key,x.cause_rows,s.fact_cause_rows,
       x.cause_rows-s.fact_cause_rows AS rows_diff,
       x.total_cause_minutes-s.fact_cause_minutes AS minutes_diff
FROM (
 SELECT month_key,SUM(cause_rows) AS cause_rows,
        SUM(total_cause_minutes) AS total_cause_minutes
 FROM mart.v_delay_cause_monthly GROUP BY month_key
) x
JOIN (
 SELECT f.month_key,COUNT(*) AS fact_cause_rows,
        SUM(d.delay_minutes) AS fact_cause_minutes
 FROM dw.fact_delay d JOIN dw.fact_flight f ON f.flight_key=d.flight_key
 GROUP BY f.month_key
) s USING(month_key)
ORDER BY x.month_key;

-- D. T-100 mart, sumber, anomali dan tujuh measure; selisih nol.
SELECT m.month_key,
 m.fact_rows-f.fact_rows AS fact_rows_diff,
 m.source_rows_represented-f.source_rows_represented AS source_rows_diff,
 m.departures_scheduled-f.scheduled AS scheduled_diff,
 m.departures_performed-f.performed AS performed_diff,
 m.seats-f.seats AS seats_diff,
 m.passengers-f.passengers AS passengers_diff,
 m.freight-f.freight AS freight_diff,
 m.ramp_minutes_raw-f.ramp AS ramp_diff,
 m.air_minutes_raw-f.airtime AS airtime_diff,
 m.flagged_fact_rows-f.flagged AS flagged_diff
FROM mart.v_traffic_monthly m
JOIN (
 SELECT month_key,COUNT(*) AS fact_rows,SUM(source_row_count) AS source_rows_represented,
 SUM(departures_scheduled) AS scheduled,SUM(departures_performed) AS performed,
 SUM(seats) AS seats,SUM(passengers) AS passengers,SUM(freight) AS freight,
 SUM(ramp_to_ramp_minutes) AS ramp,SUM(air_time_minutes) AS airtime,
 COUNT(*) FILTER (WHERE has_time_anomaly) AS flagged
 FROM dw.fact_traffic GROUP BY month_key
) f USING(month_key)
ORDER BY m.month_key;

-- E. PLF proxy serta anomaly seat > passenger sesuai hasil preflight.
SELECT month_key,eligible_fact_rows,passenger_total,seat_total,
       passenger_load_factor_proxy_pct,rows_passengers_exceed_seats
FROM mart.v_traffic_passenger_monthly ORDER BY month_key;

-- F. Jumlah per rute di mart sama dengan fakta, tanpa menggandakan baris.
SELECT 'OTP' AS dataset,
 (SELECT SUM(flight_records) FROM mart.v_airline_route_monthly_otp) AS mart_rows,
 (SELECT COUNT(*) FROM dw.fact_flight) AS fact_rows,
 (SELECT SUM(flight_records) FROM mart.v_airline_route_monthly_otp)
 -(SELECT COUNT(*) FROM dw.fact_flight) AS diff
UNION ALL
SELECT 'T100',
 (SELECT SUM(source_rows_represented) FROM mart.v_airline_route_monthly_traffic),
 (SELECT SUM(source_row_count) FROM dw.fact_traffic),
 (SELECT SUM(source_rows_represented) FROM mart.v_airline_route_monthly_traffic)
 -(SELECT SUM(source_row_count) FROM dw.fact_traffic);

-- G. Total jumlah view terbuat (target 7).
SELECT COUNT(*) AS total_mart_views FROM information_schema.views
WHERE table_schema='mart' AND table_name IN (
'v_otp_monthly','v_otp_daily','v_delay_cause_monthly','v_traffic_monthly',
'v_traffic_passenger_monthly','v_airline_route_monthly_otp','v_airline_route_monthly_traffic');
