# Installation Guide

This guide covers installing HotSeatAI from pre-built releases and building from source.

## Installing from Release

### Download

Download the latest release for your platform from the [Releases page](../../releases):

| Platform | File | Notes |
|----------|------|-------|
| macOS (Apple Silicon) | `HotSeatAI_x.x.x_aarch64.dmg` | M1, M2, M3 Macs |
| macOS (Intel) | `HotSeatAI_x.x.x_x64.dmg` | Older Intel Macs |
| Windows | `HotSeatAI_x.x.x_x64-setup.msi` | Windows 10/11 64-bit |
| Linux (Debian/Ubuntu) | `hotseat-ai_x.x.x_amd64.deb` | Ubuntu, Debian, Mint |
| Linux (Universal) | `HotSeatAI_x.x.x_amd64.AppImage` | Any Linux distribution |

### macOS Installation

1. Download the `.dmg` file for your Mac type:
   - **Apple Silicon** (M1/M2/M3): Download the `aarch64` version
   - **Intel Mac**: Download the `x64` version

2. Open the downloaded `.dmg` file

3. Drag **HotSeatAI** to your **Applications** folder

4. Eject the disk image

5. Open HotSeatAI from Applications
   - If blocked by Gatekeeper, see [SECURITY.md](./SECURITY.md#macos---gatekeeper)

### Windows Installation

1. Download the `.msi` installer

2. Double-click the installer to run it
   - If SmartScreen appears, click "More info" then "Run anyway"
   - See [SECURITY.md](./SECURITY.md#windows---smartscreen)

3. Follow the installation wizard:
   - Accept the license agreement
   - Choose installation directory (default: `C:\Program Files\HotSeatAI\`)
   - Click Install

4. Launch from the Start Menu or desktop shortcut

### Linux Installation

#### Debian/Ubuntu (.deb)

```bash
# Download the .deb file, then:
sudo dpkg -i hotseat-ai_*.deb

# If there are missing dependencies:
sudo apt-get install -f

# Launch
hotseat-ai
```

#### AppImage (Universal)

```bash
# Download the AppImage, then make it executable:
chmod +x Hotseat-AI-*.AppImage

# Run the application:
./Hotseat-AI-*.AppImage
```

Optional: Integrate with your desktop environment:

```bash
# Using AppImageLauncher (if installed)
# Just double-click the AppImage and choose "Integrate and run"
```

## Building from Source

### Prerequisites

#### All Platforms

- **Git**: For cloning the repository
- **Node.js 20+**: For the frontend build
- **Python 3.11+**: For the backend
- **Rust (stable)**: For Tauri

#### macOS Additional Requirements

```bash
# Install Xcode Command Line Tools
xcode-select --install

# Install Homebrew (if not installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Install Python (if not using system Python)
brew install python@3.11
```

#### Windows Additional Requirements

1. **Visual Studio Build Tools**
   - Download from [Visual Studio Downloads](https://visualstudio.microsoft.com/downloads/)
   - Install "Desktop development with C++"

2. **Rust**
   - Download from [rustup.rs](https://rustup.rs/)

3. **Python 3.11+**
   - Download from [python.org](https://www.python.org/downloads/)
   - Check "Add Python to PATH" during installation

4. **Node.js**
   - Download from [nodejs.org](https://nodejs.org/)

#### Linux Additional Requirements

##### Ubuntu/Debian

```bash
# System dependencies
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    curl \
    wget \
    libssl-dev \
    libgtk-3-dev \
    libwebkit2gtk-4.0-dev \
    libayatana-appindicator3-dev \
    librsvg2-dev \
    python3.11 \
    python3.11-venv \
    python3-pip

# Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
source ~/.cargo/env

# Install Node.js (via NodeSource)
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs
```

##### Fedora

```bash
sudo dnf install -y \
    gcc \
    openssl-devel \
    gtk3-devel \
    webkit2gtk4.0-devel \
    libayatana-appindicator-gtk3 \
    librsvg2-devel \
    python3.11 \
    nodejs
```

### Clone and Setup

```bash
# Clone the repository
git clone https://github.com/fullstackgrower/fsg-hotseat-ai.git
cd fsg-hotseat-ai

# Create Python virtual environment
cd backend
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cd ..

# Install frontend dependencies
cd frontend
npm install
cd ..

# Install Tauri CLI
cargo install tauri-cli
```

### Development Mode

There are two ways to run the app in development:

#### Option A: Web Browser Mode (Frontend + Backend separately)

This is useful for frontend-only development:

```bash
# Terminal 1: Start Ollama (required for LLM inference)
ollama serve

# Terminal 2: Start the Python backend
cd backend
source venv/bin/activate  # Windows: venv\Scripts\activate
python run_server.py
# Backend runs on http://localhost:8000

# Terminal 3: Start the frontend dev server
cd frontend
npm run dev
# Frontend runs on http://localhost:5173
```

Open `http://localhost:5173` in your browser.

#### Option B: Tauri Desktop Mode (Full App)

This runs the complete desktop application with hot reloading:

```bash
# First, ensure Ollama is running (in a separate terminal)
ollama serve

# Then start Tauri dev mode
cd frontend
npm run tauri dev
```

This will:

1. Start the Vite dev server for the frontend
2. Build and start the Tauri desktop wrapper
3. The backend is bundled and started by Tauri

> **Note:** The first Tauri build takes longer as it compiles the Rust code. Subsequent builds are faster.

### Local Build (Current Platform)

Build a production app for your current platform for testing. The Tauri app requires sidecar binaries (bundled Python backend and Ollama) which must be built first.

#### Initial Build (First Time)

Run all steps to create the sidecar binaries and build the app:

```bash
# From project root directory

# 1. Build the Python backend sidecar (uses PyInstaller)
./scripts/package-backend.sh

# 2. Download Ollama binary for your platform
./scripts/download-ollama.sh --current

# 3. Build the frontend
npm run build --prefix frontend

# 4. Build the Tauri app
cargo tauri build
```

The first build takes several minutes due to Rust compilation and PyInstaller bundling.

#### Subsequent Builds

Once sidecars exist in `src-tauri/binaries/`, you only need to rebuild what changed:

```bash
# Frontend changes only - rebuild frontend and Tauri
npm run build --prefix frontend && cargo tauri build

# Backend code changes - rebuild backend sidecar, then Tauri
./scripts/package-backend.sh && cargo tauri build

# Tauri/Rust changes only
cargo tauri build
```

#### Quick Full Build

Use the package script to run all steps automatically:

```bash
# Full build (backend + ollama + frontend + Tauri)
./scripts/package.sh --release

# Skip backend if sidecar already exists
./scripts/package.sh --release --skip-backend
```

#### Clean Build

To clear cached build artifacts and force a fresh build:

```bash
# Clear Rust/Tauri build cache
cargo clean

# Clear sidecar binaries (forces rebuild of backend and Ollama download)
rm -rf src-tauri/binaries

# Full clean (both Tauri cache and sidecars)
cargo clean && rm -rf src-tauri/binaries
```

After cleaning, run the full build process again:

```bash
./scripts/package.sh --release
```

#### Build Output Locations

| Platform | Output |
|----------|--------|
| macOS | `src-tauri/target/release/bundle/macos/HotSeatAI.app` |
| Windows | `src-tauri/target/release/bundle/msi/*.msi` |
| Linux | `src-tauri/target/release/bundle/deb/*.deb` |
| Linux | `src-tauri/target/release/bundle/appimage/*.AppImage` |

### Build Scripts

The `scripts/` directory contains build automation:

| Script | Purpose |
|--------|---------|
| `package.sh` | Full application build (runs all steps) |
| `package-backend.sh` | Bundle Python backend with PyInstaller |
| `download-ollama.sh` | Download Ollama binary for target platform |
| `build-frontend.sh` | Frontend production build |

### Cross-Compilation

#### macOS Universal Binary

Build for both Intel and Apple Silicon:

```bash
# Add targets
rustup target add x86_64-apple-darwin
rustup target add aarch64-apple-darwin

# Build sidecars for each architecture (requires running on each platform)
# Then build Tauri for specific target
cargo tauri build --target x86_64-apple-darwin
cargo tauri build --target aarch64-apple-darwin
```

#### Windows from Linux (Experimental)

Cross-compilation for Windows requires additional setup and is not fully supported.

## Post-Installation Setup

### First Launch

1. **Welcome & Storage Setup**
   - Choose where to store your data (default: `~/HotSeatAI/`)
   - The app starts the AI engine (Ollama) and backend services

2. **Grant Permissions**
   - Allow microphone access when prompted (required for voice interviews)
   - Optionally allow camera access for body language analysis

3. **Profile Creation**
   - Enter your name
   - Specify your target role and experience level

4. **AI Model Download** (On-Demand)
   - Models are downloaded when you first start an interview
   - You can choose between:
     - **Recommended**: Gemma 2 9B (~5 GB) - Best quality, requires 16GB+ RAM
     - **Lightweight**: Gemma 3 4B (~3 GB) - Faster, works with 8GB RAM
   - Additional models can be downloaded from Settings → AI Models

### Data Storage

All application data is stored in a single directory (default: `~/HotSeatAI/`):

```
~/HotSeatAI/
├── models/                     # Whisper, TTS models
├── ollama-models/              # LLM models (managed by Ollama)
├── profiles/                   # User profiles and session data
├── hotseat.db                  # Application database
└── logs/                       # Application logs
```

You can change the storage location during first-time setup or later in Settings → Storage.

### Configuration Files

Application configuration is stored separately from user data:

- **macOS**: `~/Library/Application Support/hotseat-ai/config.json`
- **Windows**: `%LOCALAPPDATA%\hotseat-ai\config.json`
- **Linux**: `~/.config/hotseat-ai/config.json`

### Model Management

To manage AI models:

1. Open Settings → AI Models
2. Download additional models as needed
3. Set your preferred default model

## Troubleshooting Installation

### Build Fails: Missing Dependencies

**macOS:**

```bash
xcode-select --install
brew install python@3.11 node
```

**Linux:**

```bash
sudo apt-get install -y libwebkit2gtk-4.0-dev libgtk-3-dev
```

### Rust Compilation Errors

Update Rust to the latest stable version:

```bash
rustup update stable
```

### Node.js/npm Errors

Clear npm cache and reinstall:

```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Python Virtual Environment Issues

Recreate the virtual environment:

```bash
cd backend
rm -rf venv
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### PyInstaller Build Fails

Ensure PyInstaller is installed:

```bash
pip install pyinstaller
```

### Tauri Build Fails on Linux

Install all required development libraries:

```bash
sudo apt-get install -y \
    libwebkit2gtk-4.0-dev \
    libayatana-appindicator3-dev \
    librsvg2-dev
```

## Uninstallation

### macOS

1. Drag HotSeatAI from Applications to Trash
2. Optionally delete data:

   ```bash
   rm -rf ~/Library/Application\ Support/hotseat-ai/
   ```

### Windows

1. Open Settings > Apps
2. Find HotSeatAI and click Uninstall
3. Optionally delete data:
   - Delete `%APPDATA%\hotseat-ai\`

### Linux

**DEB package:**

```bash
sudo apt-get remove hotseat-ai
```

**AppImage:**

- Simply delete the AppImage file

**Data cleanup:**

```bash
rm -rf ~/.config/hotseat-ai/
```
