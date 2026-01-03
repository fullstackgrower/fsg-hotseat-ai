#!/bin/bash
# Generate all Tauri app icons from a source image
# Usage: ./scripts/generate-icons.sh <source-image.png>
#
# Requirements:
#   - macOS (uses sips and iconutil)
#   - ImageMagick (for .ico generation): brew install imagemagick
#
# The source image should be at least 1024x1024 pixels, PNG with transparency

set -e

SOURCE=$1
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ICONS_DIR="$PROJECT_ROOT/src-tauri/icons"

if [ -z "$SOURCE" ]; then
    echo "Usage: $0 <source-image.png>"
    echo ""
    echo "The source image should be:"
    echo "  - At least 1024x1024 pixels"
    echo "  - PNG format with transparency (RGBA)"
    echo ""
    echo "Example: $0 ~/Desktop/hotseat-icon-1024.png"
    exit 1
fi

if [ ! -f "$SOURCE" ]; then
    echo "Error: Source file not found: $SOURCE"
    exit 1
fi

# Check source image dimensions
WIDTH=$(sips -g pixelWidth "$SOURCE" | tail -1 | awk '{print $2}')
HEIGHT=$(sips -g pixelHeight "$SOURCE" | tail -1 | awk '{print $2}')

echo "Source image: $SOURCE"
echo "Dimensions: ${WIDTH}x${HEIGHT}"

if [ "$WIDTH" -lt 1024 ] || [ "$HEIGHT" -lt 1024 ]; then
    echo "Warning: Source image is smaller than 1024x1024. Quality may be reduced."
fi

if [ "$WIDTH" != "$HEIGHT" ]; then
    echo "Warning: Source image is not square (${WIDTH}x${HEIGHT}). Icons may be distorted."
fi

echo ""
echo "Generating icons in: $ICONS_DIR"
mkdir -p "$ICONS_DIR"

# Create a temporary directory for intermediate files
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Copy source to temp and ensure it's PNG with alpha
cp "$SOURCE" "$TEMP_DIR/source.png"

echo ""
echo "=== Generating PNG icons ==="

# Generate PNG sizes
echo "  Creating 32x32.png..."
sips -z 32 32 "$TEMP_DIR/source.png" --out "$ICONS_DIR/32x32.png" > /dev/null

echo "  Creating 128x128.png..."
sips -z 128 128 "$TEMP_DIR/source.png" --out "$ICONS_DIR/128x128.png" > /dev/null

echo "  Creating 128x128@2x.png (256x256)..."
sips -z 256 256 "$TEMP_DIR/source.png" --out "$ICONS_DIR/128x128@2x.png" > /dev/null

echo "  Creating icon.png (512x512)..."
sips -z 512 512 "$TEMP_DIR/source.png" --out "$ICONS_DIR/icon.png" > /dev/null

# Also create 256x256 for completeness
echo "  Creating 256x256.png..."
sips -z 256 256 "$TEMP_DIR/source.png" --out "$ICONS_DIR/256x256.png" > /dev/null

# Ensure all PNG files are RGBA format (required for Linux builds)
echo ""
echo "=== Converting PNGs to RGBA format ==="
if command -v magick &> /dev/null; then
    for png in "$ICONS_DIR"/*.png; do
        magick "$png" -alpha on "$png"
    done
elif command -v convert &> /dev/null; then
    for png in "$ICONS_DIR"/*.png; do
        convert "$png" -alpha on "$png"
    done
fi

echo ""
echo "=== Generating macOS .icns ==="

# Create iconset directory for macOS .icns
ICONSET_DIR="$TEMP_DIR/icon.iconset"
mkdir -p "$ICONSET_DIR"

# Generate all sizes needed for .icns
echo "  Creating iconset..."
sips -z 16 16     "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_16x16.png" > /dev/null
sips -z 32 32     "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_16x16@2x.png" > /dev/null
sips -z 32 32     "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_32x32.png" > /dev/null
sips -z 64 64     "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_32x32@2x.png" > /dev/null
sips -z 128 128   "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_128x128.png" > /dev/null
sips -z 256 256   "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_128x128@2x.png" > /dev/null
sips -z 256 256   "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_256x256.png" > /dev/null
sips -z 512 512   "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_256x256@2x.png" > /dev/null
sips -z 512 512   "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_512x512.png" > /dev/null
sips -z 1024 1024 "$TEMP_DIR/source.png" --out "$ICONSET_DIR/icon_512x512@2x.png" > /dev/null

echo "  Converting to icon.icns..."
iconutil -c icns "$ICONSET_DIR" -o "$ICONS_DIR/icon.icns"

echo ""
echo "=== Generating Windows .ico ==="

# Check if ImageMagick is installed
if command -v magick &> /dev/null; then
    echo "  Creating icon.ico with ImageMagick..."
    # Create multi-resolution .ico file
    magick "$TEMP_DIR/source.png" \
        -define icon:auto-resize=256,128,96,64,48,32,16 \
        "$ICONS_DIR/icon.ico"
elif command -v convert &> /dev/null; then
    echo "  Creating icon.ico with ImageMagick (legacy)..."
    convert "$TEMP_DIR/source.png" \
        -define icon:auto-resize=256,128,96,64,48,32,16 \
        "$ICONS_DIR/icon.ico"
else
    echo "  Warning: ImageMagick not found. Skipping .ico generation."
    echo "  Install with: brew install imagemagick"
    echo "  Or use an online converter for icon.ico"
fi

echo ""
echo "=== Icon Generation Complete ==="
echo ""
echo "Generated files in $ICONS_DIR:"
ls -la "$ICONS_DIR"

echo ""
echo "Preview the 32x32 icon to check legibility:"
echo "  open $ICONS_DIR/32x32.png"
