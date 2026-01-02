#!/bin/bash
# Download Ollama binaries for bundling with Tauri
# This script downloads the Ollama binary for each supported platform
# and renames them to match Tauri's sidecar naming convention.
#
# Since v0.6.0, Ollama releases use .tgz/.zip archives instead of direct binaries.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BINARIES_DIR="$PROJECT_ROOT/src-tauri/binaries"
TEMP_DIR="$PROJECT_ROOT/src-tauri/binaries/.tmp"

# Ollama version to bundle (pin for reproducibility)
# NOTE: gemma3 requires Ollama v0.6.0+
OLLAMA_VERSION="0.13.5"

# GitHub release URLs
GITHUB_BASE="https://github.com/ollama/ollama/releases/download/v${OLLAMA_VERSION}"

echo "=== Downloading Ollama v${OLLAMA_VERSION} ==="
echo "Output directory: $BINARIES_DIR"

mkdir -p "$BINARIES_DIR"
mkdir -p "$TEMP_DIR"

# Function to download with progress
download_file() {
    local url="$1"
    local output="$2"
    local description="$3"

    echo ""
    echo "Downloading $description..."
    echo "URL: $url"

    if command -v curl &> /dev/null; then
        curl -L --progress-bar -o "$output" "$url"
    elif command -v wget &> /dev/null; then
        wget --show-progress -O "$output" "$url"
    else
        echo "Error: Neither curl nor wget found"
        exit 1
    fi

    echo "Downloaded: $output ($(du -h "$output" | cut -f1))"
}

# Function to download and extract tgz archive
download_and_extract_tgz() {
    local url="$1"
    local output_binary="$2"
    local description="$3"
    local archive_name=$(basename "$url")
    local archive_path="$TEMP_DIR/$archive_name"

    download_file "$url" "$archive_path" "$description"

    echo "Extracting $archive_name..."

    # Extract to temp dir
    tar -xzf "$archive_path" -C "$TEMP_DIR"

    # Find and move the ollama binary
    # The archive typically contains: bin/ollama or just ollama
    if [ -f "$TEMP_DIR/bin/ollama" ]; then
        mv "$TEMP_DIR/bin/ollama" "$output_binary"
    elif [ -f "$TEMP_DIR/ollama" ]; then
        mv "$TEMP_DIR/ollama" "$output_binary"
    else
        echo "Error: Could not find ollama binary in archive"
        ls -la "$TEMP_DIR"
        exit 1
    fi

    chmod +x "$output_binary"
    echo "Installed: $output_binary ($(du -h "$output_binary" | cut -f1))"

    # Cleanup archive and extracted files
    rm -f "$archive_path"
    rm -rf "$TEMP_DIR/bin" "$TEMP_DIR/lib" 2>/dev/null || true
}

# Function to download and extract zip archive (Windows)
download_and_extract_zip() {
    local url="$1"
    local output_binary="$2"
    local description="$3"
    local archive_name=$(basename "$url")
    local archive_path="$TEMP_DIR/$archive_name"

    download_file "$url" "$archive_path" "$description"

    echo "Extracting $archive_name..."

    # Extract to temp dir
    unzip -q -o "$archive_path" -d "$TEMP_DIR"

    # Find and move the ollama.exe binary
    if [ -f "$TEMP_DIR/ollama.exe" ]; then
        mv "$TEMP_DIR/ollama.exe" "$output_binary"
    else
        echo "Error: Could not find ollama.exe in archive"
        ls -la "$TEMP_DIR"
        exit 1
    fi

    echo "Installed: $output_binary ($(du -h "$output_binary" | cut -f1))"

    # Cleanup
    rm -f "$archive_path"
}

# Parse arguments
PLATFORM=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --platform)
            PLATFORM="$2"
            shift 2
            ;;
        --all)
            PLATFORM="all"
            shift
            ;;
        --current)
            # Detect current platform
            case "$(uname -s)" in
                Darwin*)
                    if [[ "$(uname -m)" == "arm64" ]]; then
                        PLATFORM="macos-arm64"
                    else
                        PLATFORM="macos-intel"
                    fi
                    ;;
                Linux*)
                    PLATFORM="linux"
                    ;;
                MINGW*|CYGWIN*|MSYS*)
                    PLATFORM="windows"
                    ;;
            esac
            shift
            ;;
        --help)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --platform <name>  Download for specific platform"
            echo "                     (macos-arm64, macos-intel, linux, windows)"
            echo "  --current          Download for current platform only"
            echo "  --all              Download for all platforms"
            echo "  --help             Show this help message"
            echo ""
            echo "If no option specified, downloads for current platform."
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Default to current platform if not specified
if [ -z "$PLATFORM" ]; then
    case "$(uname -s)" in
        Darwin*)
            if [[ "$(uname -m)" == "arm64" ]]; then
                PLATFORM="macos-arm64"
            else
                PLATFORM="macos-intel"
            fi
            ;;
        Linux*)
            PLATFORM="linux"
            ;;
        MINGW*|CYGWIN*|MSYS*)
            PLATFORM="windows"
            ;;
        *)
            echo "Unsupported platform: $(uname -s)"
            exit 1
            ;;
    esac
fi

# Download functions for each platform
download_macos_arm64() {
    # macOS uses universal binary that works on both ARM and Intel
    local output="$BINARIES_DIR/ollama-aarch64-apple-darwin"
    download_and_extract_tgz "$GITHUB_BASE/ollama-darwin.tgz" "$output" "Ollama for macOS ARM64"
}

download_macos_intel() {
    # macOS uses universal binary
    local output="$BINARIES_DIR/ollama-x86_64-apple-darwin"
    download_and_extract_tgz "$GITHUB_BASE/ollama-darwin.tgz" "$output" "Ollama for macOS Intel"
}

download_linux() {
    local output="$BINARIES_DIR/ollama-x86_64-unknown-linux-gnu"
    download_and_extract_tgz "$GITHUB_BASE/ollama-linux-amd64.tgz" "$output" "Ollama for Linux x86_64"
}

download_windows() {
    local output="$BINARIES_DIR/ollama-x86_64-pc-windows-msvc.exe"
    download_and_extract_zip "$GITHUB_BASE/ollama-windows-amd64.zip" "$output" "Ollama for Windows x86_64"
}

# Execute downloads based on platform selection
case "$PLATFORM" in
    macos-arm64)
        download_macos_arm64
        ;;
    macos-intel)
        download_macos_intel
        ;;
    linux)
        download_linux
        ;;
    windows)
        download_windows
        ;;
    all)
        download_macos_arm64
        download_macos_intel
        download_linux
        download_windows
        ;;
    *)
        echo "Unknown platform: $PLATFORM"
        exit 1
        ;;
esac

# Cleanup temp directory
rm -rf "$TEMP_DIR"

echo ""
echo "=== Ollama Download Complete ==="
echo ""
echo "Binaries in $BINARIES_DIR:"
ls -la "$BINARIES_DIR"/ollama-* 2>/dev/null || echo "(no ollama binaries found)"
