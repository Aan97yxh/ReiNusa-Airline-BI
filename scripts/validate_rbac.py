
"""Validate Neon dashboard role and serving table privileges."""

import sys
from pathlib import Path

import psycopg
from dotenv import dotenv_values


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG = dotenv_values(ROOT_DIR / ".env")

EXPECTED_ROLE = "reinusa_dashboard"

EXPECTED_TABLES = {
    "dw.dim_airline",
    "dw.dim_airport",
    "mart.v_otp_monthly",
    "mart.v_otp_daily",
    "mart.v_delay_cause_monthly",
    "mart.v_traffic_monthly",
    "mart.v_traffic_passenger_monthly",
    "mart.v_airline_route_monthly_otp",
    "mart.v_airline_route_monthly_traffic",
    "mart.v_otp_calendar_airline",
    "mart.v_otp_hourly_airline",
    "mart.v_traffic_capacity_breakdown",
}


def main():
    url = CONFIG.get("NEON_READONLY_URL")

    if not url:
        print("FAIL: NEON_READONLY_URL is not configured.")
        return 1

    print("=" * 85)
    print("REINUSA - NEON RBAC VALIDATION")
    print("=" * 85)

    try:
        with psycopg.connect(
            url, connect_timeout=15
        ) as conn:
            with conn.cursor() as cur:

                cur.execute("SET TRANSACTION READ ONLY")

                # 1. Verify database identity
                cur.execute("""
                    SELECT current_user, current_database()
                """)

                role, database = cur.fetchone()

                print(f"Database : {database}")
                print(f"Role     : {role}")

                role_ok = role == EXPECTED_ROLE

                # 2. Verify encrypted client connection
                ssl_ok = bool(conn.pgconn.ssl_in_use)

                print(f"Client SSL/TLS : {ssl_ok}")
                print(f"SSL mode       : {conn.info.parameter_status('sslmode') or conn.info.get_parameters().get('sslmode', 'default')}")

                # 3. Verify database privileges
                cur.execute("""
                    SELECT
                        has_database_privilege(
                            current_user,
                            current_database(),
                            'CONNECT'
                        ),
                        has_database_privilege(
                            current_user,
                            current_database(),
                            'CREATE'
                        )
                """)

                connect_ok, db_create = cur.fetchone()

                print(f"CONNECT  : {connect_ok}")
                print(f"CREATE DB objects : {db_create}")

                # 4. Verify schema privileges
                print("\nSCHEMA PRIVILEGES")
                print("-" * 85)

                cur.execute("""
                    SELECT
                        nspname,
                        has_schema_privilege(
                            current_user, oid, 'USAGE'
                        ),
                        has_schema_privilege(
                            current_user, oid, 'CREATE'
                        )
                    FROM pg_namespace
                    WHERE nspname IN ('dw', 'mart')
                    ORDER BY nspname
                """)

                schemas = cur.fetchall()

                for schema, usage, create in schemas:
                    print(
                        f"{schema:<10} "
                        f"USAGE={usage} CREATE={create}"
                    )

                schema_ok = (
                    {row[0] for row in schemas} == {"dw", "mart"}
                    and all(
                        usage and not create
                        for _, usage, create in schemas
                    )
                )

                # 5. Verify serving table privileges
                cur.execute("""
                    SELECT
                        n.nspname || '.' || c.relname,
                        has_table_privilege(
                            current_user, c.oid, 'SELECT'
                        ),
                        has_table_privilege(
                            current_user, c.oid, 'INSERT'
                        ),
                        has_table_privilege(
                            current_user, c.oid, 'UPDATE'
                        ),
                        has_table_privilege(
                            current_user, c.oid, 'DELETE'
                        ),
                        has_table_privilege(
                            current_user, c.oid, 'TRUNCATE'
                        )
                    FROM pg_class c
                    JOIN pg_namespace n
                        ON n.oid = c.relnamespace
                    WHERE n.nspname IN ('dw', 'mart')
                      AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
                    ORDER BY n.nspname, c.relname
                """)

                tables = cur.fetchall()

                print("\nTABLE PRIVILEGES")
                print("-" * 85)

                table_ok = True
                found = set()

                for name, select, insert, update, delete, truncate in tables:
                    found.add(name)

                    passed = (
                        select
                        and not insert
                        and not update
                        and not delete
                        and not truncate
                    )

                    table_ok = table_ok and passed

                    status = "PASS" if passed else "FAIL"

                    print(
                        f"{name:<45} "
                        f"S={int(select)} "
                        f"I={int(insert)} "
                        f"U={int(update)} "
                        f"D={int(delete)} "
                        f"T={int(truncate)} "
                        f"{status}"
                    )

                coverage_ok = EXPECTED_TABLES.issubset(found)

                print(f"\nObjects checked : {len(tables)}")
                print(f"Missing objects : {EXPECTED_TABLES - found}")

                # 6. Final validation result
                checks = {
                    "Expected role": role_ok,
                    "SSL connection": ssl_ok,
                    "Database privileges": connect_ok and not db_create,
                    "Schema privileges": schema_ok,
                    "Table privileges": table_ok,
                    "Serving coverage": coverage_ok,
                }

                print("\nVALIDATION SUMMARY")
                print("-" * 85)

                for name, passed in checks.items():
                    print(
                        f"{name:<30} "
                        f"{'PASS' if passed else 'FAIL'}"
                    )

                success = all(checks.values())

                print("=" * 85)
                print(
                    "ALL RBAC CHECKS PASSED"
                    if success
                    else "RBAC VALIDATION FAILED"
                )
                print("=" * 85)

                return 0 if success else 1

    except Exception as exc:
        # Avoid exposing database connection credentials.
        print(f"ERROR: {type(exc).__name__}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
