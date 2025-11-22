"""Excel (XLSX) import/export functionality."""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from ..domain.models import UserProviderRecord, ValidationResult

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


def export_validation_results_excel(
    file_path: str, results: List[ValidationResult]
) -> None:
    """
    Export validation results to Excel.

    Args:
        file_path: Path to output Excel file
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

    write_excel(file_path, rows, sheet_name="Validation Results")

