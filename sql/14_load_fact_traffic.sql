-- ReiNusa Airlines | 14_load_fact_traffic.sql
-- Fase 4.5 | T-100 Jan-Mar 2025 -> dw.fact_traffic
-- Prasyarat: 05, 06, 08, 09, 10 telah berhasil.
-- Aturan: nilai sumber dipertahankan, 7 measure SUM, DISTANCE harus konstan.
-- Granularity: (month, airline, directed route, aircraft type, service class).
-- Anomali: AIR_TIME / DEPARTURES_PERFORMED > 1000 menit pada tingkat baris,
--          hanya sebagai FLAG investigasi, BUKAN aturan resmi BTS.
-- Rerun aman: jika nilai target sudah cocok akan dilewati, bila tidak cocok
-- akan gagal dan ROLLBACK. Tidak ada koreksi atau penghapusan data sumber.
-- Tabel lineage etl.traffic_source_link menyimpan keterkaitan many-to-one.
-- Jalankan script utuh di reinusa_bi dengan Auto-commit aktif.

BEGIN;
SET LOCAL statement_timeout = 0;

-- Audit lineage rinci. Setiap baris T-100 hanya boleh masuk ke satu fakta.
CREATE TABLE IF NOT EXISTS etl.traffic_source_link (
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL CHECK (source_row_number >= 2),
    traffic_key BIGINT NOT NULL REFERENCES dw.fact_traffic(traffic_key),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_traffic_source_link PRIMARY KEY (source_file, source_row_number)
);
CREATE INDEX IF NOT EXISTS ix_traffic_source_link_fact
    ON etl.traffic_source_link (traffic_key);

DO $$
DECLARE n BIGINT;
BEGIN
    SELECT COUNT(*) INTO n FROM stg.t100_raw;
    IF n <> 108598 THEN
        RAISE EXCEPTION 'Jumlah staging T-100 %, diharapkan 108598', n;
    END IF;

    SELECT COUNT(*) INTO n FROM (
        SELECT source_file, source_row_number
        FROM stg.t100_raw
        GROUP BY 1,2 HAVING COUNT(*) > 1
    ) d;
    IF n <> 0 THEN
        RAISE EXCEPTION 'Identitas sumber T-100 tidak unik: %', n;
    END IF;
END $$;

-- Konversi dibuat satu kali sehingga casting dan pemetaan bisa diverifikasi.
-- Kolom metrik masih NUMERIC di tabel temporer supaya nilai pecahan,
-- jika ada, tidak dibulatkan diam-diam menjadi BIGINT.
CREATE TEMP TABLE tmp_t100_mapped ON COMMIT DROP AS
SELECT
    s.source_file,
    s.source_row_number,
    (s."YEAR"::INTEGER * 100 + s."MONTH"::INTEGER) AS month_key,
    a.airline_key,
    r.route_key,
    ac.aircraft_key,
    sc.service_class_key,
    NULLIF(BTRIM(s."DEPARTURES_SCHEDULED"), '')::NUMERIC AS departures_scheduled,
    NULLIF(BTRIM(s."DEPARTURES_PERFORMED"), '')::NUMERIC AS departures_performed,
    NULLIF(BTRIM(s."SEATS"), '')::NUMERIC AS seats,
    NULLIF(BTRIM(s."PASSENGERS"), '')::NUMERIC AS passengers,
    NULLIF(BTRIM(s."FREIGHT"), '')::NUMERIC AS freight,
    NULLIF(BTRIM(s."DISTANCE"), '')::NUMERIC AS distance_miles,
    NULLIF(BTRIM(s."RAMP_TO_RAMP"), '')::NUMERIC AS ramp_to_ramp_minutes,
    NULLIF(BTRIM(s."AIR_TIME"), '')::NUMERIC AS air_time_minutes,
    CASE WHEN s."UNIQUE_CARRIER" = 'ABX'
           AND s."YEAR"::INTEGER = 2025
           AND s."MONTH"::INTEGER = 2
           AND NULLIF(BTRIM(s."DEPARTURES_PERFORMED"), '')::NUMERIC > 0
           AND NULLIF(BTRIM(s."AIR_TIME"), '')::NUMERIC
               / NULLIF(BTRIM(s."DEPARTURES_PERFORMED"), '')::NUMERIC > 1000
         THEN TRUE ELSE FALSE END AS is_abx_time_anomaly
FROM stg.t100_raw s
LEFT JOIN dw.dim_month m
  ON m.month_key = s."YEAR"::INTEGER * 100 + s."MONTH"::INTEGER
LEFT JOIN dw.dim_airline a
  ON a.airline_id = s."AIRLINE_ID"::INTEGER
LEFT JOIN dw.dim_airport o
  ON o.airport_id = s."ORIGIN_AIRPORT_ID"::INTEGER
LEFT JOIN dw.dim_airport d
  ON d.airport_id = s."DEST_AIRPORT_ID"::INTEGER
LEFT JOIN dw.dim_route r
  ON r.origin_airport_key = o.airport_key
 AND r.dest_airport_key = d.airport_key
LEFT JOIN dw.dim_aircraft ac
  ON ac.aircraft_type_code = s."AIRCRAFT_TYPE"::INTEGER
LEFT JOIN dw.dim_service_class sc
  ON sc.class_code = s."CLASS";

CREATE UNIQUE INDEX ix_tmp_t100_mapped_source
ON tmp_t100_mapped (source_file, source_row_number);
ANALYZE tmp_t100_mapped;

-- Semua baris terpetakan tepat sekali dan nilai numerik valid.
DO $$
DECLARE
    invalid_keys BIGINT;
    invalid_measures BIGINT;
    rows_mapped BIGINT;
    flagged_source BIGINT;
BEGIN
    SELECT COUNT(*) INTO rows_mapped FROM tmp_t100_mapped;

    SELECT COUNT(*) INTO invalid_keys
    FROM tmp_t100_mapped
    WHERE month_key IS NULL OR airline_key IS NULL OR route_key IS NULL
       OR aircraft_key IS NULL OR service_class_key IS NULL
       OR airline_key = -1 OR route_key = -1 OR aircraft_key = -1
       OR service_class_key = -1;

    SELECT COUNT(*) INTO invalid_measures
    FROM tmp_t100_mapped x
    CROSS JOIN LATERAL (
        VALUES (departures_scheduled), (departures_performed),
               (seats), (passengers), (freight),
               (distance_miles), (ramp_to_ramp_minutes),
               (air_time_minutes)
    ) v(n)
    WHERE v.n IS NULL OR v.n < 0 OR v.n <> TRUNC(v.n);

    SELECT COUNT(*) INTO flagged_source
    FROM tmp_t100_mapped WHERE is_abx_time_anomaly;

    IF rows_mapped <> 108598 OR invalid_keys <> 0 OR invalid_measures <> 0 THEN
        RAISE EXCEPTION
            'Mapping/measure invalid: mapped %, invalid keys %, invalid numeric %',
            rows_mapped, invalid_keys, invalid_measures;
    END IF;

    RAISE NOTICE
      'Preflight FACT_TRAFFIC PASS: % sumber, pemetaan lengkap, integer non-negatif; anomali ABX Februari % baris',
      rows_mapped, flagged_source;
END $$;

-- Pastikan jarak sama dalam seluruh kombinasi grain surrogate.
DO $$
DECLARE conflicts BIGINT;
BEGIN
    SELECT COUNT(*) INTO conflicts
    FROM (
        SELECT month_key, airline_key, route_key,
               aircraft_key, service_class_key
        FROM tmp_t100_mapped
        GROUP BY 1,2,3,4,5
        HAVING MIN(distance_miles) <> MAX(distance_miles)
    ) x;
    IF conflicts <> 0 THEN
        RAISE EXCEPTION 'DISTANCE tidak konsisten pada % kelompok', conflicts;
    END IF;
END $$;

-- Rekonsiliasi dengan grain asli: mapping surrogate tidak boleh
-- menggabungkan kombinasi yang semula berbeda.
DO $$
DECLARE n BIGINT;
BEGIN
    SELECT COUNT(*) INTO n
    FROM (
      SELECT DISTINCT
          "YEAR", "MONTH", "AIRLINE_ID", "ORIGIN_AIRPORT_ID",
          "DEST_AIRPORT_ID", "AIRCRAFT_TYPE", "CLASS"
      FROM stg.t100_raw
    ) x;
    IF n <> 108499 THEN
        RAISE EXCEPTION 'Kandidat grain sumber % bukan 108499', n;
    END IF;
END $$;

CREATE TEMP TABLE tmp_traffic_expected ON COMMIT DROP AS
SELECT
    month_key, airline_key, route_key, aircraft_key, service_class_key,
    SUM(departures_scheduled)::BIGINT AS departures_scheduled,
    SUM(departures_performed)::BIGINT AS departures_performed,
    SUM(seats)::BIGINT AS seats,
    SUM(passengers)::BIGINT AS passengers,
    SUM(freight)::BIGINT AS freight,
    MIN(distance_miles)::INTEGER AS distance_miles,
    SUM(ramp_to_ramp_minutes)::BIGINT AS ramp_to_ramp_minutes,
    SUM(air_time_minutes)::BIGINT AS air_time_minutes,
    COUNT(*)::INTEGER AS source_row_count,
    BOOL_OR(is_abx_time_anomaly) AS has_time_anomaly,
    CASE WHEN BOOL_OR(is_abx_time_anomaly) THEN
      'ABX Feb 2025: source AIR_TIME/DEPARTURES_PERFORMED > 1000 min; perlu review'
      ELSE NULL END AS anomaly_reason
FROM tmp_t100_mapped
GROUP BY month_key, airline_key, route_key, aircraft_key, service_class_key;

CREATE UNIQUE INDEX ix_tmp_traffic_expected_grain
  ON tmp_traffic_expected
  (month_key, airline_key, route_key, aircraft_key, service_class_key);
ANALYZE tmp_traffic_expected;

DO $$
DECLARE n BIGINT; represented BIGINT; anomalies BIGINT;
BEGIN
    SELECT COUNT(*), SUM(source_row_count),
           COUNT(*) FILTER (WHERE has_time_anomaly)
    INTO n, represented, anomalies
    FROM tmp_traffic_expected;
    IF n <> 108499 OR represented <> 108598 THEN
        RAISE EXCEPTION 'Agregasi gagal: fakta %, sumber terwakili %', n, represented;
    END IF;
    RAISE NOTICE
       'Agregasi siap: % kombinasi, % baris terwakili, % kombinasi ter-flag',
       n, represented, anomalies;
END $$;

-- INSERT baru saja; konflik tidak boleh menimpa nilai yang sudah ada.
INSERT INTO dw.fact_traffic (
    month_key, airline_key, route_key, aircraft_key, service_class_key,
    departures_scheduled, departures_performed, seats, passengers, freight,
    distance_miles, ramp_to_ramp_minutes, air_time_minutes, source_row_count,
    has_time_anomaly, anomaly_reason
)
SELECT
    month_key, airline_key, route_key, aircraft_key, service_class_key,
    departures_scheduled, departures_performed, seats, passengers, freight,
    distance_miles, ramp_to_ramp_minutes, air_time_minutes, source_row_count,
    has_time_anomaly, anomaly_reason
FROM tmp_traffic_expected
ON CONFLICT (month_key, airline_key, route_key, aircraft_key, service_class_key)
DO NOTHING;

-- Hubungkan setiap baris sumber dengan traffic_key untuk audit lineage.
INSERT INTO etl.traffic_source_link
    (source_file, source_row_number, traffic_key)
SELECT s.source_file, s.source_row_number, f.traffic_key
FROM tmp_t100_mapped s
JOIN dw.fact_traffic f
  ON f.month_key = s.month_key
 AND f.airline_key = s.airline_key
 AND f.route_key = s.route_key
 AND f.aircraft_key = s.aircraft_key
 AND f.service_class_key = s.service_class_key
ON CONFLICT (source_file, source_row_number) DO NOTHING;

-- Rekonsiliasi lengkap: setiap kombinasi + semua measure dan flags identik.
DO $$
DECLARE
    actual_count BIGINT;
    missing_or_different BIGINT;
    extra BIGINT;
    missing_links BIGINT;
    extra_links BIGINT;
    wrong_links BIGINT;
BEGIN
    SELECT COUNT(*) INTO actual_count FROM dw.fact_traffic;

    SELECT COUNT(*) INTO missing_or_different
    FROM tmp_traffic_expected e
    LEFT JOIN dw.fact_traffic f
      ON f.month_key=e.month_key AND f.airline_key=e.airline_key
     AND f.route_key=e.route_key AND f.aircraft_key=e.aircraft_key
     AND f.service_class_key=e.service_class_key
    WHERE f.traffic_key IS NULL
       OR f.departures_scheduled IS DISTINCT FROM e.departures_scheduled
       OR f.departures_performed IS DISTINCT FROM e.departures_performed
       OR f.seats IS DISTINCT FROM e.seats
       OR f.passengers IS DISTINCT FROM e.passengers
       OR f.freight IS DISTINCT FROM e.freight
       OR f.distance_miles IS DISTINCT FROM e.distance_miles
       OR f.ramp_to_ramp_minutes IS DISTINCT FROM e.ramp_to_ramp_minutes
       OR f.air_time_minutes IS DISTINCT FROM e.air_time_minutes
       OR f.source_row_count IS DISTINCT FROM e.source_row_count
       OR f.has_time_anomaly IS DISTINCT FROM e.has_time_anomaly
       OR f.anomaly_reason IS DISTINCT FROM e.anomaly_reason;

    SELECT COUNT(*) INTO extra
    FROM dw.fact_traffic f
    LEFT JOIN tmp_traffic_expected e
      ON f.month_key=e.month_key AND f.airline_key=e.airline_key
     AND f.route_key=e.route_key AND f.aircraft_key=e.aircraft_key
     AND f.service_class_key=e.service_class_key
    WHERE e.month_key IS NULL;

    SELECT COUNT(*) INTO missing_links
    FROM tmp_t100_mapped s
    LEFT JOIN etl.traffic_source_link l
      ON l.source_file=s.source_file
     AND l.source_row_number=s.source_row_number
    WHERE l.traffic_key IS NULL;

    SELECT COUNT(*) INTO extra_links
    FROM etl.traffic_source_link l
    LEFT JOIN tmp_t100_mapped s
      ON s.source_file=l.source_file
     AND s.source_row_number=l.source_row_number
    WHERE s.source_file IS NULL;

    SELECT COUNT(*) INTO wrong_links
    FROM tmp_t100_mapped s
    JOIN etl.traffic_source_link l
      ON l.source_file=s.source_file
     AND l.source_row_number=s.source_row_number
    JOIN dw.fact_traffic f ON f.traffic_key=l.traffic_key
    WHERE (f.month_key, f.airline_key, f.route_key, f.aircraft_key,
           f.service_class_key)
       IS DISTINCT FROM
          (s.month_key, s.airline_key, s.route_key, s.aircraft_key,
           s.service_class_key);

    IF actual_count <> 108499 OR missing_or_different <> 0 OR extra <> 0
       OR missing_links <> 0 OR extra_links <> 0 OR wrong_links <> 0 THEN
      RAISE EXCEPTION
        'FACT_TRAFFIC FAIL: rows %, missing/different %, extra %, links missing %, extra %, wrong %',
        actual_count, missing_or_different, extra,
        missing_links, extra_links, wrong_links;
    END IF;

    RAISE NOTICE
      'PASS FACT_TRAFFIC: 108499 grain unik, 108598 sumber terlacak, semua measure/flag cocok, missing 0, extra 0';
END $$;

COMMIT;

-- Ringkasan akhir (jalankan SELECT sendiri bila pgAdmin hanya menampilkan
-- hasil SELECT terakhir).
SELECT
   COUNT(*) AS total_fact_traffic,
   SUM(source_row_count) AS source_rows_represented,
   COUNT(*) FILTER (WHERE has_time_anomaly) AS flagged_fact_rows,
   (SELECT COUNT(*) FROM etl.traffic_source_link) AS lineage_links
FROM dw.fact_traffic;

SELECT
    month_key,
    COUNT(*) AS fact_rows,
    SUM(source_row_count) AS source_rows_represented,
    SUM(departures_scheduled) AS departures_scheduled,
    SUM(departures_performed) AS departures_performed,
    SUM(seats) AS seats,
    SUM(passengers) AS passengers,
    SUM(freight) AS freight,
    SUM(ramp_to_ramp_minutes) AS ramp_to_ramp_minutes,
    SUM(air_time_minutes) AS air_time_minutes,
    COUNT(*) FILTER (WHERE has_time_anomaly) AS flagged_rows
FROM dw.fact_traffic
GROUP BY month_key
ORDER BY month_key;
