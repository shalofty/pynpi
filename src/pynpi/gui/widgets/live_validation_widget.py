"""Widget for live validation with spreadsheet-like interface."""

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from PySide6.QtCore import QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ..viewmodels.live_validation_vm import LiveValidationViewModel
from ...domain.models import ValidationResult, ValidationStatus
from ...infrastructure.io_csv import read_csv, write_csv
from ...infrastructure.io_excel import read_excel, write_excel


@dataclass
class UndoAction:
    """Represents an undo action."""
    row: int
    column: int
    old_value: str
    new_value: str


class LiveValidationWidget(QWidget):
    """Widget for live validation with spreadsheet view."""

    def __init__(self, view_model: LiveValidationViewModel, parent=None):
        """Initialize the widget."""
        super().__init__(parent)
        self.view_model = view_model
        self.original_data: List[Dict[str, str]] = []
        self.column_headers: List[str] = []
        self.validation_results: List[ValidationResult] = []
        
        # Track which rows are registry rows (for copy-up feature)
        self.registry_row_indices: set[int] = set()
        # Track original CSV row indices (before registry rows inserted)
        self.csv_row_to_original_index: Dict[int, int] = {}
        
        # Undo history
        self.undo_history: List[UndoAction] = []
        
        # Batch mode
        self.batch_mode: bool = False
        self.selected_registry_rows: set[int] = set()
        
        # State tracking
        self.is_dirty: bool = False  # Track if data has unsaved changes
        self.validated_npis: Set[str] = set()  # Track which NPIs have been validated
        self.auto_save_path: Optional[str] = None  # Path to auto-save file
        self.auto_save_timer: Optional[QTimer] = None
        self.current_validation_temp_file: Optional[str] = None  # Track temp file for cleanup
        self.npi_to_row_index: Dict[str, int] = {}  # Map NPI to row index for validation results
        
        self._setup_ui()
        self._connect_signals()
        self._initialize_blank_spreadsheet()

    def _setup_ui(self) -> None:
        """Setup the UI components."""
        layout = QVBoxLayout()

        # Toolbar with all tools
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        
        # File operations
        self.new_spreadsheet_button = QPushButton("New Spreadsheet")
        self.new_spreadsheet_button.clicked.connect(self._on_new_spreadsheet)
        toolbar.addWidget(self.new_spreadsheet_button)
        
        self.import_file_button = QPushButton("Import File...")
        self.import_file_button.clicked.connect(self._on_import_file)
        toolbar.addWidget(self.import_file_button)
        
        toolbar.addSeparator()
        
        # Column management
        self.add_column_button = QPushButton("Add Column")
        self.add_column_button.clicked.connect(self._on_add_column)
        toolbar.addWidget(self.add_column_button)
        
        self.remove_column_button = QPushButton("Remove Column")
        self.remove_column_button.clicked.connect(self._on_remove_column)
        toolbar.addWidget(self.remove_column_button)
        
        toolbar.addSeparator()
        
        # Validation and export
        self.validate_button = QPushButton("Validate")
        self.validate_button.setEnabled(False)
        self.validate_button.clicked.connect(self._on_validate_clicked)
        toolbar.addWidget(self.validate_button)
        
        self.export_button = QPushButton("Export...")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self._on_export_clicked)
        toolbar.addWidget(self.export_button)
        
        toolbar.addSeparator()
        
        # Copy actions
        self.batch_mode_button = QPushButton("Batch Mode: Off")
        self.batch_mode_button.setCheckable(True)
        self.batch_mode_button.clicked.connect(self._toggle_batch_mode)
        toolbar.addWidget(self.batch_mode_button)
        
        self.undo_button = QPushButton("Undo")
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(self._undo_last_action)
        toolbar.addWidget(self.undo_button)
        
        layout.addWidget(toolbar)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        # Spreadsheet table
        self.spreadsheet_table = QTableWidget()
        self.spreadsheet_table.setAlternatingRowColors(True)
        self.spreadsheet_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.spreadsheet_table.customContextMenuRequested.connect(self._show_context_menu)
        self.spreadsheet_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.spreadsheet_table.itemDoubleClicked.connect(self._on_cell_double_clicked)
        self.spreadsheet_table.setMouseTracking(True)  # Enable hover tracking
        layout.addWidget(self.spreadsheet_table)

        self.setLayout(layout)

        self.selected_file_path: str = ""
        
        # Setup keyboard shortcuts
        self._setup_shortcuts()
        
        # Setup auto-save timer
        self._setup_auto_save()

    def _initialize_blank_spreadsheet(self) -> None:
        """Initialize a blank spreadsheet with all registry columns and empty rows."""
        # Get all registry field names
        self.column_headers = self._get_all_registry_field_names()
        
        # Initialize with 50 empty rows
        initial_row_count = 50
        
        # Set up table
        self.spreadsheet_table.setColumnCount(len(self.column_headers))
        self.spreadsheet_table.setHorizontalHeaderLabels(self.column_headers)
        self.spreadsheet_table.setRowCount(initial_row_count)
        
        # Make table editable (except registry rows will be made read-only later)
        self.spreadsheet_table.setEditTriggers(QTableWidget.EditTrigger.AllEditTriggers)
        
        # Create empty data structure
        self.original_data = []
        for _ in range(initial_row_count):
            row_data = {header: "" for header in self.column_headers}
            self.original_data.append(row_data)
        
        # Populate table with empty editable cells
        for row_idx in range(initial_row_count):
            for col_idx, header in enumerate(self.column_headers):
                item = QTableWidgetItem("")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                self.spreadsheet_table.setItem(row_idx, col_idx, item)
        
        # Connect cell change signal to track dirty state
        self.spreadsheet_table.itemChanged.connect(self._on_cell_changed)
        
        # Connect header context menu for column management
        header = self.spreadsheet_table.horizontalHeader()
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._show_column_header_menu)
        
        self.spreadsheet_table.resizeColumnsToContents()
        self.status_label.setText("Blank spreadsheet ready")
        self.is_dirty = False

    def _setup_auto_save(self) -> None:
        """Setup auto-save timer."""
        # Create temp file path
        temp_dir = Path(tempfile.gettempdir())
        self.auto_save_path = str(temp_dir / f"pynpi_autosave_{id(self)}.xlsx")
        
        # Create timer for auto-save (every 30 seconds)
        self.auto_save_timer = QTimer(self)
        self.auto_save_timer.timeout.connect(self._auto_save)
        self.auto_save_timer.start(30000)  # 30 seconds

    def _auto_save(self) -> None:
        """Auto-save current data to temp file."""
        if self.is_dirty and self.original_data:
            try:
                # Export to temp file
                write_excel(self.auto_save_path, self.original_data, sheet_name="Data")
                self.is_dirty = False
                # Optionally show brief status message
                # self.status_label.setText("Auto-saved")
            except Exception as e:
                # Silently fail auto-save (don't interrupt user)
                pass

    def _on_cell_changed(self, item: QTableWidgetItem) -> None:
        """Handle cell change - update original_data and mark as dirty."""
        if self._is_registry_row(item.row()):
            # Don't allow editing registry rows
            return
        
        row = item.row()
        col = item.column()
        
        if row < len(self.original_data) and col < len(self.column_headers):
            header = self.column_headers[col]
            new_value = item.text()
            old_value = self.original_data[row].get(header, "")
            
            if new_value != old_value:
                self.original_data[row][header] = new_value
                self.is_dirty = True
                
                # Update validate button state
                self._update_validate_button_state()

    def _update_validate_button_state(self) -> None:
        """Update validate button enabled state based on whether there's data with NPIs."""
        has_npi_data = False
        for row_data in self.original_data:
            npi = row_data.get("npi", "").strip()
            if npi:
                has_npi_data = True
                break
        
        self.validate_button.setEnabled(has_npi_data)

    def _connect_signals(self) -> None:
        """Connect view model signals to UI updates."""
        self.view_model.status_changed.connect(self._on_status_changed)
        self.view_model.progress_changed.connect(self._on_progress_changed)
        self.view_model.validation_complete.connect(self._on_validation_complete)
        self.view_model.error_occurred.connect(self._on_error)

    def _on_new_spreadsheet(self) -> None:
        """Handle new spreadsheet button - clear and start fresh."""
        if self.is_dirty:
            reply = QMessageBox.question(
                self,
                "Unsaved Changes",
                "You have unsaved changes. Create a new spreadsheet anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        # Clear everything
        self._clear_spreadsheet()
        self._initialize_blank_spreadsheet()

    def _clear_spreadsheet(self) -> None:
        """Clear the spreadsheet and reset state."""
        self.spreadsheet_table.setRowCount(0)
        self.spreadsheet_table.setColumnCount(0)
        self.original_data.clear()
        self.column_headers.clear()
        self.validation_results.clear()
        self.registry_row_indices.clear()
        self.csv_row_to_original_index.clear()
        self.undo_history.clear()
        self.selected_registry_rows.clear()
        self.validated_npis.clear()
        self.is_dirty = False
        self.validate_button.setEnabled(False)
        self.export_button.setEnabled(False)

    def _on_import_file(self) -> None:
        """Handle import file button - append to existing data."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import CSV or Excel File",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx *.xls);;All Files (*)",
        )
        if file_path:
            self._import_file_with_preview(file_path)

    def _import_file_with_preview(self, file_path: str) -> None:
        """Import file with preview dialog showing row count and column matching."""
        try:
            # Read file
            file_path_obj = Path(file_path)
            suffix = file_path_obj.suffix.lower()
            
            if suffix == ".csv":
                import_data = read_csv(file_path)
            elif suffix in [".xlsx", ".xls"]:
                import_data = read_excel(file_path)
            else:
                QMessageBox.warning(self, "Unsupported Format", f"Unsupported file format: {suffix}")
                return
            
            if not import_data:
                QMessageBox.information(self, "Empty File", "The selected file is empty.")
                return
            
            # Analyze columns
            import_headers = set(import_data[0].keys()) if import_data else set()
            existing_headers = set(self.column_headers)
            matching_headers = import_headers & existing_headers
            new_headers = import_headers - existing_headers
            
            # Show preview dialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Import Preview")
            dialog_layout = QVBoxLayout()
            
            info_label = QLabel(
                f"<b>Rows to import:</b> {len(import_data)}<br>"
                f"<b>Matching columns:</b> {len(matching_headers)}<br>"
                f"<b>New columns:</b> {len(new_headers)}"
            )
            dialog_layout.addWidget(info_label)
            
            if new_headers:
                new_cols_label = QLabel("<b>New columns will be added:</b>")
                dialog_layout.addWidget(new_cols_label)
                new_cols_list = QListWidget()
                new_cols_list.addItems(sorted(new_headers))
                dialog_layout.addWidget(new_cols_list)
            
            button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            button_box.accepted.connect(dialog.accept)
            button_box.rejected.connect(dialog.reject)
            dialog_layout.addWidget(button_box)
            
            dialog.setLayout(dialog_layout)
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self._append_import_data(import_data, matching_headers, new_headers)
        
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to import file:\n{str(e)}")

    def _append_import_data(self, import_data: List[Dict[str, str]], matching_headers: Set[str], new_headers: Set[str]) -> None:
        """Append imported data to existing spreadsheet."""
        # Add new columns if any
        if new_headers:
            sorted_new = sorted(new_headers)
            current_col_count = self.spreadsheet_table.columnCount()
            
            for col_name in sorted_new:
                self.column_headers.append(col_name)
                self.spreadsheet_table.insertColumn(current_col_count)
                self.spreadsheet_table.setHorizontalHeaderItem(
                    current_col_count, QTableWidgetItem(col_name)
                )
                current_col_count += 1
                
                # Add empty cells for new columns in existing rows
                for row_idx in range(self.spreadsheet_table.rowCount()):
                    if not self.spreadsheet_table.item(row_idx, current_col_count - 1):
                        item = QTableWidgetItem("")
                        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                        self.spreadsheet_table.setItem(row_idx, current_col_count - 1, item)
        
        # Get current row count
        current_row_count = self.spreadsheet_table.rowCount()
        
        # Append new rows
        for import_row in import_data:
            # Create row data with all columns
            row_data = {}
            for header in self.column_headers:
                if header in import_row:
                    row_data[header] = import_row[header]
                else:
                    row_data[header] = ""
            
            self.original_data.append(row_data)
            
            # Add row to table
            row_idx = self.spreadsheet_table.rowCount()
            self.spreadsheet_table.insertRow(row_idx)
            
            for col_idx, header in enumerate(self.column_headers):
                value = row_data.get(header, "")
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                self.spreadsheet_table.setItem(row_idx, col_idx, item)
        
        self.spreadsheet_table.resizeColumnsToContents()
        self.is_dirty = True
        self._update_validate_button_state()
        self.status_label.setText(f"Imported {len(import_data)} rows. Total: {len(self.original_data)} rows")

    def _on_add_column(self) -> None:
        """Handle add column button."""
        # Get available registry fields not already in use
        available_fields = set(self._get_all_registry_field_names()) - set(self.column_headers)
        
        if not available_fields:
            # Allow custom column name
            name, ok = QInputDialog.getText(
                self,
                "Add Column",
                "Enter column name:",
            )
            if ok and name and name not in self.column_headers:
                self._add_column(name)
        else:
            # Show dialog with available fields
            from PySide6.QtWidgets import QInputDialog
            items = sorted(available_fields)
            name, ok = QInputDialog.getItem(
                self,
                "Add Column",
                "Select column to add:",
                items,
                0,
                False
            )
            if ok and name:
                self._add_column(name)

    def _add_column(self, column_name: str) -> None:
        """Add a new column to the spreadsheet."""
        if column_name in self.column_headers:
            QMessageBox.warning(self, "Column Exists", f"Column '{column_name}' already exists.")
            return
        
        col_idx = self.spreadsheet_table.columnCount()
        self.column_headers.append(column_name)
        self.spreadsheet_table.insertColumn(col_idx)
        self.spreadsheet_table.setHorizontalHeaderItem(col_idx, QTableWidgetItem(column_name))
        
        # Add empty cells for all existing rows
        for row_idx in range(self.spreadsheet_table.rowCount()):
            if not self._is_registry_row(row_idx):
                item = QTableWidgetItem("")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                self.spreadsheet_table.setItem(row_idx, col_idx, item)
                
                # Update original_data
                if row_idx < len(self.original_data):
                    self.original_data[row_idx][column_name] = ""
        
        self.is_dirty = True
        self.spreadsheet_table.resizeColumnsToContents()

    def _on_remove_column(self) -> None:
        """Handle remove column button."""
        if not self.column_headers:
            return
        
        # Show dialog to select column
        col_name, ok = QInputDialog.getItem(
            self,
            "Remove Column",
            "Select column to remove:",
            self.column_headers,
            0,
            False
        )
        
        if ok and col_name:
            # Check if column has data
            col_idx = self.column_headers.index(col_name)
            has_data = False
            for row_data in self.original_data:
                if row_data.get(col_name, "").strip():
                    has_data = True
                    break
            
            if has_data:
                reply = QMessageBox.question(
                    self,
                    "Column Has Data",
                    f"Column '{col_name}' contains data. Remove anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.No:
                    return
            
            self._remove_column(col_name)

    def _remove_column(self, column_name: str) -> None:
        """Remove a column from the spreadsheet."""
        if column_name not in self.column_headers:
            return
        
        col_idx = self.column_headers.index(column_name)
        
        # Remove from headers
        self.column_headers.remove(column_name)
        
        # Remove from table
        self.spreadsheet_table.removeColumn(col_idx)
        
        # Remove from original_data
        for row_data in self.original_data:
            if column_name in row_data:
                del row_data[column_name]
        
        self.is_dirty = True

    def _show_column_header_menu(self, position) -> None:
        """Show context menu for column header."""
        col = self.spreadsheet_table.horizontalHeader().logicalIndexAt(position)
        if col < 0 or col >= len(self.column_headers):
            return
        
        menu = QMenu(self)
        
        add_action = menu.addAction("Add Column...")
        add_action.triggered.connect(self._on_add_column)
        
        remove_action = menu.addAction(f"Remove '{self.column_headers[col]}'...")
        remove_action.triggered.connect(lambda: self._remove_column(self.column_headers[col]))
        
        menu.exec(self.spreadsheet_table.horizontalHeader().mapToGlobal(position))

    def _load_file_into_table(self, file_path: str) -> None:
        """Load CSV/Excel file and display in table."""
        from pathlib import Path

        file_path_obj = Path(file_path)
        suffix = file_path_obj.suffix.lower()

        try:
            if suffix == ".csv":
                self.original_data = read_csv(file_path)
            elif suffix in [".xlsx", ".xls"]:
                self.original_data = read_excel(file_path)
            else:
                self.status_label.setText(f"Unsupported file format: {suffix}")
                return

            if not self.original_data:
                self.status_label.setText("File is empty")
                return

            # Reset state for new file
            self.registry_row_indices.clear()
            self.csv_row_to_original_index.clear()
            self.undo_history.clear()
            self.undo_button.setEnabled(False)
            self.selected_registry_rows.clear()
            self.batch_mode = False
            self.batch_mode_button.setChecked(False)
            self.batch_mode_button.setText("Batch Mode: Off")
            self.validation_results.clear()
            self.export_button.setEnabled(False)  # Disable export until validation is done

            # Get column headers from first row
            self.column_headers = list(self.original_data[0].keys())

            # Populate table
            self.spreadsheet_table.setColumnCount(len(self.column_headers))
            self.spreadsheet_table.setHorizontalHeaderLabels(self.column_headers)
            self.spreadsheet_table.setRowCount(len(self.original_data))

            for row_idx, row_data in enumerate(self.original_data):
                for col_idx, header in enumerate(self.column_headers):
                    value = row_data.get(header, "")
                    item = QTableWidgetItem(str(value))
                    self.spreadsheet_table.setItem(row_idx, col_idx, item)

            self.spreadsheet_table.resizeColumnsToContents()
            self.status_label.setText(f"Loaded {len(self.original_data)} rows")

        except Exception as e:
            self.status_label.setText(f"Error loading file: {str(e)}")

    def _on_validate_clicked(self) -> None:
        """Handle validate button click - validate all rows with NPIs."""
        # Collect rows to validate (skip already validated NPIs and rows without NPIs)
        rows_to_validate = []
        rows_without_npi = []
        
        for row_idx, row_data in enumerate(self.original_data):
            if self._is_registry_row(row_idx):
                continue
            
            npi = row_data.get("npi", "").strip()
            if not npi:
                # Only count as "without NPI" if row has some data
                has_data = any(str(value).strip() for value in row_data.values() if value)
                if has_data:
                    rows_without_npi.append(row_idx)
                continue
            
            # Skip if already validated
            if npi in self.validated_npis:
                continue
            
            rows_to_validate.append((row_idx, npi, row_data))
        
        if not rows_to_validate:
            if rows_without_npi:
                QMessageBox.warning(
                    self,
                    "No Rows to Validate",
                    f"All rows either have no NPI ({len(rows_without_npi)} rows) or have already been validated."
                )
            else:
                QMessageBox.information(self, "No Rows to Validate", "No rows with NPIs found to validate.")
            return
        
        # Show warning if there are rows without NPIs
        if rows_without_npi:
            reply = QMessageBox.question(
                self,
                "Rows Without NPIs",
                f"{len(rows_without_npi)} row(s) without NPIs will be skipped. Continue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        # Highlight rows without NPIs
        self._highlight_rows_without_npi(rows_without_npi)
        
        # Create temp file with rows to validate
        temp_file = self._create_temp_validation_file(rows_to_validate)
        
        # Field mapping - maps column names to canonical field names
        field_mapping = {col: col for col in self.column_headers}
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.view_model.validate_file(temp_file, field_mapping)

    def _validate_single_row(self, row: int) -> None:
        """Validate a single row."""
        if row >= len(self.original_data) or self._is_registry_row(row):
            return
        
        row_data = self.original_data[row]
        npi = row_data.get("npi", "").strip()
        
        if not npi:
            QMessageBox.warning(self, "No NPI", "This row does not have an NPI to validate.")
            return
        
        # Skip if already validated
        if npi in self.validated_npis:
            QMessageBox.information(self, "Already Validated", f"NPI {npi} has already been validated.")
            return
        
        # Create temp file with single row
        temp_file = self._create_temp_validation_file([(row, npi, row_data)])
        
        # Field mapping
        field_mapping = {col: col for col in self.column_headers}
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.view_model.validate_file(temp_file, field_mapping)

    def _create_temp_validation_file(self, rows_to_validate: List[Tuple[int, str, Dict[str, str]]]) -> str:
        """Create a temporary file with rows to validate."""
        import tempfile
        import csv
        
        # Clean up previous temp file if exists
        if self.current_validation_temp_file:
            try:
                Path(self.current_validation_temp_file).unlink()
            except:
                pass
        
        # Create new temp file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='')
        
        # Write header and rows
        writer = csv.DictWriter(temp_file, fieldnames=self.column_headers)
        writer.writeheader()
        
        # Track NPI to row index mapping
        self.npi_to_row_index.clear()
        for row_idx, npi, row_data in rows_to_validate:
            writer.writerow(row_data)
            self.npi_to_row_index[npi] = row_idx
        
        temp_file.close()
        self.current_validation_temp_file = temp_file.name
        return temp_file.name

    def _highlight_rows_without_npi(self, row_indices: List[int]) -> None:
        """Highlight rows that don't have NPIs."""
        warning_color = QColor(255, 240, 200)  # Light orange
        text_color = QColor(150, 100, 0)  # Dark orange
        
        for row_idx in row_indices:
            if self._is_registry_row(row_idx):
                continue
            
            for col_idx in range(self.spreadsheet_table.columnCount()):
                item = self.spreadsheet_table.item(row_idx, col_idx)
                if item:
                    item.setBackground(warning_color)
                    item.setForeground(text_color)

    def _on_progress_changed(self, processed: int, total: int) -> None:
        """Update progress bar."""
        if total > 0:
            progress = int((processed / total) * 100)
            self.progress_bar.setValue(progress)
            self.progress_bar.setMaximum(100)

    def _on_validation_complete(self, results: List[ValidationResult]) -> None:
        """Handle validation completion - update table with colors and comparison rows."""
        self.progress_bar.setVisible(False)
        
        # Track validated NPIs
        for result in results:
            if result.npi:
                self.validated_npis.add(result.npi)
        
        # Append to existing validation results
        self.validation_results.extend(results)

        # Create a mapping of NPI to result for quick lookup
        result_map = {r.npi: r for r in results}

        # First, identify all registry-only fields that should be added as columns
        registry_only_fields = set()
        for result in results:
            if result.registry_record:
                registry_fields = self._get_all_registry_fields(result.registry_record)
                # Find fields that aren't in the original CSV columns
                for field in registry_fields.keys():
                    if field not in self.column_headers:
                        registry_only_fields.add(field)

        # Add new columns for registry-only fields
        if registry_only_fields:
            # Sort for consistent ordering
            new_columns = sorted(registry_only_fields)
            current_col_count = self.spreadsheet_table.columnCount()
            
            # Add new columns
            for col_name in new_columns:
                self.column_headers.append(col_name)
                self.spreadsheet_table.insertColumn(current_col_count)
                self.spreadsheet_table.setHorizontalHeaderItem(
                    current_col_count, QTableWidgetItem(col_name)
                )
                current_col_count += 1
            
            # Add empty cells for new columns in existing rows
            for row_idx in range(self.spreadsheet_table.rowCount()):
                for col_idx in range(len(self.column_headers) - len(new_columns), len(self.column_headers)):
                    if not self.spreadsheet_table.item(row_idx, col_idx):
                        item = QTableWidgetItem("")
                        self.spreadsheet_table.setItem(row_idx, col_idx, item)

        # Track which rows to insert (we'll insert from bottom to top)
        rows_to_insert = []

        # First pass: color existing rows and identify where to insert comparison rows
        # Use npi_to_row_index mapping if available (for partial validation), otherwise use enumerate
        rows_to_process = []
        if self.npi_to_row_index:
            # Partial validation - only process rows that were validated
            for npi, row_idx in self.npi_to_row_index.items():
                if row_idx < len(self.original_data):
                    rows_to_process.append((row_idx, self.original_data[row_idx]))
        else:
            # Full validation - process all rows
            rows_to_process = [(idx, data) for idx, data in enumerate(self.original_data)]
        
        for original_row_idx, row_data in rows_to_process:
            npi = row_data.get("npi", "").strip()
            result = result_map.get(npi)

            if result:
                # Calculate actual table row index (accounting for already-inserted registry rows)
                # Count how many registry rows have been inserted before this row
                registry_rows_before = sum(1 for reg_row in self.registry_row_indices if reg_row <= original_row_idx)
                actual_table_row = original_row_idx + registry_rows_before
                
                # Color the row based on status with better contrast
                row_bg_color = None
                text_color = None
                if result.status == ValidationStatus.MATCH:
                    row_bg_color = QColor(200, 255, 200)  # lighter green
                    text_color = QColor(0, 100, 0)  # dark green text
                    # Insert comparison row for matches too (to show registry data)
                    if result.registry_record:
                        rows_to_insert.append((actual_table_row + 1, result, original_row_idx))
                elif result.status == ValidationStatus.MISMATCH:
                    row_bg_color = QColor(255, 255, 200)  # lighter yellow
                    text_color = QColor(150, 100, 0)  # dark orange/brown text
                    # Mark this row for insertion of comparison row below
                    # Insert after the actual table row
                    if result.registry_record:
                        rows_to_insert.append((actual_table_row + 1, result, original_row_idx))
                elif result.status == ValidationStatus.NOT_FOUND:
                    row_bg_color = QColor(255, 200, 200)  # lighter red/pink
                    text_color = QColor(150, 0, 0)  # dark red text
                    # Insert comparison row if we have registry data (shouldn't happen for NOT_FOUND, but just in case)
                    if result.registry_record:
                        rows_to_insert.append((actual_table_row + 1, result, original_row_idx))
                elif result.status == ValidationStatus.ERROR:
                    row_bg_color = QColor(255, 180, 180)  # lighter red
                    text_color = QColor(150, 0, 0)  # dark red text
                    # Insert comparison row if we have registry data
                    if result.registry_record:
                        rows_to_insert.append((actual_table_row + 1, result, original_row_idx))

                if row_bg_color:
                    for col_idx in range(self.spreadsheet_table.columnCount()):
                        item = self.spreadsheet_table.item(actual_table_row, col_idx)
                        if item:
                            item.setBackground(row_bg_color)
                            if text_color:
                                item.setForeground(text_color)

        # Second pass: insert comparison rows (from bottom to top to preserve indices)
        for table_row_idx, result, original_row_idx in reversed(rows_to_insert):
            self._insert_comparison_row(table_row_idx, result)
            # Track this as a registry row
            self.registry_row_indices.add(table_row_idx)
            # Track which CSV row this corresponds to (original data row index)
            self.csv_row_to_original_index[table_row_idx] = original_row_idx

        self.status_label.setText(
            f"Validation complete. {len([r for r in results if r.status == ValidationStatus.MATCH])} matches, "
            f"{len([r for r in results if r.status == ValidationStatus.MISMATCH])} mismatches"
        )
        
        # Enable export button after validation
        self.export_button.setEnabled(True)

    @staticmethod
    def _get_all_registry_field_names() -> List[str]:
        """Get all available registry field names as a list."""
        # This matches the fields returned by _get_all_registry_fields
        return [
            "npi",
            "organization_name",
            "provider_first_name",
            "provider_last_name",
            "provider_middle_name",
            "provider_name_prefix",
            "provider_name_suffix",
            "provider_credential",
            "entity_type",
            "enumeration_type",
            "status",
            "enumeration_date",
            "last_updated",
            "certification_date",
            "organizational_subpart",
            "authorized_official_first_name",
            "authorized_official_last_name",
            "authorized_official_title",
            "authorized_official_telephone",
            "practice_address",
            "practice_address_2",
            "practice_city",
            "practice_state",
            "practice_postal_code",
            "practice_country",
            "practice_telephone",
            "practice_fax",
            "mailing_address",
            "mailing_address_2",
            "mailing_city",
            "mailing_state",
            "mailing_postal_code",
            "mailing_country",
            "mailing_telephone",
            "taxonomy_code",
            "taxonomy_description",
            "taxonomy_group",
            "all_taxonomy_codes",
            "other_names",
            "other_identifiers",
        ]

    def _get_all_registry_fields(self, registry_record) -> dict:
        """Get all available fields from registry record as a dictionary."""
        registry_data = {}
        
        # Basic fields - match 1:1 with API
        registry_data["npi"] = registry_record.npi
        registry_data["organization_name"] = registry_record.organization_name or ""
        registry_data["provider_first_name"] = registry_record.provider_first_name or ""
        registry_data["provider_last_name"] = registry_record.provider_last_name or ""
        registry_data["provider_middle_name"] = registry_record.provider_middle_name or ""
        registry_data["provider_name_prefix"] = registry_record.provider_name_prefix_text or ""
        registry_data["provider_name_suffix"] = registry_record.provider_name_suffix_text or ""
        registry_data["provider_credential"] = registry_record.provider_credential_text or ""
        
        # Entity type
        registry_data["entity_type"] = (
            "Individual" if registry_record.is_individual else "Organization"
        )
        registry_data["enumeration_type"] = registry_record.enumeration_type
        registry_data["status"] = registry_record.status
        
        # Dates
        if registry_record.enumeration_date:
            registry_data["enumeration_date"] = registry_record.enumeration_date.strftime("%Y-%m-%d")
        if registry_record.last_updated:
            registry_data["last_updated"] = registry_record.last_updated.strftime("%Y-%m-%d")
        if registry_record.certification_date:
            registry_data["certification_date"] = registry_record.certification_date.strftime("%Y-%m-%d")
        
        # Organization-specific
        if registry_record.organizational_subpart:
            registry_data["organizational_subpart"] = registry_record.organizational_subpart
        if registry_record.authorized_official_first_name:
            registry_data["authorized_official_first_name"] = registry_record.authorized_official_first_name
        if registry_record.authorized_official_last_name:
            registry_data["authorized_official_last_name"] = registry_record.authorized_official_last_name
        if registry_record.authorized_official_title_or_position:
            registry_data["authorized_official_title"] = registry_record.authorized_official_title_or_position
        if registry_record.authorized_official_telephone_number:
            registry_data["authorized_official_telephone"] = registry_record.authorized_official_telephone_number
        
        # Practice location address
        if registry_record.practice_location:
            registry_data["practice_address"] = registry_record.practice_location.address_1 or ""
            registry_data["practice_address_2"] = registry_record.practice_location.address_2 or ""
            registry_data["practice_city"] = registry_record.practice_location.city or ""
            registry_data["practice_state"] = registry_record.practice_location.state or ""
            registry_data["practice_postal_code"] = registry_record.practice_location.postal_code or ""
            registry_data["practice_country"] = registry_record.practice_location.country_name or ""
            registry_data["practice_telephone"] = registry_record.practice_location.telephone_number or ""
            registry_data["practice_fax"] = registry_record.practice_location.fax_number or ""
        
        # Mailing address
        if registry_record.mailing_address:
            registry_data["mailing_address"] = registry_record.mailing_address.address_1 or ""
            registry_data["mailing_address_2"] = registry_record.mailing_address.address_2 or ""
            registry_data["mailing_city"] = registry_record.mailing_address.city or ""
            registry_data["mailing_state"] = registry_record.mailing_address.state or ""
            registry_data["mailing_postal_code"] = registry_record.mailing_address.postal_code or ""
            registry_data["mailing_country"] = registry_record.mailing_address.country_name or ""
            registry_data["mailing_telephone"] = registry_record.mailing_address.telephone_number or ""
        
        # Taxonomies - show all, not just primary
        if registry_record.taxonomies:
            primary_tax = next((t for t in registry_record.taxonomies if t.primary), registry_record.taxonomies[0])
            if primary_tax:
                registry_data["taxonomy_code"] = primary_tax.code or ""
                registry_data["taxonomy_description"] = primary_tax.desc or ""
                registry_data["taxonomy_group"] = primary_tax.taxonomy_group or ""
            
            # Show all taxonomy codes if multiple
            all_codes = [t.code for t in registry_record.taxonomies if t.code]
            if len(all_codes) > 1:
                registry_data["all_taxonomy_codes"] = ", ".join(all_codes)
        
        # Other names
        if registry_record.other_names:
            other_names_list = []
            for other_name in registry_record.other_names:
                if other_name.get("organization_name"):
                    other_names_list.append(other_name["organization_name"])
                elif other_name.get("first_name") and other_name.get("last_name"):
                    other_names_list.append(f"{other_name.get('first_name', '')} {other_name.get('last_name', '')}".strip())
            if other_names_list:
                registry_data["other_names"] = " | ".join(other_names_list)
        
        # Identifiers
        if registry_record.identifiers:
            identifier_list = []
            for ident in registry_record.identifiers:
                ident_type = ident.get("type", "")
                ident_value = ident.get("value") or ident.get("identifier", "")
                if ident_type and ident_value:
                    identifier_list.append(f"{ident_type}: {ident_value}")
            if identifier_list:
                registry_data["other_identifiers"] = " | ".join(identifier_list)
        
        return registry_data

    def _insert_comparison_row(self, insert_after_row: int, result: ValidationResult) -> None:
        """Insert a comparison row showing ALL registry values below a mismatched row."""
        self.spreadsheet_table.insertRow(insert_after_row)

        # Add a "Copy Row" button in the first column (we'll use a widget)
        # For now, we'll add it as a special item that can be clicked
        # Actually, let's add it as a button in a separate column or use the context menu
        
        # Get all registry fields
        registry_data = {}
        if result.registry_record:
            registry_data = self._get_all_registry_fields(result.registry_record)
            # Prefix NPI to indicate it's from registry
            registry_data["npi"] = f"[Registry] {result.registry_record.npi}"

        # Populate comparison row for all columns (CSV columns + registry-only columns)
        for col_idx, header in enumerate(self.column_headers):
            value = registry_data.get(header, "")
            item = QTableWidgetItem(str(value))
            
            # Make registry rows read-only (not editable)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            
            # Style the comparison row differently (light gray background, italic, darker text)
            item.setBackground(QColor(230, 230, 230))  # light gray
            item.setForeground(QColor(80, 80, 80))  # dark gray text for better contrast
            font = item.font()
            font.setItalic(True)
            item.setFont(font)
            
            # Add tooltip for copy-up hint
            if col_idx == 0:  # First column
                item.setToolTip("Right-click or double-click to copy cell. Right-click for row copy options.")
            else:
                item.setToolTip("Right-click or double-click to copy this cell to CSV row above")
            
            self.spreadsheet_table.setItem(insert_after_row, col_idx, item)
        
        # Add a visual indicator in the first cell (could add a small icon or text)
        first_item = self.spreadsheet_table.item(insert_after_row, 0)
        if first_item:
            # Add a visual cue that this is copyable
            current_text = first_item.text()
            if not current_text.startswith("↑"):
                first_item.setText(f"↑ {current_text}")

    def _on_status_changed(self, message: str) -> None:
        """Update status label."""
        self.status_label.setText(message)

    def _on_error(self, error_message: str) -> None:
        """Display error message."""
        self.status_label.setText(f"Error: {error_message}")

    def _setup_shortcuts(self) -> None:
        """Setup keyboard shortcuts."""
        # Ctrl+U / Cmd+U to copy cell up
        copy_cell_shortcut = QShortcut(QKeySequence("Ctrl+U"), self)
        copy_cell_shortcut.activated.connect(self._copy_cell_up_from_selection)
        
        # Ctrl+Shift+U to copy row up
        copy_row_shortcut = QShortcut(QKeySequence("Ctrl+Shift+U"), self)
        copy_row_shortcut.activated.connect(self._copy_row_up_from_selection)
        
        # Ctrl+Z / Cmd+Z to undo
        undo_shortcut = QShortcut(QKeySequence("Ctrl+Z"), self)
        undo_shortcut.activated.connect(self._undo_last_action)

    def _is_registry_row(self, row: int) -> bool:
        """Check if a row is a registry row."""
        return row in self.registry_row_indices

    def _get_csv_row_above(self, registry_row: int) -> Optional[int]:
        """Get the CSV row index above a registry row (table row index)."""
        # Registry rows are inserted right after their corresponding CSV row
        # So the CSV row is registry_row - 1
        csv_row = registry_row - 1
        if csv_row >= 0 and csv_row not in self.registry_row_indices:
            return csv_row
        return None
    
    def _table_row_to_original_index(self, table_row: int) -> Optional[int]:
        """Convert table row index to original_data index."""
        if table_row < 0:
            return None
        
        # Count how many registry rows are before this table row
        registry_rows_before = sum(1 for reg_row in self.registry_row_indices if reg_row < table_row)
        
        # The original_data index is the table row minus the registry rows before it
        original_idx = table_row - registry_rows_before
        
        # Make sure it's valid
        if original_idx >= 0 and original_idx < len(self.original_data):
            return original_idx
        return None

    def _show_context_menu(self, position) -> None:
        """Show context menu for copy-up actions and row validation."""
        item = self.spreadsheet_table.itemAt(position)
        if not item:
            return
        
        row = item.row()
        col = item.column()
        
        menu = QMenu(self)
        
        # If it's a registry row, show copy actions
        if self._is_registry_row(row):
            # Copy cell action
            copy_cell_action = menu.addAction("Copy Cell to CSV Row Above")
            copy_cell_action.triggered.connect(lambda: self._copy_cell_up(row, col))
            
            # Copy row action
            copy_row_action = menu.addAction("Copy Entire Row to CSV Row Above")
            copy_row_action.triggered.connect(lambda: self._copy_row_up(row))
            
            # Batch mode actions
            if self.batch_mode:
                menu.addSeparator()
                if row in self.selected_registry_rows:
                    deselect_action = menu.addAction("Deselect Row")
                    deselect_action.triggered.connect(lambda: self._toggle_row_selection(row))
                else:
                    select_action = menu.addAction("Select Row for Batch Copy")
                    select_action.triggered.connect(lambda: self._toggle_row_selection(row))
                
                if self.selected_registry_rows:
                    menu.addSeparator()
                    copy_selected_action = menu.addAction(f"Copy {len(self.selected_registry_rows)} Selected Rows")
                    copy_selected_action.triggered.connect(self._copy_selected_rows)
        else:
            # It's a data row - show validation option
            validate_row_action = menu.addAction("Validate This Row")
            validate_row_action.triggered.connect(lambda: self._validate_single_row(row))
            
            # Check if row has NPI
            if row < len(self.original_data):
                npi = self.original_data[row].get("npi", "").strip()
                if not npi:
                    menu.addSeparator()
                    warning_action = menu.addAction("⚠ No NPI - will be skipped")
                    warning_action.setEnabled(False)
        
        menu.exec(self.spreadsheet_table.mapToGlobal(position))

    def _on_cell_double_clicked(self, item: QTableWidgetItem) -> None:
        """Handle double-click on a cell - copy up if it's a registry cell."""
        row = item.row()
        col = item.column()
        
        if self._is_registry_row(row):
            self._copy_cell_up(row, col)

    def _toggle_batch_mode(self, checked: bool) -> None:
        """Toggle batch mode on/off."""
        self.batch_mode = checked
        self.batch_mode_button.setText(f"Batch Mode: {'On' if checked else 'Off'}")
        self.selected_registry_rows.clear()
        self._update_batch_mode_visuals()

    def _toggle_row_selection(self, row: int) -> None:
        """Toggle selection of a registry row for batch copy."""
        if row in self.selected_registry_rows:
            self.selected_registry_rows.remove(row)
        else:
            self.selected_registry_rows.add(row)
        self._update_batch_mode_visuals()

    def _update_batch_mode_visuals(self) -> None:
        """Update visual indicators for batch mode."""
        # Highlight selected rows
        for row in range(self.spreadsheet_table.rowCount()):
            if row in self.selected_registry_rows:
                # Add visual indicator (e.g., border or different background)
                for col in range(self.spreadsheet_table.columnCount()):
                    item = self.spreadsheet_table.item(row, col)
                    if item:
                        # Add a border or highlight
                        pass  # Could add styling here

    def _copy_cell_up_from_selection(self) -> None:
        """Copy cell up from currently selected cell."""
        current_item = self.spreadsheet_table.currentItem()
        if current_item:
            row = current_item.row()
            col = current_item.column()
            if self._is_registry_row(row):
                self._copy_cell_up(row, col)

    def _copy_row_up_from_selection(self) -> None:
        """Copy row up from currently selected row."""
        current_row = self.spreadsheet_table.currentRow()
        if current_row >= 0 and self._is_registry_row(current_row):
            self._copy_row_up(current_row)

    def _copy_cell_up(self, registry_row: int, col: int) -> None:
        """Copy a single cell from registry row to CSV row above."""
        csv_row = self._get_csv_row_above(registry_row)
        if csv_row is None:
            return
        
        registry_item = self.spreadsheet_table.item(registry_row, col)
        csv_item = self.spreadsheet_table.item(csv_row, col)
        
        if not registry_item or not csv_item:
            return
        
        registry_value = registry_item.text()
        csv_value = csv_item.text()
        
        # Remove "[Registry]" prefix and "↑" indicator if present
        if registry_value.startswith("↑ "):
            registry_value = registry_value[2:]
        if registry_value.startswith("[Registry] "):
            registry_value = registry_value[11:]
        
        # Smart copy: only copy if different
        if registry_value == csv_value:
            return
        
        # Confirm before overwriting
        reply = QMessageBox.question(
            self,
            "Copy Cell",
            f"Overwrite '{csv_value}' with '{registry_value}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Convert table row index to original_data index for storage
            original_idx = self._table_row_to_original_index(csv_row)
            if original_idx is None:
                return
            
            # Save to undo history (store original_data index)
            self.undo_history.append(UndoAction(
                row=original_idx,
                column=col,
                old_value=csv_value,
                new_value=registry_value
            ))
            self.undo_button.setEnabled(True)
            
            # Copy the value
            csv_item.setText(registry_value)
            
            # Animate the copy
            self._animate_cell_copy(csv_row, col)
            
            # Update original_data to reflect change
            header = self.column_headers[col]
            self.original_data[original_idx][header] = registry_value

    def _copy_row_up(self, registry_row: int) -> None:
        """Copy entire registry row to CSV row above."""
        csv_row = self._get_csv_row_above(registry_row)
        if csv_row is None:
            return
        
        # Collect all changes
        changes = []
        for col in range(self.spreadsheet_table.columnCount()):
            registry_item = self.spreadsheet_table.item(registry_row, col)
            csv_item = self.spreadsheet_table.item(csv_row, col)
            
            if registry_item and csv_item:
                registry_value = registry_item.text()
                csv_value = csv_item.text()
                
                # Remove "[Registry]" prefix and "↑" indicator if present
                if registry_value.startswith("↑ "):
                    registry_value = registry_value[2:]
                if registry_value.startswith("[Registry] "):
                    registry_value = registry_value[11:]
                
                # Smart copy: only include cells that differ
                if registry_value != csv_value:
                    changes.append((col, csv_value, registry_value))
        
        if not changes:
            QMessageBox.information(self, "Copy Row", "No differences found. All values match.")
            return
        
        # Confirm before overwriting
        change_count = len(changes)
        reply = QMessageBox.question(
            self,
            "Copy Row",
            f"Overwrite {change_count} cell(s) in CSV row with registry data?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Convert table row index to original_data index
            original_idx = self._table_row_to_original_index(csv_row)
            if original_idx is None:
                return
            
            # Save to undo history (store original_data index)
            for col, old_val, new_val in changes:
                self.undo_history.append(UndoAction(
                    row=original_idx,
                    column=col,
                    old_value=old_val,
                    new_value=new_val
                ))
            
            self.undo_button.setEnabled(True)
            
            # Copy all changed values
            for col, old_val, new_val in changes:
                csv_item = self.spreadsheet_table.item(csv_row, col)
                if csv_item:
                    csv_item.setText(new_val)
                    # Update original_data
                    header = self.column_headers[col]
                    self.original_data[original_idx][header] = new_val
            
            # Animate the row copy
            self._animate_row_copy(csv_row)

    def _copy_selected_rows(self) -> None:
        """Copy all selected registry rows to their corresponding CSV rows."""
        if not self.selected_registry_rows:
            return
        
        # Collect all changes from all selected rows
        all_changes = []
        for registry_row in sorted(self.selected_registry_rows):
            csv_row = self._get_csv_row_above(registry_row)
            if csv_row is None:
                continue
            
            for col in range(self.spreadsheet_table.columnCount()):
                registry_item = self.spreadsheet_table.item(registry_row, col)
                csv_item = self.spreadsheet_table.item(csv_row, col)
                
                if registry_item and csv_item:
                    registry_value = registry_item.text()
                    csv_value = csv_item.text()
                    
                    # Remove "[Registry]" prefix and "↑" indicator if present
                    if registry_value.startswith("↑ "):
                        registry_value = registry_value[2:]
                    if registry_value.startswith("[Registry] "):
                        registry_value = registry_value[11:]
                    
                    if registry_value != csv_value:
                        all_changes.append((csv_row, col, csv_value, registry_value))
        
        if not all_changes:
            QMessageBox.information(self, "Batch Copy", "No differences found in selected rows.")
            return
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "Batch Copy",
            f"Overwrite {len(all_changes)} cell(s) across {len(self.selected_registry_rows)} row(s)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Save to undo history and apply changes
            for csv_row, col, old_val, new_val in all_changes:
                # Convert table row index to original_data index
                original_idx = self._table_row_to_original_index(csv_row)
                if original_idx is None:
                    continue
                
                # Save to undo history (store original_data index)
                self.undo_history.append(UndoAction(
                    row=original_idx,
                    column=col,
                    old_value=old_val,
                    new_value=new_val
                ))
                
                # Update table
                csv_item = self.spreadsheet_table.item(csv_row, col)
                if csv_item:
                    csv_item.setText(new_val)
                
                # Update original_data
                header = self.column_headers[col]
                self.original_data[original_idx][header] = new_val
            
            self.undo_button.setEnabled(True)
            
            # Animate
            for csv_row in set(row for row, _, _, _ in all_changes):
                self._animate_row_copy(csv_row)
            
            # Clear selection
            self.selected_registry_rows.clear()
            self._update_batch_mode_visuals()

    def _animate_cell_copy(self, row: int, col: int) -> None:
        """Animate a cell copy with a brief highlight."""
        item = self.spreadsheet_table.item(row, col)
        if not item:
            return
        
        # Store original background
        original_bg = item.background()
        
        # Flash with a bright color
        item.setBackground(QColor(100, 200, 255))  # Light blue flash
        
        # Reset after animation
        QTimer.singleShot(300, lambda: item.setBackground(original_bg))

    def _animate_row_copy(self, row: int) -> None:
        """Animate a row copy with a brief highlight."""
        # Flash the entire row
        original_colors = []
        for col in range(self.spreadsheet_table.columnCount()):
            item = self.spreadsheet_table.item(row, col)
            if item:
                original_colors.append((col, item.background()))
                item.setBackground(QColor(100, 200, 255))  # Light blue flash
        
        # Reset after animation
        def reset_colors():
            for col, bg in original_colors:
                item = self.spreadsheet_table.item(row, col)
                if item:
                    item.setBackground(bg)
        
        QTimer.singleShot(300, reset_colors)

    def _undo_last_action(self) -> None:
        """Undo the last copy action."""
        if not self.undo_history:
            return
        
        # Get the last action (or group of actions from same operation)
        # For simplicity, undo one action at a time
        action = self.undo_history.pop()
        
        # action.row is the original_data index, need to convert to table row index
        # Count how many registry rows are before this original_data row
        # We need to find the table row that corresponds to this original_data index
        table_row = None
        registry_rows_before = 0
        for reg_row in sorted(self.registry_row_indices):
            # Get the original_data index for this registry row
            orig_idx = self.csv_row_to_original_index.get(reg_row)
            if orig_idx is not None and orig_idx < action.row:
                registry_rows_before += 1
        
        table_row = action.row + registry_rows_before
        
        # Update table
        if table_row is not None:
            item = self.spreadsheet_table.item(table_row, action.column)
            if item:
                item.setText(action.old_value)
        
        # Update original_data
        if action.row < len(self.original_data):
            header = self.column_headers[action.column]
            self.original_data[action.row][header] = action.old_value
        
        # Disable undo button if no more history
        if not self.undo_history:
            self.undo_button.setEnabled(False)

    def _on_export_clicked(self) -> None:
        """Handle export button click - export modified CSV data."""
        if not self.original_data:
            QMessageBox.warning(
                self,
                "No Data",
                "No data to export. Please load and validate a file first."
            )
            return
        
        # Get file path from user
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Results",
            "",
            "CSV Files (*.csv);;Excel Files (*.xlsx);;All Files (*)",
        )
        
        if not file_path:
            return
        
        # Determine format from extension or filter
        from pathlib import Path
        file_path_obj = Path(file_path)
        suffix = file_path_obj.suffix.lower()
        
        format_type = "csv"
        if suffix == ".xlsx" or (not suffix and "Excel" in selected_filter):
            format_type = "excel"
            if not suffix:
                file_path = str(file_path_obj.with_suffix(".xlsx"))
        elif not suffix:
            file_path = str(file_path_obj.with_suffix(".csv"))
        
        try:
            # Prepare export data from original_data (which has been updated by copy-up)
            # Filter out registry rows - only export actual data rows
            export_data = []
            for row_idx, row_data in enumerate(self.original_data):
                # Skip registry rows (they're not in original_data, but double-check)
                if self._is_registry_row(row_idx):
                    continue
                
                # Skip rows that have "[Registry]" prefix in NPI (shouldn't happen, but safety check)
                npi = str(row_data.get("npi", "")).strip()
                if npi.startswith("[Registry]"):
                    continue
                
                # Create a new dict with all columns, filling missing ones with empty strings
                export_row = {}
                for header in self.column_headers:
                    value = row_data.get(header, "")
                    # Remove "[Registry]" prefix if somehow it got into the data
                    if header == "npi" and str(value).startswith("[Registry]"):
                        value = str(value).replace("[Registry]", "").strip()
                    export_row[header] = value
                export_data.append(export_row)
            
            # Export based on format
            if format_type == "csv":
                write_csv(file_path, export_data, self.column_headers)
            else:  # excel
                write_excel(file_path, export_data, sheet_name="Validation Results")
            
            # Show success message
            QMessageBox.information(
                self,
                "Export Complete",
                f"Successfully exported {len(export_data)} rows to:\n{file_path}"
            )
            
            self.status_label.setText(f"Exported {len(export_data)} rows to {file_path}")
            
        except Exception as e:
            error_msg = str(e)
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export data:\n{error_msg}"
            )
            self.status_label.setText(f"Export error: {error_msg}")

