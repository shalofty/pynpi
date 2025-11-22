"""Reusable table widget for displaying validation results."""

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem

from ...domain.models import ValidationResult


class ResultsTableWidget(QTableWidget):
    """Table widget for displaying validation results."""

    def __init__(self, parent=None):
        """Initialize the results table."""
        super().__init__(parent)
        self._setup_table()

    def _setup_table(self) -> None:
        """Setup table columns and headers."""
        self.setColumnCount(5)
        self.setHorizontalHeaderLabels(
            ["NPI", "Status", "Mismatches", "Provider Name", "Error"]
        )
        self.setAlternatingRowColors(True)

    def set_results(self, results: list[ValidationResult]) -> None:
        """
        Populate table with validation results.

        Args:
            results: List of ValidationResult objects
        """
        self.setRowCount(len(results))

        for row, result in enumerate(results):
            # NPI
            self.setItem(row, 0, QTableWidgetItem(result.npi))

            # Status
            status_item = QTableWidgetItem(result.status.value)
            # Color code status
            if result.status.value == "match":
                status_item.setBackground("lightgreen")
            elif result.status.value == "mismatch":
                status_item.setBackground("yellow")
            elif result.status.value == "not_found":
                status_item.setBackground("lightcoral")
            elif result.status.value == "error":
                status_item.setBackground("red")
            self.setItem(row, 1, status_item)

            # Mismatch count
            self.setItem(row, 2, QTableWidgetItem(str(result.mismatch_count)))

            # Provider name
            if result.registry_record:
                name = result.registry_record.display_name
            elif result.user_record:
                if result.user_record.organization_name:
                    name = result.user_record.organization_name
                else:
                    name = f"{result.user_record.provider_first_name or ''} {result.user_record.provider_last_name or ''}".strip()
            else:
                name = ""
            self.setItem(row, 3, QTableWidgetItem(name))

            # Error message
            error_text = result.error_message or ""
            self.setItem(row, 4, QTableWidgetItem(error_text))

        self.resizeColumnsToContents()

