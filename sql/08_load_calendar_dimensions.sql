-- ReiNusa Airlines | 08_load_calendar_dimensions.sql
-- Fase 4.2a: muat kalender dari staging (Januari–Maret 2025).
-- Jalankan di database reinusa_bi setelah 05_create_dimensions.sql.
-- Aman dijalankan ulang: upsert berdasarkan month_key/date_key.
-- Tidak memodifikasi staging, fact, atau CSV sumber.

BEGIN;

-- Pemeriksaan awal. Jika data tanggal/periode tidak sesuai, transaksi dibatalkan.
DO $$
DECLARE
    bad_otp_period BIGINT;
    bad_t100_period BIGINT;
    bad_date_format BIGINT;
    bad_date_match BIGINT;
    otp_count BIGINT;
    t100_count BIGINT;
BEGIN
    SELECT COUNT(*) INTO otp_count FROM stg.otp_raw;
    SELECT COUNT(*) INTO t100_count FROM stg.t100_raw;

    IF otp_count <> 1645503 OR t100_count <> 108598 THEN
        RAISE EXCEPTION
          'Jumlah staging tidak cocok: OTP %, T100 % (target 1645503, 108598)',
          otp_count, t100_count;
    END IF;

    SELECT COUNT(*) INTO bad_otp_period
    FROM stg.otp_raw
    WHERE "Year" IS DISTINCT FROM '2025'
       OR "Month" NOT IN ('1','2','3')
       OR "Month" IS NULL;

    SELECT COUNT(*) INTO bad_t100_period
    FROM stg.t100_raw
    WHERE "YEAR" IS DISTINCT FROM '2025'
       OR "MONTH" NOT IN ('1','2','3')
       OR "MONTH" IS NULL;

    IF bad_otp_period > 0 OR bad_t100_period > 0 THEN
        RAISE EXCEPTION 'Periode di luar cakupan: OTP %, T100 %',
          bad_otp_period, bad_t100_period;
    END IF;

    SELECT COUNT(*) INTO bad_date_format
    FROM stg.otp_raw
    WHERE "FlightDate" IS NULL
       OR "FlightDate" !~ '^2025-(0[1-3])-(0[1-9]|[12][0-9]|3[01])$';

    IF bad_date_format > 0 THEN
        RAISE EXCEPTION 'Format FlightDate tidak memenuhi YYYY-MM-DD periode Q1: % baris',
          bad_date_format;
    END IF;

    -- Regex tidak menjamin kalender valid; cast tanggal di bawah akan
    -- menggagalkan seluruh transaksi jika ada tanggal seperti 2025-02-30.
    SELECT COUNT(*) INTO bad_date_match
    FROM stg.otp_raw
    WHERE EXTRACT(YEAR FROM "FlightDate"::DATE)::INTEGER <> "Year"::INTEGER
       OR EXTRACT(MONTH FROM "FlightDate"::DATE)::INTEGER <> "Month"::INTEGER
       OR EXTRACT(DAY FROM "FlightDate"::DATE)::INTEGER <> "DayofMonth"::INTEGER;

    IF bad_date_match > 0 THEN
        RAISE EXCEPTION 'FlightDate dan Year/Month/DayofMonth tidak konsisten: %',
          bad_date_match;
    END IF;

    RAISE NOTICE 'Preflight kalender PASS: OTP %, T100 %', otp_count, t100_count;
END $$;

-- Cakupan bulan ditentukan dari kedua dataset, bukan asumsi bahwa
-- masing-masing sumber sudah memiliki semua bulan.
WITH periods AS (
    SELECT "Year"::INTEGER AS yr, "Month"::INTEGER AS mo,
           TRUE AS from_otp, FALSE AS from_t100
    FROM stg.otp_raw
    GROUP BY 1,2
    UNION ALL
    SELECT "YEAR"::INTEGER, "MONTH"::INTEGER, FALSE, TRUE
    FROM stg.t100_raw
    GROUP BY 1,2
),
coverage AS (
    SELECT yr, mo, BOOL_OR(from_otp) AS has_otp,
           BOOL_OR(from_t100) AS has_t100
    FROM periods
    GROUP BY yr, mo
)
INSERT INTO dw.dim_month (
    month_key, year_num, month_num, quarter_num,
    month_start_date, has_ontime_data, has_t100_data
)
SELECT
    yr * 100 + mo,
    yr::SMALLINT,
    mo::SMALLINT,
    ((mo - 1) / 3 + 1)::SMALLINT,
    MAKE_DATE(yr, mo, 1),
    has_otp,
    has_t100
FROM coverage
ON CONFLICT (month_key) DO UPDATE SET
    has_ontime_data = EXCLUDED.has_ontime_data,
    has_t100_data = EXCLUDED.has_t100_data;

-- Menciptakan hari kalender penuh dari hari paling awal sampai hari
-- paling akhir yang TERAMATI di sumber OTP, bukan hanya tanggal aktif.
WITH bounds AS (
    SELECT MIN("FlightDate"::DATE) AS min_date,
           MAX("FlightDate"::DATE) AS max_date
    FROM stg.otp_raw
),
calendar AS (
    SELECT g.day::DATE AS full_date
    FROM bounds
    CROSS JOIN LATERAL GENERATE_SERIES(
        bounds.min_date, bounds.max_date, INTERVAL '1 day'
    ) AS g(day)
)
INSERT INTO dw.dim_date (
    date_key, full_date, month_key, year_num, quarter_num,
    month_num, day_of_month, day_of_week_iso, is_weekend,
    is_us_federal_holiday
)
SELECT
    TO_CHAR(c.full_date, 'YYYYMMDD')::INTEGER,
    c.full_date,
    TO_CHAR(c.full_date, 'YYYYMM')::INTEGER,
    EXTRACT(YEAR FROM c.full_date)::SMALLINT,
    EXTRACT(QUARTER FROM c.full_date)::SMALLINT,
    EXTRACT(MONTH FROM c.full_date)::SMALLINT,
    EXTRACT(DAY FROM c.full_date)::SMALLINT,
    EXTRACT(ISODOW FROM c.full_date)::SMALLINT,
    EXTRACT(ISODOW FROM c.full_date)::INTEGER IN (6,7),
    NULL
FROM calendar c
ON CONFLICT (date_key) DO NOTHING;

-- Pemeriksaan pasca-load (gagal = ROLLBACK).
DO $$
DECLARE
    month_count INTEGER;
    date_count INTEGER;
    missing_otp_date BIGINT;
    missing_t100_month BIGINT;
BEGIN
    SELECT COUNT(*) INTO month_count
    FROM dw.dim_month WHERE year_num=2025 AND month_num BETWEEN 1 AND 3;

    SELECT COUNT(*) INTO date_count
    FROM dw.dim_date
    WHERE full_date BETWEEN DATE '2025-01-01' AND DATE '2025-03-31';

    SELECT COUNT(*) INTO missing_otp_date
    FROM (
      SELECT DISTINCT "FlightDate"::DATE AS flight_date
      FROM stg.otp_raw
    ) s
    LEFT JOIN dw.dim_date d ON d.full_date=s.flight_date
    WHERE d.date_key IS NULL;

    SELECT COUNT(*) INTO missing_t100_month
    FROM (
      SELECT DISTINCT ("YEAR"::INTEGER * 100 + "MONTH"::INTEGER) AS month_key
      FROM stg.t100_raw
    ) s
    LEFT JOIN dw.dim_month m ON m.month_key=s.month_key
    WHERE m.month_key IS NULL;

    IF month_count <> 3 OR date_count <> 90
       OR missing_otp_date <> 0 OR missing_t100_month <> 0 THEN
        RAISE EXCEPTION
          'Validasi kalender gagal: months %, dates %, missing_otp_dates %, missing_t100_months %',
          month_count,date_count,missing_otp_date,missing_t100_month;
    END IF;

    RAISE NOTICE
      'Validasi kalender PASS: 3 bulan, 90 hari, semua tanggal/periode terpetakan';
END $$;

COMMIT;

-- Query hasil untuk diperiksa di pgAdmin.
SELECT month_key, month_start_date, quarter_num,
       has_ontime_data, has_t100_data
FROM dw.dim_month
WHERE year_num=2025
ORDER BY month_key;

SELECT
    m.month_key,
    COUNT(d.date_key) AS days_in_month,
    MIN(d.full_date) AS first_date,
    MAX(d.full_date) AS last_date
FROM dw.dim_month m
LEFT JOIN dw.dim_date d ON d.month_key=m.month_key
WHERE m.year_num=2025
GROUP BY m.month_key
ORDER BY m.month_key;
