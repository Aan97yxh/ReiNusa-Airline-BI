#!/usr/bin/env python3
"""ReiNusa serving snapshot: inspect, export, import, verify.

Source: readonly PostgreSQL DW on Windows (BI_Airline/.env).
Target: empty separate DB (e.g. Neon), never the primary reinusa_bi.
Only 10 explicitly allowlisted mart views and 2 dimension tables are copied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SNAPSHOT = ROOT / "deploy" / "serving_snapshot"
OBJECTS = [
    ("mart", "v_otp_monthly"),
    ("mart", "v_otp_daily"),
    ("mart", "v_delay_cause_monthly"),
    ("mart", "v_traffic_monthly"),
    ("mart", "v_traffic_passenger_monthly"),
    ("mart", "v_airline_route_monthly_otp"),
    ("mart", "v_airline_route_monthly_traffic"),
    ("mart", "v_otp_calendar_airline"),
    ("mart", "v_otp_hourly_airline"),
    ("mart", "v_traffic_capacity_breakdown"),
    ("dw", "dim_airline"),
    ("dw", "dim_airport"),
]


def local_params() -> dict:
    load_dotenv(ROOT / ".env", override=False)
    return {
        "host": os.getenv("PGHOST") or os.getenv("DB_HOST") or "localhost",
        "port": int(os.getenv("PGPORT") or os.getenv("DB_PORT") or 5432),
        "dbname": os.getenv("PGDATABASE") or os.getenv("DB_NAME") or "reinusa_bi",
        "user": os.getenv("PGUSER") or os.getenv("DB_USER") or "postgres",
        "password": os.getenv("PGPASSWORD") or os.getenv("DB_PASSWORD") or "",
        "connect_timeout": 15,
    }


def ident(conn: psycopg.Connection, schema: str, table: str) -> str:
    return sql.Identifier(schema, table).as_string(conn)


def get_columns(conn: psycopg.Connection, schema: str, table: str):
    rows = conn.execute(
        """
        SELECT a.attname, pg_catalog.format_type(a.atttypid,a.atttypmod)
        FROM pg_catalog.pg_attribute a
        JOIN pg_catalog.pg_class c ON a.attrelid=c.oid
        JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname=%s AND c.relname=%s AND a.attnum > 0
          AND NOT a.attisdropped AND c.relkind IN ('r','v','m','p')
        ORDER BY a.attnum
        """, (schema, table)
    ).fetchall()
    if not rows:
        raise RuntimeError(f"Objek atau metadata tidak ada: {schema}.{table}")
    return rows


def inspect_source(conn):
    print("AUDIT KETERSEDIAAN SUMBER (hanya membaca metadata)")
    print("=" * 72)
    for schema, table in OBJECTS:
        columns = get_columns(conn, schema, table)
        print(f"OK {schema}.{table:<41} {len(columns):3d} kolom")
    print(f"Selesai. {len(OBJECTS)} objek diperlukan; tidak ada perubahan database.")


def file_details(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            h.update(block)
    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        header = next(reader)
        count = sum(1 for _ in reader)
    return h.hexdigest(), count, header


def validate_manifest(snap_dir: Path):
    manifest_path = snap_dir / "manifest.json"
    if not manifest_path.is_file():
        raise RuntimeError(f"Tidak ada manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    names = {(o["schema"], o["name"]) for o in manifest["objects"]}
    if names != set(OBJECTS) or len(manifest["objects"]) != len(OBJECTS):
        raise RuntimeError("Daftar objek manifest tidak cocok dengan daftar allowlist.")
    for o in manifest["objects"]:
        file = snap_dir / o["file"]
        sha, count, cols = file_details(file)
        if sha != o["sha256"] or count != o["rows"] or cols != [c[0] for c in o["columns"]]:
            raise RuntimeError(f"Checksum, baris, atau header tidak cocok: {file.name}")
    return manifest


def snapshot_export(dest: Path, overwrite: bool):
    dest = dest.resolve()
    if dest in {ROOT.resolve(), Path.cwd().resolve(), dest.parent}:
        raise RuntimeError("Folder snapshot tidak aman.")
    if dest.exists() and not overwrite:
        raise RuntimeError(f"Folder sudah ada: {dest} (gunakan --overwrite jika ingin menimpa snapshot lama)")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="._reinusa_export_", dir=dest.parent) as tmp:
        stage = Path(tmp)
        with psycopg.connect(**local_params()) as conn:
            # All copies observe a consistent snapshot even if ETL is running.
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            origin = conn.execute("SELECT current_database()").fetchone()[0]
            ddl = ["-- ReiNusa serving snapshot: independent tables, not the original DW.\n",
                   "CREATE SCHEMA IF NOT EXISTS mart;\n",
                   "CREATE SCHEMA IF NOT EXISTS dw;\n"]
            entries = []
            for i, (schema, name) in enumerate(OBJECTS, start=1):
                cols = get_columns(conn, schema, name)
                fq = ident(conn, schema, name)
                col_ddl = ", ".join(f"{sql.Identifier(c).as_string(conn)} {t}" for c, t in cols)
                ddl.append(f"CREATE TABLE {fq} ({col_ddl});\n")
                file_name = f"{schema}__{name}.csv"
                path = stage / file_name
                q = sql.SQL("COPY (SELECT * FROM {}) TO STDOUT WITH (FORMAT CSV, HEADER TRUE)").format(
                    sql.Identifier(schema, name)
                )
                with path.open("wb") as out:
                    with conn.cursor() as cur:
                        with cur.copy(q) as cp:
                            for block in cp:
                                out.write(block)
                sha, rows, header = file_details(path)
                if header != [c for c, _ in cols]:
                    raise RuntimeError(f"Header CSV tidak cocok: {file_name}")
                entries.append({"schema": schema, "name": name, "file": file_name,
                                "rows": rows, "bytes": path.stat().st_size,
                                "sha256": sha, "columns": cols})
                print(f"{i:02d}/{len(OBJECTS)} {schema}.{name}: {rows:,} baris; {path.stat().st_size/1048576:.2f} MiB")
        (stage / "schema.sql").write_text("".join(ddl), encoding="utf-8")
        manifest = {"format_version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
                    "source_database": origin, "objects": entries}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        validate_manifest(stage)
        if dest.exists():
            if not dest.is_dir():
                raise RuntimeError(f"Output ada dan bukan folder: {dest}")
            shutil.rmtree(dest)
        # Move completed export only after verification.
        shutil.move(str(stage), str(dest))
    print(f"\nSNAPSHOT SIAP: {dest}")
    print(f"TOTAL CSV: {sum(e['bytes'] for e in entries)/1048576:.2f} MiB")
    print("JANGAN unggah folder snapshot/ atau credential ke GitHub.")


def cloud_url(args):
    if args.env_file:
        load_dotenv(Path(args.env_file), override=False)
    url = os.getenv("SERVING_DATABASE_URL")
    if not url:
        raise RuntimeError("SERVING_DATABASE_URL belum diatur. Gunakan --env-file .env.serving (file pribadi).")
    return url


def validate_cloud_target(conn):
    db, usr = conn.execute("SELECT current_database(), current_user").fetchone()
    if db.lower() == "reinusa_bi":
        raise RuntimeError("DITOLAK: target adalah database utama reinusa_bi. Gunakan database serving yang TERPISAH.")
    print(f"Target DB: {db} | user: {usr} (password tidak ditampilkan)")


def snapshot_import(snap: Path, url: str, replace: bool):
    manifest = validate_manifest(snap)
    with psycopg.connect(url, connect_timeout=20) as conn:
        validate_cloud_target(conn)
        existing = []
        for schema, name in OBJECTS:
            present = conn.execute("SELECT to_regclass(%s)", (f"{schema}.{name}",)).fetchone()[0]
            if present:
                existing.append(f"{schema}.{name}")
        if existing and not replace:
            raise RuntimeError("Objek tujuan sudah ada. Impor dibatalkan (tanpa perubahan). "
                               "Pakai --replace HANYA untuk database serving terpisah yang ingin diperbarui. "
                               f"Objek: {', '.join(existing[:4])}")
        if replace:
            print("Mode REPLACE: hanya 12 objek snapshot yang akan diganti, dalam satu transaksi.")
            for schema, name in reversed(OBJECTS):
                if f"{schema}.{name}" in existing:
                    conn.execute(sql.SQL("DROP TABLE {} ").format(sql.Identifier(schema, name)))
        # One statement per line; avoids driver limitations with multi-statement SQL.
        for statement in (snap / "schema.sql").read_text(encoding="utf-8").splitlines():
            statement = statement.strip()
            if statement and not statement.startswith("--"):
                conn.execute(statement)
        for index, o in enumerate(manifest["objects"], 1):
            fq = sql.Identifier(o["schema"], o["name"])
            with (snap / o["file"]).open("rb") as infile:
                with conn.cursor() as cur:
                    with cur.copy(sql.SQL("COPY {} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)").format(fq)) as cp:
                        for chunk in iter(lambda: infile.read(1024*1024), b""):
                            cp.write(chunk)
            n = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(fq)).fetchone()[0]
            if n != o["rows"]:
                raise RuntimeError(f"Jumlah baris salah {o['schema']}.{o['name']}: {n} != {o['rows']}")
            print(f"{index:02d}/{len(OBJECTS)} OK {o['schema']}.{o['name']}: {n:,}")
        # Single transaction automatically rolls back if anything fails.
    print("Impor selesai. Jalankan 'verify' sebelum memakai dashboard online.")


def snapshot_verify(snap: Path, url: str):
    manifest = validate_manifest(snap)
    with psycopg.connect(url, connect_timeout=20) as conn:
        validate_cloud_target(conn)
        conn.execute("SET TRANSACTION READ ONLY")
        for o in manifest["objects"]:
            fq = sql.Identifier(o["schema"], o["name"])
            count = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(fq)).fetchone()[0]
            if count != o["rows"]:
                raise RuntimeError(f"FAIL {o['schema']}.{o['name']}: cloud {count}, snapshot {o['rows']}")
            print(f"PASS {o['schema']}.{o['name']} -> {count:,} baris")
        otp = conn.execute("SELECT COALESCE(SUM(flight_records),0) FROM mart.v_otp_monthly").fetchone()[0]
        traffic = conn.execute("SELECT COALESCE(SUM(source_rows_represented),0) FROM mart.v_traffic_monthly").fetchone()[0]
        delay = conn.execute("SELECT COALESCE(SUM(cause_rows),0) FROM mart.v_delay_cause_monthly").fetchone()[0]
    print(f"\nKPI AUDIT: OTP={otp:,}; T100 sumber terwakili={traffic:,}; baris penyebab delay={delay:,}")
    print("Untuk data Jan-Mar 2025 target historis: 1,645,503 / 108,598 / 501,698.")
    print("VERIFIKASI SELESAI: 12/12 objek sesuai jumlah baris snapshot.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("audit", help="Periksa kehadiran 12 objek pada PostgreSQL lokal")
    export = sub.add_parser("export", help="Salin agregasi/read-only dims dari database lokal ke CSV snapshot")
    export.add_argument("--output", type=Path, default=DEFAULT_SNAPSHOT)
    export.add_argument("--overwrite", action="store_true")
    for cmd in ("import", "verify"):
        parser = sub.add_parser(cmd, help="Gunakan pada database serving terpisah")
        parser.add_argument("--input", type=Path, default=DEFAULT_SNAPSHOT)
        parser.add_argument("--env-file", type=Path, default=None)
        if cmd == "import":
            parser.add_argument("--replace", action="store_true", help="Timpa tabel serving yang ada; BUKAN DW asli")
    args = p.parse_args()
    try:
        if args.action == "audit":
            with psycopg.connect(**local_params()) as conn:
                conn.execute("SET TRANSACTION READ ONLY")
                inspect_source(conn)
        elif args.action == "export":
            snapshot_export(args.output, args.overwrite)
        elif args.action == "import":
            snapshot_import(args.input, cloud_url(args), args.replace)
        elif args.action == "verify":
            snapshot_verify(args.input, cloud_url(args))
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
