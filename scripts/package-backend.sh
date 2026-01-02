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
        PLATFORM="apple-darwin"
        if [[ "$(uname -m)" == "arm64" ]]; then
            ARCH="aarch64"
        else
            ARCH="x86_64"
        fi
        EXT=""
        ;;
    Linux*)
        PLATFORM="unknown-linux-gnu"
        ARCH="x86_64"
        EXT=""
        ;;
    MINGW*|CYGWIN*|MSYS*)
        PLATFORM="pc-windows-msvc"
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
import site
from pathlib import Path

block_cipher = None

# Get the backend source directory
backend_src = Path('src')

# Collect all source files - include the entire src directory structure
datas = [('src', 'src')]

# Also collect any prompt templates, configs etc.
for pattern in ['**/*.json', '**/*.yaml', '**/*.yml', '**/*.txt', '**/*.md']:
    for f in backend_src.glob(pattern):
        datas.append((str(f), str(f.parent)))

# Find and include piper espeak-ng data files (required for TTS)
for site_pkg in site.getsitepackages() + [site.getusersitepackages()]:
    if site_pkg:
        piper_espeak = Path(site_pkg) / 'piper' / 'espeak-ng-data'
        if piper_espeak.exists():
            datas.append((str(piper_espeak), 'piper/espeak-ng-data'))
            print(f"Including piper espeak data from: {piper_espeak}")
            break

# Also check venv
venv_piper = Path('venv/lib/python3.11/site-packages/piper/espeak-ng-data')
if venv_piper.exists():
    datas.append((str(venv_piper), 'piper/espeak-ng-data'))
    print(f"Including piper espeak data from venv: {venv_piper}")

# Collect piper binaries (espeakbridge.so, etc.)
binaries = []
venv_piper_dir = Path('venv/lib/python3.11/site-packages/piper')
if venv_piper_dir.exists():
    for so_file in venv_piper_dir.glob('*.so'):
        binaries.append((str(so_file), 'piper'))
        print(f"Including piper binary: {so_file}")
    for dylib_file in venv_piper_dir.glob('*.dylib'):
        binaries.append((str(dylib_file), 'piper'))
        print(f"Including piper binary: {dylib_file}")

a = Analysis(
    ['run_server.py'],
    pathex=['.', 'src'],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        # Uvicorn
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
        # FastAPI / Starlette
        'fastapi',
        'fastapi.responses',
        'fastapi.staticfiles',
        'starlette',
        'starlette.responses',
        'starlette.websockets',
        # Pydantic
        'pydantic',
        'pydantic_settings',
        # SQLAlchemy
        'sqlalchemy',
        'sqlalchemy.dialects.sqlite',
        'sqlalchemy.ext.asyncio',
        'aiosqlite',
        # HTTP
        'httpx',
        'websockets',
        'anyio',
        'sniffio',
        # App modules
        'src',
        'src.main',
        'src.api',
        'src.api.routes',
        'src.api.routes.profiles',
        'src.api.routes.sessions',
        'src.api.routes.personas',
        'src.api.routes.jobs',
        'src.api.routes.system',
        'src.api.routes.ws_session',
        'src.api.middleware',
        'src.models',
        'src.services',
        'src.storage',
        'src.storage.database',
        'src.ai',
        'src.data',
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
