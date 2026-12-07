-- ReiNusa Airlines | Fase 3.3 | PostgreSQL: reinusa_bi
-- Galaxy Schema: tiga tabel fakta yang berbagi dimensi.
-- Prasyarat: jalankan 05_create_dimensions.sql terlebih dahulu.
-- Tidak memuat atau mengubah baris staging; tabel fakta mula-mula kosong.
-- PENTING: CREATE TABLE IF NOT EXISTS tidak memigrasikan tabel yang sudah ada.

BEGIN;

-- FACT_FLIGHT: tepat satu baris untuk satu record OTP yang dimuat.
-- Identitas teknis sumber (source_file, source_row_number) menjamin keterlacakan.
CREATE TABLE IF NOT EXISTS dw.fact_flight (
    flight_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL CHECK (source_row_number >= 2),
    -- Natural identifier OTP; kombinasi belum dijadikan UNIQUE karena tidak perlu
    -- memaksakan bahwa flight number + tanggal adalah identitas teknis tunggal.
    reporting_airline_code TEXT,
    flight_number TEXT,
    tail_number TEXT,
    flight_date_key INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
    month_key INTEGER NOT NULL REFERENCES dw.dim_month(month_key),
    airline_key BIGINT NOT NULL REFERENCES dw.dim_airline(airline_key),
    origin_airport_key BIGINT NOT NULL REFERENCES dw.dim_airport(airport_key),
    dest_airport_key BIGINT NOT NULL REFERENCES dw.dim_airport(airport_key),
    route_key BIGINT NOT NULL REFERENCES dw.dim_route(route_key),
    dep_time_of_day_key SMALLINT REFERENCES dw.dim_time_of_day(time_of_day_key),
    arr_time_of_day_key SMALLINT REFERENCES dw.dim_time_of_day(time_of_day_key),
    cancel_reason_key SMALLINT REFERENCES dw.dim_cancel_reason(cancel_reason_key),
    scheduled_departure_hhmm TEXT,
    scheduled_arrival_hhmm TEXT,
    actual_departure_hhmm TEXT,
    actual_arrival_hhmm TEXT,
    -- Delay signed: negatif dapat berarti tiba/berangkat lebih awal.
    departure_delay_minutes NUMERIC(12,2),
    arrival_delay_minutes NUMERIC(12,2),
    departure_delay_positive_minutes NUMERIC(12,2) CHECK (departure_delay_positive_minutes >= 0),
    arrival_delay_positive_minutes NUMERIC(12,2) CHECK (arrival_delay_positive_minutes >= 0),
    arrival_delay_15_flag BOOLEAN,
    departure_delay_15_flag BOOLEAN,
    cancelled BOOLEAN NOT NULL,
    diverted BOOLEAN NOT NULL,
    distance_miles NUMERIC(12,2) CHECK (distance_miles >= 0),
    scheduled_elapsed_minutes NUMERIC(12,2),
    actual_elapsed_minutes NUMERIC(12,2),
    air_time_minutes NUMERIC(12,2),
    flights_count SMALLINT NOT NULL DEFAULT 1 CHECK (flights_count >= 0),
    data_quality_status TEXT NOT NULL DEFAULT 'UNREVIEWED'
        CHECK (data_quality_status IN ('UNREVIEWED','VALID','FLAGGED')),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_fact_flight_source UNIQUE (source_file, source_row_number)
);

-- FACT_DELAY: satu baris per penerbangan dan jenis penyebab positif.
-- Tabel ini menyimpan breakdown penyebab, BUKAN total ArrDelay.
CREATE TABLE IF NOT EXISTS dw.fact_delay (
    delay_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flight_key BIGINT NOT NULL REFERENCES dw.fact_flight(flight_key) ON DELETE CASCADE,
    delay_type_key SMALLINT NOT NULL REFERENCES dw.dim_delay_type(delay_type_key),
    delay_minutes NUMERIC(12,2) NOT NULL CHECK (delay_minutes > 0),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_fact_delay_flight_type UNIQUE (flight_key, delay_type_key)
);

-- FACT_TRAFFIC: satu baris per bulan, maskapai, rute berarah,
-- tipe pesawat, dan kelas layanan dari T-100, SETELAH agregasi tervalidasi.
-- Rute mengidentifikasi asal+tujuan; redundansi airport key tidak diperlukan.
CREATE TABLE IF NOT EXISTS dw.fact_traffic (
    traffic_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    month_key INTEGER NOT NULL REFERENCES dw.dim_month(month_key),
    airline_key BIGINT NOT NULL REFERENCES dw.dim_airline(airline_key),
    route_key BIGINT NOT NULL REFERENCES dw.dim_route(route_key),
    aircraft_key BIGINT NOT NULL REFERENCES dw.dim_aircraft(aircraft_key),
    service_class_key SMALLINT NOT NULL REFERENCES dw.dim_service_class(service_class_key),
    departures_scheduled BIGINT NOT NULL CHECK (departures_scheduled >= 0),
    departures_performed BIGINT NOT NULL CHECK (departures_performed >= 0),
    seats BIGINT NOT NULL CHECK (seats >= 0),
    passengers BIGINT NOT NULL CHECK (passengers >= 0),
    freight BIGINT NOT NULL CHECK (freight >= 0),
    distance_miles INTEGER NOT NULL CHECK (distance_miles >= 0),
    ramp_to_ramp_minutes BIGINT NOT NULL CHECK (ramp_to_ramp_minutes >= 0),
    air_time_minutes BIGINT NOT NULL CHECK (air_time_minutes >= 0),
    source_row_count INTEGER NOT NULL CHECK (source_row_count >= 1),
    has_time_anomaly BOOLEAN NOT NULL DEFAULT FALSE,
    anomaly_reason TEXT,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_fact_traffic_grain UNIQUE (
        month_key, airline_key, route_key, aircraft_key, service_class_key
    )
);

-- Indeks untuk query/dashboard dan pemuatan data.
CREATE INDEX IF NOT EXISTS ix_fact_flight_month_airline
    ON dw.fact_flight (month_key, airline_key);
CREATE INDEX IF NOT EXISTS ix_fact_flight_date_route
    ON dw.fact_flight (flight_date_key, route_key);
CREATE INDEX IF NOT EXISTS ix_fact_flight_origin
    ON dw.fact_flight (origin_airport_key);
CREATE INDEX IF NOT EXISTS ix_fact_flight_dest
    ON dw.fact_flight (dest_airport_key);
CREATE INDEX IF NOT EXISTS ix_fact_delay_type
    ON dw.fact_delay (delay_type_key);
CREATE INDEX IF NOT EXISTS ix_fact_traffic_month_airline
    ON dw.fact_traffic (month_key, airline_key);
CREATE INDEX IF NOT EXISTS ix_fact_traffic_route
    ON dw.fact_traffic (route_key);

COMMIT;

-- Query A: tiga fakta harus ada.
SELECT table_name FROM information_schema.tables
WHERE table_schema='dw' AND table_type='BASE TABLE'
  AND table_name IN ('fact_flight','fact_delay','fact_traffic')
ORDER BY table_name;

-- Query B: ketiganya harus 0 baris sebelum ETL.
SELECT 'fact_flight' AS table_name, COUNT(*) AS total_rows FROM dw.fact_flight
UNION ALL SELECT 'fact_delay', COUNT(*) FROM dw.fact_delay
UNION ALL SELECT 'fact_traffic', COUNT(*) FROM dw.fact_traffic
ORDER BY table_name;

-- Query C: periksa FK dan keunikan yang dibuat pada tabel fakta.
SELECT conrelid::regclass AS table_name,
       conname AS constraint_name,
       CASE contype WHEN 'p' THEN 'PRIMARY KEY'
                    WHEN 'f' THEN 'FOREIGN KEY'
                    WHEN 'u' THEN 'UNIQUE'
                    WHEN 'c' THEN 'CHECK'
                    ELSE contype::text END AS constraint_type
FROM pg_constraint
WHERE conrelid IN (
    'dw.fact_flight'::regclass,
    'dw.fact_delay'::regclass,
    'dw.fact_traffic'::regclass
)
ORDER BY table_name, constraint_type, constraint_name;
