"""CSV import/export functionality."""

import csv
import logging
from typing import Dict, List, Optional

import pandas as pd

from ..domain.models import ValidationResult
from .validation_report_rows import build_summary_rows

logger = logging.getLogger(__name__)


def read_csv(file_path: str) -> List[Dict[str, str]]:
    """
    Read CSV file and return list of row dictionaries.

    Args:
        file_path: Path to CSV file

    Returns:
        List of dictionaries, one per row
    """
    try:
        df = pd.read_csv(file_path)
        # Convert to list of dicts, handling NaN values
        rows = df.fillna("").to_dict("records")
        # Convert all values to strings
        return [{k: str(v) if v else "" for k, v in row.items()} for row in rows]
    except Exception as e:
        logger.error(f"Error reading CSV file {file_path}: {e}")
        raise


def write_csv(
    file_path: str, data: List[Dict[str, any]], headers: Optional[List[str]] = None
) -> None:
    """
    Write data to CSV file.

    Args:
        file_path: Path to output CSV file
        data: List of dictionaries to write
        headers: Optional list of column headers. If None, uses keys from first row.
    """
    try:
        if not data:
            logger.warning(f"No data to write to {file_path}")
            return

        if headers is None:
            headers = list(data[0].keys())

        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            for row in data:
                # Convert all values to strings
                writer.writerow({k: str(v) if v is not None else "" for k, v in row.items()})

        logger.info(f"Wrote {len(data)} rows to {file_path}")
    except Exception as e:
        logger.error(f"Error writing CSV file {file_path}: {e}")
        raise


def export_validation_results_csv(file_path: str, results: List[ValidationResult]) -> None:
    """
    Export validation results to CSV.

    Args:
        file_path: Path to output CSV file
        results: List of ValidationResult objects
    """
    rows = build_summary_rows(results)
    headers = list(rows[0].keys()) if rows else []
    write_csv(file_path, rows, headers)
