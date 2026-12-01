"""Pixel asset generator entry point. Run with --help, or see README.md."""
import sys

from pipeline.cli import main  # importing the package first checks the Python version

if __name__ == "__main__":
    sys.exit(main())
