
"""ReiNusa BI - PostgreSQL local connection test."""

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")


def main():
    try:
        with psycopg.connect(
            host=os.getenv("PGHOST", "localhost"),
            port=os.getenv("PGPORT", "5432"),
            dbname=os.getenv("PGDATABASE", "reinusa_bi"),
            user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD", ""),
            connect_timeout=10,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT current_database(), current_user"
                )
                database, user = cur.fetchone()

                print("KONEKSI BERHASIL!")
                print(f"Database : {database}")
                print(f"User     : {user}")

        return 0

    except Exception as exc:
        print("KONEKSI GAGAL!", file=sys.stderr)
        print(f"Error: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
