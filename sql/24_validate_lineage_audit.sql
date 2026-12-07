-- =====================================================================
-- ReiNusa Aviation Intelligence
-- 24_validate_lineage_audit.sql
-- Purpose : Reproduce Data Lineage and Ingestion Audit Trail validation
-- Database: reinusa_bi (local PostgreSQL)
-- Scope   : OTP and T100, January-March 2025
-- Mode    : Read-only; no data or schema changes
--
-- Run after ETL and quality gate (23_quality_gate.sql).
-- This is a standalone evidence / demonstration script, not a new ETL step.
-- Expected values below refer to the validated Q1 2025 dataset.
-- Inspect each result set; the script does not raise exceptions on mismatch.
-- =====================================================================

BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

-- 01. Inspect lineage and audit table structure
SELECT
    table_schema,
    table_name,
    ordinal_position,
    column_name,
    data_type
FROM information_schema.columns
WHERE
    (table_schema = 'etl'
        AND table_name IN (
            'ingestion_file_log',
            'traffic_source_link'
        ))
    OR
    (table_schema = 'dw'
        AND table_name IN (
            'fact_flight',
            'fact_traffic'
        ))
ORDER BY
    table_schema,
    table_name,
    ordinal_position;

-- 02. OTP: completeness and uniqueness of source identity
-- Expected: 1645503 | 1645503 | 0 | 1645503 | 0
SELECT
    COUNT(*) AS total_fact_rows,
    COUNT(*) FILTER (
        WHERE source_file IS NOT NULL
          AND TRIM(source_file) <> ''
          AND source_row_number > 0
    ) AS valid_lineage_rows,
    COUNT(*) FILTER (
        WHERE source_file IS NULL
           OR TRIM(source_file) = ''
           OR source_row_number IS NULL
           OR source_row_number <= 0
    ) AS missing_or_invalid_lineage,
    COUNT(DISTINCT (
        source_file,
        source_row_number
    )) AS unique_source_rows,
    COUNT(*) - COUNT(DISTINCT (
        source_file,
        source_row_number
    )) AS duplicate_source_rows
FROM dw.fact_flight;

-- 03. T100: completeness and consistency of aggregation lineage
-- Expected: 108499 | 108499 | 0 | 108598 | 108598 | 0
WITH link_summary AS (
    SELECT
        traffic_key,
        COUNT(*) AS actual_source_rows
    FROM etl.traffic_source_link
    GROUP BY traffic_key
)
SELECT
    COUNT(*) AS total_fact_rows,
    COUNT(*) FILTER (
        WHERE l.traffic_key IS NOT NULL
    ) AS facts_with_lineage,
    COUNT(*) FILTER (
        WHERE l.traffic_key IS NULL
    ) AS facts_without_lineage,
    SUM(f.source_row_count) AS expected_source_rows,
    COALESCE(
        SUM(l.actual_source_rows), 0
    ) AS actual_source_links,
    COUNT(*) FILTER (
        WHERE f.source_row_count
            IS DISTINCT FROM l.actual_source_rows
    ) AS source_count_mismatch
FROM dw.fact_traffic f
LEFT JOIN link_summary l
    ON f.traffic_key = l.traffic_key;

-- 04. Bidirectional staging coverage and orphan link checks
-- Expected: five result rows, each with violation_count = 0.
SELECT
    'OTP fact without staging source' AS validation,
    COUNT(*) AS violation_count
FROM dw.fact_flight f
WHERE NOT EXISTS (
    SELECT 1
    FROM stg.otp_raw s
    WHERE s.source_file = f.source_file
      AND s.source_row_number = f.source_row_number
)

UNION ALL

SELECT
    'OTP staging without fact',
    COUNT(*)
FROM stg.otp_raw s
WHERE NOT EXISTS (
    SELECT 1
    FROM dw.fact_flight f
    WHERE f.source_file = s.source_file
      AND f.source_row_number = s.source_row_number
)

UNION ALL

SELECT
    'T100 link without staging source',
    COUNT(*)
FROM etl.traffic_source_link l
WHERE NOT EXISTS (
    SELECT 1
    FROM stg.t100_raw s
    WHERE s.source_file = l.source_file
      AND s.source_row_number = l.source_row_number
)

UNION ALL

SELECT
    'T100 staging without lineage link',
    COUNT(*)
FROM stg.t100_raw s
WHERE NOT EXISTS (
    SELECT 1
    FROM etl.traffic_source_link l
    WHERE l.source_file = s.source_file
      AND l.source_row_number = s.source_row_number
)

UNION ALL

SELECT
    'T100 orphan traffic link',
    COUNT(*)
FROM etl.traffic_source_link l
WHERE NOT EXISTS (
    SELECT 1
    FROM dw.fact_traffic f
    WHERE f.traffic_key = l.traffic_key
);

-- 05. Ingestion audit: reconcile staging rows per source file
-- Expected: 6 files; row_difference = 0; hash_length = 64; all PASS.
-- OTP total: 1645503; T100 total: 108598; combined: 1754101.
-- SHA-256 is checked for format only, not recalculated from CSV files.
WITH staging_summary AS (
    SELECT
        source_file,
        COUNT(*) AS actual_rows
    FROM stg.otp_raw
    GROUP BY source_file

    UNION ALL

    SELECT
        source_file,
        COUNT(*) AS actual_rows
    FROM stg.t100_raw
    GROUP BY source_file
)
SELECT
    l.ingestion_id,
    l.dataset_type,
    l.source_file,
    l.loaded_rows,
    s.actual_rows AS staging_rows,
    l.loaded_rows - s.actual_rows AS row_difference,
    LENGTH(TRIM(l.source_sha256)) AS hash_length,
    l.loaded_at,
    CASE
        WHEN l.loaded_rows = s.actual_rows
         AND TRIM(l.source_sha256) ~ '^[0-9a-fA-F]{64}$'
         AND l.loaded_at IS NOT NULL
        THEN 'PASS'
        ELSE 'FAIL'
    END AS audit_status
FROM etl.ingestion_file_log l
FULL OUTER JOIN staging_summary s
    ON l.source_file = s.source_file
ORDER BY
    l.dataset_type,
    l.source_file;

-- 06. OTP sample: five American Airlines facts in January 2025
-- Expected: five rows with matching source and staging row numbers.
-- Observed sample: flight_key 173417-173421, source rows 2-6.
-- Surrogate keys may differ if the warehouse is rebuilt.
SELECT
    f.flight_key,
    f.month_key,
    f.reporting_airline_code,
    f.flight_number,
    f.arrival_delay_minutes,
    f.source_file,
    f.source_row_number,
    s.source_row_number AS staging_row_number,
    l.ingestion_id,
    l.source_sha256,
    l.loaded_at AS ingestion_timestamp,
    f.loaded_at AS fact_loaded_at
FROM dw.fact_flight f
JOIN stg.otp_raw s
    ON f.source_file = s.source_file
   AND f.source_row_number = s.source_row_number
JOIN etl.ingestion_file_log l
    ON f.source_file = l.source_file
WHERE f.reporting_airline_code = 'AA'
  AND f.month_key = 202501
ORDER BY f.flight_key
LIMIT 5;

-- 07. T100 sample: one fact with multiple contributing source rows
-- Expected: one traffic_key, matching source/staging row identities,
-- and result row count equal to source_row_count.
-- Observed sample: traffic_key 22859, source rows 4303, 4305, 35415.
-- passengers = 30909; seats = 35592 (fact values, not recalculated here).
-- Surrogate keys may differ if the warehouse is rebuilt.
WITH sample_fact AS (
    SELECT *
    FROM dw.fact_traffic
    WHERE source_row_count > 1
    ORDER BY source_row_count DESC, traffic_key
    LIMIT 1
)
SELECT
    f.traffic_key,
    f.month_key,
    f.airline_key,
    f.route_key,
    f.aircraft_key,
    f.service_class_key,
    f.source_row_count,
    f.passengers AS aggregated_passengers,
    f.seats AS aggregated_seats,
    l.source_file,
    l.source_row_number,
    s.source_row_number AS staging_row_number,
    i.ingestion_id,
    i.loaded_at AS ingestion_timestamp,
    l.linked_at,
    f.loaded_at AS fact_loaded_at
FROM sample_fact f
JOIN etl.traffic_source_link l
    ON f.traffic_key = l.traffic_key
JOIN stg.t100_raw s
    ON l.source_file = s.source_file
   AND l.source_row_number = s.source_row_number
JOIN etl.ingestion_file_log i
    ON l.source_file = i.source_file
ORDER BY
    l.source_file,
    l.source_row_number;

COMMIT;

-- End of standalone lineage and audit validation.
-- Limitations: source identity checks are not full attribute reconciliation;
-- this script does not validate CSV bytes or Neon serving snapshot freshness.
