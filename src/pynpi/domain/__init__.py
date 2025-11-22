"""Domain layer - core business models and logic."""

from .exceptions import (
    DomainException,
    InvalidNPIError,
    ProviderNotFoundError,
    ValidationError,
)
from .models import (
    Address,
    FieldComparisonResult,
    ProviderRecord,
    Taxonomy,
    UserProviderRecord,
    ValidationResult,
    ValidationStatus,
)

__all__ = [
    "Address",
    "DomainException",
    "FieldComparisonResult",
    "InvalidNPIError",
    "ProviderNotFoundError",
    "ProviderRecord",
    "Taxonomy",
    "UserProviderRecord",
    "ValidationError",
    "ValidationResult",
    "ValidationStatus",
]

