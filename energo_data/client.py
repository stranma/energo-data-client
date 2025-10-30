"""Main client for Energo Data."""

import logging
from datetime import datetime
from io import BytesIO
from typing import Any

import pandas as pd
import requests

from energo_data.config import Config
from energo_data.retry import RetryHandler

logger = logging.getLogger(__name__)


class EnergoDataClient:
    """Client for fetching energy time-series data."""

    def __init__(
        self,
        endpoint: str | None = None,
        timeout: int = 300,
        config: Config | None = None,
        api_key: str | None = None,
    ) -> None:
        """Initialize client.

        Args:
            endpoint: Lambda Function URL (if None, reads from config)
            timeout: Request timeout in seconds
            config: Configuration object (if None, creates default)
            api_key: API key for authentication (if None, reads from config)
        """
        self.config = config or Config()
        self.endpoint = endpoint or self.config.get("endpoint")
        self.api_key = api_key or self.config.get("api_key")
        self.timeout = timeout

        if not self.endpoint:
            raise ValueError(
                "No endpoint configured. Set via constructor or run: "
                "energo-data config set endpoint <url>"
            )

        if not self.api_key:
            raise ValueError(
                "No API key configured. Set via constructor or run: "
                "energo-data config set api_key <your-key>"
            )

        self.retry_handler = RetryHandler(self)

    def get_data(
        self,
        dataset: str,
        start_date: str | datetime,
        end_date: str | datetime,
        format: str = "dataframe",
        auto_retry: bool = False,
    ) -> pd.DataFrame | dict[str, Any]:
        """Fetch data with intelligent retry handling.

        Args:
            dataset: Dataset name (day_ahead_prices, actual_generation, etc.)
            start_date: Start date (ISO string or datetime)
            end_date: End date (ISO string or datetime)
            format: Response format (dataframe, json, csv, presigned_url)
            auto_retry: Automatically split and retry if rate limited

        Returns:
            DataFrame if format=dataframe, otherwise dict with response

        Raises:
            ValueError: If parameters are invalid
            requests.HTTPError: If request fails
        """
        # Convert dates to ISO strings
        if isinstance(start_date, datetime):
            start_date = start_date.date().isoformat()
        if isinstance(end_date, datetime):
            end_date = end_date.date().isoformat()

        # Build request
        params = {
            "dataset": dataset,
            "start": start_date,
            "end": end_date,
            "format": "json" if format == "dataframe" else format,
        }

        # Add authentication header
        headers = {"X-API-Key": self.api_key}

        # Try request
        response = requests.get(
            self.endpoint, params=params, headers=headers, timeout=self.timeout
        )

        # Handle rate limiting with auto-retry
        if response.status_code == 429 and auto_retry:
            logger.info("Rate limited, using auto-retry to split request")
            return self.retry_handler.fetch_with_retry(
                dataset, start_date, end_date, format
            )

        # Raise for other errors
        response.raise_for_status()

        # Parse response
        if format == "dataframe":
            data = response.json()
            return pd.DataFrame(data)
        elif format == "presigned_url":
            return response.json()
        elif format == "csv":
            return {"csv": response.text}
        elif format == "json":
            return response.json()
        else:
            raise ValueError(f"Unknown format: {format}")

    def check_coverage(
        self, dataset: str, start_date: str | datetime, end_date: str | datetime
    ) -> dict[str, Any]:
        """Check what data exists without fetching.

        Args:
            dataset: Dataset name
            start_date: Start date (ISO string or datetime)
            end_date: End date (ISO string or datetime)

        Returns:
            Dictionary with coverage information
        """
        # TODO: Implement coverage check endpoint
        raise NotImplementedError("Coverage check not yet implemented")

    def list_datasets(self) -> list[str]:
        """List available datasets.

        Returns:
            List of dataset names
        """
        # TODO: Implement datasets list endpoint
        raise NotImplementedError("List datasets not yet implemented")
