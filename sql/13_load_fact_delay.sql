-- ================================================================
-- ReiNusa Airlines | Fase 4.4 | 13_load_fact_delay.sql
-- Sumber: stg.otp_raw (lima atribut penyebab keterlambatan)
-- Target: dw.fact_delay, grain = (flight_key, delay_type_key)
-- Prasyarat: 05_create_dimensions.sql, 06_create_facts.sql,
--            12_load_fact_flight.sql telah berhasil dan committed.
-- ================================================================
-- Aturan bisnis:
-- * Hanya nilai penyebab > 0 yang menjadi baris fact_delay.
-- * Nilai NULL/kosong dan 0 TIDAK dibuat menjadi baris penyebab.
-- * Tidak menyamakan total penyebab dengan ArrDelay; semantiknya berbeda.
-- * Nilai sumber di staging tidak diubah.
-- * Pemetaan melalui source_file + source_row_number -> flight_key.
-- * Rerun aman: existing yang identik dilewati; existing yang berbeda
--   menyebabkan validasi gagal (tidak ditimpa diam-diam).
-- * Semua operasi DML berada dalam satu transaksi.

BEGIN;
SET LOCAL statement_timeout = 0;

-- A. Periksa lima dimensi penyebab; cegah duplikasi atau kode tertukar.
DO $$
DECLARE
    n_source BIGINT;
    n_flights BIGINT;
    n_mapping BIGINT;
BEGIN
    SELECT COUNT(*) INTO n_source FROM stg.otp_raw;
    SELECT COUNT(*) INTO n_flights FROM dw.fact_flight;

    IF n_source <> 1645503 OR n_flights <> n_source THEN
        RAISE EXCEPTION 'Prasyarat tidak cocok: source OTP %, fact_flight % (target 1645503)',
            n_source, n_flights;
    END IF;

    SELECT COUNT(*) INTO n_mapping
    FROM dw.dim_delay_type
    WHERE (delay_type_key, source_column) IN (
        (1, 'CarrierDelay'),
        (2, 'WeatherDelay'),
        (3, 'NASDelay'),
        (4, 'SecurityDelay'),
        (5, 'LateAircraftDelay')
    );

    IF n_mapping <> 5 THEN
        RAISE EXCEPTION 'Mapping dim_delay_type tidak sesuai seed yang diharapkan: % dari 5', n_mapping;
    END IF;

    RAISE NOTICE 'Preflight FACT_DELAY PASS: % OTP, % penerbangan, 5 kategori',
        n_source, n_flights;
END $$;

-- B. Bentuk data yang SEHARUSNYA menjadi fact_delay.
-- Konversi ke NUMERIC mengikuti kolom tujuan. Cast akan menghentikan
-- transaksi jika ada representasi angka sumber yang tidak sah.
CREATE TEMP TABLE tmp_expected_fact_delay ON COMMIT DROP AS
SELECT
    f.flight_key,
    d.delay_type_key,
    v.delay_minutes
FROM stg.otp_raw s
JOIN dw.fact_flight f
  ON f.source_file = s.source_file
 AND f.source_row_number = s.source_row_number
CROSS JOIN LATERAL (
    VALUES
      ('CarrierDelay',      NULLIF(BTRIM(s."CarrierDelay"), '')::NUMERIC(12,2)),
      ('WeatherDelay',      NULLIF(BTRIM(s."WeatherDelay"), '')::NUMERIC(12,2)),
      ('NASDelay',          NULLIF(BTRIM(s."NASDelay"), '')::NUMERIC(12,2)),
      ('SecurityDelay',     NULLIF(BTRIM(s."SecurityDelay"), '')::NUMERIC(12,2)),
      ('LateAircraftDelay', NULLIF(BTRIM(s."LateAircraftDelay"), '')::NUMERIC(12,2))
) AS v(source_column, delay_minutes)
JOIN dw.dim_delay_type d ON d.source_column = v.source_column
WHERE v.delay_minutes > 0;

-- Grain tidak boleh mengandung pasangan flight+type berulang.
CREATE UNIQUE INDEX ix_tmp_expected_fact_delay
    ON tmp_expected_fact_delay (flight_key, delay_type_key);
ANALYZE tmp_expected_fact_delay;

-- C. Periksa apakah ada baris sumber yang tidak punya fact_flight.
-- Pemeriksaan ini bukan hanya COUNT total: melindungi dari kasus
-- jumlah sama tetapi identitas sumber berbeda.
DO $$
DECLARE n_missing BIGINT;
BEGIN
    SELECT COUNT(*) INTO n_missing
    FROM stg.otp_raw s
    LEFT JOIN dw.fact_flight f
      ON f.source_file = s.source_file
     AND f.source_row_number = s.source_row_number
    WHERE f.flight_key IS NULL;

    IF n_missing > 0 THEN
        RAISE EXCEPTION 'Terdapat % baris OTP tanpa pasangan fact_flight', n_missing;
    END IF;
END $$;

-- D. Masukkan pasangan baru. Konflik tidak menyebabkan penggandaan.
-- Jika record lama memiliki delay_minutes berbeda, validasi E menolak
-- sehingga tidak ada keberhasilan palsu.
INSERT INTO dw.fact_delay (flight_key, delay_type_key, delay_minutes)
SELECT flight_key, delay_type_key, delay_minutes
FROM tmp_expected_fact_delay
ON CONFLICT (flight_key, delay_type_key) DO NOTHING;

-- E. Rekonsiliasi EXACT: tidak boleh hilang, bertambah, atau berubah.
DO $$
DECLARE
    n_expected BIGINT;
    n_actual BIGINT;
    n_missing_or_different BIGINT;
    n_extra BIGINT;
BEGIN
    SELECT COUNT(*) INTO n_expected FROM tmp_expected_fact_delay;
    SELECT COUNT(*) INTO n_actual FROM dw.fact_delay;

    SELECT COUNT(*) INTO n_missing_or_different
    FROM tmp_expected_fact_delay e
    LEFT JOIN dw.fact_delay d
      ON d.flight_key = e.flight_key AND d.delay_type_key = e.delay_type_key
    WHERE d.delay_key IS NULL OR d.delay_minutes IS DISTINCT FROM e.delay_minutes;

    SELECT COUNT(*) INTO n_extra
    FROM dw.fact_delay d
    LEFT JOIN tmp_expected_fact_delay e
      ON e.flight_key = d.flight_key AND e.delay_type_key = d.delay_type_key
    WHERE e.flight_key IS NULL;

    IF n_expected <> n_actual OR n_missing_or_different <> 0 OR n_extra <> 0 THEN
        RAISE EXCEPTION
          'FACT_DELAY FAIL: expected %, actual %, hilang/berbeda %, ekstra %',
          n_expected, n_actual, n_missing_or_different, n_extra;
    END IF;

    RAISE NOTICE
      'PASS FACT_DELAY: % baris kategori positif; pasangan+menit tepat; missing 0; extra 0',
      n_actual;
END $$;

COMMIT;

-- F. Ringkasan untuk laporan/demonstrasi; jalankan terpisah bila hanya
-- satu Data Output yang ditampilkan pgAdmin.
SELECT
    d.delay_type_key,
    t.delay_name,
    COUNT(*) AS positive_cause_rows,
    SUM(d.delay_minutes) AS total_cause_minutes,
    COUNT(DISTINCT d.flight_key) AS distinct_flights_for_type
FROM dw.fact_delay d
JOIN dw.dim_delay_type t ON t.delay_type_key = d.delay_type_key
GROUP BY d.delay_type_key, t.delay_name
ORDER BY d.delay_type_key;

-- Catatan: total flight dengan >=1 penyebab positif berbeda dari
-- jumlah baris penyebab apabila satu flight mempunyai lebih dari satu.
SELECT
    COUNT(*) AS total_fact_delay_rows,
    COUNT(DISTINCT flight_key) AS flights_with_positive_cause,
    SUM(delay_minutes) AS sum_cause_minutes
FROM dw.fact_delay;
