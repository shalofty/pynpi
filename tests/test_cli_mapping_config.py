"""Tests for CLI field mapping loader."""

import json
from pathlib import Path

import pytest

from pynpi.cli.mapping_config import DEFAULT_FIELD_MAPPING, load_field_mapping


def test_default_mapping_has_npi():
    assert DEFAULT_FIELD_MAPPING["npi"] == "npi"


def test_load_field_mapping_none():
    m = load_field_mapping(None)
    assert m["npi"] == "npi"


def test_load_field_mapping_wrapped(tmp_path: Path):
    p = tmp_path / "m.json"
    p.write_text(
        json.dumps(
            {
                "version": 1,
                "columns": {"npi": "NPI_COL", "provider_first_name": "First"},
            }
        ),
        encoding="utf-8",
    )
    m = load_field_mapping(p)
    assert m["npi"] == "NPI_COL"
    assert m["provider_first_name"] == "First"


def test_load_field_mapping_flat(tmp_path: Path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"npi": "N"}), encoding="utf-8")
    m = load_field_mapping(p)
    assert m["npi"] == "N"


def test_load_field_mapping_missing_npi(tmp_path: Path):
    p = tmp_path / "m.json"
    p.write_text(json.dumps({"provider_first_name": "F"}), encoding="utf-8")
    with pytest.raises(ValueError, match="npi"):
        load_field_mapping(p)
