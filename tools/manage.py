#!/usr/bin/env python3
"""Repository and installed-launcher entry point (Python 3.10+)."""
import sys

# Check before importing zjconfig so older interpreters can print the version requirement.
if sys.version_info < (3, 10):
    raise SystemExit('Python 3.10 or newer is required for zellij-config helpers.')

from zjconfig.cli import main

if __name__ == '__main__':
    raise SystemExit(main())
