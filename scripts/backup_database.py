
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

from run_pipeline import (
    build_env,
    setup_logging,
    run_step,
)

# ============================================================
# 1. KONFIGURASI BACKUP
# ============================================================

BACKUP_DIR = Path.home() / "ReiNusa_Backups"

PG_DUMP = Path(
    r"C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"
)

PG_RESTORE = Path(
    r"C:\Program Files\PostgreSQL\18\bin\pg_restore.exe"
)


# ============================================================
# 2. PROSES BACKUP
# ============================================================

def main():
    log_file = setup_logging()
    started = time.monotonic()
    partial_file = None

    logging.info("=" * 60)
    logging.info("REINUSA AVIATION INTELLIGENCE")
    logging.info("DATABASE BACKUP")
    logging.info("=" * 60)

    try:
        env = build_env()

        if env["PGDATABASE"] != "reinusa_bi":
            raise ValueError("Target backup harus reinusa_bi")

        if env["PGHOST"] not in (
            "localhost", "127.0.0.1", "::1"
        ):
            raise ValueError("Backup hanya untuk database lokal")

        for executable in (PG_DUMP, PG_RESTORE):
            if not executable.is_file():
                raise FileNotFoundError(executable)

        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        backup_file = (
            BACKUP_DIR / f"reinusa_bi_{timestamp}.dump"
        )

        partial_file = backup_file.with_suffix(".dump.partial")

        # Membuat backup database
        run_step(
            "PostgreSQL Database Backup",
            [
                str(PG_DUMP),
                "-w",
                "--format=custom",
                "--compress=6",
                "--file", str(partial_file),
            ],
            env,
        )

        if not partial_file.is_file():
            raise FileNotFoundError("File backup tidak ditemukan")

        if partial_file.stat().st_size == 0:
            raise RuntimeError("File backup kosong")

        # Memeriksa struktur archive backup
        run_step(
            "Backup Archive Verification",
            [
                str(PG_RESTORE),
                "--list",
                str(partial_file),
            ],
            env,
        )

        # Finalisasi setelah verifikasi berhasil
        partial_file.rename(backup_file)

        size_mb = backup_file.stat().st_size / (1024 ** 2)

        logging.info("Backup file: %s", backup_file)
        logging.info("Backup size: %.2f MiB", size_mb)
        logging.info("BACKUP SUCCESS")

        return 0

    except Exception:
        logging.exception("BACKUP FAILED")

        if partial_file and partial_file.exists():
            logging.warning(
                "Backup tidak lengkap: %s", partial_file
            )

        return 1

    finally:
        logging.info(
            "Total durasi: %.2f detik",
            time.monotonic() - started,
        )
        logging.info("Log file: %s", log_file)


if __name__ == "__main__":
    sys.exit(main())
