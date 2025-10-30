# Energo Data Client

Python client for Energo Data - on-demand energy time-series data.

## Installation

```bash
# Basic installation (JSON/CSV support)
uv add energo-data
# or: pip install energo-data

# With Parquet support
uv add energo-data --optional parquet
# or: pip install energo-data[parquet]
```

## Configuration

```bash
# Set Lambda endpoint
energo-data config set endpoint https://your-lambda-url.lambda-url.us-east-1.on.aws/

# Set API key (required for authentication)
energo-data config set api_key ek_your-api-key
```

Configuration is stored in `~/.energo-data/config.yml`. Alternatively, use environment variables:
```bash
export ENERGO_ENDPOINT=https://your-lambda-url.lambda-url.us-east-1.on.aws/
export ENERGO_API_KEY=ek_your-api-key
```

## Usage

### CLI

```bash
# Fetch as JSON (default)
energo-data fetch --dataset day_ahead_prices --start 2024-01-01 --end 2024-12-31 --format json

# Export as CSV
energo-data fetch --dataset day_ahead_prices --start 2024-01-01 --end 2024-12-31 --format csv --output data.csv

# Export as Parquet (requires pyarrow)
energo-data fetch --dataset day_ahead_prices --start 2024-01-01 --end 2024-12-31 --format parquet --output data.parquet

# Get presigned URL for large datasets
energo-data fetch --dataset day_ahead_prices --start 2020-01-01 --end 2024-12-31 --format presigned_url

# With auto-retry for rate-limited requests
energo-data fetch --dataset day_ahead_prices --start 2020-01-01 --end 2024-12-31 --auto-retry
```

### Python API

```python
from energo_data import EnergoDataClient

# Initialize client (reads from config if not provided)
client = EnergoDataClient()

# Or provide credentials explicitly
client = EnergoDataClient(
    endpoint="https://your-lambda-url...",
    api_key="ek_your-api-key"
)

# Fetch data as DataFrame
df = client.get_data(
    dataset="day_ahead_prices",
    start_date="2024-01-01",
    end_date="2024-12-31",
)

print(df.head())

# With auto-retry
df = client.get_data(
    dataset="day_ahead_prices",
    start_date="2020-01-01",
    end_date="2024-12-31",
    auto_retry=True,
)
```

## Available Datasets

### Currently Implemented
- `day_ahead_prices` - ENTSOE day-ahead electricity prices (Czech Republic)

### Planned (not yet implemented)
- `actual_generation` - ENTSOE actual generation per type
- `cross_border_flows` - ENTSOE cross-border physical flows
- `cz_generation` - ČEPS Czech generation by source
- `cz_consumption` - ČEPS Czech consumption data
- `power_futures` - EEX power futures prices

## Output Formats

- `json` - JSON array (default, works everywhere)
- `csv` - CSV text format
- `parquet` - Binary Parquet format (requires `pyarrow`)
- `presigned_url` - Get S3 download URL for large datasets (recommended for >1 year of data)

## Development

```bash
cd client
uv sync
uv pip install -e .
uv run pytest
```
