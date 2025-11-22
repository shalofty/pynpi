"""NPPES API client for fetching provider records."""

import logging
from typing import Optional

import httpx

from ..config.settings import Settings
from ..domain.exceptions import ProviderNotFoundError
from ..domain.models import Address, ProviderRecord, Taxonomy

logger = logging.getLogger(__name__)


class NPPESClient:
    """Client for interacting with the NPPES Read API."""

    def __init__(self, settings: Settings):
        """
        Initialize NPPES client.

        Args:
            settings: Application settings containing API configuration
        """
        self.settings = settings
        self.base_url = settings.nppes_base_url.rstrip("/")
        self.api_version = settings.nppes_api_version
        self.timeout = settings.nppes_timeout

    def get_by_npi(self, npi: str) -> ProviderRecord:
        """
        Fetch provider record by NPI.

        Args:
            npi: 10-digit NPI number

        Returns:
            ProviderRecord with provider information

        Raises:
            ProviderNotFoundError: If provider not found
            httpx.HTTPError: If API request fails
        """
        url = f"{self.base_url}/"
        params = {"number": npi, "version": self.api_version}

        logger.info(f"Fetching provider data for NPI: {npi}")

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                # Check if results were found
                result_count = data.get("result_count", 0)
                if result_count == 0:
                    raise ProviderNotFoundError(npi)

                # Parse the first result
                results = data.get("results", [])
                if not results:
                    raise ProviderNotFoundError(npi)

                return self._parse_provider_record(results[0])

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ProviderNotFoundError(npi) from e
            logger.error(f"HTTP error fetching NPI {npi}: {e}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Request error fetching NPI {npi}: {e}")
            raise

    def _parse_provider_record(self, data: dict) -> ProviderRecord:
        """Parse NPPES API response into ProviderRecord."""
        from datetime import datetime

        # Basic info
        npi = data.get("number", "")
        enum_type = data.get("enumeration_type", "")

        # Name fields and dates from basic
        basic_info = data.get("basic", {})
        status = basic_info.get("status", "A")
        
        provider_first_name = basic_info.get("first_name")
        provider_middle_name = basic_info.get("middle_name")
        provider_last_name = basic_info.get("last_name")
        provider_name_prefix = basic_info.get("name_prefix")
        provider_name_suffix = basic_info.get("name_suffix")
        provider_credential = basic_info.get("credential")
        organization_name = basic_info.get("organization_name")
        organizational_subpart = basic_info.get("organizational_subpart")
        
        # Dates
        enum_date_str = basic_info.get("enumeration_date")
        enum_date = None
        if enum_date_str:
            try:
                enum_date = datetime.strptime(enum_date_str, "%Y-%m-%d")
            except (ValueError, TypeError):
                pass

        last_updated_str = basic_info.get("last_updated")
        last_updated = None
        if last_updated_str:
            try:
                last_updated = datetime.strptime(last_updated_str, "%Y-%m-%d")
            except (ValueError, TypeError):
                pass

        cert_date_str = basic_info.get("certification_date")
        cert_date = None
        if cert_date_str:
            try:
                cert_date = datetime.strptime(cert_date_str, "%Y-%m-%d")
            except (ValueError, TypeError):
                pass

        # Authorized official (for organizations)
        authorized_official_first_name = basic_info.get("authorized_official_first_name")
        authorized_official_last_name = basic_info.get("authorized_official_last_name")
        authorized_official_telephone = basic_info.get("authorized_official_telephone_number")
        authorized_official_title = basic_info.get("authorized_official_title_or_position")

        # Addresses - parse all addresses
        addresses_data = data.get("addresses", [])
        practice_location = None
        mailing_address = None
        all_addresses = []

        for addr_data in addresses_data:
            address_purpose = addr_data.get("address_purpose", "").upper()
            address = Address(
                address_1=addr_data.get("address_1"),
                address_2=addr_data.get("address_2"),
                city=addr_data.get("city"),
                state=addr_data.get("state"),
                postal_code=addr_data.get("postal_code"),
                country_code=addr_data.get("country_code"),
                country_name=addr_data.get("country_name"),
                telephone_number=addr_data.get("telephone_number"),
                fax_number=addr_data.get("fax_number"),
                address_purpose=address_purpose,
                address_type=addr_data.get("address_type"),
            )
            all_addresses.append(address)

            # Set practice_location and mailing_address for backward compatibility
            if address_purpose == "LOCATION":
                practice_location = address
            elif address_purpose == "MAILING":
                mailing_address = address

        # Taxonomies
        taxonomies = []
        taxonomy_list = data.get("taxonomies", [])
        for tax_data in taxonomy_list:
            taxonomy = Taxonomy(
                code=tax_data.get("code", ""),
                desc=tax_data.get("desc"),
                primary=tax_data.get("primary", False),
                state=tax_data.get("state"),
                license=tax_data.get("license"),
                taxonomy_group=tax_data.get("taxonomy_group"),
            )
            taxonomies.append(taxonomy)

        # Other identifiers
        identifiers = data.get("identifiers", [])
        other_identifiers = data.get("other_identifiers", [])
        
        # Other names
        other_names = data.get("other_names", [])
        
        # Endpoints
        endpoints = data.get("endpoints", [])

        return ProviderRecord(
            npi=npi,
            enumeration_type=enum_type,
            enumeration_date=enum_date,
            last_updated=last_updated,
            status=status,
            provider_first_name=provider_first_name,
            provider_middle_name=provider_middle_name,
            provider_last_name=provider_last_name,
            provider_name_prefix_text=provider_name_prefix,
            provider_name_suffix_text=provider_name_suffix,
            provider_credential_text=provider_credential,
            organization_name=organization_name,
            practice_location=practice_location,
            mailing_address=mailing_address,
            all_addresses=all_addresses,
            taxonomies=taxonomies,
            other_identifiers=other_identifiers,
            organizational_subpart=organizational_subpart,
            certification_date=cert_date,
            authorized_official_first_name=authorized_official_first_name,
            authorized_official_last_name=authorized_official_last_name,
            authorized_official_telephone_number=authorized_official_telephone,
            authorized_official_title_or_position=authorized_official_title,
            other_names=other_names,
            identifiers=identifiers,
            endpoints=endpoints,
        )

