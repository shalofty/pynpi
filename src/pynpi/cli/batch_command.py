"""Batch validate from file and write report (composition root for CLI)."""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from ..application.batch_service import BatchValidationService
from ..application.export_service import ExportService
from ..config.settings import Settings
from ..domain.models import ValidationResult, ValidationStatus
from ..infrastructure.io_csv import export_validation_results_csv

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BatchCliRunResult:
    """Outcome of a CLI batch run (after validation and export)."""

    results: List[ValidationResult]
    output_path: Path
    status_counts: Dict[str, int]


def _count_statuses(results: List[ValidationResult]) -> Dict[str, int]:
    return dict(Counter(r.status.value for r in results))


def _resolve_fail_on_exit_code(results: List[ValidationResult], fail_on: str) -> int:
    """
    Return 0 if policy satisfied, 2 if run succeeded but policy failed.

    fail_on:
      never — always 0
      error — 2 if any ERROR row
      any — 2 if any row is not MATCH
    """
    if fail_on == "never":
        return 0
    if fail_on == "error":
        if any(r.status == ValidationStatus.ERROR for r in results):
            return 2
        return 0
    if fail_on == "any":
        if any(r.status != ValidationStatus.MATCH for r in results):
            return 2
        return 0
    raise ValueError(f"Unknown fail-on mode: {fail_on}")


def run_batch_validate(
    settings: Settings,
    *,
    input_path: Path,
    output_path: Path,
    field_mapping: Dict[str, str],
    excel_sheet_name: Optional[str] = None,
    include_mismatch_detail: bool = True,
    freeze_header_row: bool = True,
    fail_on: str = "never",
) -> tuple[BatchCliRunResult, int]:
    """
    Validate input file and write output.

    Returns:
        (run_result, exit_code) where exit_code is 0 or 2 (policy) on success;
        caller should use 1 for fatal errors.
    """
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    batch = BatchValidationService(settings)
    results = batch.validate_file(
        str(input_path),
        field_mapping,
        excel_sheet_name=excel_sheet_name,
    )

    suffix = output_path.suffix.lower()
    if suffix == ".csv":
        export_validation_results_csv(str(output_path), results)
    elif suffix == ".xlsx":
        ExportService.export_enrollment_workbook(
            str(output_path),
            results,
            include_mismatch_detail=include_mismatch_detail,
            freeze_header_row=freeze_header_row,
        )
    else:
        raise ValueError(f"Unsupported output extension {suffix!r}; use .xlsx or .csv")

    counts = _count_statuses(results)
    logger.info("Status counts: %s", counts)
    policy_exit = _resolve_fail_on_exit_code(results, fail_on)
    run = BatchCliRunResult(
        results=results,
        output_path=output_path,
        status_counts=counts,
    )
    return run, policy_exit
