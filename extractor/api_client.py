"""
Thin, resilient client around the Alpha Vantage TIME_SERIES_DAILY endpoint.

Handles retries with backoff and Alpha Vantage's quirky error payloads
(it returns HTTP 200 even on rate-limit / error responses, so we have to
inspect the body).
"""
import logging
import time
from typing import Any, Dict

import requests

from .config import config

logger = logging.getLogger(__name__)


class AlphaVantageError(Exception):
    """Raised when the API returns an error or rate-limit payload."""


class AlphaVantageClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or config.alpha_vantage_api_key
        if not self.api_key:
            raise ValueError(
                "No Alpha Vantage API key found. Set ALPHA_VANTAGE_API_KEY in .env"
            )

    def get_daily_series(self, symbol: str, output_size: str = "compact") -> Dict[str, Any]:
        """
        Fetch daily OHLCV data for a symbol.

        output_size: 'compact' returns the last 100 data points,
                     'full' returns 20+ years of history (used for full-refresh).
        """
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "outputsize": output_size,
            "apikey": self.api_key,
        }

        last_exception: Exception | None = None
        for attempt in range(1, config.max_retries + 1):
            try:
                response = requests.get(
                    config.alpha_vantage_base_url,
                    params=params,
                    timeout=config.request_timeout_seconds,
                )
                response.raise_for_status()
                payload = response.json()

                if "Error Message" in payload:
                    raise AlphaVantageError(f"API error for {symbol}: {payload['Error Message']}")
                if "Note" in payload:
                    # Rate limit hit — back off and retry
                    raise AlphaVantageError(f"Rate limited: {payload['Note']}")
                if "Time Series (Daily)" not in payload:
                    raise AlphaVantageError(f"Unexpected payload shape for {symbol}: {payload}")

                return payload

            except (requests.RequestException, AlphaVantageError) as exc:
                last_exception = exc
                wait = config.retry_backoff_seconds * attempt
                logger.warning(
                    "Attempt %s/%s failed for %s: %s. Retrying in %ss.",
                    attempt, config.max_retries, symbol, exc, wait,
                )
                time.sleep(wait)

        raise AlphaVantageError(
            f"Failed to fetch {symbol} after {config.max_retries} attempts"
        ) from last_exception
