"""Tests for validation report row builders."""

from pynpi.domain.models import (
    ProviderRecord,
    UserProviderRecord,
    ValidationResult,
    ValidationStatus,
)
from pynpi.infrastructure.validation_report_rows import (
    build_mismatch_detail_rows,
    build_summary_rows,
)


def test_build_summary_rows_match():
    user = UserProviderRecord(npi="1234567890", provider_first_name="Jane")
    reg = ProviderRecord(
        npi="1234567890",
        enumeration_type="NPI-1",
        provider_first_name="Jane",
        provider_last_name="Doe",
    )
    r = ValidationResult(npi="1234567890", status=ValidationStatus.MATCH, user_record=user)
    r.registry_record = reg
    rows = build_summary_rows([r])
    assert len(rows) == 1
    assert rows[0]["npi"] == "1234567890"
    assert rows[0]["status"] == "match"
    assert rows[0]["registry_name"]


def test_build_mismatch_detail_only_non_matching():
    r = ValidationResult(npi="1", status=ValidationStatus.MISMATCH)
    from pynpi.domain.models import FieldComparisonResult

    r.field_comparisons = [
        FieldComparisonResult(
            field_name="name",
            user_value="A",
            registry_value="B",
            matches=False,
            comparison_strategy="normalized",
        ),
        FieldComparisonResult(
            field_name="ok",
            user_value="1",
            registry_value="1",
            matches=True,
            comparison_strategy="exact",
        ),
    ]
    detail = build_mismatch_detail_rows([r])
    assert len(detail) == 1
    assert detail[0]["field_name"] == "name"
