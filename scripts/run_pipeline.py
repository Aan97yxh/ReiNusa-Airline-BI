
import msvcrt
import argparse
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import dotenv_values


# ============================================================
# 1. KONFIGURASI
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT_DIR / "sql"
SCRIPTS_DIR = ROOT_DIR / "scripts"
LOG_DIR = ROOT_DIR / "logs"

PSQL_PATH = Path(
    r"C:\Program Files\PostgreSQL\18\bin\psql.exe"
)

CONFIG = dotenv_values(ROOT_DIR / ".env")


# ============================================================
# 2. URUTAN PIPELINE
# ============================================================

SETUP_SQL = [
    "01_create_schemas.sql.sql",
    "02_create_staging_tables.sql",
    "03_create_ingestion_log.sql",
    "05_create_dimensions.sql",
    "06_create_facts.sql",
]

ETL_SQL = [
    "04_validate_staging.sql",
    "07_preflight_etl_mapping.sql",
    "08_load_calendar_dimensions.sql",
    "09_load_airline_airport_dimensions.sql",
    "10_load_route_aircraft_dimensions.sql",
    "11_preflight_fact_load.sql",
    "11b_validate_otp_status.sql",
    "12_load_fact_flight.sql",
    "13_load_fact_delay.sql",
    "14_load_fact_traffic.sql",
    "15_validate_data_warehouse.sql",
    "16_preflight_kpi_mart.sql",
    "17_create_mart_views.sql",
    "18_validate_mart_views.sql",
    "19_create_temporal_mart.sql",
    "20_validate_airline_comparison.sql",
    "21_create_capacity_mart.sql",
    "22_validate_capacity_mart.sql",
    "23_quality_gate.sql",
]


# ============================================================
# 3. LOGGING
# ============================================================

def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_file = LOG_DIR / f"pipeline_{run_id}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )

    return log_file


# ============================================================
# 4. VALIDASI KONFIGURASI
# ============================================================

def validate_config():
    required = [
        "DATA_DIR",
        "PGHOST",
        "PGPORT",
        "PGDATABASE",
        "PGUSER",
        "PGPASSWORD",
    ]

    missing = [key for key in required if not CONFIG.get(key)]

    if missing:
        raise ValueError(
            f"Konfigurasi .env belum lengkap: {missing}"
        )

    if CONFIG["PGDATABASE"] != "reinusa_bi":
        raise ValueError("Database target harus reinusa_bi")

    if CONFIG["PGHOST"] not in (
        "localhost", "127.0.0.1", "::1"
    ):
        raise ValueError("Pipeline hanya boleh mengakses database lokal")

    if not PSQL_PATH.is_file():
        raise FileNotFoundError("psql.exe tidak ditemukan")

    if not Path(CONFIG["DATA_DIR"]).is_dir():
        raise FileNotFoundError("Folder DATA_DIR tidak ditemukan")

    for filename in SETUP_SQL + ETL_SQL:
        if not (SQL_DIR / filename).is_file():
            raise FileNotFoundError(f"SQL tidak ditemukan: {filename}")

    if not (SCRIPTS_DIR / "ingest_staging.py").is_file():
        raise FileNotFoundError("ingest_staging.py tidak ditemukan")

    logging.info("Validasi konfigurasi berhasil")


def build_env():
    env = os.environ.copy()

    for key in list(env):
        if key.startswith(("PG", "NEON_")):
            env.pop(key)

    for key in (
        "DATA_DIR", "PGHOST", "PGPORT",
        "PGDATABASE", "PGUSER", "PGPASSWORD"
    ):
        env[key] = CONFIG[key]

    env["REINUSA_DB_MODE"] = "local"
    env["PGCLIENTENCODING"] = "UTF8"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env["PGCONNECT_TIMEOUT"] = "15"

    return env


# ============================================================
# 5. EKSEKUSI TAHAPAN
# ============================================================

def run_step(name, command, env):
    started = time.monotonic()

    logging.info("START | %s", name)

    with subprocess.Popen(
        command,
        cwd=ROOT_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
    ) as process:

        for line in process.stdout:
            logging.info("OUTPUT | %s", line.rstrip())

        return_code = process.wait()

    duration = time.monotonic() - started

    if return_code != 0:
        logging.error(
            "FAILED | %s | Exit code: %s | %.2f detik",
            name,
            return_code,
            duration,
        )
        raise RuntimeError(f"Tahapan gagal: {name}")

    logging.info(
        "SUCCESS | %s | %.2f detik",
        name,
        duration,
    )


def run_sql(filename, env):
    command = [
        str(PSQL_PATH),
        "-X",
        "-w",
        "-v", "ON_ERROR_STOP=1",
        "-f", str(SQL_DIR / filename),
    ]

    run_step(filename, command, env)


# ============================================================
# 6. MASTER PIPELINE
# ============================================================

def acquire_pipeline_lock():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    lock_path = LOG_DIR / "pipeline.lock"
    lock_file = lock_path.open("a+b")

    try:
        lock_file.seek(0)
        msvcrt.locking(
            lock_file.fileno(),
            msvcrt.LK_NBLCK,
            1,
        )
        return lock_file

    except OSError:
        lock_file.close()
        raise RuntimeError(
            "Pipeline sedang berjalan atau lock tidak dapat diperoleh."
        )

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validasi konfigurasi dan tampilkan urutan pipeline",
    )

    args = parser.parse_args()
    log_file = setup_logging()
    lock_file = None
    started = time.monotonic()

    logging.info("=" * 60)
    logging.info("REINUSA AVIATION INTELLIGENCE")
    logging.info("MASTER ETL PIPELINE")
    logging.info("=" * 60)

    try:
        validate_config()
        env = build_env()

        if args.dry_run:
            logging.info("DRY RUN - Tidak mengeksekusi ETL")

            for filename in SETUP_SQL:
                logging.info("PLAN | SETUP | %s", filename)

            logging.info(
                "PLAN | INGESTION | ingest_staging.py --only all"
            )

            for filename in ETL_SQL:
                logging.info("PLAN | ETL | %s", filename)

            logging.info("DRY RUN SUCCESS")
            return 0

        lock_file = acquire_pipeline_lock()
        logging.info("LOCK ACQUIRED | Pipeline lock aktif")

        run_step(
            "Database Connection Check",
            [
                str(PSQL_PATH),
                "-X",
                "-w",
                "-v", "ON_ERROR_STOP=1",
                "-c", "SELECT current_database(), current_user;",
            ],
            env,
        )

        for filename in SETUP_SQL:
            run_sql(filename, env)

        run_step(
            "Ingestion OTP dan T100",
            [
                sys.executable,
                str(SCRIPTS_DIR / "ingest_staging.py"),
                "--only", "all",
            ],
            env,
        )

        for filename in ETL_SQL:
            run_sql(filename, env)

        logging.info("PIPELINE SUCCESS")
        return 0

    except Exception:
        logging.exception("PIPELINE FAILED")
        return 1

    finally:
        if lock_file is not None:
            lock_file.close()
            logging.info("LOCK RELEASED | Pipeline lock dilepaskan")

        logging.info(
            "Total durasi: %.2f detik",
            time.monotonic() - started,
        )
        logging.info("Log file: %s", log_file)


if __name__ == "__main__":
    sys.exit(main())
