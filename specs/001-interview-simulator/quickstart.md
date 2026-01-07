# Quickstart Guide: Hotseat-AI

This guide walks through setting up and running the hotseat-ai interview practice application.

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Docker | 24.0+ | Container runtime (recommended) |
| OR Python | 3.11+ | Backend runtime (alternative) |
| Node.js | 20 LTS | Frontend build (development only) |
| Git | 2.40+ | Clone repository |

### System Requirements

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| RAM | 8 GB | 16 GB |
| Storage | 10 GB free | 20 GB free |
| CPU | 4 cores | 8 cores |
| GPU | Not required | Optional (speeds up inference) |

### Supported Platforms

- macOS 12+ (Intel and Apple Silicon)
- Windows 10+ (x64)
- Linux (Ubuntu 22.04+, Fedora 38+)

---

## Quick Start (Docker - Recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/fullstackgrower/fsg-hotseat-ai.git
cd fsg-hotseat-ai
```

### 2. Start the Application

```bash
# First run will download AI models (~2.5 GB)
docker compose up
```

### 3. Open the Application

Navigate to: **<http://localhost:3000>**

### 4. Create Your Profile

1. Enter your name
2. (Optional) Upload your resume for personalized questions
3. Click "Create Profile"

### 5. Start Your First Interview

1. Select an interviewer persona
2. Set session duration (5-60 minutes)
3. (Optional) Paste a job description for tailored questions
4. Click "Start Interview"

---

## Alternative: Binary Distribution

### Download

Download the latest release for your platform from the [Releases page](https://github.com/fullstackgrower/fsg-hotseat-ai/releases):

- `hotseat-ai-macos-arm64.dmg` (Apple Silicon)
- `hotseat-ai-macos-x64.dmg` (Intel Mac)
- `hotseat-ai-windows-x64.exe` (Windows)
- `hotseat-ai-linux-x64.AppImage` (Linux)

### macOS Installation

1. Download the `.dmg` file
2. Open the disk image
3. Drag Hotseat-AI to Applications

**First Launch (Gatekeeper)**:

- Right-click the app → "Open"
- Click "Open" in the security dialog
- Or: System Preferences → Security & Privacy → "Open Anyway"

### Windows Installation

1. Download the `.exe` installer
2. Run the installer

**SmartScreen Warning**:

- Click "More info"
- Click "Run anyway"

### Linux Installation

```bash
chmod +x hotseat-ai-linux-x64.AppImage
./hotseat-ai-linux-x64.AppImage
```

---

## Development Setup

### Backend (Python)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download AI models
python -m hotseat.download_models

# Run development server
uvicorn hotseat.main:app --reload --port 8000
```

### Frontend (React)

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

### Full Stack (Docker Development)

```bash
# Development mode with hot reload
docker compose -f docker-compose.dev.yml up
```

---

## First Run: Model Download

On first launch, the application downloads required AI models:

| Model | Size | Purpose |
|-------|------|---------|
| whisper-small | 466 MB | Speech recognition |
| qwen2.5-3b-q4 | 2.0 GB | Question generation & analysis |
| piper-amy | 40 MB | Female interviewer voice |
| piper-joe | 40 MB | Male interviewer voice |
| **Total** | ~2.5 GB | |

Download time: 5-15 minutes depending on connection speed.

**Progress is displayed in the UI**. Download can be resumed if interrupted.

---

## Verification Steps

After setup, verify the installation:

### 1. System Check

Navigate to Settings → System Status and confirm:

- ✅ All models downloaded
- ✅ Microphone detected
- ✅ Camera detected (optional)
- ✅ Storage location writable

### 2. Quick Test

1. Create a test profile
2. Start a 5-minute session
3. Answer one question
4. Stop the session
5. Verify report is generated

### 3. Offline Test

1. Disconnect from internet
2. Start a new session
3. Complete the session
4. Verify all features work offline

---

## Data Storage

By default, data is stored in:

| Platform | Default Location |
|----------|------------------|
| macOS | `~/HotSeatAI/` |
| Windows | `%USERPROFILE%\HotSeatAI\` |
| Linux | `~/HotSeatAI/` |

**Structure**:

```text
~/HotSeatAI/
├── hotseat.db              # SQLite database
├── models/                 # Downloaded AI models
└── profiles/
    └── {name}/
        └── sessions/
            └── {timestamp}/
                ├── audio.webm
                ├── transcript.json
                └── report.md
```

To change the storage location:

1. Go to Settings → Storage
2. Click "Change Location"
3. Select a new directory

---

## Troubleshooting

### Models Not Downloading

```bash
# Manual model download
cd backend
python -m hotseat.download_models --force
```

### Microphone Not Detected

1. Check system permissions (Settings → Privacy → Microphone)
2. Verify device in system settings
3. Try a different browser (Chrome recommended)

### High Memory Usage

1. Close other applications
2. Disable video analysis in Settings
3. Use the "Minimal Resources" mode

### Port Already in Use

```bash
# Change default port
docker compose up -e PORT=3001
# or
uvicorn hotseat.main:app --port 8001
```

### macOS: "App is damaged" Error

```bash
xattr -cr /Applications/Hotseat-AI.app
```

### Windows: Missing DLLs

Install [Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

---

## Next Steps

1. **Complete a full interview session** to see the report format
2. **Upload your resume** for personalized question matching
3. **Add a job description** for role-specific practice
4. **Review your progress** after 3+ sessions to see improvement trends
5. **Export reports as PDF** to share with career coaches

---

## Support

- Documentation: [docs/README.md](../docs/README.md)
- Issues: [GitHub Issues](https://github.com/fullstackgrower/fsg-hotseat-ai/issues)
- Discussions: [GitHub Discussions](https://github.com/fullstackgrower/fsg-hotseat-ai/discussions)

---

## License

MIT License - See [LICENSE](../LICENSE) for details.
