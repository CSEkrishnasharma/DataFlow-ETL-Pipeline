"""
Incremental extractor for daily stock prices.

Design notes:
- Idempotent: re-running for a date range that's already been extracted
  overwrites the same file rather than duplicating data.
- Watermark-based: tracks the last successfully extracted date per symbol
  in a small local JSON file, so a scheduled run only pulls new data.
- Output: newline-delimited JSON, one file per (symbol, extraction run),
  ready for a Snowflake external stage + COPY INTO with VARIANT columns.

In production this would write to S3/Azure Blob/GCS instead of local disk —
swap `write_raw_file()` for a boto3/adlfs call and point Snowflake's
external stage at that bucket. Everything else stays the same.
"""
import argparse
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .api_client import AlphaVantageClient
from .config import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _watermark_path(symbol: str) -> Path:
    return Path(config.watermark_dir) / f"{symbol}.json"


def read_watermark(symbol: str) -> Optional[str]:
    path = _watermark_path(symbol)
    if not path.exists():
        return None
    with open(path, "r") as f:
        return json.load(f).get("last_extracted_date")


def write_watermark(symbol: str, last_date: str) -> None:
    path = _watermark_path(symbol)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"last_extracted_date": last_date, "updated_at": datetime.now(timezone.utc).isoformat()}, f)


def write_raw_file(symbol: str, records: list[dict]) -> Path:
    """Writes newline-delimited JSON — the format Snowflake's COPY INTO
    expects for a VARIANT-typed raw table."""
    out_dir = Path(config.raw_landing_dir) / symbol
    out_dir.mkdir(parents=True, exist_ok=True)

    run_ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = out_dir / f"{symbol}_{run_ts}.jsonl"

    with open(out_path, "w") as f:
        for record in records:
            f.write(json.dumps(record) + "\n")

    logger.info("Wrote %s records to %s", len(records), out_path)
    return out_path


def extract_symbol(symbol: str, full_refresh: bool = False) -> Path:
    client = AlphaVantageClient()
    output_size = "full" if full_refresh else "compact"

    logger.info("Fetching %s (output_size=%s)", symbol, output_size)
    payload = client.get_daily_series(symbol, output_size=output_size)

    series = payload["Time Series (Daily)"]
    watermark = None if full_refresh else read_watermark(symbol)

    records = []
    max_date_seen = watermark
    for trade_date, ohlcv in series.items():
        if watermark and trade_date <= watermark:
            continue  # already extracted in a previous run
        records.append({
            "symbol": symbol,
            "trade_date": trade_date,
            "open": float(ohlcv["1. open"]),
            "high": float(ohlcv["2. high"]),
            "low": float(ohlcv["3. low"]),
            "close": float(ohlcv["4. close"]),
            "volume": int(ohlcv["5. volume"]),
            "_extracted_at": datetime.now(timezone.utc).isoformat(),
        })
        if max_date_seen is None or trade_date > max_date_seen:
            max_date_seen = trade_date

    if not records:
        logger.info("No new data for %s since watermark %s", symbol, watermark)
        return Path()

    out_path = write_raw_file(symbol, records)
    write_watermark(symbol, max_date_seen)
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Extract daily stock data from Alpha Vantage")
    parser.add_argument("--symbol", required=True, help="Ticker symbol, e.g. AAPL")
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help="Pull full history and ignore the existing watermark",
    )
    args = parser.parse_args()

    extract_symbol(args.symbol.upper(), full_refresh=args.full_refresh)


if __name__ == "__main__":
    main()
