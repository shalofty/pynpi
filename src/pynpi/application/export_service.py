"""Service for exporting validation results."""

import logging
from pathlib import Path
from typing import List

from ..domain.models import ValidationResult
from ..infrastructure.io_csv import export_validation_results_csv
from ..infrastructure.io_excel import (
    export_enrollment_workbook,
    export_validation_results_excel,
)

logger = logging.getLogger(__name__)


class ExportService:
    """Service for exporting validation results to various formats."""

    @staticmethod
    def export_results(
        file_path: str,
        results: List[ValidationResult],
        format: str = "auto",
    ) -> None:
        """
        Export validation results to file.

        Args:
            file_path: Path to output file
            results: List of ValidationResult objects
            format: Export format ('csv', 'excel', or 'auto' to detect from extension)
        """
        file_path_obj = Path(file_path)
        suffix = file_path_obj.suffix.lower()

        # Auto-detect format if needed
        if format == "auto":
            if suffix == ".csv":
                format = "csv"
            elif suffix in [".xlsx", ".xls"]:
                format = "excel"
            else:
                # Default to CSV
                format = "csv"
                file_path = str(file_path_obj.with_suffix(".csv"))

        # Export based on format
        if format == "csv":
            export_validation_results_csv(file_path, results)
        elif format == "excel":
            export_validation_results_excel(file_path, results)
        else:
            raise ValueError(f"Unsupported export format: {format}")

        logger.info(f"Exported {len(results)} results to {file_path}")

    @staticmethod
    def export_enrollment_workbook(
        file_path: str,
        results: List[ValidationResult],
        *,
        include_mismatch_detail: bool = True,
        freeze_header_row: bool = True,
    ) -> None:
        """Write multi-sheet Excel for enrollment-style review."""
        export_enrollment_workbook(
            file_path,
            results,
            include_mismatch_detail=include_mismatch_detail,
            freeze_header_row=freeze_header_row,
        )
        logger.info("Exported enrollment workbook with %s rows", len(results))
