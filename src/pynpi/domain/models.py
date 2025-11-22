"""Domain models for provider records and validation results."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional


class ValidationStatus(str, Enum):
    """Validation status for a provider record."""

    MATCH = "match"
    MISMATCH = "mismatch"
    NOT_FOUND = "not_found"
    ERROR = "error"


@dataclass
class Address:
    """Provider address information."""

    address_1: Optional[str] = None
    address_2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country_code: Optional[str] = None
    country_name: Optional[str] = None
    telephone_number: Optional[str] = None
    fax_number: Optional[str] = None
    address_purpose: Optional[str] = None  # "LOCATION", "MAILING"
    address_type: Optional[str] = None  # "DOM", "FOREIGN", etc.

    def to_string(self) -> str:
        """Convert address to a single string representation."""
        parts = []
        if self.address_1:
            parts.append(self.address_1)
        if self.address_2:
            parts.append(self.address_2)
        if self.city:
            parts.append(self.city)
        if self.state:
            parts.append(self.state)
        if self.postal_code:
            parts.append(self.postal_code)
        if self.country_name and self.country_code != "US":
            parts.append(self.country_name)
        return ", ".join(parts)


@dataclass
class Taxonomy:
    """Provider taxonomy/specialty information."""

    code: str
    desc: Optional[str] = None
    primary: bool = False
    state: Optional[str] = None
    license: Optional[str] = None
    taxonomy_group: Optional[str] = None


@dataclass
class ProviderRecord:
    """Provider record from NPPES registry."""

    npi: str
    enumeration_type: str  # "NPI-1" (individual) or "NPI-2" (organization)
    enumeration_date: Optional[datetime] = None
    last_updated: Optional[datetime] = None
    status: str = "A"  # "A" = Active, "I" = Inactive

    # Name fields (varies by entity type)
    provider_first_name: Optional[str] = None
    provider_middle_name: Optional[str] = None
    provider_last_name: Optional[str] = None
    provider_name_prefix_text: Optional[str] = None
    provider_name_suffix_text: Optional[str] = None
    provider_credential_text: Optional[str] = None
    organization_name: Optional[str] = None

    # Addresses
    practice_location: Optional[Address] = None
    mailing_address: Optional[Address] = None
    all_addresses: List[Address] = field(default_factory=list)  # All addresses

    # Taxonomies
    taxonomies: List[Taxonomy] = field(default_factory=list)

    # Other identifiers
    other_identifiers: List[Dict[str, str]] = field(default_factory=list)
    
    # Organization-specific fields
    organizational_subpart: Optional[str] = None
    certification_date: Optional[datetime] = None
    authorized_official_first_name: Optional[str] = None
    authorized_official_last_name: Optional[str] = None
    authorized_official_telephone_number: Optional[str] = None
    authorized_official_title_or_position: Optional[str] = None
    
    # Other names (Doing Business As, etc.)
    other_names: List[Dict[str, str]] = field(default_factory=list)
    
    # Identifiers and endpoints
    identifiers: List[Dict[str, str]] = field(default_factory=list)
    endpoints: List[Dict[str, str]] = field(default_factory=list)

    @property
    def is_individual(self) -> bool:
        """Check if this is an individual provider."""
        return self.enumeration_type == "NPI-1"

    @property
    def is_organization(self) -> bool:
        """Check if this is an organization provider."""
        return self.enumeration_type == "NPI-2"

    @property
    def display_name(self) -> str:
        """Get the display name for the provider."""
        if self.is_organization:
            return self.organization_name or "Unknown Organization"
        else:
            parts = []
            if self.provider_name_prefix_text:
                parts.append(self.provider_name_prefix_text)
            if self.provider_first_name:
                parts.append(self.provider_first_name)
            if self.provider_middle_name:
                parts.append(self.provider_middle_name)
            if self.provider_last_name:
                parts.append(self.provider_last_name)
            if self.provider_name_suffix_text:
                parts.append(self.provider_name_suffix_text)
            if self.provider_credential_text:
                parts.append(f", {self.provider_credential_text}")
            return " ".join(parts) if parts else "Unknown Provider"

    @property
    def primary_taxonomy(self) -> Optional[Taxonomy]:
        """Get the primary taxonomy."""
        for taxonomy in self.taxonomies:
            if taxonomy.primary:
                return taxonomy
        return self.taxonomies[0] if self.taxonomies else None


@dataclass
class UserProviderRecord:
    """User-provided provider record from CSV/Excel file."""

    npi: str
    provider_first_name: Optional[str] = None
    provider_last_name: Optional[str] = None
    organization_name: Optional[str] = None
    entity_type: Optional[str] = None
    taxonomy_code: Optional[str] = None
    practice_address: Optional[str] = None
    practice_city: Optional[str] = None
    practice_state: Optional[str] = None
    practice_postal_code: Optional[str] = None
    # Allow additional fields as a dict
    additional_fields: Dict[str, str] = field(default_factory=dict)


@dataclass
class FieldComparisonResult:
    """Result of comparing a single field between user data and registry data."""

    field_name: str
    user_value: Optional[str]
    registry_value: Optional[str]
    matches: bool
    comparison_strategy: str  # e.g., "exact", "case_insensitive", "normalized"
    notes: Optional[str] = None


@dataclass
class ValidationResult:
    """Validation result for a single provider record."""

    npi: str
    status: ValidationStatus
    user_record: Optional[UserProviderRecord] = None
    registry_record: Optional[ProviderRecord] = None
    field_comparisons: List[FieldComparisonResult] = field(default_factory=list)
    mismatch_count: int = 0
    error_message: Optional[str] = None
    notes: Optional[str] = None

    def add_comparison(self, comparison: FieldComparisonResult) -> None:
        """Add a field comparison result."""
        self.field_comparisons.append(comparison)
        if not comparison.matches:
            self.mismatch_count += 1

