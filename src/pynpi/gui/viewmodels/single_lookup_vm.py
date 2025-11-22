"""ViewModel for single NPI lookup."""

from typing import Optional

from PySide6.QtCore import QObject, Signal

from ...application.lookup_service import LookupService
from ...config.settings import Settings
from ...domain.models import ProviderRecord


class SingleLookupViewModel(QObject):
    """ViewModel for single NPI lookup widget."""

    # Signals
    status_changed = Signal(str)
    provider_found = Signal(ProviderRecord)
    error_occurred = Signal(str)

    def __init__(self, settings: Settings):
        """Initialize the view model."""
        super().__init__()
        self.settings = settings
        self.lookup_service = LookupService(settings)
        self.current_provider: Optional[ProviderRecord] = None

    def lookup_npi(self, npi: str) -> None:
        """
        Look up a provider by NPI.

        Args:
            npi: NPI number to look up
        """
        self.status_changed.emit(f"Looking up NPI: {npi}...")

        def progress_callback(message: str) -> None:
            self.status_changed.emit(message)

        try:
            provider = self.lookup_service.lookup_npi(npi, progress_callback)
            self.current_provider = provider
            self.provider_found.emit(provider)
            self.status_changed.emit(f"Found: {provider.display_name}")
        except Exception as e:
            error_msg = str(e)
            self.error_occurred.emit(error_msg)
            self.status_changed.emit(f"Error: {error_msg}")

