"""Tests for Energo Data client."""

import json
from datetime import datetime
from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from energo_data.client import EnergoDataClient


@pytest.fixture
def mock_config():
    """Mock config with test endpoint."""
    with patch("energo_data.client.Config") as mock_cfg_cls:
        mock_cfg = Mock()
        mock_cfg.get.return_value = "https://test.lambda-url.us-east-1.on.aws/"
        mock_cfg_cls.return_value = mock_cfg
        yield mock_cfg


@pytest.fixture
def client(mock_config):
    """Create test client."""
    return EnergoDataClient()


@pytest.fixture
def sample_response_data():
    """Sample API response data."""
    return [
        {
            "timestamp": "2024-01-01T00:00:00+00:00",
            "price": 45.0,
            "currency": "EUR",
            "area": "CZ",
            "source": "entsoe",
            "dataset": "day_ahead_prices",
        },
        {
            "timestamp": "2024-01-01T01:00:00+00:00",
            "price": 48.0,
            "currency": "EUR",
            "area": "CZ",
            "source": "entsoe",
            "dataset": "day_ahead_prices",
        },
    ]


def test_client_init_no_endpoint(mock_config):
    """Test client initialization without configured endpoint."""
    mock_config.get.return_value = None

    with pytest.raises(ValueError, match="endpoint not configured"):
        EnergoDataClient()


def test_client_init_with_explicit_endpoint():
    """Test client initialization with explicit endpoint."""
    client = EnergoDataClient(endpoint="https://explicit.example.com/")

    assert client.endpoint == "https://explicit.example.com/"


@patch("energo_data.client.requests.get")
def test_get_data_success(mock_get, client, sample_response_data):
    """Test successful data fetch."""
    # Mock successful response
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = sample_response_data
    mock_get.return_value = mock_response

    df = client.get_data(
        dataset="day_ahead_prices",
        start_date="2024-01-01",
        end_date="2024-01-02",
        format="dataframe",
    )

    # Verify DataFrame
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2
    assert "timestamp" in df.columns
    assert "price" in df.columns

    # Verify API call
    mock_get.assert_called_once()
    call_kwargs = mock_get.call_args[1]
    assert call_kwargs["params"]["dataset"] == "day_ahead_prices"
    assert call_kwargs["params"]["start"] == "2024-01-01"
    assert call_kwargs["params"]["end"] == "2024-01-02"
    assert call_kwargs["params"]["format"] == "json"


@patch("energo_data.client.requests.get")
def test_get_data_with_datetime_objects(mock_get, client, sample_response_data):
    """Test get_data with datetime objects."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = sample_response_data
    mock_get.return_value = mock_response

    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)

    df = client.get_data(
        dataset="day_ahead_prices",
        start_date=start,
        end_date=end,
    )

    # Verify dates were converted to ISO format
    call_kwargs = mock_get.call_args[1]
    assert call_kwargs["params"]["start"] == "2024-01-01"
    assert call_kwargs["params"]["end"] == "2024-01-02"


@patch("energo_data.client.requests.get")
def test_get_data_rate_limit_no_retry(mock_get, client):
    """Test rate limit response without auto-retry."""
    # Mock 429 response
    mock_response = Mock()
    mock_response.status_code = 429
    mock_response.json.return_value = {
        "status": "rate_limit_exceeded",
        "missing_dates": 500,
        "max_dates_per_request": 100,
        "suggestion": "Split into 5 requests",
    }
    mock_get.return_value = mock_response

    with pytest.raises(requests.HTTPError):
        client.get_data(
            dataset="day_ahead_prices",
            start_date="2024-01-01",
            end_date="2025-01-01",
            auto_retry=False,
        )


@patch("energo_data.client.RetryHandler")
@patch("energo_data.client.requests.get")
def test_get_data_rate_limit_with_retry(mock_get, mock_retry_handler_cls, client, sample_response_data):
    """Test rate limit response with auto-retry."""
    # Mock 429 response
    mock_response = Mock()
    mock_response.status_code = 429
    mock_get.return_value = mock_response

    # Mock retry handler
    mock_handler = Mock()
    expected_df = pd.DataFrame(sample_response_data)
    mock_handler.fetch_with_retry.return_value = expected_df
    mock_retry_handler_cls.return_value = mock_handler

    df = client.get_data(
        dataset="day_ahead_prices",
        start_date="2024-01-01",
        end_date="2025-01-01",
        auto_retry=True,
    )

    # Verify retry handler was used
    mock_retry_handler_cls.assert_called_once_with(client)
    mock_handler.fetch_with_retry.assert_called_once()
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2


@patch("energo_data.client.requests.get")
def test_get_data_json_format(mock_get, client, sample_response_data):
    """Test getting data in JSON format."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = sample_response_data
    mock_get.return_value = mock_response

    result = client.get_data(
        dataset="day_ahead_prices",
        start_date="2024-01-01",
        end_date="2024-01-02",
        format="json",
    )

    # Should return the JSON data directly
    assert isinstance(result, list)
    assert len(result) == 2


@patch("energo_data.client.requests.get")
def test_get_data_presigned_url(mock_get, client):
    """Test getting data as presigned URL."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "status": "success",
        "records": 100,
        "download_url": "https://s3.amazonaws.com/bucket/key?signature=...",
        "expires_in": 3600,
    }
    mock_get.return_value = mock_response

    result = client.get_data(
        dataset="day_ahead_prices",
        start_date="2024-01-01",
        end_date="2024-01-02",
        format="presigned_url",
    )

    assert isinstance(result, dict)
    assert "download_url" in result
    assert result["records"] == 100


@patch("energo_data.client.requests.get")
def test_check_coverage_not_implemented(mock_get, client):
    """Test check_coverage raises NotImplementedError."""
    with pytest.raises(NotImplementedError):
        client.check_coverage("day_ahead_prices", "2024-01-01", "2024-01-02")


@patch("energo_data.client.requests.get")
def test_list_datasets_not_implemented(mock_get, client):
    """Test list_datasets raises NotImplementedError."""
    with pytest.raises(NotImplementedError):
        client.list_datasets()


@patch("energo_data.client.requests.get")
def test_get_data_network_error(mock_get, client):
    """Test handling of network errors."""
    mock_get.side_effect = requests.ConnectionError("Network error")

    with pytest.raises(requests.ConnectionError):
        client.get_data(
            dataset="day_ahead_prices",
            start_date="2024-01-01",
            end_date="2024-01-02",
        )


@patch("energo_data.client.requests.get")
def test_get_data_server_error(mock_get, client):
    """Test handling of server errors."""
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.json.return_value = {"status": "error", "error": "Internal server error"}
    mock_get.return_value = mock_response

    with pytest.raises(requests.HTTPError):
        client.get_data(
            dataset="day_ahead_prices",
            start_date="2024-01-01",
            end_date="2024-01-02",
        )
