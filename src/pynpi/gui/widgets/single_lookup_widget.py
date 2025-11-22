"""Widget for single NPI lookup."""

from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..viewmodels.single_lookup_vm import SingleLookupViewModel
from ...domain.models import ProviderRecord


class SingleLookupWidget(QWidget):
    """Widget for single NPI lookup."""

    def __init__(self, view_model: SingleLookupViewModel, parent=None):
        """Initialize the widget."""
        super().__init__(parent)
        self.view_model = view_model
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Setup the UI components."""
        layout = QVBoxLayout()

        # NPI input
        npi_label = QLabel("Enter NPI (10 digits):")
        layout.addWidget(npi_label)

        self.npi_input = QLineEdit()
        self.npi_input.setPlaceholderText("1234567890")
        self.npi_input.setMaxLength(10)
        layout.addWidget(self.npi_input)

        # Lookup button
        self.lookup_button = QPushButton("Lookup")
        self.lookup_button.clicked.connect(self._on_lookup_clicked)
        layout.addWidget(self.lookup_button)

        # Status label
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        # Results display
        self.results_display = QTextEdit()
        self.results_display.setReadOnly(True)
        self.results_display.setPlaceholderText("Provider information will appear here...")
        layout.addWidget(self.results_display)

        self.setLayout(layout)

    def _connect_signals(self) -> None:
        """Connect view model signals to UI updates."""
        self.view_model.status_changed.connect(self._on_status_changed)
        self.view_model.provider_found.connect(self._on_provider_found)
        self.view_model.error_occurred.connect(self._on_error)

    def _on_lookup_clicked(self) -> None:
        """Handle lookup button click."""
        npi = self.npi_input.text().strip()
        if npi:
            self.view_model.lookup_npi(npi)

    def _on_status_changed(self, message: str) -> None:
        """Update status label."""
        self.status_label.setText(message)

    def _on_provider_found(self, provider: ProviderRecord) -> None:
        """Display provider information."""
        text = self._format_provider_info(provider)
        self.results_display.setPlainText(text)

    def _on_error(self, error_message: str) -> None:
        """Display error message."""
        self.results_display.setPlainText(f"Error: {error_message}")

    def _format_provider_info(self, provider: ProviderRecord) -> str:
        """Format provider record as text."""
        lines = []
        
        # Basic Information
        lines.append("=" * 80)
        lines.append("BASIC INFORMATION")
        lines.append("=" * 80)
        lines.append(f"NPI: {provider.npi}")
        lines.append(f"Name: {provider.display_name}")
        lines.append(f"Entity Type: {provider.enumeration_type}")
        lines.append(f"Status: {'Active' if provider.status == 'A' else 'Inactive'}")
        
        if provider.enumeration_date:
            lines.append(f"Enumeration Date: {provider.enumeration_date.strftime('%Y-%m-%d')}")
        if provider.last_updated:
            lines.append(f"Last Updated: {provider.last_updated.strftime('%Y-%m-%d')}")
        if provider.certification_date:
            lines.append(f"Certification Date: {provider.certification_date.strftime('%Y-%m-%d')}")
        
        # Organization-specific fields
        if provider.is_organization:
            if provider.organizational_subpart:
                lines.append(f"Organizational Subpart: {provider.organizational_subpart}")
            if provider.authorized_official_first_name or provider.authorized_official_last_name:
                lines.append(f"\nAuthorized Official:")
                if provider.authorized_official_first_name:
                    lines.append(f"  Name: {provider.authorized_official_first_name} {provider.authorized_official_last_name or ''}")
                if provider.authorized_official_title_or_position:
                    lines.append(f"  Title: {provider.authorized_official_title_or_position}")
                if provider.authorized_official_telephone_number:
                    lines.append(f"  Telephone: {provider.authorized_official_telephone_number}")

        # All Addresses
        if provider.all_addresses:
            lines.append(f"\n{'=' * 80}")
            lines.append("ADDRESSES")
            lines.append("=" * 80)
            for i, addr in enumerate(provider.all_addresses, 1):
                purpose = addr.address_purpose or "UNKNOWN"
                lines.append(f"\n{purpose} Address:")
                lines.append(f"  {addr.to_string()}")
                if addr.telephone_number:
                    lines.append(f"  Telephone: {addr.telephone_number}")
                if addr.fax_number:
                    lines.append(f"  Fax: {addr.fax_number}")
                if addr.address_type:
                    lines.append(f"  Type: {addr.address_type}")

        # All Taxonomies
        if provider.taxonomies:
            lines.append(f"\n{'=' * 80}")
            lines.append("TAXONOMIES")
            lines.append("=" * 80)
            for i, tax in enumerate(provider.taxonomies, 1):
                primary_marker = " (PRIMARY)" if tax.primary else ""
                lines.append(f"\nTaxonomy {i}{primary_marker}:")
                lines.append(f"  Code: {tax.code}")
                if tax.desc:
                    lines.append(f"  Description: {tax.desc}")
                if tax.taxonomy_group:
                    lines.append(f"  Group: {tax.taxonomy_group}")
                if tax.state:
                    lines.append(f"  State: {tax.state}")
                if tax.license:
                    lines.append(f"  License: {tax.license}")

        # Other Names
        if provider.other_names:
            lines.append(f"\n{'=' * 80}")
            lines.append("OTHER NAMES")
            lines.append("=" * 80)
            for other_name in provider.other_names:
                name_type = other_name.get("type", "Unknown")
                org_name = other_name.get("organization_name") or other_name.get("name", "")
                lines.append(f"  {name_type}: {org_name}")

        # Identifiers
        if provider.identifiers:
            lines.append(f"\n{'=' * 80}")
            lines.append("IDENTIFIERS")
            lines.append("=" * 80)
            for identifier in provider.identifiers:
                identifier_type = identifier.get("type", "Unknown")
                identifier_value = identifier.get("value", identifier.get("identifier", ""))
                lines.append(f"  {identifier_type}: {identifier_value}")

        # Endpoints
        if provider.endpoints:
            lines.append(f"\n{'=' * 80}")
            lines.append("ENDPOINTS")
            lines.append("=" * 80)
            for endpoint in provider.endpoints:
                endpoint_type = endpoint.get("endpointType", "Unknown")
                endpoint_value = endpoint.get("endpoint", endpoint.get("value", ""))
                lines.append(f"  {endpoint_type}: {endpoint_value}")

        return "\n".join(lines)

