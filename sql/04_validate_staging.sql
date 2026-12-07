-- ReiNusa Airlines | validasi setelah ingestion
SELECT 'OTP' AS dataset, source_file, COUNT(*) AS loaded_rows,
       MIN(source_row_number) AS first_row, MAX(source_row_number) AS last_row
FROM stg.otp_raw GROUP BY source_file
UNION ALL
SELECT 'T100', source_file, COUNT(*), MIN(source_row_number), MAX(source_row_number)
FROM stg.t100_raw GROUP BY source_file
ORDER BY dataset, source_file;

SELECT dataset_type, source_file, loaded_rows, loaded_at
FROM etl.ingestion_file_log ORDER BY dataset_type, source_file;

SELECT 'OTP' AS dataset, COUNT(*) AS total_rows FROM stg.otp_raw
UNION ALL
SELECT 'T100', COUNT(*) FROM stg.t100_raw;

-- Harus kosong jika semua audit sesuai data staging:
WITH counts AS (
  SELECT 'OTP' AS dataset_type, source_file, count(*) AS actual_count
  FROM stg.otp_raw GROUP BY source_file
  UNION ALL
  SELECT 'T100', source_file, count(*) FROM stg.t100_raw GROUP BY source_file
)
SELECT COALESCE(c.dataset_type, l.dataset_type) AS dataset_type,
       COALESCE(c.source_file, l.source_file) AS source_file,
       c.actual_count, l.loaded_rows
FROM counts c FULL JOIN etl.ingestion_file_log l
ON c.dataset_type=l.dataset_type AND c.source_file=l.source_file
WHERE c.actual_count IS DISTINCT FROM l.loaded_rows;
