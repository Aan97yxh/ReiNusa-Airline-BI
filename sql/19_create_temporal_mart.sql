-- ReiNusa BI | v6 temporal Data Mart; PostgreSQL reinusa_bi
-- Execute ONCE before opening Flight Calendar. Read-only against facts.
-- Re-runnable: CREATE OR REPLACE VIEW. Does NOT alter staging/facts.
BEGIN;
CREATE SCHEMA IF NOT EXISTS mart;

-- One row per calendar date and airline, zero-hour flights included.
CREATE OR REPLACE VIEW mart.v_otp_calendar_airline AS
SELECT d.full_date, f.flight_date_key, f.month_key, f.airline_key,
       d.day_of_week_iso,
       COUNT(*)::BIGINT AS flight_records,
       COUNT(*) FILTER (WHERE f.cancelled)::BIGINT AS cancelled_records,
       COUNT(*) FILTER (WHERE f.diverted)::BIGINT AS diverted_records,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted AND f.arrival_delay_minutes IS NOT NULL)::BIGINT AS eligible_arrivals,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted AND f.arrival_delay_minutes <= 14)::BIGINT AS on_time_arrivals,
       COALESCE(SUM(f.departure_delay_minutes) FILTER (WHERE NOT f.cancelled AND f.departure_delay_minutes IS NOT NULL),0)::NUMERIC AS sum_dep_delay_signed,
       COUNT(f.departure_delay_minutes) FILTER (WHERE NOT f.cancelled)::BIGINT AS count_dep_delay
FROM dw.fact_flight f
JOIN dw.dim_date d ON d.date_key=f.flight_date_key
GROUP BY d.full_date, f.flight_date_key, f.month_key, f.airline_key,d.day_of_week_iso;

-- One row per calendar date x airline x scheduled-departure hour.
-- Unknown scheduled time retained as hour -1 (excluded from hourly plot;
-- daily volume still includes it). 'dep_time_of_day_key' mapped from scheduled CRD time.
CREATE OR REPLACE VIEW mart.v_otp_hourly_airline AS
SELECT f.flight_date_key, f.month_key, f.airline_key,
       COALESCE(f.dep_time_of_day_key, -1)::INTEGER AS scheduled_hour,
       COUNT(*)::BIGINT AS flight_records,
       COUNT(*) FILTER (WHERE f.cancelled)::BIGINT AS cancelled_records,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted AND f.arrival_delay_minutes IS NOT NULL)::BIGINT AS eligible_arrivals,
       COUNT(*) FILTER (WHERE NOT f.cancelled AND NOT f.diverted AND f.arrival_delay_minutes <= 14)::BIGINT AS on_time_arrivals,
       COALESCE(SUM(f.departure_delay_minutes) FILTER (WHERE NOT f.cancelled AND f.departure_delay_minutes IS NOT NULL),0)::NUMERIC AS sum_dep_delay_signed,
       COUNT(f.departure_delay_minutes) FILTER (WHERE NOT f.cancelled)::BIGINT AS count_dep_delay
FROM dw.fact_flight f
GROUP BY f.flight_date_key,f.month_key,f.airline_key,COALESCE(f.dep_time_of_day_key, -1);
COMMIT;

-- CHECK A: dates/airline aggregate reconcilation; 0 differences required.
SELECT (SELECT COUNT(*) FROM dw.fact_flight) -
       (SELECT COALESCE(SUM(flight_records),0) FROM mart.v_otp_calendar_airline) AS calendar_rows_diff,
       (SELECT COUNT(*) FROM dw.fact_flight) -
       (SELECT COALESCE(SUM(flight_records),0) FROM mart.v_otp_hourly_airline) AS hourly_rows_diff;
-- CHECK B: 90 distinct dates expected for Q1 2025.
SELECT COUNT(DISTINCT full_date) AS dates_total, MIN(full_date) AS first_date, MAX(full_date) AS last_date
FROM mart.v_otp_calendar_airline;
