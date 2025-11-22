"""Tests for update checker."""

import pytest
from unittest.mock import Mock, patch

from pynpi.config.settings import Settings
from pynpi.infrastructure.update_checker import UpdateChecker, UpdateInfo


@patch("pynpi.infrastructure.update_checker.httpx.Client")
def test_check_for_updates_new_version_available(mock_client_class):
    """Test update check when new version is available."""
    # Mock response
    mock_response = Mock()
    mock_response.json.return_value = {
        "latest_version": "0.2.0",
        "download_url": "https://example.com/download",
        "release_notes_url": "https://example.com/releases",
    }
    mock_response.raise_for_status = Mock()

    mock_client = Mock()
    mock_client.__enter__ = Mock(return_value=mock_client)
    mock_client.__exit__ = Mock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_class.return_value = mock_client

    settings = Settings.default()
    settings.update_check_url = "https://example.com/version.json"
    checker = UpdateChecker(settings, "0.1.0")

    update_info = checker.check_for_updates()

    assert update_info.is_update_available is True
    assert update_info.latest_version == "0.2.0"
    assert update_info.current_version == "0.1.0"


@patch("pynpi.infrastructure.update_checker.httpx.Client")
def test_check_for_updates_current_version(mock_client_class):
    """Test update check when current version is latest."""
    # Mock response
    mock_response = Mock()
    mock_response.json.return_value = {
        "latest_version": "0.1.0",
        "download_url": "https://example.com/download",
    }
    mock_response.raise_for_status = Mock()

    mock_client = Mock()
    mock_client.__enter__ = Mock(return_value=mock_client)
    mock_client.__exit__ = Mock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_class.return_value = mock_client

    settings = Settings.default()
    settings.update_check_url = "https://example.com/version.json"
    checker = UpdateChecker(settings, "0.1.0")

    update_info = checker.check_for_updates()

    assert update_info.is_update_available is False
    assert update_info.latest_version == "0.1.0"


def test_check_for_updates_no_url():
    """Test update check when URL is not configured."""
    settings = Settings.default()
    settings.update_check_url = None
    checker = UpdateChecker(settings, "0.1.0")

    update_info = checker.check_for_updates()

    assert update_info.is_update_available is False
    assert update_info.error_message is not None

