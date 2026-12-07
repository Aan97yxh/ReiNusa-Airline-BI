-- ReiNusa Airlines | Fase 4.2c | 10_load_route_aircraft_dimensions.sql
-- Prasyarat: 05_create_dimensions.sql, 09_load_airline_airport_dimensions.sql.
-- Jalankan pada database reinusa_bi.
-- Memuat pasangan bandara berarah dan AIRCRAFT_TYPE tanpa mengarang atribut.
-- Semua perubahan dalam satu transaksi; error = rollback. Aman dijalankan ulang.

BEGIN;

-- 1. Daftar rute teramati dari OTP dan T-100.
--    A -> B berbeda dengan B -> A.
CREATE TEMP TABLE tmp_route_ids ON COMMIT DROP AS
SELECT DISTINCT "OriginAirportID"::INTEGER AS origin_id,
                "DestAirportID"::INTEGER AS dest_id
FROM stg.otp_raw
UNION
SELECT DISTINCT "ORIGIN_AIRPORT_ID"::INTEGER,
                "DEST_AIRPORT_ID"::INTEGER
FROM stg.t100_raw;

-- 2. Daftar tipe pesawat T-100.
CREATE TEMP TABLE tmp_aircraft_types ON COMMIT DROP AS
SELECT DISTINCT "AIRCRAFT_TYPE"::INTEGER AS aircraft_type_code
FROM stg.t100_raw;

-- 3. Preflight: semua ID terpetakan dan tidak menggunakan Unknown (-1).
DO $$
DECLARE
    missing_origin BIGINT;
    missing_dest BIGINT;
    missing_code BIGINT;
    unknown_aircraft BIGINT;
    bad_existing_routes BIGINT;
BEGIN
    SELECT COUNT(*) INTO missing_origin
    FROM tmp_route_ids r
    LEFT JOIN dw.dim_airport a ON a.airport_id = r.origin_id
    WHERE a.airport_key IS NULL OR a.airport_key = -1;

    SELECT COUNT(*) INTO missing_dest
    FROM tmp_route_ids r
    LEFT JOIN dw.dim_airport a ON a.airport_id = r.dest_id
    WHERE a.airport_key IS NULL OR a.airport_key = -1;

    SELECT COUNT(*) INTO missing_code
    FROM tmp_route_ids r
    JOIN dw.dim_airport o ON o.airport_id = r.origin_id
    JOIN dw.dim_airport d ON d.airport_id = r.dest_id
    WHERE o.airport_code IS NULL OR d.airport_code IS NULL;

    SELECT COUNT(*) INTO unknown_aircraft
    FROM tmp_aircraft_types
    WHERE aircraft_type_code IS NULL OR aircraft_type_code < 0;

    -- Jika rute sudah ada, cek apakah route_code tidak berkonflik
    -- dengan identitas pasangan bandara di dim_airport.
    SELECT COUNT(*) INTO bad_existing_routes
    FROM tmp_route_ids r
    JOIN dw.dim_airport o ON o.airport_id = r.origin_id
    JOIN dw.dim_airport d ON d.airport_id = r.dest_id
    JOIN dw.dim_route existing
      ON existing.origin_airport_key = o.airport_key
     AND existing.dest_airport_key = d.airport_key
    WHERE existing.route_code IS NOT NULL
      AND existing.route_code <> o.airport_code || '-' || d.airport_code;

    IF missing_origin <> 0 OR missing_dest <> 0
       OR missing_code <> 0 OR unknown_aircraft <> 0
       OR bad_existing_routes <> 0 THEN
       RAISE EXCEPTION
         'Preflight gagal: origin missing %, dest missing %, airport_code missing %, aircraft invalid %, route conflicts %',
         missing_origin, missing_dest, missing_code,
         unknown_aircraft, bad_existing_routes;
    END IF;
    RAISE NOTICE 'PASS preflight: seluruh pasangan bandara dan AIRCRAFT_TYPE valid';
END $$;

-- 4. Dimensi rute. Jarak referensi belum diisi karena measure DISTANCE
--    perlu pengecekan semantik lintas sumber; T-100 tetap menyimpan jarak
--    pada fact_traffic nanti.
INSERT INTO dw.dim_route (
    origin_airport_key, dest_airport_key, route_code,
    reference_distance_miles, mapping_status
)
SELECT o.airport_key, d.airport_key,
       o.airport_code || '-' || d.airport_code,
       NULL, 'UNVERIFIED'
FROM tmp_route_ids r
JOIN dw.dim_airport o ON o.airport_id = r.origin_id
JOIN dw.dim_airport d ON d.airport_id = r.dest_id
ON CONFLICT (origin_airport_key, dest_airport_key)
DO UPDATE SET route_code = COALESCE(dw.dim_route.route_code, EXCLUDED.route_code);

-- 5. Dimensi tipe pesawat; manufacturer/model diisi hanya jika nanti
--    tersedia lookup resmi, bukan berdasarkan dugaan.
INSERT INTO dw.dim_aircraft (aircraft_type_code, mapping_status)
SELECT aircraft_type_code, 'UNVERIFIED'
FROM tmp_aircraft_types
ON CONFLICT (aircraft_type_code) DO NOTHING;

-- 6. Validasi cakupan dan keunikan setelah insert.
DO $$
DECLARE
    n_routes BIGINT;
    n_aircraft BIGINT;
    missing_routes BIGINT;
    missing_aircraft BIGINT;
    duplicate_routes BIGINT;
BEGIN
    SELECT COUNT(*) INTO n_routes FROM tmp_route_ids;
    SELECT COUNT(*) INTO n_aircraft FROM tmp_aircraft_types;

    SELECT COUNT(*) INTO missing_routes
    FROM tmp_route_ids r
    JOIN dw.dim_airport o ON o.airport_id = r.origin_id
    JOIN dw.dim_airport d ON d.airport_id = r.dest_id
    LEFT JOIN dw.dim_route dr
      ON dr.origin_airport_key = o.airport_key
     AND dr.dest_airport_key = d.airport_key
    WHERE dr.route_key IS NULL OR dr.route_key = -1;

    SELECT COUNT(*) INTO missing_aircraft
    FROM tmp_aircraft_types t
    LEFT JOIN dw.dim_aircraft a ON a.aircraft_type_code = t.aircraft_type_code
    WHERE a.aircraft_key IS NULL OR a.aircraft_key = -1;

    SELECT COUNT(*) INTO duplicate_routes
    FROM (
       SELECT origin_airport_key, dest_airport_key
       FROM dw.dim_route
       GROUP BY 1,2 HAVING COUNT(*) > 1
    ) x;

    IF missing_routes <> 0 OR missing_aircraft <> 0 OR duplicate_routes <> 0 THEN
       RAISE EXCEPTION
         'Validasi gagal: rute missing %, pesawat missing %, rute duplicate %',
         missing_routes, missing_aircraft, duplicate_routes;
    END IF;
    RAISE NOTICE 'PASS: % rute dan % tipe pesawat sumber terpetakan; tidak ada rute duplikat',
       n_routes, n_aircraft;
END $$;

COMMIT;

-- 7. Ringkasan hasil: Query Tool pgAdmin dapat menampilkan SELECT terakhir.
SELECT 'dim_route' AS dimension_name,
       COUNT(*) AS total_rows,
       COUNT(*) FILTER (WHERE route_key <> -1) AS mapped_rows,
       COUNT(*) FILTER (WHERE route_key = -1) AS unknown_rows
FROM dw.dim_route
UNION ALL
SELECT 'dim_aircraft', COUNT(*),
       COUNT(*) FILTER (WHERE aircraft_key <> -1),
       COUNT(*) FILTER (WHERE aircraft_key = -1)
FROM dw.dim_aircraft;

-- Contoh rute (tanpa memaksa jarak referensi)
SELECT r.route_key, r.route_code,
       o.airport_id AS origin_airport_id,
       d.airport_id AS dest_airport_id,
       r.reference_distance_miles
FROM dw.dim_route r
JOIN dw.dim_airport o ON o.airport_key = r.origin_airport_key
JOIN dw.dim_airport d ON d.airport_key = r.dest_airport_key
WHERE r.route_key <> -1
ORDER BY r.route_code
LIMIT 15;

-- Contoh tipe pesawat: kode tersedia, nama belum diperkaya.
SELECT aircraft_key, aircraft_type_code, manufacturer,
       aircraft_model, mapping_status
FROM dw.dim_aircraft
WHERE aircraft_key <> -1
ORDER BY aircraft_type_code
LIMIT 15;
