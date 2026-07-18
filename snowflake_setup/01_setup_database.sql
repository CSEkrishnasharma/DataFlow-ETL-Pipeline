-- =========================================================
-- 01_setup_database.sql
-- Run once as ACCOUNTADMIN (or a role with CREATE privileges).
-- Sets up the warehouse, database, schemas, role, and grants.
-- =========================================================

-- Warehouse: XS is plenty for this data volume.
-- AUTO_SUSPEND after 60s idle keeps costs near zero between runs —
-- this matters in real production use, and it's worth calling out
-- explicitly since Snowflake bills by warehouse-second.
CREATE WAREHOUSE IF NOT EXISTS ETL_WH
    WITH WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = 'Warehouse for the stock ETL pipeline';

CREATE DATABASE IF NOT EXISTS STOCK_PIPELINE
    COMMENT = 'Stock market ETL pipeline: raw -> staging -> intermediate -> marts';

USE DATABASE STOCK_PIPELINE;

-- Layered schema design mirrors the medallion architecture (bronze/silver/gold)
CREATE SCHEMA IF NOT EXISTS RAW          COMMENT = 'Untouched API payloads, VARIANT columns';
CREATE SCHEMA IF NOT EXISTS STAGING      COMMENT = 'Flattened, typed, deduped (dbt staging models)';
CREATE SCHEMA IF NOT EXISTS INTERMEDIATE COMMENT = 'Joins, derived calcs (dbt intermediate models)';
CREATE SCHEMA IF NOT EXISTS MARTS        COMMENT = 'Analytics-ready fact tables (dbt marts)';

-- Dedicated role for the pipeline, following least-privilege rather than
-- running everything as ACCOUNTADMIN/SYSADMIN.
CREATE ROLE IF NOT EXISTS TRANSFORM_ROLE
    COMMENT = 'Role used by the extractor, dbt, and Airflow to run this pipeline';

GRANT USAGE ON WAREHOUSE ETL_WH TO ROLE TRANSFORM_ROLE;
GRANT USAGE ON DATABASE STOCK_PIPELINE TO ROLE TRANSFORM_ROLE;
GRANT ALL ON SCHEMA RAW TO ROLE TRANSFORM_ROLE;
GRANT ALL ON SCHEMA STAGING TO ROLE TRANSFORM_ROLE;
GRANT ALL ON SCHEMA INTERMEDIATE TO ROLE TRANSFORM_ROLE;
GRANT ALL ON SCHEMA MARTS TO ROLE TRANSFORM_ROLE;

-- Grant this role to your user (replace with your actual username):
-- GRANT ROLE TRANSFORM_ROLE TO USER <your_username>;
