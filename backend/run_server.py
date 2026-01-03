#!/usr/bin/env python3
"""
Entry point for PyInstaller-bundled backend.
This script sets up the Python path and runs the FastAPI server.
"""

import os
import sys

# Add the src directory to the path so imports work correctly
if getattr(sys, "frozen", False):
    # Running as PyInstaller bundle
    bundle_dir = sys._MEIPASS
    src_dir = os.path.join(bundle_dir, "src")
else:
    # Running as regular Python script
    bundle_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(bundle_dir, "src")

# Add src to path
sys.path.insert(0, src_dir)
sys.path.insert(0, bundle_dir)

# Now import and run
import argparse

import uvicorn


def main():
    parser = argparse.ArgumentParser(description="HotSeatAI Backend Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    args = parser.parse_args()

    # Import the app after path is set up
    from src.main import app

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
