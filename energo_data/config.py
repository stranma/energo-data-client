"""Configuration management for client."""

import os
from pathlib import Path
from typing import Any

import yaml


class Config:
    """Client configuration manager."""

    DEFAULT_CONFIG_PATH = Path.home() / ".energo-data" / "config.yml"

    def __init__(self, config_path: Path | None = None) -> None:
        """Initialize configuration.

        Args:
            config_path: Optional path to config file
        """
        self.config_path = config_path or self.DEFAULT_CONFIG_PATH
        self._config: dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load configuration from file."""
        if self.config_path.exists():
            with open(self.config_path) as f:
                self._config = yaml.safe_load(f) or {}

    def save(self) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, "w") as f:
            yaml.dump(self._config, f)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value
        """
        # Check environment variable first
        env_key = f"ENERGO_{key.upper()}"
        env_value = os.environ.get(env_key)
        if env_value:
            return env_value

        # Check config file
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set configuration value.

        Args:
            key: Configuration key
            value: Configuration value
        """
        self._config[key] = value
        self.save()
