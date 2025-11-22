"""ViewModel for live validation (spreadsheet view)."""

from typing import Dict, List, Optional

from PySide6.QtCore import QObject, Signal

from ...application.batch_service import BatchValidationService
from ...config.settings import Settings
from ...domain.models import ValidationResult


class LiveValidationViewModel(QObject):
    """ViewModel for live validation widget."""

    # Signals
    status_changed = Signal(str)
    progress_changed = Signal(int, int)  # processed, total
    validation_complete = Signal(list)  # List of ValidationResult
    error_occurred = Signal(str)

    def __init__(self, settings: Settings):
        """Initialize the view model."""
        super().__init__()
        self.settings = settings
        self.batch_service = BatchValidationService(settings)
        self.current_results: List[ValidationResult] = []

    def validate_file(
        self, file_path: str, field_mapping: Dict[str, str]
    ) -> None:
        """
        Validate a file of provider records.

        Args:
            file_path: Path to CSV or Excel file
            field_mapping: Dictionary mapping user columns to canonical fields
        """
        self.status_changed.emit("Starting validation...")

        def progress_callback(processed: int, total: int, message: str) -> None:
            self.progress_changed.emit(processed, total)
            self.status_changed.emit(message)

        try:
            results = self.batch_service.validate_file(
                file_path, field_mapping, progress_callback
            )
            self.current_results = results
            self.validation_complete.emit(results)
            self.status_changed.emit(
                f"Validation complete: {len(results)} records processed"
            )
        except Exception as e:
            error_msg = str(e)
            self.error_occurred.emit(error_msg)
            self.status_changed.emit(f"Error: {error_msg}")

