-- ReiNusa Airlines | Fase 4.3b - diagnosis status OTP
-- READ ONLY: tidak mengubah staging ataupun DW.
-- Jalankan per SELECT secara terpisah di pgAdmin apabila perlu.

-- 1. Bentuk nilai status yang benar-benar tersimpan.
SELECT 'Cancelled' AS status_column,
       COALESCE('[' || "Cancelled" || ']', '<NULL>') AS source_value,
       COUNT(*) AS rows_total
FROM stg.otp_raw
GROUP BY "Cancelled"
UNION ALL
SELECT 'Diverted', COALESCE('[' || "Diverted" || ']', '<NULL>'), COUNT(*)
FROM stg.otp_raw
GROUP BY "Diverted"
ORDER BY status_column, rows_total DESC, source_value;

-- 2. Cek nilai status menggunakan regex angka biner yang membolehkan
--    0 / 1 / 0.0 / 1.0 / 0.00 / 1.00 serta spasi luar.
--    Semua status lain tetap ditandai INVALID, tidak dipaksa menjadi nol.
WITH normalized AS (
    SELECT NULLIF(BTRIM("Cancelled"), '') AS cancelled_text,
           NULLIF(BTRIM("Diverted"), '') AS diverted_text,
           NULLIF(BTRIM("CancellationCode"), '') AS cancellation_code
    FROM stg.otp_raw
), checked AS (
    SELECT *,
        (cancelled_text ~ '^[01](\.0+)?$') AS valid_cancelled,
        (diverted_text ~ '^[01](\.0+)?$') AS valid_diverted,
        (cancelled_text ~ '^1(\.0+)?$') AS is_cancelled
    FROM normalized
)
SELECT COUNT(*) AS otp_rows,
       COUNT(*) FILTER (WHERE valid_cancelled IS NOT TRUE) AS invalid_cancelled,
       COUNT(*) FILTER (WHERE valid_diverted IS NOT TRUE) AS invalid_diverted,
       COUNT(*) FILTER (WHERE is_cancelled IS TRUE) AS cancelled_rows,
       COUNT(*) FILTER (WHERE is_cancelled IS TRUE AND cancellation_code IS NULL)
           AS missing_cancel_code_when_cancelled
FROM checked;

-- 3. Rincian nilai menyimpang jika ada, termasuk kosong/NULL.
WITH src AS (
    SELECT 'Cancelled' AS status_column, NULLIF(BTRIM("Cancelled"),'') AS status_text
    FROM stg.otp_raw
    UNION ALL
    SELECT 'Diverted', NULLIF(BTRIM("Diverted"),'')
    FROM stg.otp_raw
)
SELECT status_column, COALESCE('[' || status_text || ']','<NULL/BLANK>') AS invalid_value,
       COUNT(*) AS rows_total
FROM src
WHERE (status_text ~ '^[01](\.0+)?$') IS NOT TRUE
GROUP BY status_column, status_text
ORDER BY status_column, rows_total DESC;
