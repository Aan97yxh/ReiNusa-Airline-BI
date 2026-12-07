-- ReiNusa Airlines | 09_load_airline_airport_dimensions.sql
-- Fase 4.2b | PostgreSQL | jalankan di database reinusa_bi.
-- Membaca dua tabel staging, mengisi DIM_AIRLINE dan DIM_AIRPORT.
-- Tidak memodifikasi staging; satu transaksi (gagal = rollback).
-- Tidak mengarang nama bandara atau nama maskapai yang tidak ada di sumber.
-- Bila muncul konflik atribut, hentikan load dan evaluasi data sumber.
-- Menjaga unknown (-1) yang telah dibuat pada 05_create_dimensions.sql.

BEGIN;

-- Ringkas identitas dari semua baris tanpa mengabaikan salah satu sumber.
CREATE TEMP TABLE tmp_airline_sources ON COMMIT DROP AS
SELECT DISTINCT
       NULLIF(BTRIM("DOT_ID_Reporting_Airline"), '') AS id_text,
       NULLIF(BTRIM("Reporting_Airline"), '') AS airline_code,
       NULL::TEXT AS airline_name,
       TRUE AS is_otp,
       FALSE AS is_t100
FROM stg.otp_raw
UNION ALL
SELECT DISTINCT
       NULLIF(BTRIM("AIRLINE_ID"), ''),
       NULLIF(BTRIM("UNIQUE_CARRIER"), ''),
       NULLIF(BTRIM("UNIQUE_CARRIER_NAME"), ''),
       FALSE,
       TRUE
FROM stg.t100_raw;

CREATE TEMP TABLE tmp_airport_sources ON COMMIT DROP AS
SELECT DISTINCT
       NULLIF(BTRIM("OriginAirportID"), '') AS id_text,
       NULLIF(BTRIM("Origin"), '') AS airport_code,
       NULLIF(BTRIM("OriginCityName"), '') AS city_name,
       NULLIF(BTRIM("OriginState"), '') AS state_code,
       NULLIF(BTRIM("OriginStateName"), '') AS state_name,
       TRUE AS from_otp
FROM stg.otp_raw
UNION ALL
SELECT DISTINCT
       NULLIF(BTRIM("DestAirportID"), ''),
       NULLIF(BTRIM("Dest"), ''),
       NULLIF(BTRIM("DestCityName"), ''),
       NULLIF(BTRIM("DestState"), ''),
       NULLIF(BTRIM("DestStateName"), ''),
       TRUE
FROM stg.otp_raw
UNION ALL
SELECT DISTINCT
       NULLIF(BTRIM("ORIGIN_AIRPORT_ID"), ''),
       NULLIF(BTRIM("ORIGIN"), ''),
       NULL,
       NULL,
       NULL,
       FALSE
FROM stg.t100_raw
UNION ALL
SELECT DISTINCT
       NULLIF(BTRIM("DEST_AIRPORT_ID"), ''),
       NULLIF(BTRIM("DEST"), ''),
       NULL,
       NULL,
       NULL,
       FALSE
FROM stg.t100_raw;

DO $$
DECLARE
  n BIGINT;
BEGIN
  SELECT COUNT(*) INTO n FROM tmp_airline_sources
   WHERE id_text IS NULL OR id_text !~ '^[0-9]+$'
      OR CASE WHEN id_text ~ '^[0-9]+$' THEN id_text::NUMERIC > 2147483647 ELSE FALSE END;
  IF n > 0 THEN
     RAISE EXCEPTION 'Airline ID tidak valid / melebihi INTEGER: %', n;
  END IF;

  SELECT COUNT(*) INTO n FROM tmp_airport_sources
   WHERE id_text IS NULL OR id_text !~ '^[0-9]+$'
      OR CASE WHEN id_text ~ '^[0-9]+$' THEN id_text::NUMERIC > 2147483647 ELSE FALSE END;
  IF n > 0 THEN
     RAISE EXCEPTION 'Airport ID tidak valid / melebihi INTEGER: %', n;
  END IF;

  SELECT COUNT(*) INTO n
  FROM (
     SELECT id_text
       FROM tmp_airline_sources
      GROUP BY id_text
     HAVING COUNT(DISTINCT airline_code) > 1
         OR COUNT(DISTINCT airline_name) > 1
         OR COUNT(airline_code) = 0
  ) c;
  IF n > 0 THEN
     RAISE EXCEPTION 'Konflik / kode kosong pada % Airline ID. Tinjau sumber.', n;
  END IF;

  SELECT COUNT(*) INTO n
  FROM (
     SELECT id_text
       FROM tmp_airport_sources
      GROUP BY id_text
     HAVING COUNT(DISTINCT airport_code) > 1
         OR COUNT(DISTINCT city_name) > 1
         OR COUNT(DISTINCT state_code) > 1
         OR COUNT(DISTINCT state_name) > 1
         OR COUNT(airport_code) = 0
  ) c;
  IF n > 0 THEN
     RAISE EXCEPTION
       'Konflik kode/kota/negara bagian pada % Airport ID. Tinjau sumber.', n;
  END IF;

  -- Jangan menimpa label non-null pada baris dimensi yang sudah ada
  -- bila label tersebut bertentangan dengan sumber.
  SELECT COUNT(*) INTO n
  FROM dw.dim_airline d
  JOIN (
      SELECT id_text::INTEGER AS airline_id,
             MIN(airline_code) AS airline_code,
             MIN(airline_name) AS airline_name
      FROM tmp_airline_sources GROUP BY id_text
  ) s USING (airline_id)
  WHERE (d.airline_code IS NOT NULL AND s.airline_code IS NOT NULL
         AND d.airline_code <> s.airline_code)
     OR (d.airline_name IS NOT NULL AND s.airline_name IS NOT NULL
         AND d.airline_name <> s.airline_name);
  IF n > 0 THEN
     RAISE EXCEPTION 'Konflik % ID dengan dim_airline existing', n;
  END IF;

  SELECT COUNT(*) INTO n
  FROM dw.dim_airport d
  JOIN (
      SELECT id_text::INTEGER AS airport_id, MIN(airport_code) AS airport_code,
             MIN(city_name) AS city_name, MIN(state_code) AS state_code,
             MIN(state_name) AS state_name
      FROM tmp_airport_sources GROUP BY id_text
  ) s USING (airport_id)
  WHERE (d.airport_code IS NOT NULL AND s.airport_code IS NOT NULL
           AND d.airport_code <> s.airport_code)
     OR (d.city_name IS NOT NULL AND s.city_name IS NOT NULL
           AND d.city_name <> s.city_name)
     OR (d.state_code IS NOT NULL AND s.state_code IS NOT NULL
           AND d.state_code <> s.state_code)
     OR (d.state_name IS NOT NULL AND s.state_name IS NOT NULL
           AND d.state_name <> s.state_name);
  IF n > 0 THEN
     RAISE EXCEPTION 'Konflik % ID dengan dim_airport existing', n;
  END IF;
END $$;

WITH s AS (
 SELECT id_text::INTEGER AS airline_id,
        MIN(airline_code) AS airline_code,
        MIN(airline_name) AS airline_name,
        BOOL_OR(is_otp) AS in_ontime,
        BOOL_OR(is_t100) AS in_t100
 FROM tmp_airline_sources
 GROUP BY id_text
)
INSERT INTO dw.dim_airline
   (airline_id, airline_code, airline_name, in_ontime, in_t100, mapping_status)
SELECT airline_id, airline_code, airline_name, in_ontime, in_t100, 'UNVERIFIED'
FROM s
ON CONFLICT (airline_id) DO UPDATE SET
 airline_code = COALESCE(dw.dim_airline.airline_code, EXCLUDED.airline_code),
 airline_name = COALESCE(dw.dim_airline.airline_name, EXCLUDED.airline_name),
 in_ontime = EXCLUDED.in_ontime,
 in_t100 = EXCLUDED.in_t100;

WITH s AS (
 SELECT id_text::INTEGER AS airport_id,
        MIN(airport_code) AS airport_code,
        MIN(city_name) AS city_name,
        MIN(state_code) AS state_code,
        MIN(state_name) AS state_name
 FROM tmp_airport_sources
 GROUP BY id_text
)
INSERT INTO dw.dim_airport
   (airport_id, airport_code, city_name, state_code, state_name, mapping_status)
SELECT airport_id, airport_code, city_name, state_code, state_name, 'UNVERIFIED'
FROM s
ON CONFLICT (airport_id) DO UPDATE SET
 airport_code = COALESCE(dw.dim_airport.airport_code, EXCLUDED.airport_code),
 city_name = COALESCE(dw.dim_airport.city_name, EXCLUDED.city_name),
 state_code = COALESCE(dw.dim_airport.state_code, EXCLUDED.state_code),
 state_name = COALESCE(dw.dim_airport.state_name, EXCLUDED.state_name);

-- Pastikan setiap natural key dari kedua dataset terpetakan.
DO $$
DECLARE
 missing_airlines BIGINT;
 missing_airports BIGINT;
 unknown_airlines BIGINT;
 unknown_airports BIGINT;
BEGIN
 SELECT COUNT(*) INTO missing_airlines
 FROM (SELECT DISTINCT id_text::INTEGER AS id FROM tmp_airline_sources) s
 LEFT JOIN dw.dim_airline d ON d.airline_id=s.id
 WHERE d.airline_key IS NULL;

 SELECT COUNT(*) INTO missing_airports
 FROM (SELECT DISTINCT id_text::INTEGER AS id FROM tmp_airport_sources) s
 LEFT JOIN dw.dim_airport d ON d.airport_id=s.id
 WHERE d.airport_key IS NULL;

 SELECT COUNT(*) INTO unknown_airlines
 FROM (SELECT DISTINCT id_text::INTEGER AS id FROM tmp_airline_sources) s
 JOIN dw.dim_airline d ON d.airline_id=s.id
 WHERE d.airline_key=-1;

 SELECT COUNT(*) INTO unknown_airports
 FROM (SELECT DISTINCT id_text::INTEGER AS id FROM tmp_airport_sources) s
 JOIN dw.dim_airport d ON d.airport_id=s.id
 WHERE d.airport_key=-1;

 IF missing_airlines > 0 OR missing_airports > 0
    OR unknown_airlines > 0 OR unknown_airports > 0 THEN
    RAISE EXCEPTION
      'Rekonsiliasi gagal: airline missing %, airport missing %, airline unknown %, airport unknown %',
      missing_airlines, missing_airports, unknown_airlines, unknown_airports;
 END IF;

 RAISE NOTICE 'PASS: seluruh airline_id dan airport_id sumber terpetakan';
END $$;

COMMIT;

-- Hasil ringkasan: jalankan SELECT satu per satu bila pgAdmin hanya
-- menampilkan output dari perintah SELECT terakhir.
SELECT 'dim_airline' AS dimension_name,
       COUNT(*) AS total_rows,
       COUNT(*) FILTER (WHERE airline_id IS NOT NULL) AS mapped_ids,
       COUNT(*) FILTER (WHERE airline_key = -1) AS unknown_rows
FROM dw.dim_airline
UNION ALL
SELECT 'dim_airport', COUNT(*),
       COUNT(*) FILTER (WHERE airport_id IS NOT NULL),
       COUNT(*) FILTER (WHERE airport_key=-1)
FROM dw.dim_airport;

SELECT in_ontime, in_t100, COUNT(*) AS airlines
FROM dw.dim_airline
WHERE airline_id IS NOT NULL
GROUP BY in_ontime, in_t100
ORDER BY in_ontime, in_t100;

SELECT airport_id, airport_code, city_name, state_code, state_name
FROM dw.dim_airport
WHERE airport_id IS NOT NULL
ORDER BY airport_id
LIMIT 15;
