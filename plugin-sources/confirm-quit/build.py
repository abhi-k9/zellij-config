#!/usr/bin/env python3
"""Build this plugin using the repository's reproducible build settings."""
from pathlib import Path
import sys

if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root.parent))
    from build_plugin import build

    build(root, 'confirm-quit')
