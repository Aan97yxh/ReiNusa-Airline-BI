-- ReiNusa Airlines | Fase 5.1 | Read-only KPI / Data Mart preflight
-- Database: reinusa_bi. Tidak membuat view, mengubah data, atau memberi
-- hasil asumsi. Eksekusi SELECT A-E secara terpisah jika pgAdmin hanya
-- menampilkan hasil query SELECT terakhir.

-- A. OTP: denominator, pembilang, status, dan dua definisi mean delay.
WITH counts AS (
 SELECT f.month_key,
        COUNT(*) AS flight_records,
        COUNT(*) FILTER (WHERE f.cancelled) AS cancelled_records,
        COUNT(*) FILTER (WHERE f.diverted) AS diverted_records,
        COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                                   AND f.arrival_delay_minutes IS NOT NULL)
            AS eligible_arrivals,
        COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                                   AND f.arrival_delay_minutes IS NOT NULL
                                   AND f.arrival_delay_minutes <= 14)
            AS on_time_arrivals,
        COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                                   AND f.arrival_delay_minutes IS NOT NULL
                                   AND f.arrival_delay_minutes >= 15)
            AS delayed_15_arrivals,
        SUM(f.arrival_delay_minutes) FILTER (WHERE NOT f.cancelled
                      AND NOT f.diverted AND f.arrival_delay_minutes IS NOT NULL)
            AS sum_arrival_delay_signed,
        SUM(f.arrival_delay_positive_minutes) FILTER (WHERE NOT f.cancelled
                      AND NOT f.diverted AND f.arrival_delay_minutes IS NOT NULL)
            AS sum_positive_delay,
        COUNT(f.arrival_delay_positive_minutes) FILTER (WHERE NOT f.cancelled
                      AND NOT f.diverted AND f.arrival_delay_minutes IS NOT NULL)
            AS positive_delay_denominator
 FROM dw.fact_flight f GROUP BY f.month_key
)
SELECT month_key, flight_records, cancelled_records, diverted_records,
       eligible_arrivals, on_time_arrivals, delayed_15_arrivals,
       eligible_arrivals - on_time_arrivals - delayed_15_arrivals AS unclassified_arrivals,
       ROUND(100.0 * on_time_arrivals / NULLIF(eligible_arrivals,0), 2) AS on_time_pct,
       ROUND(100.0 * cancelled_records / NULLIF(flight_records,0), 2) AS cancellation_pct,
       ROUND(100.0 * diverted_records / NULLIF(flight_records,0), 2) AS diversion_pct,
       ROUND(sum_arrival_delay_signed / NULLIF(eligible_arrivals,0), 2) AS avg_arrival_delay_signed_min,
       ROUND(sum_positive_delay / NULLIF(positive_delay_denominator,0), 2) AS avg_positive_delay_min
FROM counts ORDER BY month_key;

-- B. Komparasi flag source (ArrDel15) terhadap nilai delay terhitung.
-- Tidak mengubah status, dan hanya membandingkan eligible yang flag-nya ada.
SELECT f.month_key,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                AND f.arrival_delay_minutes IS NOT NULL
                AND f.arrival_delay_15_flag IS NULL) AS missing_arrdel15_flag,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                AND f.arrival_delay_minutes IS NOT NULL
                AND f.arrival_delay_15_flag IS NOT NULL
                AND f.arrival_delay_15_flag IS DISTINCT FROM
                    (f.arrival_delay_minutes >= 15)) AS flag_numeric_mismatch,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted
                AND f.arrival_delay_minutes IS NOT NULL
                AND f.arrival_delay_minutes > 14
                AND f.arrival_delay_minutes < 15) AS fractional_threshold_rows
FROM dw.fact_flight f GROUP BY f.month_key ORDER BY f.month_key;

-- C. T-100: volume tiap kelas dan potensi anomali kapasitas.
SELECT t.month_key, COALESCE(c.class_code,'UNKNOWN') AS class_code,
       COALESCE(c.class_name,'Unknown') AS class_name,
       COUNT(*) AS fact_rows,
       SUM(t.departures_performed) AS departures_performed,
       SUM(t.seats) AS seats, SUM(t.passengers) AS passengers,
       COUNT(*) FILTER (WHERE t.seats = 0) AS rows_zero_seats,
       COUNT(*) FILTER (WHERE t.passengers > t.seats) AS rows_passengers_exceed_seats,
       COUNT(*) FILTER (WHERE t.has_time_anomaly) AS flagged_time_rows
FROM dw.fact_traffic t
JOIN dw.dim_service_class c ON c.service_class_key=t.service_class_key
GROUP BY t.month_key,c.class_code,c.class_name
ORDER BY t.month_key,c.class_code;

-- D. Passenger load factor proxy: F/L + seats > 0 ONLY.
-- Jumlah passengers > seats tidak otomatis dianggap valid; cek tabel C.
SELECT t.month_key,
       COUNT(*) AS eligible_fact_rows,
       SUM(t.passengers) AS passenger_total,
       SUM(t.seats) AS seat_total,
       ROUND(100.0 * SUM(t.passengers) / NULLIF(SUM(t.seats),0),2)
           AS passenger_load_factor_proxy_pct,
       COUNT(*) FILTER (WHERE t.passengers > t.seats)
           AS rows_passengers_exceed_seats,
       COUNT(*) FILTER (WHERE t.has_time_anomaly)
           AS flagged_time_rows
FROM dw.fact_traffic t
JOIN dw.dim_service_class c ON c.service_class_key=t.service_class_key
WHERE c.class_code IN ('F','L') AND t.seats > 0
GROUP BY t.month_key ORDER BY t.month_key;

-- E. KPI cause coverage by month: count UNIQUE flights with positive causes.
SELECT f.month_key,
       COUNT(*) AS cause_rows,
       COUNT(DISTINCT d.flight_key) AS flights_with_positive_cause,
       SUM(d.delay_minutes) AS total_cause_minutes,
       COUNT(DISTINCT d.delay_type_key) AS cause_types
FROM dw.fact_delay d
JOIN dw.fact_flight f ON f.flight_key = d.flight_key
GROUP BY f.month_key ORDER BY f.month_key;
