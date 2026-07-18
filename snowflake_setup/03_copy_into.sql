-- =========================================================
-- 03_copy_into.sql
-- Loads new files from the stage into the raw table.
-- Idempotent: Snowflake's COPY INTO tracks loaded file names by default
-- and will not reload a file it has already ingested (load metadata is
-- kept for 64 days), so this is safe to run repeatedly / on a schedule.
--
-- In local/dev use, first PUT the extractor's output files onto the stage:
--   snowsql -q "PUT file://./data/raw/AAPL/*.jsonl @RAW.STOCK_DATA_STAGE/AAPL/ AUTO_COMPRESS=TRUE"
-- Then run this script (or let the Airflow DAG do both steps).
-- =========================================================

USE ROLE TRANSFORM_ROLE;
USE WAREHOUSE ETL_WH;
USE DATABASE STOCK_PIPELINE;
USE SCHEMA RAW;

COPY INTO RAW.STOCK_PRICES_RAW (raw_data, _file_name)
FROM (
    SELECT
        $1              AS raw_data,
        METADATA$FILENAME AS _file_name
    FROM @RAW.STOCK_DATA_STAGE
)
FILE_FORMAT = (FORMAT_NAME = 'RAW.JSONL_FORMAT')
PATTERN = '.*\\.jsonl(\\.gz)?'
ON_ERROR = 'ABORT_STATEMENT';

-- Quick sanity check after load
SELECT
    raw_data:symbol::STRING     AS symbol,
    raw_data:trade_date::DATE   AS trade_date,
    raw_data:close::FLOAT       AS close,
    _file_name,
    _loaded_at
FROM RAW.STOCK_PRICES_RAW
ORDER BY _loaded_at DESC
LIMIT 10;
