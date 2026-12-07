-- ReiNusa Airlines | Fase 2.3 | Jalankan di database reinusa_bi
CREATE SCHEMA IF NOT EXISTS etl;
CREATE TABLE IF NOT EXISTS etl.ingestion_file_log (
    ingestion_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_type TEXT NOT NULL CHECK (dataset_type IN ('OTP', 'T100')),
    source_file TEXT NOT NULL,
    source_sha256 CHAR(64) NOT NULL,
    loaded_rows BIGINT NOT NULL CHECK (loaded_rows >= 0),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_ingestion_file UNIQUE (dataset_type, source_file)
);

-- Verifikasi: hasil awal 0 baris
SELECT COUNT(*) AS loaded_file_count FROM etl.ingestion_file_log;
