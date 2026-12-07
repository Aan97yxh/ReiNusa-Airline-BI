-- Jalankan di DB serving Neon SETELAH membuat role LOGIN reinusa_reader
-- lewat Neon Console. Buat password kuat di dashboard Neon, JANGAN di GitHub.
-- Jalankan sebagai owner yang memiliki tabel-tabel snapshot.
-- Database CONNECT is usually granted by default. If revoked, grant it
-- manually using the actual database name (do not put credentials here).
GRANT USAGE ON SCHEMA mart, dw TO reinusa_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA mart, dw TO reinusa_reader;
-- Future refreshed tables (if this user owns the new tables):
ALTER DEFAULT PRIVILEGES IN SCHEMA mart GRANT SELECT ON TABLES TO reinusa_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA dw GRANT SELECT ON TABLES TO reinusa_reader;
-- No INSERT/UPDATE/DELETE/TRUNCATE/CREATE rights are granted to this role.
