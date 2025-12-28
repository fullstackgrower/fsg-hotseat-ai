#!/bin/bash
# Cross-platform packaging script for Hotseat AI
# This script builds the complete application for distribution

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "================================================"
echo "  Hotseat AI - Application Packager"
echo "================================================"
echo ""

# Detect platform
case "$(uname -s)" in
    Darwin*)
        PLATFORM="macos"
        echo "Platform: macOS"
        ;;
    Linux*)
        PLATFORM="linux"
        echo "Platform: Linux"
        ;;
    MINGW*|CYGWIN*|MSYS*)
        PLATFORM="windows"
        echo "Platform: Windows"
        ;;
    *)
        echo "Unsupported platform: $(uname -s)"
        exit 1
        ;;
esac

# Parse arguments
BUILD_BACKEND=true
BUILD_FRONTEND=true
BUILD_TAURI=true
RELEASE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-backend)
            BUILD_BACKEND=false
            shift
            ;;
        --skip-frontend)
            BUILD_FRONTEND=false
            shift
            ;;
        --skip-tauri)
            BUILD_TAURI=false
            shift
            ;;
        --release)
            RELEASE=true
            shift
            ;;
        --help)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --skip-backend   Skip building the Python backend"
            echo "  --skip-frontend  Skip building the frontend"
            echo "  --skip-tauri     Skip building the Tauri application"
            echo "  --release        Build in release mode"
            echo "  --help           Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Step 1: Build Backend
if [ "$BUILD_BACKEND" = true ]; then
    echo ""
    echo "Step 1: Building Python Backend..."
    echo "-----------------------------------"
    bash "$SCRIPT_DIR/package-backend.sh"
else
    echo ""
    echo "Step 1: Skipping backend build"
fi

# Step 2: Build Frontend
if [ "$BUILD_FRONTEND" = true ]; then
    echo ""
    echo "Step 2: Building Frontend..."
    echo "----------------------------"
    bash "$SCRIPT_DIR/build-frontend.sh"
else
    echo ""
    echo "Step 2: Skipping frontend build"
fi

# Step 3: Build Tauri Application
if [ "$BUILD_TAURI" = true ]; then
    echo ""
    echo "Step 3: Building Tauri Application..."
    echo "-------------------------------------"

    cd "$PROJECT_ROOT"

    # Check for Rust
    if ! command -v cargo &> /dev/null; then
        echo "Error: Rust/Cargo is not installed"
        echo "Install from: https://rustup.rs"
        exit 1
    fi

    # Check for Tauri CLI
    if ! command -v cargo-tauri &> /dev/null; then
        echo "Installing Tauri CLI..."
        cargo install tauri-cli
    fi

    # Build Tauri app
    if [ "$RELEASE" = true ]; then
        echo "Building in release mode..."
        cd "$PROJECT_ROOT/frontend"
        npm run tauri build
    else
        echo "Building in debug mode..."
        cd "$PROJECT_ROOT/frontend"
        npm run tauri build -- --debug
    fi

    # Show output location
    echo ""
    echo "=== Build Complete ==="

    case "$PLATFORM" in
        macos)
            echo "Output: src-tauri/target/release/bundle/dmg/"
            ls -la "$PROJECT_ROOT/src-tauri/target/release/bundle/dmg/" 2>/dev/null || echo "(DMG not found - check target/release/bundle/)"
            ;;
        linux)
            echo "Output: src-tauri/target/release/bundle/deb/ and appimage/"
            ls -la "$PROJECT_ROOT/src-tauri/target/release/bundle/deb/" 2>/dev/null || echo "(DEB not found)"
            ls -la "$PROJECT_ROOT/src-tauri/target/release/bundle/appimage/" 2>/dev/null || echo "(AppImage not found)"
            ;;
        windows)
            echo "Output: src-tauri/target/release/bundle/msi/"
            ls -la "$PROJECT_ROOT/src-tauri/target/release/bundle/msi/" 2>/dev/null || echo "(MSI not found)"
            ;;
    esac
else
    echo ""
    echo "Step 3: Skipping Tauri build"
fi

echo ""
echo "================================================"
echo "  Packaging Complete!"
echo "================================================"
