#!/bin/bash
# Package Python backend as a standalone executable using PyInstaller
# This creates a sidecar binary for Tauri

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
OUTPUT_DIR="$PROJECT_ROOT/src-tauri/binaries"

echo "=== Packaging Hotseat AI Backend ==="
echo "Backend directory: $BACKEND_DIR"
echo "Output directory: $OUTPUT_DIR"

# Detect platform
case "$(uname -s)" in
    Darwin*)
        PLATFORM="darwin"
        if [[ "$(uname -m)" == "arm64" ]]; then
            ARCH="aarch64"
        else
            ARCH="x86_64"
        fi
        EXT=""
        ;;
    Linux*)
        PLATFORM="linux"
        ARCH="x86_64"
        EXT=""
        ;;
    MINGW*|CYGWIN*|MSYS*)
        PLATFORM="windows"
        ARCH="x86_64"
        EXT=".exe"
        ;;
    *)
        echo "Unsupported platform: $(uname -s)"
        exit 1
        ;;
esac

BINARY_NAME="hotseat-backend-${ARCH}-${PLATFORM}${EXT}"
echo "Target binary: $BINARY_NAME"

# Navigate to backend directory
cd "$BACKEND_DIR"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

# Create PyInstaller spec file
echo "Creating PyInstaller spec..."
cat > hotseat_backend.spec << 'EOF'
# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

block_cipher = None

# Get the backend source directory
backend_src = Path('src')

# Collect all Python files from src
datas = []
for pattern in ['**/*.py', '**/*.json', '**/*.yaml', '**/*.yml']:
    for f in backend_src.glob(pattern):
        datas.append((str(f), str(f.parent)))

a = Analysis(
    ['src/main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'pydantic',
        'sqlalchemy',
        'sqlalchemy.dialects.sqlite',
        'aiosqlite',
        'httpx',
        'websockets',
        'starlette',
        'anyio',
        'sniffio',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='hotseat-backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
EOF

# Build with PyInstaller
echo "Building executable with PyInstaller..."
pyinstaller --clean --noconfirm hotseat_backend.spec

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Copy binary to Tauri binaries directory
echo "Copying binary to Tauri binaries..."
cp "dist/hotseat-backend${EXT}" "$OUTPUT_DIR/$BINARY_NAME"

# Make executable
chmod +x "$OUTPUT_DIR/$BINARY_NAME"

# Cleanup
rm -rf build dist hotseat_backend.spec

# Deactivate virtual environment
deactivate

echo "=== Backend packaging complete ==="
echo "Binary: $OUTPUT_DIR/$BINARY_NAME"
echo "Size: $(du -h "$OUTPUT_DIR/$BINARY_NAME" | cut -f1)"
