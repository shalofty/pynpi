"""Main application window."""

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QMainWindow,
    QMenuBar,
    QMessageBox,
)

from ..config.settings import Settings
from ..infrastructure.update_checker import UpdateInfo
from ..versioning.metadata import get_version
from .viewmodels.live_validation_vm import LiveValidationViewModel
from .viewmodels.settings_vm import SettingsViewModel
from .widgets.about_dialog import AboutDialog
from .widgets.live_validation_widget import LiveValidationWidget


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, settings: Settings):
        """Initialize the main window."""
        super().__init__()
        self.settings = settings
        self._setup_ui()
        self._setup_menu_bar()

    def _setup_ui(self) -> None:
        """Setup the main UI."""
        self.setWindowTitle(f"pynpi v{get_version()}")
        self.setMinimumSize(800, 600)

        # Create live validation widget (main feature)
        live_validation_vm = LiveValidationViewModel(self.settings)
        live_validation_widget = LiveValidationWidget(live_validation_vm)
        self.setCentralWidget(live_validation_widget)

        # Status bar
        self.statusBar().showMessage(f"Version {get_version()}")

    def _setup_menu_bar(self) -> None:
        """Setup the menu bar."""
        menubar = self.menuBar()

        # Help menu
        help_menu = menubar.addMenu("Help")

        # About action
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self._show_about_dialog)

        # Check for updates action
        update_action = help_menu.addAction("Check for Updates...")
        update_action.triggered.connect(self._check_for_updates)

    def _show_about_dialog(self) -> None:
        """Show the about dialog."""
        dialog = AboutDialog(self)
        dialog.exec()

    def _check_for_updates(self) -> None:
        """Check for application updates."""
        settings_vm = SettingsViewModel(self.settings)
        settings_vm.update_check_complete.connect(self._on_update_check_complete)
        settings_vm.error_occurred.connect(self._on_update_check_error)
        settings_vm.check_for_updates()

    def _on_update_check_complete(self, update_info: UpdateInfo) -> None:
        """Handle update check completion."""
        if update_info.is_update_available:
            msg = (
                f"A new version is available: {update_info.latest_version}\n"
                f"You are running: {update_info.current_version}\n\n"
                "Would you like to open the download page?"
            )
            reply = QMessageBox.question(
                self,
                "Update Available",
                msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes and update_info.download_url:
                QDesktopServices.openUrl(QUrl(update_info.download_url))
        else:
            if update_info.error_message:
                QMessageBox.warning(
                    self, "Check for Updates", f"Error: {update_info.error_message}"
                )
            else:
                QMessageBox.information(
                    self,
                    "Check for Updates",
                    f"You are up to date.\nCurrent version: {update_info.current_version}",
                )

    def _on_update_check_error(self, error_message: str) -> None:
        """Handle update check error."""
        QMessageBox.warning(self, "Check for Updates", f"Error: {error_message}")

