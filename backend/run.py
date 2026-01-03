#!/usr/bin/env python3
"""
Entry point for PyInstaller-packaged backend.

This script exists outside the src/ package to avoid relative import issues
when PyInstaller bundles the application as a single executable.
"""

import os
import sys

# Ensure the src directory is in the path for imports
if getattr(sys, "frozen", False):
    # Running as PyInstaller bundle
    bundle_dir = sys._MEIPASS
    sys.path.insert(0, bundle_dir)
else:
    # Running as script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, script_dir)

# Now import and run the application
from src.main import run

if __name__ == "__main__":
    run()
