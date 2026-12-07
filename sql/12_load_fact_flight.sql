-- ReiNusa Airlines | Fase 4.3 | Load FACT_FLIGHT OTP, Januari-Maret 2025
-- PostgreSQL, database reinusa_bi. Prasyarat: SQL 01-11b sudah dijalankan.
-- Satu transaksi: kegagalan cast/constraint/validasi => ROLLBACK seluruh load.
-- Jalankan sekali di pgAdmin Query Tool dengan F5 (jangan pilih sebagian isi).
-- Tidak memodifikasi staging. Idempotent untuk baris yang telah masuk:
-- source_file + source_row_number merupakan UNIQUE, ON CONFLICT DO NOTHING.
-- Catatan: ON CONFLICT tidak memperbarui perubahan isi CSV; audit perubahan file
-- perlu ditangani oleh prosedur reprocessing tersendiri.

BEGIN;
SET LOCAL statement_timeout = 0;

-- Pastikan kalender dan status OTP telah memenuhi prasyarat.
DO $$
DECLARE
 n_source BIGINT;
 n_bad BIGINT;
BEGIN
 SELECT COUNT(*) INTO n_source FROM stg.otp_raw;
 IF n_source <> 1645503 THEN
   RAISE EXCEPTION 'Jumlah staging OTP berbeda: % (target 1645503)', n_source;
 END IF;
 SELECT COUNT(*) INTO n_bad
 FROM stg.otp_raw
 WHERE (BTRIM("Cancelled") ~ '^[01](\.0+)?$') IS NOT TRUE
    OR (BTRIM("Diverted") ~ '^[01](\.0+)?$') IS NOT TRUE;
 IF n_bad <> 0 THEN
   RAISE EXCEPTION 'Status Cancelled/Diverted tidak valid: % baris', n_bad;
 END IF;
 SELECT COUNT(*) INTO n_bad
 FROM stg.otp_raw s
 LEFT JOIN dw.dim_cancel_reason c
   ON c.cancellation_code = NULLIF(BTRIM(s."CancellationCode"), '')
 WHERE s."Cancelled"::NUMERIC = 1
   AND c.cancel_reason_key IS NULL;
 IF n_bad <> 0 THEN
   RAISE EXCEPTION 'Kode pembatalan tidak ada dalam dim_cancel_reason: % baris', n_bad;
 END IF;
 RAISE NOTICE 'Preflight OTP PASS: % baris, status dan kode pembatalan terpetakan', n_source;
END $$;

-- Pemetaan menggunakan ID resmi sumber; INNER JOIN mencegah Unknown diam-diam.
-- 2400 pada waktu aktual menjadi hour=0, sedangkan TEXT nilai asli disimpan.
-- NULL status delay dan waktu aktual tetap NULL; delay signed tetap signed.
WITH source_normalized AS (
 SELECT s.*,
    regexp_replace(BTRIM(s."CRSDepTime"), '\.0+$', '')::INTEGER AS crs_dep_hhmm,
    regexp_replace(BTRIM(s."CRSArrTime"), '\.0+$', '')::INTEGER AS crs_arr_hhmm,
    CASE WHEN s."DepTime" IS NOT NULL
      THEN regexp_replace(BTRIM(s."DepTime"), '\.0+$', '')::INTEGER END AS dep_hhmm,
    CASE WHEN s."ArrTime" IS NOT NULL
      THEN regexp_replace(BTRIM(s."ArrTime"), '\.0+$', '')::INTEGER END AS arr_hhmm
 FROM stg.otp_raw s
), mapped AS (
 SELECT s.*, d.date_key AS mapped_date_key, m.month_key AS mapped_month_key,
        a.airline_key AS mapped_airline_key,
        o.airport_key AS mapped_origin_key,
        p.airport_key AS mapped_dest_key,
        r.route_key AS mapped_route_key,
        c.cancel_reason_key AS mapped_cancel_reason_key
 FROM source_normalized s
 JOIN dw.dim_date d ON d.full_date = s."FlightDate"::DATE
 JOIN dw.dim_month m ON m.month_key =
      (s."Year"::INTEGER * 100 + s."Month"::INTEGER)
 JOIN dw.dim_airline a ON a.airline_id = s."DOT_ID_Reporting_Airline"::INTEGER
 JOIN dw.dim_airport o ON o.airport_id = s."OriginAirportID"::INTEGER
 JOIN dw.dim_airport p ON p.airport_id = s."DestAirportID"::INTEGER
 JOIN dw.dim_route r ON r.origin_airport_key = o.airport_key
                    AND r.dest_airport_key = p.airport_key
 LEFT JOIN dw.dim_cancel_reason c
   ON c.cancellation_code = NULLIF(BTRIM(s."CancellationCode"),'')
)
INSERT INTO dw.fact_flight (
 source_file, source_row_number, reporting_airline_code, flight_number,
 tail_number, flight_date_key, month_key, airline_key, origin_airport_key,
 dest_airport_key, route_key, dep_time_of_day_key, arr_time_of_day_key,
 cancel_reason_key, scheduled_departure_hhmm, scheduled_arrival_hhmm,
 actual_departure_hhmm, actual_arrival_hhmm,
 departure_delay_minutes, arrival_delay_minutes,
 departure_delay_positive_minutes, arrival_delay_positive_minutes,
 arrival_delay_15_flag, departure_delay_15_flag,
 cancelled, diverted, distance_miles, scheduled_elapsed_minutes,
 actual_elapsed_minutes, air_time_minutes, flights_count, data_quality_status
)
SELECT
 s.source_file, s.source_row_number,
 NULLIF(BTRIM(s."Reporting_Airline"),''),
 NULLIF(BTRIM(s."Flight_Number_Reporting_Airline"),''),
 NULLIF(BTRIM(s."Tail_Number"),''),
 s.mapped_date_key, s.mapped_month_key, s.mapped_airline_key,
 s.mapped_origin_key, s.mapped_dest_key, s.mapped_route_key,
 CASE WHEN s.dep_hhmm IS NULL THEN NULL
      ELSE ((s.dep_hhmm % 2400) / 100)::SMALLINT END,
 CASE WHEN s.arr_hhmm IS NULL THEN NULL
      ELSE ((s.arr_hhmm % 2400) / 100)::SMALLINT END,
 CASE WHEN s."Cancelled"::NUMERIC = 1 THEN s.mapped_cancel_reason_key
      ELSE 0 END,
 s."CRSDepTime", s."CRSArrTime", s."DepTime", s."ArrTime",
 NULLIF(BTRIM(s."DepDelay"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."ArrDelay"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."DepDelayMinutes"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."ArrDelayMinutes"),'')::NUMERIC(12,2),
 CASE WHEN s."ArrDel15" IS NULL THEN NULL
      ELSE s."ArrDel15"::NUMERIC = 1 END,
 CASE WHEN s."DepDel15" IS NULL THEN NULL
      ELSE s."DepDel15"::NUMERIC = 1 END,
 (s."Cancelled"::NUMERIC = 1), (s."Diverted"::NUMERIC = 1),
 NULLIF(BTRIM(s."Distance"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."CRSElapsedTime"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."ActualElapsedTime"),'')::NUMERIC(12,2),
 NULLIF(BTRIM(s."AirTime"),'')::NUMERIC(12,2),
 COALESCE(NULLIF(BTRIM(s."Flights"),'')::NUMERIC,1)::SMALLINT,
 'UNREVIEWED'
FROM mapped s
ON CONFLICT (source_file, source_row_number) DO NOTHING;

-- Tidak boleh ada baris hilang meskipun INNER JOIN menghasilkan baris lebih sedikit.
-- Verifikasi statistik status dari data aktual yang sudah diperiksa.
DO $$
DECLARE
 n_flights BIGINT;
 n_missing BIGINT;
 n_cancel BIGINT;
 n_divert BIGINT;
 n_dep_null BIGINT;
 n_arr_null BIGINT;
BEGIN
 SELECT COUNT(*), COUNT(*) FILTER (WHERE cancelled),
        COUNT(*) FILTER (WHERE diverted),
        COUNT(*) FILTER (WHERE departure_delay_minutes IS NULL),
        COUNT(*) FILTER (WHERE arrival_delay_minutes IS NULL)
 INTO n_flights, n_cancel, n_divert, n_dep_null, n_arr_null
 FROM dw.fact_flight;
 SELECT COUNT(*) INTO n_missing
 FROM stg.otp_raw s
 LEFT JOIN dw.fact_flight f
 ON f.source_file = s.source_file AND f.source_row_number = s.source_row_number
 WHERE f.flight_key IS NULL;
 IF n_flights <> 1645503 OR n_missing <> 0 THEN
   RAISE EXCEPTION 'Gagal rekonsiliasi OTP: fact %, source_missing %', n_flights, n_missing;
 END IF;
 IF n_cancel <> 30640 OR n_divert <> 3817
    OR n_dep_null <> 29671 OR n_arr_null <> 34457 THEN
   RAISE EXCEPTION 'Distribusi status/NULL berubah: cancelled %, diverted %, dep_null %, arr_null %',
        n_cancel, n_divert, n_dep_null, n_arr_null;
 END IF;
 RAISE NOTICE 'PASS FACT_FLIGHT: %, cancelled %, diverted %, dep_null %, arr_null %',
   n_flights, n_cancel, n_divert, n_dep_null, n_arr_null;
END $$;
COMMIT;

-- Query hasil untuk dokumentasi UAS (jika pgAdmin hanya tampilkan satu,
-- jalankan SELECT berikut satu per satu).
SELECT source_file, COUNT(*) AS fact_rows,
       COUNT(*) FILTER (WHERE cancelled) AS cancelled_rows,
       COUNT(*) FILTER (WHERE diverted) AS diverted_rows
FROM dw.fact_flight
GROUP BY source_file ORDER BY source_file;

SELECT COUNT(*) AS total_fact_rows,
       COUNT(*) FILTER (WHERE departure_delay_minutes IS NULL) AS dep_delay_null,
       COUNT(*) FILTER (WHERE arrival_delay_minutes IS NULL) AS arr_delay_null,
       COUNT(*) FILTER (WHERE actual_departure_hhmm IS NOT NULL
                 AND regexp_replace(actual_departure_hhmm,'\.0+$','')='2400') AS actual_dep_2400,
       COUNT(*) FILTER (WHERE actual_arrival_hhmm IS NOT NULL
                 AND regexp_replace(actual_arrival_hhmm,'\.0+$','')='2400') AS actual_arr_2400
FROM dw.fact_flight;
