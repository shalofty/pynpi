"""Tests for batch validation service."""

import pytest
from unittest.mock import Mock, patch

from pynpi.application.batch_service import BatchValidationService
from pynpi.config.settings import Settings
from pynpi.domain.models import ProviderRecord, ValidationStatus


@patch("pynpi.application.batch_service.read_csv")
@patch("pynpi.application.batch_service.LookupService")
def test_validate_file_success(mock_lookup_service_class, mock_read_csv):
    """Test successful batch validation."""
    # Mock CSV data
    mock_read_csv.return_value = [
        {
            "npi": "1234567890",
            "provider_first_name": "John",
            "provider_last_name": "Doe",
        }
    ]

    # Mock lookup service
    mock_lookup_service = Mock()
    mock_provider = ProviderRecord(
        npi="1234567890",
        enumeration_type="NPI-1",
        provider_first_name="John",
        provider_last_name="Doe",
    )
    mock_lookup_service.lookup_npi.return_value = mock_provider
    mock_lookup_service_class.return_value = mock_lookup_service

    settings = Settings.default()
    service = BatchValidationService(settings, lookup_service=mock_lookup_service)

    field_mapping = {
        "npi": "npi",
        "provider_first_name": "provider_first_name",
        "provider_last_name": "provider_last_name",
    }

    results = service.validate_file("test.csv", field_mapping)

    assert len(results) == 1
    assert results[0].npi == "1234567890"
    assert results[0].status in [ValidationStatus.MATCH, ValidationStatus.MISMATCH]


def test_map_row_to_user_record():
    """Test mapping row to UserProviderRecord."""
    from pynpi.application.batch_service import BatchValidationService

    settings = Settings.default()
    service = BatchValidationService(settings)

    row = {
        "npi": "1234567890",
        "first_name": "John",
        "last_name": "Doe",
    }

    field_mapping = {
        "npi": "npi",
        "provider_first_name": "first_name",
        "provider_last_name": "last_name",
    }

    user_record = service._map_row_to_user_record(row, field_mapping)

    assert user_record.npi == "1234567890"
    assert user_record.provider_first_name == "John"
    assert user_record.provider_last_name == "Doe"

