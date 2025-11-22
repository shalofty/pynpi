"""Field comparison strategies and validation rules."""

from typing import Optional

from .models import FieldComparisonResult


class ComparisonStrategy:
    """Base class for field comparison strategies."""

    @staticmethod
    def normalize(value: Optional[str]) -> str:
        """Normalize a string value for comparison."""
        if value is None:
            return ""
        # Remove extra whitespace, convert to lowercase
        return " ".join(value.lower().split())

    def compare(
        self, field_name: str, user_value: Optional[str], registry_value: Optional[str]
    ) -> FieldComparisonResult:
        """Compare two values and return a comparison result."""
        raise NotImplementedError


class ExactMatchStrategy(ComparisonStrategy):
    """Exact string match comparison."""

    def compare(
        self, field_name: str, user_value: Optional[str], registry_value: Optional[str]
    ) -> FieldComparisonResult:
        """Compare values using exact match."""
        matches = user_value == registry_value
        return FieldComparisonResult(
            field_name=field_name,
            user_value=user_value,
            registry_value=registry_value,
            matches=matches,
            comparison_strategy="exact",
        )


class CaseInsensitiveStrategy(ComparisonStrategy):
    """Case-insensitive string comparison."""

    def compare(
        self, field_name: str, user_value: Optional[str], registry_value: Optional[str]
    ) -> FieldComparisonResult:
        """Compare values using case-insensitive match."""
        user_norm = (user_value or "").lower()
        registry_norm = (registry_value or "").lower()
        matches = user_norm == registry_norm
        return FieldComparisonResult(
            field_name=field_name,
            user_value=user_value,
            registry_value=registry_value,
            matches=matches,
            comparison_strategy="case_insensitive",
        )


class NormalizedStrategy(ComparisonStrategy):
    """Normalized string comparison (whitespace, case, punctuation)."""

    def compare(
        self, field_name: str, user_value: Optional[str], registry_value: Optional[str]
    ) -> FieldComparisonResult:
        """Compare values using normalized match."""
        user_norm = self.normalize(user_value)
        registry_norm = self.normalize(registry_value)
        matches = user_norm == registry_norm
        return FieldComparisonResult(
            field_name=field_name,
            user_value=user_value,
            registry_value=registry_value,
            matches=matches,
            comparison_strategy="normalized",
        )


# Default strategies for common field types
DEFAULT_STRATEGIES = {
    "npi": ExactMatchStrategy(),
    "taxonomy_code": ExactMatchStrategy(),
    "provider_first_name": NormalizedStrategy(),
    "provider_last_name": NormalizedStrategy(),
    "organization_name": NormalizedStrategy(),
    "practice_address": NormalizedStrategy(),
    "practice_city": NormalizedStrategy(),
    "practice_state": CaseInsensitiveStrategy(),
    "practice_postal_code": NormalizedStrategy(),
}


def get_strategy(field_name: str) -> ComparisonStrategy:
    """Get the default comparison strategy for a field."""
    return DEFAULT_STRATEGIES.get(field_name, NormalizedStrategy())


def compare_name(
    user_first: Optional[str],
    user_last: Optional[str],
    registry_first: Optional[str],
    registry_last: Optional[str],
) -> FieldComparisonResult:
    """Compare provider names (first + last)."""
    strategy = NormalizedStrategy()
    user_name = f"{user_first or ''} {user_last or ''}".strip()
    registry_name = f"{registry_first or ''} {registry_last or ''}".strip()
    return strategy.compare("provider_name", user_name, registry_name)


def compare_address(
    user_address: Optional[str],
    registry_address: Optional[str],
) -> FieldComparisonResult:
    """Compare addresses using normalized comparison."""
    strategy = NormalizedStrategy()
    return strategy.compare("practice_address", user_address, registry_address)

