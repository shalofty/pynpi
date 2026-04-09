"""Excel (XLSX) import/export functionality."""

import logging
from typing import Dict, List, Optional

import pandas as pd

from ..domain.models import ValidationResult
from .validation_report_rows import (
    build_mismatch_detail_rows,
    build_summary_rows,
    needs_attention_statuses,
)

logger = logging.getLogger(__name__)


def read_excel(file_path: str, sheet_name: Optional[str] = None) -> List[Dict[str, str]]:
    """
    Read Excel file and return list of row dictionaries.

    Args:
        file_path: Path to Excel file
        sheet_name: Optional sheet name. If None, reads first sheet.

    Returns:
        List of dictionaries, one per row
    """
    try:
        df = pd.read_excel(file_path, sheet_name=sheet_name)
        # Convert to list of dicts, handling NaN values
        rows = df.fillna("").to_dict("records")
        # Convert all values to strings
        return [{k: str(v) if v else "" for k, v in row.items()} for row in rows]
    except Exception as e:
        logger.error(f"Error reading Excel file {file_path}: {e}")
        raise


def write_excel(
    file_path: str,
    data: List[Dict[str, any]],
    sheet_name: str = "Sheet1",
) -> None:
    """
    Write data to Excel file.

    Args:
        file_path: Path to output Excel file
        data: List of dictionaries to write
        sheet_name: Name of the sheet to create
    """
    try:
        if not data:
            logger.warning(f"No data to write to {file_path}")
            return

        df = pd.DataFrame(data)
        df.to_excel(file_path, sheet_name=sheet_name, index=False)
        logger.info(f"Wrote {len(data)} rows to {file_path}")
    except Exception as e:
        logger.error(f"Error writing Excel file {file_path}: {e}")
        raise


def export_validation_results_excel(file_path: str, results: List[ValidationResult]) -> None:
    """
    Export validation results to Excel.

    Args:
        file_path: Path to output Excel file
        results: List of ValidationResult objects
    """
    rows = build_summary_rows(results)
    write_excel(file_path, rows, sheet_name="Validation Results")


def export_enrollment_workbook(
    file_path: str,
    results: List[ValidationResult],
    *,
    include_mismatch_detail: bool = True,
    freeze_header_row: bool = True,
) -> None:
    """
    Write a multi-sheet workbook for enrollment-style review.

    Sheets: Summary, Needs attention, and optionally Mismatch detail.
    """
    summary_rows = build_summary_rows(results)
    attention = [r for r in results if r.status in needs_attention_statuses()]
    attention_rows = build_summary_rows(attention)

    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Summary", index=False)
        pd.DataFrame(attention_rows).to_excel(writer, sheet_name="Needs attention", index=False)
        if include_mismatch_detail:
            detail_rows = build_mismatch_detail_rows(results)
            pd.DataFrame(detail_rows).to_excel(writer, sheet_name="Mismatch detail", index=False)

        if freeze_header_row:
            for sheet in writer.sheets.values():
                sheet.freeze_panes = "A2"

    logger.info(
        "Wrote enrollment workbook (%s rows summary, %s needs attention) to %s",
        len(summary_rows),
        len(attention_rows),
        file_path,
    )
