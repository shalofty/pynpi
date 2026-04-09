"""Tests for multi-sheet enrollment Excel export."""

from pathlib import Path

import pandas as pd

from pynpi.domain.models import ValidationResult, ValidationStatus
from pynpi.infrastructure.io_excel import export_enrollment_workbook


def test_export_enrollment_workbook_sheets(tmp_path: Path):
    results = [
        ValidationResult(
            npi="1234567890",
            status=ValidationStatus.MATCH,
        ),
        ValidationResult(
            npi="0987654321",
            status=ValidationStatus.ERROR,
            error_message="bad",
        ),
    ]
    out = tmp_path / "out.xlsx"
    export_enrollment_workbook(str(out), results, include_mismatch_detail=True)

    xl = pd.ExcelFile(out)
    assert "Summary" in xl.sheet_names
    assert "Needs attention" in xl.sheet_names
    assert "Mismatch detail" in xl.sheet_names

    summary = pd.read_excel(out, sheet_name="Summary")
    assert len(summary) == 2

    attention = pd.read_excel(out, sheet_name="Needs attention")
    assert len(attention) == 1
