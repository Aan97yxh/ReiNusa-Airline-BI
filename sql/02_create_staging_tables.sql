
-- ReiNusa Airlines | Fase 2: staging tables (OTP dan T-100, Januari-Maret 2025)
-- Jalankan dalam database reinusa_bi.
-- Staging RAW: setiap atribut sumber disimpan sebagai TEXT agar tidak terjadi konversi prematur.
-- String kosong pada CSV nanti dapat dipetakan menjadi SQL NULL secara eksplisit saat ingestion.
-- source_row_number dihitung dari baris fisik CSV, dimulai dari 2 (baris 1 = header).
-- Kolom CSV OTP "Unnamed: 109" sengaja tidak dimuat: kosong seluruhnya pada hasil profiling.
-- CREATE TABLE IF NOT EXISTS tidak memodifikasi struktur tabel yang sudah ada.

BEGIN;
CREATE SCHEMA IF NOT EXISTS stg;

CREATE TABLE IF NOT EXISTS stg.otp_raw (
    staging_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL CHECK (source_row_number >= 2),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "Year" TEXT,
    "Quarter" TEXT,
    "Month" TEXT,
    "DayofMonth" TEXT,
    "DayOfWeek" TEXT,
    "FlightDate" TEXT,
    "Reporting_Airline" TEXT,
    "DOT_ID_Reporting_Airline" TEXT,
    "IATA_CODE_Reporting_Airline" TEXT,
    "Tail_Number" TEXT,
    "Flight_Number_Reporting_Airline" TEXT,
    "OriginAirportID" TEXT,
    "OriginAirportSeqID" TEXT,
    "OriginCityMarketID" TEXT,
    "Origin" TEXT,
    "OriginCityName" TEXT,
    "OriginState" TEXT,
    "OriginStateFips" TEXT,
    "OriginStateName" TEXT,
    "OriginWac" TEXT,
    "DestAirportID" TEXT,
    "DestAirportSeqID" TEXT,
    "DestCityMarketID" TEXT,
    "Dest" TEXT,
    "DestCityName" TEXT,
    "DestState" TEXT,
    "DestStateFips" TEXT,
    "DestStateName" TEXT,
    "DestWac" TEXT,
    "CRSDepTime" TEXT,
    "DepTime" TEXT,
    "DepDelay" TEXT,
    "DepDelayMinutes" TEXT,
    "DepDel15" TEXT,
    "DepartureDelayGroups" TEXT,
    "DepTimeBlk" TEXT,
    "TaxiOut" TEXT,
    "WheelsOff" TEXT,
    "WheelsOn" TEXT,
    "TaxiIn" TEXT,
    "CRSArrTime" TEXT,
    "ArrTime" TEXT,
    "ArrDelay" TEXT,
    "ArrDelayMinutes" TEXT,
    "ArrDel15" TEXT,
    "ArrivalDelayGroups" TEXT,
    "ArrTimeBlk" TEXT,
    "Cancelled" TEXT,
    "CancellationCode" TEXT,
    "Diverted" TEXT,
    "CRSElapsedTime" TEXT,
    "ActualElapsedTime" TEXT,
    "AirTime" TEXT,
    "Flights" TEXT,
    "Distance" TEXT,
    "DistanceGroup" TEXT,
    "CarrierDelay" TEXT,
    "WeatherDelay" TEXT,
    "NASDelay" TEXT,
    "SecurityDelay" TEXT,
    "LateAircraftDelay" TEXT,
    "FirstDepTime" TEXT,
    "TotalAddGTime" TEXT,
    "LongestAddGTime" TEXT,
    "DivAirportLandings" TEXT,
    "DivReachedDest" TEXT,
    "DivActualElapsedTime" TEXT,
    "DivArrDelay" TEXT,
    "DivDistance" TEXT,
    "Div1Airport" TEXT,
    "Div1AirportID" TEXT,
    "Div1AirportSeqID" TEXT,
    "Div1WheelsOn" TEXT,
    "Div1TotalGTime" TEXT,
    "Div1LongestGTime" TEXT,
    "Div1WheelsOff" TEXT,
    "Div1TailNum" TEXT,
    "Div2Airport" TEXT,
    "Div2AirportID" TEXT,
    "Div2AirportSeqID" TEXT,
    "Div2WheelsOn" TEXT,
    "Div2TotalGTime" TEXT,
    "Div2LongestGTime" TEXT,
    "Div2WheelsOff" TEXT,
    "Div2TailNum" TEXT,
    "Div3Airport" TEXT,
    "Div3AirportID" TEXT,
    "Div3AirportSeqID" TEXT,
    "Div3WheelsOn" TEXT,
    "Div3TotalGTime" TEXT,
    "Div3LongestGTime" TEXT,
    "Div3WheelsOff" TEXT,
    "Div3TailNum" TEXT,
    "Div4Airport" TEXT,
    "Div4AirportID" TEXT,
    "Div4AirportSeqID" TEXT,
    "Div4WheelsOn" TEXT,
    "Div4TotalGTime" TEXT,
    "Div4LongestGTime" TEXT,
    "Div4WheelsOff" TEXT,
    "Div4TailNum" TEXT,
    "Div5Airport" TEXT,
    "Div5AirportID" TEXT,
    "Div5AirportSeqID" TEXT,
    "Div5WheelsOn" TEXT,
    "Div5TotalGTime" TEXT,
    "Div5LongestGTime" TEXT,
    "Div5WheelsOff" TEXT,
    "Div5TailNum" TEXT,
    CONSTRAINT uq_otp_raw_source_row UNIQUE (source_file, source_row_number)
);

CREATE TABLE IF NOT EXISTS stg.t100_raw (
    staging_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file TEXT NOT NULL,
    source_row_number BIGINT NOT NULL CHECK (source_row_number >= 2),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "DEPARTURES_SCHEDULED" TEXT,
    "DEPARTURES_PERFORMED" TEXT,
    "SEATS" TEXT,
    "PASSENGERS" TEXT,
    "FREIGHT" TEXT,
    "DISTANCE" TEXT,
    "RAMP_TO_RAMP" TEXT,
    "AIR_TIME" TEXT,
    "UNIQUE_CARRIER" TEXT,
    "AIRLINE_ID" TEXT,
    "UNIQUE_CARRIER_NAME" TEXT,
    "ORIGIN_AIRPORT_ID" TEXT,
    "ORIGIN" TEXT,
    "DEST_AIRPORT_ID" TEXT,
    "DEST" TEXT,
    "AIRCRAFT_TYPE" TEXT,
    "YEAR" TEXT,
    "MONTH" TEXT,
    "CLASS" TEXT,
    CONSTRAINT uq_t100_raw_source_row UNIQUE (source_file, source_row_number)
);

COMMIT;

-- Verifikasi struktur (hasil yang diharapkan: OTP 109 kolom sumber + 4 metadata = 113;
-- T-100 19 kolom sumber + 4 metadata = 23).
SELECT table_name, COUNT(*) AS total_columns,
       COUNT(*) FILTER (WHERE column_name NOT IN
           ('staging_id','source_file','source_row_number','ingested_at')) AS source_columns
FROM information_schema.columns
WHERE table_schema = 'stg' AND table_name IN ('otp_raw','t100_raw')
GROUP BY table_name
ORDER BY table_name;

-- Validasi kosong sebelum ingestion. Hasil yang diharapkan: keduanya 0.
SELECT 'otp_raw' AS table_name, COUNT(*) AS total_rows FROM stg.otp_raw
UNION ALL
SELECT 't100_raw' AS table_name, COUNT(*) AS total_rows FROM stg.t100_raw;
