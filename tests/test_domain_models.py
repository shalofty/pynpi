"""Tests for domain models."""

import pytest
from datetime import datetime

from pynpi.domain.models import (
    Address,
    ProviderRecord,
    Taxonomy,
    UserProviderRecord,
    ValidationResult,
    ValidationStatus,
)


def test_address_to_string():
    """Test Address.to_string() method."""
    address = Address(
        address_1="123 Main St",
        city="Springfield",
        state="IL",
        postal_code="62701",
    )
    assert "123 Main St" in address.to_string()
    assert "Springfield" in address.to_string()
    assert "IL" in address.to_string()


def test_provider_record_display_name_individual():
    """Test ProviderRecord.display_name for individual."""
    record = ProviderRecord(
        npi="1234567890",
        enumeration_type="NPI-1",
        provider_first_name="John",
        provider_last_name="Doe",
    )
    assert record.is_individual
    assert "John" in record.display_name
    assert "Doe" in record.display_name


def test_provider_record_display_name_organization():
    """Test ProviderRecord.display_name for organization."""
    record = ProviderRecord(
        npi="1234567890",
        enumeration_type="NPI-2",
        organization_name="Test Hospital",
    )
    assert record.is_organization
    assert record.display_name == "Test Hospital"


def test_validation_result_add_comparison():
    """Test ValidationResult.add_comparison()."""
    result = ValidationResult(
        npi="1234567890",
        status=ValidationStatus.MATCH,
    )
    from pynpi.domain.models import FieldComparisonResult

    comparison = FieldComparisonResult(
        field_name="test_field",
        user_value="value1",
        registry_value="value2",
        matches=False,
        comparison_strategy="exact",
    )
    result.add_comparison(comparison)
    assert result.mismatch_count == 1
    assert len(result.field_comparisons) == 1

