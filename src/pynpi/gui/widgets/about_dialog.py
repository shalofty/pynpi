"""About dialog showing version and license information."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout

from ...versioning.metadata import get_version


class AboutDialog(QDialog):
    """About dialog displaying application information."""

    def __init__(self, parent=None):
        """Initialize the about dialog."""
        super().__init__(parent)
        self.setWindowTitle("About pynpi")
        self.setFixedSize(400, 300)
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Setup the UI components."""
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # App name
        app_label = QLabel("pynpi")
        app_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(app_label)

        # Version
        version_label = QLabel(f"Version {get_version()}")
        layout.addWidget(version_label)

        # Description
        desc_label = QLabel(
            "A desktop application for validating provider information\n"
            "against the NPPES NPI Registry."
        )
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc_label)

        # License info
        license_label = QLabel(
            "Licensed under the MIT License.\n\n"
            "This software uses PySide6, which is available\n"
            "under the LGPL v3 license."
        )
        license_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(license_label)

        # Close button
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

        self.setLayout(layout)

