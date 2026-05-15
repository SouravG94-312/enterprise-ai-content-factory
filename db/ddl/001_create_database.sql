-- Run this script while connected to a maintenance database such as postgres.
-- psql example:
--   psql -U postgres -d postgres -f backend/db/ddl/001_create_database.sql

SELECT 'CREATE DATABASE personal_branding_os'
WHERE NOT EXISTS (
    SELECT 1
    FROM pg_database
    WHERE datname = 'personal_branding_os'
)\gexec
