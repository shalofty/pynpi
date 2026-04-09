"""Load column mapping: canonical field name -> spreadsheet column name."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

# Same defaults as batch_validation_widget (1:1 column names).
DEFAULT_FIELD_MAPPING: Dict[str, str] = {
    "npi": "npi",
    "provider_first_name": "provider_first_name",
    "provider_last_name": "provider_last_name",
    "organization_name": "organization_name",
    "entity_type": "entity_type",
    "taxonomy_code": "taxonomy_code",
    "practice_address": "practice_address",
    "practice_city": "practice_city",
    "practice_state": "practice_state",
    "practice_postal_code": "practice_postal_code",
}


def load_field_mapping(path: Optional[Path]) -> Dict[str, str]:
    """
    Load mapping from JSON or return defaults.

    File shape (either):
      {"version": 1, "columns": {"npi": "NPI", "provider_first_name": "First Name"}}
      {"npi": "NPI", "provider_first_name": "First Name"}
    """
    if path is None:
        return dict(DEFAULT_FIELD_MAPPING)

    text = path.read_text(encoding="utf-8")
    raw = json.loads(text)
    if not isinstance(raw, dict):
        raise ValueError("Mapping file must contain a JSON object")

    if "columns" in raw:
        cols = raw["columns"]
        if not isinstance(cols, dict):
            raise ValueError('"columns" must be a JSON object')
    else:
        cols = raw
        if not isinstance(cols, dict):
            raise ValueError("Mapping must be a JSON object")

    mapping = {str(k): str(v) for k, v in cols.items()}
    if "npi" not in mapping:
        raise ValueError("Mapping must include canonical key 'npi'")
    return mapping
