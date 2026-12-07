
-- ============================================
-- REINUSA AIRLINES - DATABASE INITIALIZATION
-- FASE 2: PERSIAPAN SCHEMA
-- ============================================

-- 1. Schema untuk data sumber / staging
CREATE SCHEMA IF NOT EXISTS stg;

-- 2. Schema untuk Data Warehouse
CREATE SCHEMA IF NOT EXISTS dw;

-- 3. Schema untuk logging, audit, dan ETL
CREATE SCHEMA IF NOT EXISTS etl;

-- 4. Schema untuk Data Mart / analytics
CREATE SCHEMA IF NOT EXISTS mart;

-- ============================================
-- VALIDASI SCHEMA
-- ============================================

SELECT
    schema_name
FROM information_schema.schemata
WHERE schema_name IN (
    'stg',
    'dw',
    'etl',
    'mart'
)
ORDER BY schema_name;
