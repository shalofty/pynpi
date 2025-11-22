"""Version metadata helper."""

from .. import __version__


def get_version() -> str:
    """
    Get the current application version.

    Returns:
        Version string (e.g., "0.1.0")
    """
    return __version__

