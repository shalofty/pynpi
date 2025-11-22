"""ViewModel for settings and update checking."""

from PySide6.QtCore import QObject, Signal

from ...config.settings import Settings
from ...infrastructure.update_checker import UpdateChecker, UpdateInfo
from ...versioning.metadata import get_version


class SettingsViewModel(QObject):
    """ViewModel for settings and update checking."""

    # Signals
    update_check_complete = Signal(UpdateInfo)
    error_occurred = Signal(str)

    def __init__(self, settings: Settings):
        """Initialize the view model."""
        super().__init__()
        self.settings = settings
        self.update_checker = UpdateChecker(settings, get_version())

    def check_for_updates(self) -> None:
        """Check for available updates."""
        try:
            update_info = self.update_checker.check_for_updates()
            self.update_check_complete.emit(update_info)
        except Exception as e:
            self.error_occurred.emit(f"Error checking for updates: {str(e)}")

