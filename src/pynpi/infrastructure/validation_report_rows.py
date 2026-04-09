"""Build tabular rows from validation results (shared by CSV, Excel, CLI)."""

from typing import Any, Dict, List, Optional

from ..domain.models import ValidationResult, ValidationStatus

_SUMMARY_COLUMN_ORDER: List[str] = [
    "npi",
    "status",
    "mismatch_count",
    "error_message",
    "notes",
    "mismatched_fields",
    "user_first_name",
    "user_last_name",
    "user_organization_name",
    "user_taxonomy_code",
    "user_entity_type",
    "user_practice_address",
    "user_practice_city",
    "user_practice_state",
    "user_practice_postal_code",
    "registry_name",
    "registry_enumeration_type",
    "registry_status",
    "registry_taxonomy_code",
    "registry_practice_address",
]


def _empty_summary_row() -> Dict[str, Any]:
    row: Dict[str, Any] = {k: "" for k in _SUMMARY_COLUMN_ORDER}
    row["mismatch_count"] = 0
    return row


def summary_row_from_result(result: ValidationResult) -> Dict[str, Any]:
    """One flat dict per result, stable columns for spreadsheets."""
    row = _empty_summary_row()
    row["npi"] = result.npi
    row["status"] = result.status.value
    row["mismatch_count"] = result.mismatch_count
    row["error_message"] = result.error_message or ""
    row["notes"] = result.notes or ""

    mismatched_fields: List[str] = []
    for comparison in result.field_comparisons:
        if not comparison.matches:
            mismatched_fields.append(comparison.field_name)
    row["mismatched_fields"] = ", ".join(mismatched_fields) if mismatched_fields else ""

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

    if result.registry_record:
        row["registry_name"] = result.registry_record.display_name
        row["registry_enumeration_type"] = result.registry_record.enumeration_type
        row["registry_status"] = result.registry_record.status
        if result.registry_record.primary_taxonomy:
            row["registry_taxonomy_code"] = result.registry_record.primary_taxonomy.code
        if result.registry_record.practice_location:
            row["registry_practice_address"] = result.registry_record.practice_location.to_string()

    return row


def build_summary_rows(results: List[ValidationResult]) -> List[Dict[str, Any]]:
    """Summary table rows in column order."""
    return [summary_row_from_result(r) for r in results]


def build_mismatch_detail_rows(results: List[ValidationResult]) -> List[Dict[str, Any]]:
    """Long-format rows for field-level mismatches (audit / enrollment follow-up)."""
    rows: List[Dict[str, Any]] = []
    for result in results:
        for comparison in result.field_comparisons:
            if comparison.matches:
                continue
            rows.append(
                {
                    "npi": result.npi,
                    "field_name": comparison.field_name,
                    "user_value": _cell_str(comparison.user_value),
                    "registry_value": _cell_str(comparison.registry_value),
                    "comparison_strategy": comparison.comparison_strategy,
                    "notes": comparison.notes or "",
                }
            )
    return rows


def _cell_str(value: Optional[str]) -> str:
    if value is None:
        return ""
    return str(value)


def needs_attention_statuses() -> frozenset[ValidationStatus]:
    """Statuses that enrollment teams typically triage first."""
    return frozenset(
        {
            ValidationStatus.MISMATCH,
            ValidationStatus.NOT_FOUND,
            ValidationStatus.ERROR,
        }
    )
