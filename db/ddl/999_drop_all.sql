-- Destructive rollback script.
-- Run from a maintenance database such as postgres if you want to drop the database.
-- psql example:
--   psql -U postgres -d postgres -f backend/db/ddl/999_drop_all.sql

\connect postgres

SELECT pg_terminate_backend(pid)
FROM pg_stat_activity
WHERE datname = 'personal_branding_os'
  AND pid <> pg_backend_pid();

DROP DATABASE IF EXISTS personal_branding_os;
