"""Update checker for version management."""

import logging
from dataclasses import dataclass
from typing import Optional, Tuple

import httpx
from packaging import version

from ..config.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class UpdateInfo:
    """Information about available updates."""

    is_update_available: bool
    current_version: str
    latest_version: Optional[str] = None
    download_url: Optional[str] = None
    release_notes_url: Optional[str] = None
    error_message: Optional[str] = None


class UpdateChecker:
    """Checks for application updates."""

    def __init__(self, settings: Settings, current_version: str):
        """
        Initialize update checker.

        Args:
            settings: Application settings
            current_version: Current application version
        """
        self.settings = settings
        self.current_version = current_version
        self.update_url = settings.update_check_url
        self.timeout = settings.update_check_timeout

    def check_for_updates(self) -> UpdateInfo:
        """
        Check for available updates.

        Returns:
            UpdateInfo with update status
        """
        if not self.update_url:
            return UpdateInfo(
                is_update_available=False,
                current_version=self.current_version,
                error_message="Update check URL not configured",
            )

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(self.update_url)
                response.raise_for_status()
                data = response.json()

                latest_version = data.get("latest_version")
                download_url = data.get("download_url")
                release_notes_url = data.get("release_notes_url")

                if not latest_version:
                    return UpdateInfo(
                        is_update_available=False,
                        current_version=self.current_version,
                        error_message="Update info unavailable",
                    )

                # Compare versions
                try:
                    current_ver = version.parse(self.current_version)
                    latest_ver = version.parse(latest_version)
                    is_update_available = latest_ver > current_ver
                except version.InvalidVersion:
                    logger.warning(
                        f"Invalid version format: current={self.current_version}, latest={latest_version}"
                    )
                    return UpdateInfo(
                        is_update_available=False,
                        current_version=self.current_version,
                        latest_version=latest_version,
                        error_message="Invalid version format",
                    )

                return UpdateInfo(
                    is_update_available=is_update_available,
                    current_version=self.current_version,
                    latest_version=latest_version,
                    download_url=download_url,
                    release_notes_url=release_notes_url,
                )

        except httpx.RequestError as e:
            logger.error(f"Error checking for updates: {e}")
            return UpdateInfo(
                is_update_available=False,
                current_version=self.current_version,
                error_message=f"Could not check for updates: {e}",
            )
        except Exception as e:
            logger.error(f"Unexpected error checking for updates: {e}")
            return UpdateInfo(
                is_update_available=False,
                current_version=self.current_version,
                error_message=f"Unexpected error: {e}",
            )

