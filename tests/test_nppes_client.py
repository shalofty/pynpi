"""Tests for NPPES client."""

import pytest
from unittest.mock import Mock, patch

from pynpi.config.settings import Settings
from pynpi.domain.exceptions import ProviderNotFoundError
from pynpi.infrastructure.nppes_client import NPPESClient


def test_nppes_client_init():
    """Test NPPES client initialization."""
    settings = Settings.default()
    client = NPPESClient(settings)
    assert client.base_url == settings.nppes_base_url.rstrip("/")
    assert client.api_version == settings.nppes_api_version


@patch("pynpi.infrastructure.nppes_client.httpx.Client")
def test_get_by_npi_success(mock_client_class):
    """Test successful NPI lookup."""
    # Mock response
    mock_response = Mock()
    mock_response.json.return_value = {
        "result_count": 1,
        "results": [
            {
                "number": "1234567890",
                "enumeration_type": "NPI-1",
                "status": "A",
                "basic": {
                    "first_name": "John",
                    "last_name": "Doe",
                },
                "addresses": [],
                "taxonomies": [],
            }
        ],
    }
    mock_response.raise_for_status = Mock()

    mock_client = Mock()
    mock_client.__enter__ = Mock(return_value=mock_client)
    mock_client.__exit__ = Mock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_class.return_value = mock_client

    settings = Settings.default()
    client = NPPESClient(settings)
    record = client.get_by_npi("1234567890")

    assert record.npi == "1234567890"
    assert record.enumeration_type == "NPI-1"


@patch("pynpi.infrastructure.nppes_client.httpx.Client")
def test_get_by_npi_not_found(mock_client_class):
    """Test NPI not found scenario."""
    # Mock response with no results
    mock_response = Mock()
    mock_response.json.return_value = {
        "result_count": 0,
        "results": [],
    }
    mock_response.raise_for_status = Mock()

    mock_client = Mock()
    mock_client.__enter__ = Mock(return_value=mock_client)
    mock_client.__exit__ = Mock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_class.return_value = mock_client

    settings = Settings.default()
    client = NPPESClient(settings)

    with pytest.raises(ProviderNotFoundError):
        client.get_by_npi("0000000000")

