"""Domain-level exceptions."""


class DomainException(Exception):
    """Base exception for domain layer."""

    pass


class InvalidNPIError(DomainException):
    """Raised when an NPI format is invalid."""

    def __init__(self, npi: str, message: str = "Invalid NPI format"):
        self.npi = npi
        super().__init__(f"{message}: {npi}")


class ProviderNotFoundError(DomainException):
    """Raised when a provider is not found in the registry."""

    def __init__(self, npi: str):
        self.npi = npi
        super().__init__(f"Provider with NPI {npi} not found in registry")


class ValidationError(DomainException):
    """Raised when validation fails."""

    pass

