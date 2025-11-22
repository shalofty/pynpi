"""Caching layer for provider records."""

import logging
import sqlite3
from pathlib import Path
from typing import Optional

from ..domain.models import ProviderRecord

logger = logging.getLogger(__name__)


class ProviderCache:
    """SQLite-based cache for provider records."""

    def __init__(self, cache_file: str = "npi_cache.db"):
        """
        Initialize provider cache.

        Args:
            cache_file: Path to SQLite database file
        """
        self.cache_file = Path(cache_file)
        self._init_database()

    def _init_database(self) -> None:
        """Initialize the cache database schema."""
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.cache_file) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS provider_cache (
                    npi TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def get(self, npi: str) -> Optional[ProviderRecord]:
        """
        Retrieve a provider record from cache.

        Args:
            npi: NPI number

        Returns:
            ProviderRecord if found in cache, None otherwise
        """
        try:
            with sqlite3.connect(self.cache_file) as conn:
                cursor = conn.execute(
                    "SELECT data FROM provider_cache WHERE npi = ?", (npi,)
                )
                row = cursor.fetchone()
                if row:
                    import json
                    from datetime import datetime

                    data = json.loads(row[0])
                    # Reconstruct ProviderRecord from JSON
                    # This is a simplified version - you may want to use a more robust serialization
                    logger.debug(f"Cache hit for NPI: {npi}")
                    return self._deserialize_record(data)
        except Exception as e:
            logger.warning(f"Error reading from cache for NPI {npi}: {e}")

        return None

    def set(self, npi: str, record: ProviderRecord) -> None:
        """
        Store a provider record in cache.

        Args:
            npi: NPI number
            record: ProviderRecord to cache
        """
        try:
            with sqlite3.connect(self.cache_file) as conn:
                data = self._serialize_record(record)
                conn.execute(
                    "INSERT OR REPLACE INTO provider_cache (npi, data) VALUES (?, ?)",
                    (npi, data),
                )
                conn.commit()
                logger.debug(f"Cached provider record for NPI: {npi}")
        except Exception as e:
            logger.warning(f"Error writing to cache for NPI {npi}: {e}")

    def clear(self) -> None:
        """Clear all cached records."""
        try:
            with sqlite3.connect(self.cache_file) as conn:
                conn.execute("DELETE FROM provider_cache")
                conn.commit()
                logger.info("Cache cleared")
        except Exception as e:
            logger.warning(f"Error clearing cache: {e}")

    def _serialize_record(self, record: ProviderRecord) -> str:
        """Serialize ProviderRecord to JSON string."""
        import json
        from datetime import datetime

        data = {
            "npi": record.npi,
            "enumeration_type": record.enumeration_type,
            "enumeration_date": (
                record.enumeration_date.isoformat()
                if record.enumeration_date
                else None
            ),
            "last_updated": (
                record.last_updated.isoformat() if record.last_updated else None
            ),
            "status": record.status,
            "provider_first_name": record.provider_first_name,
            "provider_middle_name": record.provider_middle_name,
            "provider_last_name": record.provider_last_name,
            "provider_name_prefix_text": record.provider_name_prefix_text,
            "provider_name_suffix_text": record.provider_name_suffix_text,
            "provider_credential_text": record.provider_credential_text,
            "organization_name": record.organization_name,
            "practice_location": (
                {
                    "address_1": record.practice_location.address_1,
                    "address_2": record.practice_location.address_2,
                    "city": record.practice_location.city,
                    "state": record.practice_location.state,
                    "postal_code": record.practice_location.postal_code,
                    "country_code": record.practice_location.country_code,
                    "telephone_number": record.practice_location.telephone_number,
                    "fax_number": record.practice_location.fax_number,
                }
                if record.practice_location
                else None
            ),
            "mailing_address": (
                {
                    "address_1": record.mailing_address.address_1,
                    "address_2": record.mailing_address.address_2,
                    "city": record.mailing_address.city,
                    "state": record.mailing_address.state,
                    "postal_code": record.mailing_address.postal_code,
                    "country_code": record.mailing_address.country_code,
                    "telephone_number": record.mailing_address.telephone_number,
                    "fax_number": record.mailing_address.fax_number,
                }
                if record.mailing_address
                else None
            ),
            "taxonomies": [
                {
                    "code": t.code,
                    "desc": t.desc,
                    "primary": t.primary,
                    "state": t.state,
                    "license": t.license,
                }
                for t in record.taxonomies
            ],
            "other_identifiers": record.other_identifiers,
            "organizational_subpart": record.organizational_subpart,
            "certification_date": (
                record.certification_date.isoformat()
                if record.certification_date
                else None
            ),
            "authorized_official_first_name": record.authorized_official_first_name,
            "authorized_official_last_name": record.authorized_official_last_name,
            "authorized_official_telephone_number": record.authorized_official_telephone_number,
            "authorized_official_title_or_position": record.authorized_official_title_or_position,
            "other_names": record.other_names,
            "identifiers": record.identifiers,
            "endpoints": record.endpoints,
        }
        return json.dumps(data)

    def _deserialize_record(self, data: dict) -> ProviderRecord:
        """Deserialize JSON dict to ProviderRecord."""
        from datetime import datetime
        from ..domain.models import Address, Taxonomy, ProviderRecord

        practice_location = None
        if data.get("practice_location"):
            addr_data = data["practice_location"]
            practice_location = Address(
                address_1=addr_data.get("address_1"),
                address_2=addr_data.get("address_2"),
                city=addr_data.get("city"),
                state=addr_data.get("state"),
                postal_code=addr_data.get("postal_code"),
                country_code=addr_data.get("country_code"),
                telephone_number=addr_data.get("telephone_number"),
                fax_number=addr_data.get("fax_number"),
            )

        mailing_address = None
        if data.get("mailing_address"):
            addr_data = data["mailing_address"]
            mailing_address = Address(
                address_1=addr_data.get("address_1"),
                address_2=addr_data.get("address_2"),
                city=addr_data.get("city"),
                state=addr_data.get("state"),
                postal_code=addr_data.get("postal_code"),
                country_code=addr_data.get("country_code"),
                telephone_number=addr_data.get("telephone_number"),
                fax_number=addr_data.get("fax_number"),
            )

        taxonomies = [
            Taxonomy(
                code=t["code"],
                desc=t.get("desc"),
                primary=t.get("primary", False),
                state=t.get("state"),
                license=t.get("license"),
            )
            for t in data.get("taxonomies", [])
        ]

        enum_date = None
        if data.get("enumeration_date"):
            try:
                enum_date = datetime.fromisoformat(data["enumeration_date"])
            except (ValueError, TypeError):
                pass

        last_updated = None
        if data.get("last_updated"):
            try:
                last_updated = datetime.fromisoformat(data["last_updated"])
            except (ValueError, TypeError):
                pass

        cert_date = None
        if data.get("certification_date"):
            try:
                cert_date = datetime.fromisoformat(data["certification_date"])
            except (ValueError, TypeError):
                pass

        return ProviderRecord(
            npi=data["npi"],
            enumeration_type=data["enumeration_type"],
            enumeration_date=enum_date,
            last_updated=last_updated,
            status=data.get("status", "A"),
            provider_first_name=data.get("provider_first_name"),
            provider_middle_name=data.get("provider_middle_name"),
            provider_last_name=data.get("provider_last_name"),
            provider_name_prefix_text=data.get("provider_name_prefix_text"),
            provider_name_suffix_text=data.get("provider_name_suffix_text"),
            provider_credential_text=data.get("provider_credential_text"),
            organization_name=data.get("organization_name"),
            practice_location=practice_location,
            mailing_address=mailing_address,
            taxonomies=taxonomies,
            other_identifiers=data.get("other_identifiers", []),
            organizational_subpart=data.get("organizational_subpart"),
            certification_date=cert_date,
            authorized_official_first_name=data.get("authorized_official_first_name"),
            authorized_official_last_name=data.get("authorized_official_last_name"),
            authorized_official_telephone_number=data.get("authorized_official_telephone_number"),
            authorized_official_title_or_position=data.get("authorized_official_title_or_position"),
            other_names=data.get("other_names", []),
            identifiers=data.get("identifiers", []),
            endpoints=data.get("endpoints", []),
        )

