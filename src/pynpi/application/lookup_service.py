"""Service for single NPI lookups."""

import logging
from typing import Callable, Optional

from ..config.settings import Settings
from ..domain.exceptions import InvalidNPIError, ProviderNotFoundError
from ..domain.models import ProviderRecord
from ..infrastructure.cache import ProviderCache
from ..infrastructure.nppes_client import NPPESClient

logger = logging.getLogger(__name__)


def validate_npi_format(npi: str) -> bool:
    """
    Validate NPI format (10 digits, optional Luhn check).

    Args:
        npi: NPI string to validate

    Returns:
        True if valid format
    """
    if not npi or len(npi) != 10:
        return False

    if not npi.isdigit():
        return False

    # Optional: Add Luhn algorithm check here if needed
    # For now, just check it's 10 digits
    return True


class LookupService:
    """Service for looking up provider records by NPI."""

    def __init__(
        self,
        settings: Settings,
        nppes_client: Optional[NPPESClient] = None,
        cache: Optional[ProviderCache] = None,
    ):
        """
        Initialize lookup service.

        Args:
            settings: Application settings
            nppes_client: Optional NPPES client (creates one if not provided)
            cache: Optional provider cache (creates one if settings.cache_enabled)
        """
        self.settings = settings
        self.nppes_client = nppes_client or NPPESClient(settings)
        self.cache = None
        if settings.cache_enabled:
            self.cache = cache or ProviderCache(settings.cache_file)

    def lookup_npi(
        self, npi: str, progress_callback: Optional[Callable[[str], None]] = None
    ) -> ProviderRecord:
        """
        Look up a provider by NPI.

        Args:
            npi: 10-digit NPI number
            progress_callback: Optional callback for progress updates

        Returns:
            ProviderRecord with provider information

        Raises:
            InvalidNPIError: If NPI format is invalid
            ProviderNotFoundError: If provider not found
        """
        if progress_callback:
            progress_callback(f"Validating NPI format: {npi}")

        # Validate format
        if not validate_npi_format(npi):
            raise InvalidNPIError(npi, "NPI must be exactly 10 digits")

        # Check cache first
        if self.cache:
            cached_record = self.cache.get(npi)
            if cached_record:
                logger.info(f"Cache hit for NPI: {npi}")
                if progress_callback:
                    progress_callback(f"Found in cache: {npi}")
                return cached_record

        # Fetch from API
        if progress_callback:
            progress_callback(f"Fetching from NPPES API: {npi}")

        try:
            record = self.nppes_client.get_by_npi(npi)

            # Cache the result
            if self.cache:
                self.cache.set(npi, record)

            if progress_callback:
                progress_callback(f"Successfully retrieved: {record.display_name}")

            return record

        except ProviderNotFoundError:
            if progress_callback:
                progress_callback(f"Provider not found: {npi}")
            raise
        except Exception as e:
            logger.error(f"Error looking up NPI {npi}: {e}")
            if progress_callback:
                progress_callback(f"Error: {str(e)}")
            raise

