"""CLI interface for Energo Data."""

import logging
from pathlib import Path

import click

from energo_data.client import EnergoDataClient
from energo_data.config import Config

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


@click.group()
def main() -> None:
    """Energo Data CLI - Fetch energy market time-series data."""
    pass


@main.group()
def config() -> None:
    """Manage configuration."""
    pass


@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str) -> None:
    """Set configuration value.

    Example: energo-data config set endpoint https://...
    """
    cfg = Config()
    cfg.set(key, value)
    click.echo(f"Set {key} = {value}")


@config.command("get")
@click.argument("key")
def config_get(key: str) -> None:
    """Get configuration value."""
    cfg = Config()
    value = cfg.get(key)
    if value:
        click.echo(f"{key} = {value}")
    else:
        click.echo(f"{key} not set")


@config.command("show")
def config_show() -> None:
    """Show all configuration."""
    cfg = Config()
    if cfg._config:
        for key, value in cfg._config.items():
            click.echo(f"{key} = {value}")
    else:
        click.echo("No configuration set")


@main.command()
@click.option("--dataset", required=True, help="Dataset name")
@click.option("--start", required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end", required=True, help="End date (YYYY-MM-DD)")
@click.option(
    "--format",
    "format_type",
    default="json",
    type=click.Choice(["json", "csv", "parquet", "presigned_url"]),
    help="Output format",
)
@click.option("--output", type=click.Path(), help="Output file path")
@click.option("--auto-retry", is_flag=True, help="Auto-retry on rate limits")
def fetch(
    dataset: str,
    start: str,
    end: str,
    format_type: str,
    output: str | None,
    auto_retry: bool,
) -> None:
    """Fetch energy data.

    Example: energo-data fetch --dataset day_ahead_prices --start 2024-01-01 --end 2024-12-31
    """
    try:
        client = EnergoDataClient()

        click.echo(f"Fetching {dataset} from {start} to {end}...")

        # Always get DataFrame for json/csv/parquet (convert locally)
        # Only use presigned_url format directly
        result = client.get_data(
            dataset=dataset,
            start_date=start,
            end_date=end,
            format="dataframe" if format_type in ["json", "csv", "parquet"] else format_type,
            auto_retry=auto_retry,
        )

        # Handle output
        if format_type == "json":
            import json

            output_str = json.dumps(result.to_dict(orient="records"), indent=2)
            if output:
                Path(output).write_text(output_str)
                click.echo(f"Saved to {output}")
            else:
                click.echo(output_str)

        elif format_type == "csv":
            output_str = result.to_csv(index=False)
            if output:
                Path(output).write_text(output_str)
                click.echo(f"Saved to {output}")
            else:
                click.echo(output_str)

        elif format_type == "parquet":
            if not output:
                click.echo("Error: --output required for parquet format")
                return
            result.to_parquet(output, compression="zstd", index=False)
            click.echo(f"Saved to {output}")

        elif format_type == "presigned_url":
            click.echo(f"Records: {result['records']}")
            click.echo(f"Download URL: {result['download_url']}")
            click.echo(f"Expires in: {result['expires_in']}s")
            if output:
                Path(output).write_text(result["download_url"])
                click.echo(f"URL saved to {output}")

        click.echo("[OK] Successfully fetched data")

    except Exception as e:
        click.echo(f"[ERROR] {e}", err=True)
        raise click.Abort()


@main.command()
@click.option("--dataset", required=True, help="Dataset name")
@click.option("--start", required=True, help="Start date (YYYY-MM-DD)")
@click.option("--end", required=True, help="End date (YYYY-MM-DD)")
def check(dataset: str, start: str, end: str) -> None:
    """Check what data exists (without fetching).

    Example: energo-data check --dataset day_ahead_prices --start 2024-01-01 --end 2024-12-31
    """
    try:
        client = EnergoDataClient()
        info = client.check_coverage(dataset, start, end)

        click.echo(f"Existing dates: {info['existing_dates']}")
        click.echo(f"Missing dates: {info['missing_dates']}")

    except NotImplementedError:
        click.echo("Check command not yet implemented")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


@main.group()
def list() -> None:
    """List available sources and datasets."""
    pass


@list.command("datasets")
def list_datasets() -> None:
    """List available datasets."""
    try:
        client = EnergoDataClient()
        datasets = client.list_datasets()

        for dataset in datasets:
            click.echo(dataset)

    except NotImplementedError:
        click.echo("List datasets not yet implemented")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
