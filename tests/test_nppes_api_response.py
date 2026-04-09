"""Test to fetch and display full NPPES API response structure."""

import json
import os
import sys
from pathlib import Path

import httpx
import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pynpi.config.settings import Settings


@pytest.mark.skipif(
    os.environ.get("PYNPI_LIVE_NPPES", "") != "1",
    reason="Set PYNPI_LIVE_NPPES=1 to run live NPPES fetch test",
)
def test_fetch_full_nppes_response():
    """
    Fetch a real NPPES API response and display the full JSON structure.
    
    This test makes an actual API call to see all available fields.
    """
    settings = Settings.default()
    npi = "1003782970"  # The NPI you tested with
    
    url = f"{settings.nppes_base_url.rstrip('/')}/"
    params = {"number": npi, "version": settings.nppes_api_version}
    
    print(f"\n{'='*80}")
    print(f"Fetching NPPES API response for NPI: {npi}")
    print(f"URL: {url}")
    print(f"Params: {params}")
    print(f"{'='*80}\n")
    
    try:
        with httpx.Client(timeout=settings.nppes_timeout) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Pretty print the full JSON response
            print("FULL API RESPONSE:")
            print(json.dumps(data, indent=2, default=str))
            
            # Also show the structure of the first result
            if data.get("result_count", 0) > 0:
                results = data.get("results", [])
                if results:
                    first_result = results[0]
                    print(f"\n{'='*80}")
                    print("FIRST RESULT STRUCTURE (keys only):")
                    print(f"{'='*80}\n")
                    _print_dict_structure(first_result, indent=0)
                    
                    print(f"\n{'='*80}")
                    print("FIRST RESULT FULL CONTENT:")
                    print(f"{'='*80}\n")
                    print(json.dumps(first_result, indent=2, default=str))

            assert "result_count" in data

    except Exception as e:
        print(f"\nERROR: {e}")
        raise


def _print_dict_structure(obj, indent=0, max_depth=5):
    """Recursively print the structure of a dictionary."""
    if indent > max_depth:
        print("  " * indent + "...")
        return
        
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, dict):
                print("  " * indent + f"{key}: (dict)")
                _print_dict_structure(value, indent + 1, max_depth)
            elif isinstance(value, list):
                print("  " * indent + f"{key}: (list[{len(value)}])")
                if value and isinstance(value[0], dict):
                    print("  " * (indent + 1) + "First item keys:")
                    _print_dict_structure(value[0], indent + 2, max_depth)
            else:
                value_str = str(value)
                if len(value_str) > 50:
                    value_str = value_str[:47] + "..."
                print("  " * indent + f"{key}: {type(value).__name__} = {value_str}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj[:3]):  # Show first 3 items
            print("  " * indent + f"[{i}]:")
            _print_dict_structure(item, indent + 1, max_depth)


if __name__ == "__main__":
    # Allow running this test directly
    test_fetch_full_nppes_response()

