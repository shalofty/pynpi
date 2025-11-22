"""ViewModel for batch validation."""

from typing import Dict, List, Optional

from PySide6.QtCore import QObject, Signal

from ...application.batch_service import BatchValidationService
from ...application.export_service import ExportService
from ...config.settings import Settings
from ...domain.models import ValidationResult


class BatchValidationViewModel(QObject):
    """ViewModel for batch validation widget."""

    # Signals
    status_changed = Signal(str)
    progress_changed = Signal(int, int)  # processed, total
    results_changed = Signal(list)  # List of ValidationResult
    error_occurred = Signal(str)

    def __init__(self, settings: Settings):
        """Initialize the view model."""
        super().__init__()
        self.settings = settings
        self.batch_service = BatchValidationService(settings)
        self.export_service = ExportService()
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
            self.results_changed.emit(results)
            self.status_changed.emit(
                f"Validation complete: {len(results)} records processed"
            )
        except Exception as e:
            error_msg = str(e)
            self.error_occurred.emit(error_msg)
            self.status_changed.emit(f"Error: {error_msg}")

    def export_results(self, file_path: str, format: str = "auto") -> None:
        """
        Export validation results to file.

        Args:
            file_path: Path to output file
            format: Export format ('csv', 'excel', or 'auto')
        """
        if not self.current_results:
            self.error_occurred.emit("No results to export")
            return

        try:
            self.export_service.export_results(file_path, self.current_results, format)
            self.status_changed.emit(f"Results exported to {file_path}")
        except Exception as e:
            error_msg = str(e)
            self.error_occurred.emit(error_msg)
            self.status_changed.emit(f"Export error: {error_msg}")

