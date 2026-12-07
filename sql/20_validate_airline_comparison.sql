-- ReiNusa v8 | OPSIONAL - VALIDASI READ-ONLY PERBANDINGAN ANTARMASKAPAI
-- Jalankan F5 di pgAdmin jika ingin audit; tidak membuat/mengubah tabel/view.
-- Kode AA dan DL hanya CONTOH, bukan batasan dropdown dashboard.

-- 1. Validasi sumber agregat per pasangan bulan-maskapai-rute.
SELECT
  COUNT(*) AS mart_rows,
  COUNT(DISTINCT (month_key, airline_key, route_key)) AS unique_grain,
  COUNT(*) - COUNT(DISTINCT (month_key, airline_key, route_key)) AS duplicate_grain,
  COUNT(*) FILTER (WHERE flight_records < 0 OR eligible_arrivals < 0
                   OR on_time_arrivals < 0 OR cancelled_records < 0) AS negative_rows,
  COUNT(*) FILTER (WHERE on_time_arrivals > eligible_arrivals
                   OR cancelled_records > flight_records) AS invalid_numerators
FROM mart.v_airline_route_monthly_otp;

-- Harapan: duplicate_grain=0, negative_rows=0, invalid_numerators=0.

-- 2. Contoh bukti rute-bulan bersama AA vs DL pada data yang tersedia.
-- Catatan: threshold ini >=30 penerbangan untuk SETIAP maskapai di SETIAP bulan-rute.
WITH base AS (
  SELECT month_key, route_key, airline_code,
         SUM(flight_records)::bigint AS flights,
         SUM(eligible_arrivals)::bigint AS eligible,
         SUM(on_time_arrivals)::bigint AS on_time,
         SUM(cancelled_records)::bigint AS cancelled
  FROM mart.v_airline_route_monthly_otp
  WHERE airline_code IN ('AA', 'DL')
  GROUP BY month_key, route_key, airline_code
), a AS (
  SELECT * FROM base WHERE airline_code='AA'
), b AS (
  SELECT * FROM base WHERE airline_code='DL'
), matched AS (
  SELECT a.month_key, a.route_key,
         a.flights AS aa_flights, b.flights AS dl_flights,
         a.eligible AS aa_eligible, b.eligible AS dl_eligible,
         a.on_time AS aa_on_time, b.on_time AS dl_on_time,
         a.cancelled AS aa_cancelled, b.cancelled AS dl_cancelled
  FROM a JOIN b USING (month_key, route_key)
  WHERE a.flights >= 30 AND b.flights >= 30
)
SELECT
  COUNT(*) AS shared_route_month_pairs,
  COUNT(DISTINCT route_key) AS shared_directional_routes,
  COUNT(DISTINCT month_key) AS shared_months,
  SUM(aa_flights) AS aa_flights, SUM(dl_flights) AS dl_flights,
  ROUND(100.0*SUM(aa_on_time)/NULLIF(SUM(aa_eligible),0),2) AS aa_on_time_pct,
  ROUND(100.0*SUM(dl_on_time)/NULLIF(SUM(dl_eligible),0),2) AS dl_on_time_pct,
  ROUND(100.0*SUM(aa_cancelled)/NULLIF(SUM(aa_flights),0),2) AS aa_cancel_pct,
  ROUND(100.0*SUM(dl_cancelled)/NULLIF(SUM(dl_flights),0),2) AS dl_cancel_pct
FROM matched;

-- Angka hasil bergantung pada periode yang tersedia di Data Mart.
-- Filter bulan/rute pada dashboard harus dipakai jika ingin membandingkan
-- angka SQL dengan angka di UI secara identik.
