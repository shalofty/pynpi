"""Service for batch validation of provider records."""

import logging
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ..config.settings import Settings
from ..domain.exceptions import InvalidNPIError
from ..domain.models import (
    FieldComparisonResult,
    ProviderRecord,
    UserProviderRecord,
    ValidationResult,
    ValidationStatus,
)
from ..domain.validation_rules import (
    compare_address,
    compare_name,
    get_strategy,
)
from ..infrastructure.cache import ProviderCache
from ..infrastructure.io_csv import read_csv
from ..infrastructure.io_excel import read_excel
from ..infrastructure.nppes_client import NPPESClient
from .lookup_service import LookupService, validate_npi_format

logger = logging.getLogger(__name__)


class BatchValidationService:
    """Service for batch validation of provider records from files."""

    def __init__(
        self,
        settings: Settings,
        lookup_service: Optional[LookupService] = None,
    ):
        """
        Initialize batch validation service.

        Args:
            settings: Application settings
            lookup_service: Optional lookup service (creates one if not provided)
        """
        self.settings = settings
        self.lookup_service = lookup_service or LookupService(settings)

    def validate_file(
        self,
        file_path: str,
        field_mapping: Dict[str, str],
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        excel_sheet_name: Optional[str] = None,
    ) -> List[ValidationResult]:
        """
        Validate provider records from a CSV or Excel file.

        Args:
            file_path: Path to CSV or Excel file
            field_mapping: Maps canonical field name to spreadsheet column name
            progress_callback: Optional callback(processed, total, status_message)
            excel_sheet_name: Excel sheet to read (default: first sheet)

        Returns:
            List of ValidationResult objects
        """
        file_path_obj = Path(file_path)
        suffix = file_path_obj.suffix.lower()

        # Read file
        if progress_callback:
            progress_callback(0, 0, f"Reading file: {file_path}")

        if suffix == ".csv":
            rows = read_csv(file_path)
        elif suffix in [".xlsx", ".xls"]:
            rows = read_excel(file_path, sheet_name=excel_sheet_name)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

        total_rows = len(rows)
        logger.info(f"Processing {total_rows} rows from {file_path}")

        results = []
        for idx, row in enumerate(rows):
            try:
                # Map row data to UserProviderRecord
                user_record = self._map_row_to_user_record(row, field_mapping)

                # Validate and process
                result = self._validate_single_record(user_record)

                results.append(result)

                if progress_callback:
                    progress_callback(
                        idx + 1,
                        total_rows,
                        f"Processed {idx + 1}/{total_rows}: {user_record.npi}",
                    )

            except Exception as e:
                logger.error(f"Error processing row {idx + 1}: {e}")
                # Create error result
                error_result = ValidationResult(
                    npi=row.get("npi", "unknown"),
                    status=ValidationStatus.ERROR,
                    error_message=str(e),
                )
                results.append(error_result)

                if progress_callback:
                    progress_callback(
                        idx + 1,
                        total_rows,
                        f"Error processing row {idx + 1}: {str(e)}",
                    )

        return results

    def _map_row_to_user_record(
        self, row: Dict[str, str], field_mapping: Dict[str, str]
    ) -> UserProviderRecord:
        """Map a row dictionary to UserProviderRecord."""
        # Find NPI column
        npi_column = field_mapping.get("npi", "npi")
        npi = row.get(npi_column, "").strip()

        if not npi:
            raise ValueError("NPI column not found or empty")

        # Map other fields
        user_record = UserProviderRecord(npi=npi)

        # Map name fields
        if "provider_first_name" in field_mapping:
            user_record.provider_first_name = row.get(
                field_mapping["provider_first_name"], ""
            ).strip()
        if "provider_last_name" in field_mapping:
            user_record.provider_last_name = row.get(
                field_mapping["provider_last_name"], ""
            ).strip()
        if "organization_name" in field_mapping:
            user_record.organization_name = row.get(
                field_mapping["organization_name"], ""
            ).strip()
        if "entity_type" in field_mapping:
            user_record.entity_type = row.get(field_mapping["entity_type"], "").strip()
        if "taxonomy_code" in field_mapping:
            user_record.taxonomy_code = row.get(
                field_mapping["taxonomy_code"], ""
            ).strip()

        # Map address fields
        if "practice_address" in field_mapping:
            user_record.practice_address = row.get(
                field_mapping["practice_address"], ""
            ).strip()
        if "practice_city" in field_mapping:
            user_record.practice_city = row.get(
                field_mapping["practice_city"], ""
            ).strip()
        if "practice_state" in field_mapping:
            user_record.practice_state = row.get(
                field_mapping["practice_state"], ""
            ).strip()
        if "practice_postal_code" in field_mapping:
            user_record.practice_postal_code = row.get(
                field_mapping["practice_postal_code"], ""
            ).strip()

        # Store any additional fields
        for user_col, canonical_field in field_mapping.items():
            if canonical_field not in [
                "npi",
                "provider_first_name",
                "provider_last_name",
                "organization_name",
                "entity_type",
                "taxonomy_code",
                "practice_address",
                "practice_city",
                "practice_state",
                "practice_postal_code",
            ]:
                user_record.additional_fields[canonical_field] = row.get(user_col, "").strip()

        return user_record

    def _validate_single_record(
        self, user_record: UserProviderRecord
    ) -> ValidationResult:
        """Validate a single user record against the registry."""
        result = ValidationResult(
            npi=user_record.npi,
            status=ValidationStatus.ERROR,
            user_record=user_record,
        )

        # Validate NPI format
        if not validate_npi_format(user_record.npi):
            result.error_message = f"Invalid NPI format: {user_record.npi}"
            result.status = ValidationStatus.ERROR
            return result

        # Lookup provider
        try:
            registry_record = self.lookup_service.lookup_npi(user_record.npi)
            result.registry_record = registry_record
        except Exception as e:
            result.error_message = str(e)
            result.status = ValidationStatus.NOT_FOUND
            return result

        # Compare fields
        self._compare_fields(user_record, registry_record, result)

        # Determine overall status
        if result.mismatch_count == 0:
            result.status = ValidationStatus.MATCH
        else:
            result.status = ValidationStatus.MISMATCH

        return result

    def _compare_fields(
        self,
        user_record: UserProviderRecord,
        registry_record: ProviderRecord,
        result: ValidationResult,
    ) -> None:
        """Compare user record fields with registry record."""
        # Compare names
        if user_record.provider_first_name or user_record.provider_last_name:
            name_comparison = compare_name(
                user_record.provider_first_name,
                user_record.provider_last_name,
                registry_record.provider_first_name,
                registry_record.provider_last_name,
            )
            result.add_comparison(name_comparison)

        # Compare organization name
        if user_record.organization_name:
            strategy = get_strategy("organization_name")
            comparison = strategy.compare(
                "organization_name",
                user_record.organization_name,
                registry_record.organization_name,
            )
            result.add_comparison(comparison)

        # Compare taxonomy
        if user_record.taxonomy_code:
            registry_taxonomy = (
                registry_record.primary_taxonomy.code
                if registry_record.primary_taxonomy
                else None
            )
            strategy = get_strategy("taxonomy_code")
            comparison = strategy.compare(
                "taxonomy_code",
                user_record.taxonomy_code,
                registry_taxonomy,
            )
            result.add_comparison(comparison)

        # Compare address
        if user_record.practice_address:
            registry_address = (
                registry_record.practice_location.to_string()
                if registry_record.practice_location
                else None
            )
            address_comparison = compare_address(
                user_record.practice_address,
                registry_address,
            )
            result.add_comparison(address_comparison)

        # Compare entity type
        if user_record.entity_type:
            strategy = get_strategy("entity_type")
            registry_entity_type = (
                "Individual" if registry_record.is_individual else "Organization"
            )
            comparison = strategy.compare(
                "entity_type",
                user_record.entity_type,
                registry_entity_type,
            )
            result.add_comparison(comparison)

