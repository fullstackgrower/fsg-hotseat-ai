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

# Step 1.5: Download Ollama Binary
if [ "$BUILD_BACKEND" = true ]; then
    echo ""
    echo "Step 1.5: Downloading Ollama..."
    echo "-------------------------------"
    bash "$SCRIPT_DIR/download-ollama.sh" --current
else
    echo ""
    echo "Step 1.5: Skipping Ollama download (backend skipped)"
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

    # Build Tauri app (run from src-tauri directory where tauri.conf.json lives)
    if [ "$RELEASE" = true ]; then
        echo "Building in release mode..."
        cd "$PROJECT_ROOT/src-tauri"
        cargo tauri build
    else
        echo "Building in debug mode..."
        cd "$PROJECT_ROOT/src-tauri"
        cargo tauri build --debug
    fi

    # macOS: Inject privacy permission descriptions into Info.plist
    if [ "$PLATFORM" = "macos" ]; then
        echo ""
        echo "Step 3.5: Adding macOS privacy permissions..."
        echo "---------------------------------------------"

        if [ "$RELEASE" = true ]; then
            APP_BUNDLE="$PROJECT_ROOT/src-tauri/target/release/bundle/macos/Hotseat AI.app"
        else
            APP_BUNDLE="$PROJECT_ROOT/src-tauri/target/debug/bundle/macos/Hotseat AI.app"
        fi

        if [ -d "$APP_BUNDLE" ]; then
            INFO_PLIST="$APP_BUNDLE/Contents/Info.plist"

            # Add camera permission description
            /usr/libexec/PlistBuddy -c "Add :NSCameraUsageDescription string 'Hotseat AI needs camera access to analyze your body language and eye contact during interview practice.'" "$INFO_PLIST" 2>/dev/null || \
            /usr/libexec/PlistBuddy -c "Set :NSCameraUsageDescription 'Hotseat AI needs camera access to analyze your body language and eye contact during interview practice.'" "$INFO_PLIST"

            # Add microphone permission description
            /usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string 'Hotseat AI needs microphone access to transcribe your responses and provide feedback during interview practice.'" "$INFO_PLIST" 2>/dev/null || \
            /usr/libexec/PlistBuddy -c "Set :NSMicrophoneUsageDescription 'Hotseat AI needs microphone access to transcribe your responses and provide feedback during interview practice.'" "$INFO_PLIST"

            echo "Privacy permissions added to Info.plist"

            # Copy to /Applications
            echo "Installing to /Applications..."
            rm -rf "/Applications/Hotseat AI.app"
            cp -R "$APP_BUNDLE" /Applications/
            echo "Installed: /Applications/Hotseat AI.app"
        else
            echo "Warning: App bundle not found at $APP_BUNDLE"
        fi
    fi

    # Show output location
    echo ""
    echo "=== Build Complete ==="

    case "$PLATFORM" in
        macos)
            echo "Output: src-tauri/target/release/bundle/macos/"
            ls -la "$PROJECT_ROOT/src-tauri/target/release/bundle/macos/" 2>/dev/null || echo "(App not found - check target/release/bundle/)"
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
