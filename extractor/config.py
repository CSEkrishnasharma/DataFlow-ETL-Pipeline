"""
Central configuration for the extractor, loaded from environment variables.
Keeping all config in one place makes the extractor testable and keeps
secrets out of source code.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    # Alpha Vantage
    alpha_vantage_api_key: str = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    alpha_vantage_base_url: str = "https://www.alphavantage.co/query"

    # Local landing zone (swap for S3 in production — see extract.py comments)
    raw_landing_dir: str = os.getenv("RAW_LANDING_DIR", "./data/raw")
    watermark_dir: str = os.getenv("WATERMARK_DIR", "./data/_watermarks")

    # Snowflake (used by snowflake_setup/03_copy_into.sql and Airflow DAG)
    snowflake_account: str = os.getenv("SNOWFLAKE_ACCOUNT", "")
    snowflake_user: str = os.getenv("SNOWFLAKE_USER", "")
    snowflake_password: str = os.getenv("SNOWFLAKE_PASSWORD", "")
    snowflake_role: str = os.getenv("SNOWFLAKE_ROLE", "TRANSFORM_ROLE")
    snowflake_warehouse: str = os.getenv("SNOWFLAKE_WAREHOUSE", "ETL_WH")
    snowflake_database: str = os.getenv("SNOWFLAKE_DATABASE", "STOCK_PIPELINE")
    snowflake_schema_raw: str = os.getenv("SNOWFLAKE_SCHEMA_RAW", "RAW")

    # Extraction defaults
    request_timeout_seconds: int = 30
    max_retries: int = 3
    retry_backoff_seconds: int = 5


config = Config()
