"""Python version gate. Must import on old Pythons so the message can print."""
from __future__ import annotations

import sys

MIN_VERSION = (3, 10)


def check_python(version_info: tuple[int, ...] | None = None) -> str | None:
    """Return an error message when Python is too old, else None."""
    version = tuple(sys.version_info if version_info is None else version_info)[:3]
    if version >= MIN_VERSION:
        return None
    found = ".".join(str(v) for v in version)
    needed = ".".join(str(v) for v in MIN_VERSION)
    return f"pixel-asset-gen needs Python {needed} or newer (found {found})."


def require_python() -> None:
    message = check_python()
    if message:
        sys.exit(message)
