-- ReiNusa Aviation Intelligence
-- 23_quality_gate.sql
-- Automatic Data Quality Gate
-- Dataset: Januari-Maret 2025
-- READ ONLY: tidak mengubah data permanen.

BEGIN TRANSACTION READ ONLY;

-- =====================================================
-- QG-01: Kelengkapan Dataset dan Periode
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM stg.otp_raw) <> 1645503 THEN
        RAISE EXCEPTION 'QG-01 FAILED: Jumlah staging OTP tidak sesuai';
    END IF;

    IF (SELECT COUNT(*) FROM stg.t100_raw) <> 108598 THEN
        RAISE EXCEPTION 'QG-01 FAILED: Jumlah staging T100 tidak sesuai';
    END IF;

    IF (SELECT COUNT(*) FROM etl.ingestion_file_log) <> 6 THEN
        RAISE EXCEPTION 'QG-01 FAILED: Jumlah ingestion file tidak sesuai';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_flight
        WHERE month_key IS NULL
           OR month_key NOT IN (202501, 202502, 202503)
    ) OR (
        SELECT COUNT(DISTINCT month_key)
        FROM dw.fact_flight
    ) <> 3 THEN
        RAISE EXCEPTION 'QG-01 FAILED: Periode OTP tidak sesuai';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_traffic
        WHERE month_key IS NULL
           OR month_key NOT IN (202501, 202502, 202503)
    ) OR (
        SELECT COUNT(DISTINCT month_key)
        FROM dw.fact_traffic
    ) <> 3 THEN
        RAISE EXCEPTION 'QG-01 FAILED: Periode T100 tidak sesuai';
    END IF;

    RAISE NOTICE 'QG-01 PASSED: Kelengkapan dataset dan periode';
END $$;


-- =====================================================
-- QG-02: Rekonsiliasi OTP Source -> DWH
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM dw.fact_flight) <>
       (SELECT COUNT(*) FROM stg.otp_raw) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Jumlah fact flight tidak sesuai';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM stg.otp_raw s
        LEFT JOIN dw.fact_flight f
          ON f.source_file = s.source_file
         AND f.source_row_number = s.source_row_number
        WHERE f.flight_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Sumber OTP tidak memiliki fakta';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_flight f
        LEFT JOIN stg.otp_raw s
          ON s.source_file = f.source_file
         AND s.source_row_number = f.source_row_number
        WHERE s.staging_id IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Fact flight tanpa sumber';
    END IF;

    IF (SELECT COUNT(*) FROM stg.otp_raw
        WHERE "Cancelled"::NUMERIC = 1) <>
       (SELECT COUNT(*) FROM dw.fact_flight
        WHERE cancelled) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Rekonsiliasi cancellation';
    END IF;

    IF (SELECT COUNT(*) FROM stg.otp_raw
        WHERE "Diverted"::NUMERIC = 1) <>
       (SELECT COUNT(*) FROM dw.fact_flight
        WHERE diverted) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Rekonsiliasi diversion';
    END IF;

    IF (SELECT COUNT(*) FROM stg.otp_raw
        WHERE "DepDelay" IS NULL) <>
       (SELECT COUNT(*) FROM dw.fact_flight
        WHERE departure_delay_minutes IS NULL) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Rekonsiliasi NULL departure delay';
    END IF;

    IF (SELECT COUNT(*) FROM stg.otp_raw
        WHERE "ArrDelay" IS NULL) <>
       (SELECT COUNT(*) FROM dw.fact_flight
        WHERE arrival_delay_minutes IS NULL) THEN
        RAISE EXCEPTION 'QG-02 FAILED: Rekonsiliasi NULL arrival delay';
    END IF;

    RAISE NOTICE 'QG-02 PASSED: Rekonsiliasi OTP Source ke DWH';
END $$;


-- =====================================================
-- QG-03: Rekonsiliasi T100 Source -> DWH
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM dw.fact_traffic) <> 108499 THEN
        RAISE EXCEPTION 'QG-03 FAILED: Jumlah fact traffic tidak sesuai';
    END IF;

    IF EXISTS (
        WITH source_by_month AS (
            SELECT
                ("YEAR"::INTEGER * 100 + "MONTH"::INTEGER) AS month_key,
                COUNT(*) AS source_rows,
                SUM("DEPARTURES_SCHEDULED"::NUMERIC) AS scheduled,
                SUM("DEPARTURES_PERFORMED"::NUMERIC) AS performed,
                SUM("SEATS"::NUMERIC) AS seats,
                SUM("PASSENGERS"::NUMERIC) AS passengers,
                SUM("FREIGHT"::NUMERIC) AS freight,
                SUM("RAMP_TO_RAMP"::NUMERIC) AS ramp,
                SUM("AIR_TIME"::NUMERIC) AS airtime
            FROM stg.t100_raw
            GROUP BY 1
        ),
        fact_by_month AS (
            SELECT
                month_key,
                SUM(source_row_count) AS represented_rows,
                SUM(departures_scheduled) AS scheduled,
                SUM(departures_performed) AS performed,
                SUM(seats) AS seats,
                SUM(passengers) AS passengers,
                SUM(freight) AS freight,
                SUM(ramp_to_ramp_minutes) AS ramp,
                SUM(air_time_minutes) AS airtime
            FROM dw.fact_traffic
            GROUP BY month_key
        )
        SELECT 1
        FROM source_by_month s
        FULL OUTER JOIN fact_by_month f USING (month_key)
        WHERE s.month_key IS NULL
           OR f.month_key IS NULL
           OR s.source_rows IS DISTINCT FROM f.represented_rows
           OR s.scheduled IS DISTINCT FROM f.scheduled
           OR s.performed IS DISTINCT FROM f.performed
           OR s.seats IS DISTINCT FROM f.seats
           OR s.passengers IS DISTINCT FROM f.passengers
           OR s.freight IS DISTINCT FROM f.freight
           OR s.ramp IS DISTINCT FROM f.ramp
           OR s.airtime IS DISTINCT FROM f.airtime
    ) THEN
        RAISE EXCEPTION 'QG-03 FAILED: Rekonsiliasi bulanan T100';
    END IF;

    RAISE NOTICE 'QG-03 PASSED: Rekonsiliasi T100 Source ke DWH';
END $$;


-- =====================================================
-- QG-04: Integritas Fakta dan Dimensi
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM dw.fact_delay) <> 501698 THEN
        RAISE EXCEPTION 'QG-04 FAILED: Jumlah fact delay tidak sesuai';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_delay
        GROUP BY flight_key, delay_type_key
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Duplikasi grain fact delay';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_delay
        WHERE delay_minutes IS NULL OR delay_minutes <= 0
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Nilai delay tidak valid';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_flight
        GROUP BY source_file, source_row_number
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Duplikasi grain fact flight';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_traffic
        GROUP BY month_key, airline_key, route_key,
                 aircraft_key, service_class_key
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Duplikasi grain fact traffic';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_flight
        WHERE airline_key = -1
           OR origin_airport_key = -1
           OR dest_airport_key = -1
           OR route_key = -1
           OR airline_key IS NULL
           OR origin_airport_key IS NULL
           OR dest_airport_key IS NULL
           OR route_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Unknown identity pada fact flight';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_traffic
        WHERE airline_key = -1
           OR route_key = -1
           OR aircraft_key = -1
           OR service_class_key = -1
           OR airline_key IS NULL
           OR route_key IS NULL
           OR aircraft_key IS NULL
           OR service_class_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-04 FAILED: Unknown identity pada fact traffic';
    END IF;

    RAISE NOTICE 'QG-04 PASSED: Integritas fakta dan dimensi';
END $$;


-- =====================================================
-- QG-05: Lineage dan Audit Trail
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM etl.traffic_source_link) <>
       (SELECT COUNT(*) FROM stg.t100_raw) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Jumlah lineage T100 tidak sesuai';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM etl.traffic_source_link
        GROUP BY source_file, source_row_number
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Duplikasi lineage T100';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM stg.t100_raw s
        LEFT JOIN etl.traffic_source_link l
          ON l.source_file = s.source_file
         AND l.source_row_number = s.source_row_number
        WHERE l.traffic_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Sumber T100 tanpa lineage';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM etl.traffic_source_link l
        LEFT JOIN stg.t100_raw s
          ON s.source_file = l.source_file
         AND s.source_row_number = l.source_row_number
        WHERE s.staging_id IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Lineage tanpa sumber';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM etl.traffic_source_link l
        LEFT JOIN dw.fact_traffic f
          ON f.traffic_key = l.traffic_key
        WHERE f.traffic_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Lineage tanpa fact traffic';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM dw.fact_traffic f
        LEFT JOIN (
            SELECT traffic_key, COUNT(*) AS n
            FROM etl.traffic_source_link
            GROUP BY traffic_key
        ) l ON l.traffic_key = f.traffic_key
        WHERE l.traffic_key IS NULL
           OR l.n IS DISTINCT FROM f.source_row_count
    ) THEN
        RAISE EXCEPTION 'QG-05 FAILED: Jumlah lineage per fakta tidak sesuai';
    END IF;

    RAISE NOTICE 'QG-05 PASSED: Lineage dan audit trail';
END $$;


-- =====================================================
-- QG-06: Ketersediaan Data Mart
-- =====================================================

DO $$
BEGIN
    IF (
        SELECT COUNT(*)
        FROM information_schema.views
        WHERE table_schema = 'mart'
          AND table_name IN (
              'v_otp_monthly',
              'v_otp_daily',
              'v_delay_cause_monthly',
              'v_traffic_monthly',
              'v_traffic_passenger_monthly',
              'v_airline_route_monthly_otp',
              'v_airline_route_monthly_traffic',
              'v_otp_calendar_airline',
              'v_otp_hourly_airline',
              'v_traffic_capacity_breakdown'
          )
    ) <> 10 THEN
        RAISE EXCEPTION 'QG-06 FAILED: Data Mart tidak lengkap';
    END IF;

    IF (SELECT COUNT(*) FROM mart.v_otp_monthly) <> 3
       OR (SELECT COUNT(*) FROM mart.v_traffic_monthly) <> 3
       OR (SELECT COUNT(*) FROM mart.v_traffic_passenger_monthly) <> 3
       OR (SELECT COUNT(*) FROM mart.v_otp_daily) <> 90 THEN
        RAISE EXCEPTION 'QG-06 FAILED: Jumlah baris temporal tidak sesuai';
    END IF;

    RAISE NOTICE 'QG-06 PASSED: Ketersediaan Data Mart';
END $$;


-- =====================================================
-- QG-07: Rekonsiliasi KPI Data Mart
-- =====================================================

DO $$
BEGIN
    -- A. OTP bulanan terhadap fact flight
    IF EXISTS (
        WITH f AS (
            SELECT month_key, COUNT(*) AS fact_rows
            FROM dw.fact_flight
            GROUP BY month_key
        )
        SELECT 1
        FROM mart.v_otp_monthly m
        FULL OUTER JOIN f USING (month_key)
        WHERE m.month_key IS NULL
           OR f.month_key IS NULL
           OR m.flight_records IS DISTINCT FROM f.fact_rows
           OR m.eligible_arrivals IS DISTINCT FROM
              (m.on_time_arrivals + m.delayed_15_arrivals)
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi OTP bulanan';
    END IF;

    -- B. OTP harian terhadap OTP bulanan
    IF EXISTS (
        WITH d AS (
            SELECT month_key,
                SUM(flight_records) AS flight_records,
                SUM(eligible_arrivals) AS eligible_arrivals,
                SUM(on_time_arrivals) AS on_time_arrivals,
                SUM(cancelled_records) AS cancelled_records,
                SUM(diverted_records) AS diverted_records
            FROM mart.v_otp_daily
            GROUP BY month_key
        )
        SELECT 1
        FROM mart.v_otp_monthly m
        FULL OUTER JOIN d USING (month_key)
        WHERE m.month_key IS NULL
           OR d.month_key IS NULL
           OR m.flight_records IS DISTINCT FROM d.flight_records
           OR m.eligible_arrivals IS DISTINCT FROM d.eligible_arrivals
           OR m.on_time_arrivals IS DISTINCT FROM d.on_time_arrivals
           OR m.cancelled_records IS DISTINCT FROM d.cancelled_records
           OR m.diverted_records IS DISTINCT FROM d.diverted_records
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi OTP harian';
    END IF;

    -- C. Penyebab keterlambatan terhadap fact delay
    IF EXISTS (
        WITH m AS (
            SELECT month_key,
                SUM(cause_rows) AS cause_rows,
                SUM(total_cause_minutes) AS cause_minutes
            FROM mart.v_delay_cause_monthly
            GROUP BY month_key
        ),
        f AS (
            SELECT fl.month_key,
                COUNT(*) AS cause_rows,
                SUM(d.delay_minutes) AS cause_minutes
            FROM dw.fact_delay d
            JOIN dw.fact_flight fl
              ON fl.flight_key = d.flight_key
            GROUP BY fl.month_key
        )
        SELECT 1
        FROM m
        FULL OUTER JOIN f USING (month_key)
        WHERE m.month_key IS NULL
           OR f.month_key IS NULL
           OR m.cause_rows IS DISTINCT FROM f.cause_rows
           OR m.cause_minutes IS DISTINCT FROM f.cause_minutes
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi penyebab delay';
    END IF;

    -- D. Traffic bulanan terhadap fact traffic
    IF EXISTS (
        WITH f AS (
            SELECT month_key,
                COUNT(*) AS fact_rows,
                SUM(source_row_count) AS source_rows,
                SUM(departures_scheduled) AS scheduled,
                SUM(departures_performed) AS performed,
                SUM(seats) AS seats,
                SUM(passengers) AS passengers,
                SUM(freight) AS freight,
                SUM(ramp_to_ramp_minutes) AS ramp,
                SUM(air_time_minutes) AS airtime,
                COUNT(*) FILTER (
                    WHERE has_time_anomaly
                ) AS flagged
            FROM dw.fact_traffic
            GROUP BY month_key
        )
        SELECT 1
        FROM mart.v_traffic_monthly m
        FULL OUTER JOIN f USING (month_key)
        WHERE m.month_key IS NULL
           OR f.month_key IS NULL
           OR m.fact_rows IS DISTINCT FROM f.fact_rows
           OR m.source_rows_represented IS DISTINCT FROM f.source_rows
           OR m.departures_scheduled IS DISTINCT FROM f.scheduled
           OR m.departures_performed IS DISTINCT FROM f.performed
           OR m.seats IS DISTINCT FROM f.seats
           OR m.passengers IS DISTINCT FROM f.passengers
           OR m.freight IS DISTINCT FROM f.freight
           OR m.ramp_minutes_raw IS DISTINCT FROM f.ramp
           OR m.air_minutes_raw IS DISTINCT FROM f.airtime
           OR m.flagged_fact_rows IS DISTINCT FROM f.flagged
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi traffic bulanan';
    END IF;

    -- E. Rekonsiliasi agregasi rute OTP
    IF (
        SELECT SUM(flight_records)
        FROM mart.v_airline_route_monthly_otp
    ) IS DISTINCT FROM (
        SELECT COUNT(*)
        FROM dw.fact_flight
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi rute OTP';
    END IF;

    -- F. Rekonsiliasi agregasi rute T100
    IF (
        SELECT SUM(source_rows_represented)
        FROM mart.v_airline_route_monthly_traffic
    ) IS DISTINCT FROM (
        SELECT SUM(source_row_count)
        FROM dw.fact_traffic
    ) THEN
        RAISE EXCEPTION 'QG-07 FAILED: Rekonsiliasi rute T100';
    END IF;

    RAISE NOTICE 'QG-07 PASSED: Rekonsiliasi KPI Data Mart';
END $$;


-- =====================================================
-- QG-08: Integritas Airline Comparison
-- =====================================================

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM mart.v_airline_route_monthly_otp
        GROUP BY month_key, airline_key, route_key
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-08 FAILED: Duplikasi grain airline route';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM mart.v_airline_route_monthly_otp
        WHERE flight_records < 0
           OR eligible_arrivals < 0
           OR on_time_arrivals < 0
           OR cancelled_records < 0
    ) THEN
        RAISE EXCEPTION 'QG-08 FAILED: Negative measure airline route';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM mart.v_airline_route_monthly_otp
        WHERE on_time_arrivals > eligible_arrivals
           OR eligible_arrivals > flight_records
           OR cancelled_records > flight_records
    ) THEN
        RAISE EXCEPTION 'QG-08 FAILED: Invalid numerator airline route';
    END IF;

    RAISE NOTICE 'QG-08 PASSED: Integritas Airline Comparison';
END $$;


-- =====================================================
-- QG-09: Integritas Capacity Mart
-- =====================================================

DO $$
BEGIN
    -- A. Rekonsiliasi Capacity Mart terhadap Traffic Mart
    IF EXISTS (
        WITH b AS (
            SELECT month_key,
                SUM(fact_rows) AS fact_rows,
                SUM(source_rows_represented) AS source_rows,
                SUM(departures_scheduled) AS scheduled,
                SUM(departures_performed) AS performed,
                SUM(seats) AS seats,
                SUM(passengers) AS passengers,
                SUM(freight) AS freight,
                SUM(flagged_fact_rows) AS flagged
            FROM mart.v_traffic_capacity_breakdown
            GROUP BY month_key
        )
        SELECT 1
        FROM b
        FULL OUTER JOIN mart.v_traffic_monthly m
            USING (month_key)
        WHERE b.month_key IS NULL
           OR m.month_key IS NULL
           OR b.fact_rows IS DISTINCT FROM m.fact_rows
           OR b.source_rows IS DISTINCT FROM m.source_rows_represented
           OR b.scheduled IS DISTINCT FROM m.departures_scheduled
           OR b.performed IS DISTINCT FROM m.departures_performed
           OR b.seats IS DISTINCT FROM m.seats
           OR b.passengers IS DISTINCT FROM m.passengers
           OR b.freight IS DISTINCT FROM m.freight
           OR b.flagged IS DISTINCT FROM m.flagged_fact_rows
    ) THEN
        RAISE EXCEPTION 'QG-09 FAILED: Rekonsiliasi Capacity Mart';
    END IF;

    -- B. Rekonsiliasi Passenger Load Factor proxy
    IF EXISTS (
        WITH b AS (
            SELECT month_key,
                SUM(eligible_passenger_fact_rows) AS eligible_rows,
                SUM(eligible_passengers) AS passenger_total,
                SUM(eligible_seats) AS seat_total,
                SUM(rows_passengers_exceed_seats) AS excess_rows
            FROM mart.v_traffic_capacity_breakdown
            GROUP BY month_key
        )
        SELECT 1
        FROM b
        FULL OUTER JOIN mart.v_traffic_passenger_monthly p
            USING (month_key)
        WHERE b.month_key IS NULL
           OR p.month_key IS NULL
           OR b.eligible_rows IS DISTINCT FROM p.eligible_fact_rows
           OR b.passenger_total IS DISTINCT FROM p.passenger_total
           OR b.seat_total IS DISTINCT FROM p.seat_total
           OR b.excess_rows IS DISTINCT FROM p.rows_passengers_exceed_seats
    ) THEN
        RAISE EXCEPTION 'QG-09 FAILED: Rekonsiliasi PLF proxy';
    END IF;

    -- C. Validasi grain
    IF EXISTS (
        SELECT 1
        FROM mart.v_traffic_capacity_breakdown
        GROUP BY month_key, airline_key,
                 service_class_key, aircraft_key
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION 'QG-09 FAILED: Duplikasi grain Capacity Mart';
    END IF;

    -- D. Validasi measure negatif
    IF EXISTS (
        SELECT 1
        FROM mart.v_traffic_capacity_breakdown
        WHERE fact_rows < 0
           OR source_rows_represented < 0
           OR departures_scheduled < 0
           OR departures_performed < 0
           OR seats < 0
           OR passengers < 0
           OR freight < 0
           OR flagged_fact_rows < 0
    ) THEN
        RAISE EXCEPTION 'QG-09 FAILED: Negative measure Capacity Mart';
    END IF;

    -- E. Validasi kelengkapan identitas
    IF EXISTS (
        SELECT 1
        FROM mart.v_traffic_capacity_breakdown
        WHERE class_code IS NULL
           OR aircraft_type_code IS NULL
           OR airline_code IS NULL
           OR month_key IS NULL
           OR airline_key IS NULL
           OR service_class_key IS NULL
           OR aircraft_key IS NULL
    ) THEN
        RAISE EXCEPTION 'QG-09 FAILED: Missing identity Capacity Mart';
    END IF;

    RAISE NOTICE 'QG-09 PASSED: Integritas Capacity Mart';
END $$;


-- =====================================================
-- Akhir Quality Gate
-- =====================================================

COMMIT;

SELECT 'ALL QUALITY GATES PASSED' AS quality_gate_status;