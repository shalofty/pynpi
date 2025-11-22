"""Test to show ALL fields available in NPPES API response."""

import json
import sys
from pathlib import Path

import httpx

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pynpi.config.settings import Settings


def test_show_all_api_fields():
    """
    Fetch a real NPPES API response and show ALL available fields.
    Tests with both an organization (NPI-2) and an individual (NPI-1) if possible.
    """
    settings = Settings.default()
    
    # Test with organization NPI
    org_npi = "1003782970"
    
    # Test with an individual NPI (we'll need to find one)
    # Let's try a common one or search for one
    individual_npi = None  # We'll search for one
    
    print(f"\n{'='*80}")
    print(f"ORGANIZATION NPI: {org_npi}")
    print(f"{'='*80}\n")
    
    _fetch_and_display(settings, org_npi, "Organization")
    
    # Try to find an individual NPI by searching
    print(f"\n{'='*80}")
    print("SEARCHING FOR AN INDIVIDUAL PROVIDER (NPI-1)")
    print(f"{'='*80}\n")
    
    url = f"{settings.nppes_base_url.rstrip('/')}/"
    params = {
        "first_name": "JOHN",
        "last_name": "SMITH",
        "version": settings.nppes_api_version,
        "limit": 1
    }
    
    try:
        with httpx.Client(timeout=settings.nppes_timeout) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data.get("result_count", 0) > 0:
                results = data.get("results", [])
                if results:
                    individual_npi = results[0].get("number")
                    print(f"Found individual NPI: {individual_npi}\n")
                    _fetch_and_display(settings, individual_npi, "Individual")
            else:
                print("No individual providers found in search. Using a known individual NPI...")
                # Use a known individual NPI if available
                individual_npi = "1234567890"  # This might not exist, but let's try
                _fetch_and_display(settings, individual_npi, "Individual")
    except Exception as e:
        print(f"Error searching for individual: {e}")


def _fetch_and_display(settings: Settings, npi: str, provider_type: str):
    """Fetch and display all fields for a given NPI."""
    url = f"{settings.nppes_base_url.rstrip('/')}/"
    params = {"number": npi, "version": settings.nppes_api_version}
    
    print(f"Fetching NPPES API response for {provider_type} NPI: {npi}")
    print(f"URL: {url}")
    print(f"Params: {params}\n")
    
    try:
        with httpx.Client(timeout=settings.nppes_timeout) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data.get("result_count", 0) == 0:
                print(f"❌ No results found for NPI {npi}")
                return
            
            results = data.get("results", [])
            if not results:
                print(f"❌ No results in response for NPI {npi}")
                return
            
            first_result = results[0]
            
            print(f"✅ Found {provider_type} provider\n")
            print(f"{'='*80}")
            print("COMPLETE JSON RESPONSE (Pretty Printed):")
            print(f"{'='*80}\n")
            print(json.dumps(first_result, indent=2, default=str))
            
            print(f"\n{'='*80}")
            print("FIELD STRUCTURE (All Keys):")
            print(f"{'='*80}\n")
            _print_all_keys(first_result, indent=0, max_depth=10)
            
    except Exception as e:
        print(f"❌ Error: {e}")


def _print_all_keys(obj, indent=0, max_depth=10, path=""):
    """Recursively print all keys in the JSON structure."""
    if indent > max_depth:
        print("  " * indent + "...")
        return
    
    indent_str = "  " * indent
    
    if isinstance(obj, dict):
        for key, value in obj.items():
            current_path = f"{path}.{key}" if path else key
            if isinstance(value, dict):
                print(f"{indent_str}{key}: (dict)")
                _print_all_keys(value, indent + 1, max_depth, current_path)
            elif isinstance(value, list):
                print(f"{indent_str}{key}: (list[{len(value)}])")
                if value:
                    print(f"{indent_str}  First item structure:")
                    _print_all_keys(value[0], indent + 2, max_depth, f"{current_path}[0]")
            else:
                value_preview = str(value)
                if len(value_preview) > 60:
                    value_preview = value_preview[:57] + "..."
                value_type = type(value).__name__
                print(f"{indent_str}{key}: {value_type} = {value_preview}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj[:2]):  # Show first 2 items
            print(f"{indent_str}[{i}]:")
            _print_all_keys(item, indent + 1, max_depth, f"{path}[{i}]")


if __name__ == "__main__":
    test_show_all_api_fields()


# Results:
