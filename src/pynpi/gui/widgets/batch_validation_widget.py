"""Widget for batch validation."""

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..viewmodels.batch_validation_vm import BatchValidationViewModel
from ...domain.models import ValidationResult, ValidationStatus


class BatchValidationWidget(QWidget):
    """Widget for batch validation."""

    def __init__(self, view_model: BatchValidationViewModel, parent=None):
        """Initialize the widget."""
        super().__init__(parent)
        self.view_model = view_model
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Setup the UI components."""
        layout = QVBoxLayout()

        # File selection
        file_layout = QVBoxLayout()
        file_label = QLabel("Select CSV or Excel file:")
        file_layout.addWidget(file_label)

        self.file_path_label = QLabel("No file selected")
        file_layout.addWidget(self.file_path_label)

        self.select_file_button = QPushButton("Select File...")
        self.select_file_button.clicked.connect(self._on_select_file)
        file_layout.addWidget(self.select_file_button)

        layout.addLayout(file_layout)

        # Validation button
        self.validate_button = QPushButton("Validate")
        self.validate_button.setEnabled(False)
        self.validate_button.clicked.connect(self._on_validate_clicked)
        layout.addWidget(self.validate_button)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(5)
        self.results_table.setHorizontalHeaderLabels(
            ["NPI", "Status", "Mismatches", "Mismatched Fields", "Error"]
        )
        self.results_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.results_table.itemDoubleClicked.connect(self._on_row_double_clicked)
        layout.addWidget(self.results_table)
        
        # Store results for detail view
        self.current_results: list[ValidationResult] = []

        # Export button
        self.export_button = QPushButton("Export Results...")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self._on_export_clicked)
        layout.addWidget(self.export_button)

        self.setLayout(layout)

        self.selected_file_path: str = ""

    def _connect_signals(self) -> None:
        """Connect view model signals to UI updates."""
        self.view_model.status_changed.connect(self._on_status_changed)
        self.view_model.progress_changed.connect(self._on_progress_changed)
        self.view_model.results_changed.connect(self._on_results_changed)
        self.view_model.error_occurred.connect(self._on_error)

    def _on_select_file(self) -> None:
        """Handle file selection."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select CSV or Excel File",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx *.xls);;All Files (*)",
        )
        if file_path:
            self.selected_file_path = file_path
            self.file_path_label.setText(file_path)
            self.validate_button.setEnabled(True)

    def _on_validate_clicked(self) -> None:
        """Handle validate button click."""
        if not self.selected_file_path:
            return

        # Field mapping - maps CSV column names to canonical field names
        # This is a simple 1:1 mapping. In a full implementation, this would
        # be configurable through a dialog that lets users map their columns.
        field_mapping = {
            "npi": "npi",
            "provider_first_name": "provider_first_name",
            "provider_last_name": "provider_last_name",
            "organization_name": "organization_name",
            "entity_type": "entity_type",
            "taxonomy_code": "taxonomy_code",
            "practice_address": "practice_address",
            "practice_city": "practice_city",
            "practice_state": "practice_state",
            "practice_postal_code": "practice_postal_code",
        }

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.view_model.validate_file(self.selected_file_path, field_mapping)

    def _on_progress_changed(self, processed: int, total: int) -> None:
        """Update progress bar."""
        if total > 0:
            progress = int((processed / total) * 100)
            self.progress_bar.setValue(progress)
            self.progress_bar.setMaximum(100)

    def _on_results_changed(self, results: list[ValidationResult]) -> None:
        """Update results table."""
        self.progress_bar.setVisible(False)
        self.current_results = results
        self.results_table.setRowCount(len(results))

        for row, result in enumerate(results):
            # NPI
            self.results_table.setItem(row, 0, QTableWidgetItem(result.npi))
            
            # Status (with color coding - improved contrast)
            status_item = QTableWidgetItem(result.status.value)
            if result.status == ValidationStatus.MATCH:
                status_item.setBackground(QColor(200, 255, 200))  # lighter green
                status_item.setForeground(QColor(0, 100, 0))  # dark green text
            elif result.status == ValidationStatus.MISMATCH:
                status_item.setBackground(QColor(255, 255, 200))  # lighter yellow
                status_item.setForeground(QColor(150, 100, 0))  # dark orange/brown text
            elif result.status == ValidationStatus.NOT_FOUND:
                status_item.setBackground(QColor(255, 200, 200))  # lighter red/pink
                status_item.setForeground(QColor(150, 0, 0))  # dark red text
            elif result.status == ValidationStatus.ERROR:
                status_item.setBackground(QColor(255, 180, 180))  # lighter red
                status_item.setForeground(QColor(150, 0, 0))  # dark red text
            self.results_table.setItem(row, 1, status_item)
            
            # Mismatch count
            self.results_table.setItem(
                row, 2, QTableWidgetItem(str(result.mismatch_count))
            )
            
            # Mismatched fields
            mismatched_fields = []
            for comparison in result.field_comparisons:
                if not comparison.matches:
                    mismatched_fields.append(comparison.field_name)
            mismatched_text = ", ".join(mismatched_fields) if mismatched_fields else ""
            self.results_table.setItem(row, 3, QTableWidgetItem(mismatched_text))
            
            # Error message
            error_text = result.error_message or ""
            self.results_table.setItem(row, 4, QTableWidgetItem(error_text))

        # Resize columns to fit content
        self.results_table.resizeColumnsToContents()
        self.export_button.setEnabled(True)

    def _on_status_changed(self, message: str) -> None:
        """Update status label."""
        self.status_label.setText(message)

    def _on_error(self, error_message: str) -> None:
        """Display error message."""
        self.status_label.setText(f"Error: {error_message}")

    def _on_row_double_clicked(self, item: QTableWidgetItem) -> None:
        """Show detailed comparison when a row is double-clicked."""
        row = item.row()
        if row < len(self.current_results):
            result = self.current_results[row]
            self._show_detail_dialog(result)

    def _show_detail_dialog(self, result: ValidationResult) -> None:
        """Show a dialog with detailed comparison information."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Validation Details - NPI {result.npi}")
        dialog.setMinimumSize(600, 400)
        
        layout = QVBoxLayout()
        
        # Summary
        summary_text = f"""
Status: {result.status.value}
Mismatch Count: {result.mismatch_count}
"""
        if result.error_message:
            summary_text += f"Error: {result.error_message}\n"
        
        summary_label = QLabel(summary_text)
        layout.addWidget(summary_label)
        
        # Detailed comparisons
        if result.field_comparisons:
            details_text = "\n" + "=" * 80 + "\n"
            details_text += "FIELD COMPARISONS\n"
            details_text += "=" * 80 + "\n\n"
            
            for comp in result.field_comparisons:
                match_status = "✓ MATCH" if comp.matches else "✗ MISMATCH"
                details_text += f"{comp.field_name}: {match_status}\n"
                details_text += f"  User Value: {comp.user_value or '(empty)'}\n"
                details_text += f"  Registry Value: {comp.registry_value or '(empty)'}\n"
                details_text += f"  Comparison: {comp.comparison_strategy}\n"
                if comp.notes:
                    details_text += f"  Notes: {comp.notes}\n"
                details_text += "\n"
        else:
            details_text = "\nNo field comparisons available.\n"
        
        details_display = QTextEdit()
        details_display.setReadOnly(True)
        details_display.setPlainText(details_text)
        layout.addWidget(details_display)
        
        # Close button
        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        
        dialog.setLayout(layout)
        dialog.exec()

    def _on_export_clicked(self) -> None:
        """Handle export button click."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Results",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx);;All Files (*)",
        )
        if file_path:
            format = "auto"
            if file_path.endswith(".csv"):
                format = "csv"
            elif file_path.endswith(".xlsx"):
                format = "excel"
            self.view_model.export_results(file_path, format)

