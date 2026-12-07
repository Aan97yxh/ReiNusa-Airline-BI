"""Import ReiNusa serving CSV snapshots into Neon PostgreSQL.

Run from the BI_Airline project root: python deploy/import_neon.py
Requires NEON_DATABASE_URL in project-root .env.
"""
import csv
import os
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / 'deploy' / 'serving_snapshot'
load_dotenv(ROOT / '.env')

# Numeric columns not listed here remain text; identifiers and flags are explicitly typed.
INTEGER_COLUMNS = set('''airline_key airport_key route_key delay_type_key service_class_key aircraft_key month_key flight_date_key day_of_week_iso scheduled_hour flight_records cancelled_records diverted_records eligible_arrivals on_time_arrivals delayed_15_arrivals count_arr_delay count_positive_arr_delay cause_rows flights_with_positive_cause count_dep_delay traffic_fact_rows source_rows_represented departures_performed departures_scheduled seats passengers freight flagged_fact_rows flagged_source_rows eligible_passengers eligible_seats eligible_passenger_fact_rows rows_passengers_exceed_seats fact_rows eligible_fact_rows passenger_total seat_total flagged_time_rows'''.split())
NUMERIC_COLUMNS = set('''sum_arr_delay_signed_minutes sum_positive_arr_delay_minutes sum_dep_delay_signed sum_dep_delay total_cause_minutes on_time_pct delayed_15_pct cancellation_pct diversion_pct avg_arrival_delay_signed_min avg_positive_delay_min passenger_load_factor_proxy_pct ramp_minutes_raw air_minutes_raw ramp_minutes_unflagged air_minutes_unflagged departures_performed_unflagged'''.split())
# Certain T-100 measures can be fractional in source aggregates; NUMERIC avoids truncation.
NUMERIC_COLUMNS.update('''departures_scheduled departures_performed seats passengers freight fact_rows traffic_fact_rows source_rows_represented flagged_fact_rows flagged_source_rows eligible_passengers eligible_seats eligible_passenger_fact_rows rows_passengers_exceed_seats eligible_fact_rows passenger_total seat_total flagged_time_rows'''.split())
BOOL_COLUMNS = {'is_weekend'}
DATE_COLUMNS = {'full_date'}
EXPECTED = {
    'mart.v_otp_monthly': 3,
    'mart.v_otp_daily': 90,
    'mart.v_delay_cause_monthly': 206,
    'mart.v_traffic_monthly': 3,
    'mart.v_traffic_passenger_monthly': 3,
    'mart.v_airline_route_monthly_otp': 28081,
    'mart.v_airline_route_monthly_traffic': 60640,
    'mart.v_otp_calendar_airline': 1260,
    'mart.v_otp_hourly_airline': 27662,
    'mart.v_traffic_capacity_breakdown': 1342,
    'dw.dim_airline': 103,
    'dw.dim_airport': 987,
}


def column_type(name):
    if name in DATE_COLUMNS:
        return sql.SQL('DATE')
    if name in BOOL_COLUMNS:
        return sql.SQL('BOOLEAN')
    if name in NUMERIC_COLUMNS:
        return sql.SQL('NUMERIC')
    if name in INTEGER_COLUMNS:
        return sql.SQL('BIGINT')
    return sql.SQL('TEXT')


def main():
    url = os.getenv('NEON_DATABASE_URL')
    if not url:
        raise SystemExit('NEON_DATABASE_URL tidak ditemukan di .env')
    if not SNAPSHOT.is_dir():
        raise SystemExit(f'Folder snapshot tidak ditemukan: {SNAPSHOT}')
    prepared = []
    for qualified, expected_count in EXPECTED.items():
        schema, table = qualified.split('.')
        path = SNAPSHOT / f'{schema}__{table}.csv'
        if not path.is_file():
            raise SystemExit(f'CSV tidak ditemukan: {path}')
        with path.open('r', encoding='utf-8-sig', newline='') as file:
            header = next(csv.reader(file), None)
        if not header or len(set(header)) != len(header) or any(not h.isidentifier() for h in header):
            raise SystemExit(f'Header tidak valid: {path}')
        prepared.append((schema, table, path, header, expected_count))

    print('Snapshot siap: 12 file. Membuka koneksi Neon...')
    with psycopg.connect(url, connect_timeout=20) as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT current_database()')
            dbname = cur.fetchone()[0]
            if dbname != 'reinusa_serving':
                raise SystemExit(f'BATAL: database tujuan {dbname!r}, bukan reinusa_serving')
            # Atomic transaction: failure rolls back all tables and data.
            for schema, table, path, header, expected_count in prepared:
                cur.execute(sql.SQL('CREATE SCHEMA IF NOT EXISTS {}').format(sql.Identifier(schema)))
                cur.execute(sql.SQL('SELECT to_regclass(%s)'), (f'{schema}.{table}',))
                if cur.fetchone()[0] is not None:
                    raise SystemExit(f'BATAL: tabel {schema}.{table} sudah ada. Tidak akan menimpa data.')
                definitions = sql.SQL(', ').join(
                    sql.SQL('{} {}').format(sql.Identifier(name), column_type(name)) for name in header
                )
                cur.execute(sql.SQL('CREATE TABLE {}.{} ({})').format(
                    sql.Identifier(schema), sql.Identifier(table), definitions
                ))
                copy_stmt = sql.SQL('COPY {}.{} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL {})').format(
                    sql.Identifier(schema), sql.Identifier(table),
                    sql.SQL(', ').join(map(sql.Identifier, header)), sql.Literal('')
                )
                with path.open('rb') as f, cur.copy(copy_stmt) as copy:
                    while chunk := f.read(1024 * 1024):
                        copy.write(chunk)
                cur.execute(sql.SQL('SELECT COUNT(*) FROM {}.{}').format(sql.Identifier(schema), sql.Identifier(table)))
                actual = cur.fetchone()[0]
                if actual != expected_count:
                    raise ValueError(f'{schema}.{table}: jumlah baris {actual}, diharapkan {expected_count}')
                print(f'OK {schema}.{table}: {actual:,} baris')
        # Commit happens automatically if no exception.
    print('SELESAI: 12 tabel diimpor dan jumlah baris sesuai.')


if __name__ == '__main__':
    main()
