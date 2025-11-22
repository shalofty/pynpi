"""CSV import/export functionality."""

import csv
import logging
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from ..domain.models import UserProviderRecord, ValidationResult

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


def write_csv(file_path: str, data: List[Dict[str, any]], headers: Optional[List[str]] = None) -> None:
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


def export_validation_results_csv(
    file_path: str, results: List[ValidationResult]
) -> None:
    """
    Export validation results to CSV.

    Args:
        file_path: Path to output CSV file
        results: List of ValidationResult objects
    """
    rows = []
    for result in results:
        row = {
            "npi": result.npi,
            "status": result.status.value,
            "mismatch_count": result.mismatch_count,
            "error_message": result.error_message or "",
            "notes": result.notes or "",
        }

        # Add mismatch details
        mismatched_fields = []
        for comparison in result.field_comparisons:
            if not comparison.matches:
                mismatched_fields.append(comparison.field_name)
        row["mismatched_fields"] = ", ".join(mismatched_fields) if mismatched_fields else ""

        # Add user record fields if available
        if result.user_record:
            row["user_first_name"] = result.user_record.provider_first_name or ""
            row["user_last_name"] = result.user_record.provider_last_name or ""
            row["user_organization_name"] = result.user_record.organization_name or ""
            row["user_taxonomy_code"] = result.user_record.taxonomy_code or ""
            row["user_entity_type"] = result.user_record.entity_type or ""
            row["user_practice_address"] = result.user_record.practice_address or ""
            row["user_practice_city"] = result.user_record.practice_city or ""
            row["user_practice_state"] = result.user_record.practice_state or ""
            row["user_practice_postal_code"] = result.user_record.practice_postal_code or ""

        # Add registry record fields if available
        if result.registry_record:
            row["registry_name"] = result.registry_record.display_name
            row["registry_enumeration_type"] = result.registry_record.enumeration_type
            row["registry_status"] = result.registry_record.status
            if result.registry_record.primary_taxonomy:
                row["registry_taxonomy_code"] = result.registry_record.primary_taxonomy.code
            else:
                row["registry_taxonomy_code"] = ""
            
            # Add registry address if available
            if result.registry_record.practice_location:
                row["registry_practice_address"] = result.registry_record.practice_location.to_string()
            else:
                row["registry_practice_address"] = ""

        rows.append(row)

    # Determine headers from first row
    headers = list(rows[0].keys()) if rows else []
    write_csv(file_path, rows, headers)

