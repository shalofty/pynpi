"""Application settings and configuration."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Settings:
    """Application settings."""

    # NPPES API settings
    nppes_base_url: str = "https://npiregistry.cms.hhs.gov/api/"
    nppes_api_version: str = "2.1"
    nppes_timeout: float = 30.0

    # Update checker settings
    update_check_url: Optional[str] = None  # Set to your version.json URL or GitHub releases API
    update_check_timeout: float = 5.0

    # Batch processing settings
    max_concurrent_requests: int = 5
    request_delay_seconds: float = 0.1  # Delay between request batches

    # Cache settings
    cache_enabled: bool = True
    cache_file: str = "npi_cache.db"

    # Logging settings
    log_level: str = "INFO"
    log_file: Optional[str] = "pynpi.log"

    @classmethod
    def default(cls) -> "Settings":
        """Return default settings."""
        return cls()

