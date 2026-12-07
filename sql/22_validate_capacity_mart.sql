-- ReiNusa | Validasi read-only Data Mart kapasitas v9.
-- Jalankan SESUDAH 21_create_capacity_mart.sql.
-- Harapan: semua *_diff = 0, duplicate_grain=0, negative_measure_rows=0.
-- Baseline Jan-Mar 2025: 108.499 fact rows, 108.598 source rows, 50 flagged fact rows.
-- Tidak menganggap DEPARTURES_PERFORMED > DEPARTURES_SCHEDULED sebagai kesalahan:
-- performed dapat memuat penerbangan tidak terjadwal, khususnya L/P.

-- A. Rekonsiliasi per bulan terhadap Data Mart T-100 yang telah tervalidasi.
WITH b AS (
    SELECT month_key,
      SUM(fact_rows) AS fact_rows,
      SUM(source_rows_represented) AS source_rows_represented,
      SUM(departures_scheduled) AS departures_scheduled,
      SUM(departures_performed) AS departures_performed,
      SUM(seats) AS seats,
      SUM(passengers) AS passengers,
      SUM(freight) AS freight,
      SUM(flagged_fact_rows) AS flagged_fact_rows
    FROM mart.v_traffic_capacity_breakdown GROUP BY month_key
)
SELECT COALESCE(b.month_key,m.month_key) AS month_key,
  COALESCE(b.fact_rows,0)-COALESCE(m.fact_rows,0) AS fact_rows_diff,
  COALESCE(b.source_rows_represented,0)-COALESCE(m.source_rows_represented,0) AS source_rows_diff,
  COALESCE(b.departures_scheduled,0)-COALESCE(m.departures_scheduled,0) AS scheduled_diff,
  COALESCE(b.departures_performed,0)-COALESCE(m.departures_performed,0) AS performed_diff,
  COALESCE(b.seats,0)-COALESCE(m.seats,0) AS seats_diff,
  COALESCE(b.passengers,0)-COALESCE(m.passengers,0) AS passengers_diff,
  COALESCE(b.freight,0)-COALESCE(m.freight,0) AS freight_diff,
  COALESCE(b.flagged_fact_rows,0)-COALESCE(m.flagged_fact_rows,0) AS flagged_diff
FROM b FULL OUTER JOIN mart.v_traffic_monthly m USING (month_key)
ORDER BY month_key;

-- B. Proxy penumpang/kursi harus cocok dengan view yang telah tervalidasi.
WITH b AS (
 SELECT month_key,
  SUM(eligible_passenger_fact_rows) AS eligible_fact_rows,
  SUM(eligible_passengers) AS passenger_total,
  SUM(eligible_seats) AS seat_total,
  SUM(rows_passengers_exceed_seats) AS rows_passengers_exceed_seats
 FROM mart.v_traffic_capacity_breakdown GROUP BY month_key
)
SELECT COALESCE(b.month_key,p.month_key) AS month_key,
 COALESCE(b.eligible_fact_rows,0)-COALESCE(p.eligible_fact_rows,0) AS eligible_fact_rows_diff,
 COALESCE(b.passenger_total,0)-COALESCE(p.passenger_total,0) AS eligible_passengers_diff,
 COALESCE(b.seat_total,0)-COALESCE(p.seat_total,0) AS eligible_seats_diff,
 COALESCE(b.rows_passengers_exceed_seats,0)-COALESCE(p.rows_passengers_exceed_seats,0) AS excess_seats_rows_diff
FROM b FULL OUTER JOIN mart.v_traffic_passenger_monthly p USING (month_key)
ORDER BY month_key;

-- C. Pemeriksaan grain, negatif dan pemetaan kelas/tipe.
SELECT COUNT(*)::bigint AS mart_rows,
 COUNT(DISTINCT (month_key, airline_key, service_class_key, aircraft_key))::bigint AS unique_grain,
 COUNT(*)-COUNT(DISTINCT (month_key, airline_key, service_class_key, aircraft_key)) AS duplicate_grain,
 COUNT(*) FILTER (WHERE fact_rows < 0 OR source_rows_represented < 0 OR
   departures_scheduled < 0 OR departures_performed < 0 OR seats < 0 OR
   passengers < 0 OR freight < 0 OR flagged_fact_rows < 0)::bigint AS negative_measure_rows,
 COUNT(*) FILTER (WHERE class_code IS NULL OR aircraft_type_code IS NULL OR airline_code IS NULL)::bigint AS missing_identity_rows
FROM mart.v_traffic_capacity_breakdown;

-- D. Analisis eksploratif kelas layanan; nol jadwal di L/P bukan otomatis masalah.
SELECT class_code,class_name,
 SUM(fact_rows) AS fact_rows,
 SUM(source_rows_represented) AS source_rows,
 SUM(departures_scheduled) AS scheduled,
 SUM(departures_performed) AS performed,
 SUM(seats) AS seats,
 SUM(passengers) AS passengers,
 SUM(freight) AS freight,
 SUM(flagged_fact_rows) AS flagged_fact_rows
FROM mart.v_traffic_capacity_breakdown
GROUP BY class_code,class_name ORDER BY class_code;

-- E. Nama tipe pesawat belum selalu terverifikasi; jangan menebak jenis/model.
SELECT aircraft_mapping_status,
 COUNT(DISTINCT aircraft_type_code) AS distinct_type_codes,
 SUM(departures_performed) AS departures_performed
FROM mart.v_traffic_capacity_breakdown
GROUP BY aircraft_mapping_status ORDER BY aircraft_mapping_status;
