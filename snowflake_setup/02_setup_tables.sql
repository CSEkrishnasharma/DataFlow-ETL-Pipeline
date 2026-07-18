-- =========================================================
-- 02_setup_tables.sql
-- Creates the raw landing table, file format, and stage.
-- Run as TRANSFORM_ROLE (or ACCOUNTADMIN) after 01_setup_database.sql.
-- =========================================================

USE ROLE TRANSFORM_ROLE;
USE WAREHOUSE ETL_WH;
USE DATABASE STOCK_PIPELINE;
USE SCHEMA RAW;

-- File format for the newline-delimited JSON files written by the extractor
CREATE FILE FORMAT IF NOT EXISTS RAW.JSONL_FORMAT
    TYPE = 'JSON'
    STRIP_OUTER_ARRAY = FALSE
    COMMENT = 'One JSON object per line, matches extractor output';

-- Internal stage for local/dev use.
-- For production, replace with an external stage pointing at S3/Azure/GCS,
-- e.g.:
--   CREATE STAGE RAW.STOCK_DATA_STAGE
--     URL = 's3://your-bucket/stock-data/'
--     CREDENTIALS = (AWS_KEY_ID = '...' AWS_SECRET_KEY = '...')
--     FILE_FORMAT = RAW.JSONL_FORMAT;
CREATE STAGE IF NOT EXISTS RAW.STOCK_DATA_STAGE
    FILE_FORMAT = RAW.JSONL_FORMAT
    COMMENT = 'Landing stage for extractor output. Swap for external stage in prod.';

-- Raw table: VARIANT column holds the whole JSON record.
-- Flattening happens downstream in dbt staging models — keeping raw data
-- untouched here means we can always replay transformations if logic changes.
CREATE TABLE IF NOT EXISTS RAW.STOCK_PRICES_RAW (
    raw_data     VARIANT,
    _file_name   STRING,
    _loaded_at   TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
)
COMMENT = 'Raw stock price payloads from Alpha Vantage, loaded via COPY INTO';
