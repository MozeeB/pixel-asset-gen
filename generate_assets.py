"""Pixel asset generator entry point. Run with --help, or see README.md."""
import sys

from pipeline.pyversion import require_python

require_python()

from pipeline.cli import main  # noqa: E402  (needs Python 3.10+)

if __name__ == "__main__":
    sys.exit(main())
