-- init_db.sql
-- Executed by Docker PostgreSQL entrypoint on first container start.
-- Creates the pgvector extension required for embedding storage.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- For trigram text search
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";  -- For gen_random_uuid()
