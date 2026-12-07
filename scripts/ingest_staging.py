"""ReiNusa Airlines, Fase 2.3: CSV -> PostgreSQL staging.

Usage:
    python scripts/ingest_staging.py --only t100
    python scripts/ingest_staging.py --only otp
    python scripts/ingest_staging.py --only all

Each file is loaded atomically. An unchanged already-loaded file is skipped;
modified or partially loaded files cause an error instead of silent duplication.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
import time
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_DIR / ".env")

OTP_PREFIX = "On_Time_Reporting_Carrier_On_Time_Performance_(1987_present)_2025_"
T100_PREFIX = "T_T100D_SEGMENT_US_CARRIER_ONLY_"
DATASETS = {
    "otp": ("OTP", "otp_raw", OTP_PREFIX, "Year", "Month", 109),
    "t100": ("T100", "t100_raw", T100_PREFIX, "YEAR", "MONTH", 19),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def db_columns(cur, table: str) -> list[str]:
    cur.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema='stg' AND table_name=%s
           AND column_name NOT IN ('staging_id','source_file','source_row_number','ingested_at')
           ORDER BY ordinal_position""",
        (table,),
    )
    return [r[0] for r in cur.fetchall()]


def connect():
    cfg = {
        "host": os.environ.get("PGHOST", "localhost"),
        "port": os.environ.get("PGPORT", "5432"),
        "dbname": os.environ.get("PGDATABASE", "reinusa_bi"),
        "user": os.environ.get("PGUSER", "postgres"),
        "password": os.environ.get("PGPASSWORD", ""),
        "connect_timeout": 10,
    }
    if cfg["dbname"] != "reinusa_bi":
        raise ValueError("PGDATABASE harus reinusa_bi, periksa .env")
    return psycopg.connect(**cfg)


def load_one(conn, csv_path: Path, dataset: str, table: str,
             year_col: str, month_col: str, expected_columns: int) -> str:
    source_name = csv_path.name
    month = int(csv_path.stem.rsplit("_", 1)[-1])
    digest = sha256_file(csv_path)
    started = time.monotonic()

    # One transaction per file: COPY + audit row must commit together.
    with conn.transaction():
        with conn.cursor() as cur:
            expected = db_columns(cur, table)
            if len(expected) != expected_columns:
                raise ValueError(f"stg.{table}: jumlah kolom bukan {expected_columns}")

            cur.execute(
                sql.SQL("SELECT COUNT(*) FROM stg.{} WHERE source_file=%s").format(sql.Identifier(table)),
                (source_name,),
            )
            existing = cur.fetchone()[0]
            cur.execute(
                """SELECT source_sha256, loaded_rows FROM etl.ingestion_file_log
                   WHERE dataset_type=%s AND source_file=%s""",
                (dataset, source_name),
            )
            previous = cur.fetchone()
            if previous is not None:
                old_hash, old_rows = previous
                if digest == old_hash and existing == old_rows:
                    print(f"SKIP {source_name}: sudah dimuat ({existing:,} baris; checksum cocok)", flush=True)
                    return "skip"
                raise RuntimeError(
                    f"{source_name}: checksum atau jumlah baris berbeda dari audit. "
                    "Jangan timpa staging otomatis; investigasi dulu."
                )
            if existing:
                raise RuntimeError(
                    f"{source_name}: ada {existing:,} baris staging tetapi audit tidak ada. "
                    "Hentikan dan investigasi sebelum mengulang load."
                )

            with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header is None:
                    raise ValueError(f"CSV kosong: {source_name}")
                # OTP's 110th CSV column is the entirely empty Unnamed: 109.
                otp_extra = dataset == "OTP" and len(header) == len(expected) + 1 and header[-1] in ("", "Unnamed: 109")
                selected_header = header[:-1] if otp_extra else header
                if selected_header != expected:
                    raise ValueError(
                        f"Header CSV tidak cocok dengan kolom stg.{table}: {source_name}\n"
                        f"CSV awal={selected_header[:7]}; DB awal={expected[:7]}; "
                        f"CSV jumlah={len(selected_header)}, DB jumlah={len(expected)}"
                    )
                year_idx = selected_header.index(year_col)
                month_idx = selected_header.index(month_col)
                target_cols = ["source_file", "source_row_number", *expected]
                copy_stmt = sql.SQL("COPY stg.{} ({}) FROM STDIN").format(
                    sql.Identifier(table),
                    sql.SQL(", ").join(sql.Identifier(c) for c in target_cols),
                )
                count = 0
                with cur.copy(copy_stmt) as cp:
                    for count, values in enumerate(reader, start=1):
                        if otp_extra:
                            if len(values) != len(header) or values[-1].strip():
                                raise ValueError(f"Kolom OTP tambahan tidak kosong/format rusak: {source_name}, record {count}")
                            values = values[:-1]
                        if len(values) != len(expected):
                            raise ValueError(f"Lebar CSV tidak cocok: {source_name}, record {count}")
                        if values[year_idx].strip() != "2025" or values[month_idx].strip() != str(month):
                            raise ValueError(f"Periode tidak cocok: {source_name}, record {count}")
                        # Blank cells become SQL NULL; nonblank text is preserved as-is.
                        cp.write_row((source_name, count + 1, *(v if v != "" else None for v in values)))
                        if count % 100_000 == 0:
                            print(f"  {source_name}: {count:,} baris disalin...", flush=True)

                cur.execute(
                    """INSERT INTO etl.ingestion_file_log
                       (dataset_type, source_file, source_sha256, loaded_rows)
                       VALUES (%s, %s, %s, %s)""",
                    (dataset, source_name, digest, count),
                )
                print(f"OK {source_name}: {count:,} baris (transaksi siap commit)", flush=True)
    print(f"COMMIT {source_name}: {time.monotonic()-started:.1f} detik", flush=True)
    return "loaded"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["t100", "otp", "all"], default="t100")
    args = parser.parse_args()
    data_dir_raw = os.environ.get("DATA_DIR", "").strip()
    if not data_dir_raw:
        raise ValueError("DATA_DIR kosong. Isi path CSV pada file .env di root proyek")
    data_dir = Path(data_dir_raw)
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Folder DATA_DIR tidak ditemukan: {data_dir}")
    selected = ["t100", "otp"] if args.only == "all" else [args.only]
    targets = []
    for kind in selected:
        dataset, table, prefix, year_col, month_col, n_cols = DATASETS[kind]
        for m in (1, 2, 3):
            path = data_dir / f"{prefix}{m}.csv"
            if not path.is_file():
                raise FileNotFoundError(f"CSV tidak ditemukan: {path}")
            targets.append((path, dataset, table, year_col, month_col, n_cols))
    with connect() as conn:
        for item in targets:
            load_one(conn, *item)
    print("Selesai. Jalankan SQL validasi staging untuk cek jumlah baris.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
