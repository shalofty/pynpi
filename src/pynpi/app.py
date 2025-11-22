"""Main application entry point."""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .config.settings import Settings
from .gui.main_window import MainWindow
from .infrastructure.logging_config import setup_logging
from .versioning.metadata import get_version


def main() -> int:
    """Main entry point for the application."""
    # Setup logging
    settings = Settings.default()
    setup_logging(
        log_level=settings.log_level,
        log_file=settings.log_file,
    )

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("pynpi")
    app.setApplicationVersion(get_version())
    app.setOrganizationName("pynpi")

    # Create and show main window
    main_window = MainWindow(settings)
    main_window.show()

    # Run event loop
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

