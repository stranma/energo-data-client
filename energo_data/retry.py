"""Retry logic for handling rate limits."""

import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:
    from energo_data.client import EnergoDataClient

logger = logging.getLogger(__name__)


class RetryHandler:
    """Handle rate limit responses by splitting requests."""

    def __init__(self, client: "EnergoDataClient") -> None:
        """Initialize handler.

        Args:
            client: EnergoDataClient instance
        """
        self.client = client

    def fetch_with_retry(
        self, dataset: str, start_date: str, end_date: str, format: str
    ) -> pd.DataFrame | dict[str, Any]:
        """Fetch data, automatically splitting if rate limited.

        Args:
            dataset: Dataset name
            start_date: Start date (ISO string)
            end_date: End date (ISO string)
            format: Response format

        Returns:
            Combined data from all chunks
        """
        # Try initial request to get rate limit info
        params = {
            "dataset": dataset,
            "start": start_date,
            "end": end_date,
            "format": "json",
        }

        import requests

        response = requests.get(self.client.endpoint, params=params, timeout=self.client.timeout)

        if response.status_code != 429:
            # Not rate limited, return normally
            response.raise_for_status()
            if format == "dataframe":
                return pd.DataFrame(response.json())
            return response.json()

        # Parse rate limit response
        limit_info = response.json()
        max_dates = limit_info.get("max_dates_per_request", 365)

        logger.info(
            f"Splitting request into chunks of max {max_dates} dates: {limit_info['suggestion']}"
        )

        # Calculate date chunks
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
        chunks = self._calculate_chunks(start_dt, end_dt, max_dates)

        logger.info(f"Fetching {len(chunks)} chunks...")

        # Fetch each chunk
        dfs: list[pd.DataFrame] = []
        for i, (chunk_start, chunk_end) in enumerate(chunks, 1):
            logger.info(f"Fetching chunk {i}/{len(chunks)}: {chunk_start} to {chunk_end}")

            chunk_params = {
                "dataset": dataset,
                "start": chunk_start.date().isoformat(),
                "end": chunk_end.date().isoformat(),
                "format": "json",
            }

            chunk_response = requests.get(
                self.client.endpoint, params=chunk_params, timeout=self.client.timeout
            )
            chunk_response.raise_for_status()

            chunk_data = chunk_response.json()
            dfs.append(pd.DataFrame(chunk_data))

        # Combine results
        combined_df = pd.concat(dfs, ignore_index=True)
        logger.info(f"Combined {len(dfs)} chunks into {len(combined_df)} records")

        if format == "dataframe":
            return combined_df
        else:
            # Convert back to requested format
            return combined_df.to_dict(orient="records")

    def _calculate_chunks(
        self, start_date: datetime, end_date: datetime, max_days: int
    ) -> list[tuple[datetime, datetime]]:
        """Calculate date chunks.

        Args:
            start_date: Start date
            end_date: End date
            max_days: Maximum days per chunk

        Returns:
            List of (chunk_start, chunk_end) tuples
        """
        chunks: list[tuple[datetime, datetime]] = []
        current = start_date

        while current <= end_date:
            chunk_end = min(current + timedelta(days=max_days - 1), end_date)
            chunks.append((current, chunk_end))
            current = chunk_end + timedelta(days=1)

        return chunks
