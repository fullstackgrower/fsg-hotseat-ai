# HotSeatAI

**Your Private AI Interview Coach**

Practice job interviews with realistic AI interviewers, get instant feedback, optimize your resume, and track your progress - all running 100% locally on your machine.

<p align="center">
  <img src="docs/screenshots/hero-dashboard.png" alt="HotSeatAI Dashboard" width="800">
</p>

<p align="center">
  <img src="docs/screenshots/session-active.png" alt="Active Interview Session" width="800">
</p>

## Why HotSeatAI?

- **Complete Privacy**: All AI processing happens locally. Your interview recordings, transcripts, and personal data never leave your computer.
- **Realistic Practice**: Natural voice conversations with AI interviewers from various industries and roles.
- **Comprehensive Feedback**: Get scored on clarity, confidence, technical accuracy, STAR method usage, and more.
- **Resume Tools**: ATS optimization, job-specific tailoring, keyword analysis, and professional critique.
- **Track Progress**: Monitor improvement over time with detailed analytics and behavioral insights.

## Features

<table>
<tr>
<td width="50%">

### Interview Practice

- Voice-based conversations with speech recognition
- 20+ AI interviewer personas across industries
- Quick Start, Targeted, and Random modes
- Real-time body language analysis via webcam

</td>
<td width="50%">

### Performance Analytics

- Detailed scoring (clarity, confidence, technical)
- STAR method and behavioral competency analysis
- Phase-by-phase breakdown with Q&A review
- Progress tracking with trend charts

</td>
</tr>
<tr>
<td width="50%">

### Resume Optimization

- ATS compatibility scoring and fixes
- Job-specific resume tailoring
- Keyword gap analysis
- Professional critique with suggestions

</td>
<td width="50%">

### Job Search Tools

- Paste job descriptions for targeted practice
- Skill match analysis and gap identification
- Job search analytics (weekly/monthly/yearly)
- Export sessions and reports as PDF

</td>
</tr>
</table>

## Screenshots

<details>
<summary><b>Click to view more screenshots</b></summary>

### Performance Report

<p align="center">
  <img src="docs/screenshots/report-overview.png" alt="Performance Report" width="700">
</p>

### Resume Optimization

<p align="center">
  <img src="docs/screenshots/resume-optimization.png" alt="Resume ATS Optimization" width="700">
</p>

### Progress Analytics

<p align="center">
  <img src="docs/screenshots/progress-analytics.png" alt="Progress Analytics" width="700">
</p>

</details>

## Quick Start

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8 GB | 16+ GB |
| Storage | 10 GB free | 20 GB free |
| OS | macOS 11+, Windows 10+, Ubuntu 20.04+ | Latest versions |
| Hardware | - | Apple Silicon / NVIDIA GPU |

### Installation

**Option 1: Download Release** (Recommended)

1. Download the latest release for your platform from [Releases](../../releases)
2. Install:
   - **macOS**: Open `.dmg`, drag to Applications
   - **Windows**: Run `.msi` installer
   - **Linux**: Install `.deb` or run `.AppImage`
3. Launch and follow the setup wizard

> **Platform Security Notes**: See below for important information about security warnings on [macOS](#macos-security), [Windows](#windows-security), and [Linux](#linux-security).

**Option 2: Run from Source**

Prerequisites: Python 3.11+, Node.js 18+, [Ollama](https://ollama.com)

```bash
# Clone repository
git clone https://github.com/fullstackgrower/fsg-hotseat-ai.git
cd fsg-hotseat-ai

# Start Ollama
ollama serve  # In one terminal

# Models can be downloaded in-app (Settings → AI Models)
# Or pre-download via terminal:
# ollama pull gemma2:9b && ollama pull qwen2.5:7b  # Recommended (16GB+ RAM)
# ollama pull gemma3:4b && ollama pull qwen2.5:3b  # Lightweight (8GB RAM)

# Backend setup (in new terminal)
cd backend
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run_server.py

# Frontend setup (in new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. See [QUICK-START.md](docs/QUICK-START.md) for detailed instructions.

## Documentation

| Document | Description |
|----------|-------------|
| [QUICK-START.md](docs/QUICK-START.md) | Detailed setup and first session guide |
| [INSTALL.md](docs/INSTALL.md) | Complete installation instructions |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture and components |
| [LLM.md](docs/LLM.md) | AI/LLM integration and interview flow |
| [SECURITY.md](docs/SECURITY.md) | Privacy, security, and data handling |

## Technology Stack

| Layer | Technologies |
|-------|--------------|
| **LLM** | Gemma 2 (9B), Gemma 3 (4B), Qwen 2.5 (7B), Qwen 2.5 (3B) via Ollama |
| **Speech** | whisper.cpp (STT), Piper TTS |
| **Vision** | MediaPipe (body language, eye contact) |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS |
| **Backend** | FastAPI, SQLite, WebSockets |
| **Desktop** | Tauri (Rust) |

## Privacy First

HotSeatAI is designed with privacy as a core principle:

- **100% Local Processing**: All AI inference runs on your machine
- **No Cloud Dependencies**: Works completely offline after initial model download
- **No Telemetry**: We don't collect any usage data
- **Your Data, Your Control**: Export or delete your data anytime

## Disclaimer

> **Educational Use Only**
>
> HotSeatAI is provided for educational and personal development purposes only. The AI-generated interview questions, feedback, and assessments are simulations intended to help users practice and improve their interview skills. This software does not guarantee employment outcomes and should not be considered as professional career counseling or coaching services. Users acknowledge that AI responses may contain inaccuracies and should exercise their own judgment. The creators assume no liability for decisions made based on information provided by this application.

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md).

## License

MIT License - See [LICENSE.md](LICENSE.md) for details.

## Support

- [Issue Tracker](../../issues) - Bug reports and feature requests
- [Discussions](../../discussions) - Questions and community help
- [Documentation](docs/) - Detailed guides and references

## Platform Security Notes

Since HotSeatAI is distributed independently (not through app stores), you may encounter security warnings on first launch. **This is normal for open-source software and does not indicate the app is harmful.**

### macOS Security

> **Most macOS users downloading from GitHub Releases will encounter this issue.**

If you see **"HotSeatAI is damaged and can't be opened"** after downloading:

```bash
# Remove the quarantine attribute (run in Terminal):
xattr -cr /Applications/HotSeatAI.app
```

This happens because macOS quarantines files downloaded from the internet. Without Apple code signing, Gatekeeper blocks the app entirely.

If you see **"Cannot be opened because the developer cannot be verified"** instead:
1. Right-click the app and select "Open"
2. Click "Open" in the dialog

See [SECURITY.md](docs/SECURITY.md#macos---gatekeeper) for detailed instructions.

### Windows Security

You may see **"Windows protected your PC"** (SmartScreen warning):
1. Click **"More info"**
2. Click **"Run anyway"**

This occurs because the app isn't signed with an Extended Validation certificate. See [SECURITY.md](docs/SECURITY.md#windows---smartscreen) for details.

### Linux Security

Linux typically doesn't block unsigned apps. For AppImage:

```bash
chmod +x HotSeatAI-*.AppImage
./HotSeatAI-*.AppImage
```

See [SECURITY.md](docs/SECURITY.md#linux) for details.

---

## App Cleanup

To completely remove HotSeatAI and all its data:

### macOS

```bash
# Remove the application
rm -rf /Applications/HotSeatAI.app

# Remove user data and models
rm -rf ~/HotSeatAI

# Remove app configuration
rm -rf ~/Library/Application\ Support/HotSeatAI
```

### Windows

```powershell
# Uninstall via Settings > Apps > HotSeatAI

# Remove user data and models
Remove-Item -Recurse -Force "$env:USERPROFILE\HotSeatAI"

# Remove app configuration
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\HotSeatAI"
```

### Linux

```bash
# Remove the application (if installed via .deb)
sudo apt remove hotseat-ai

# Or remove AppImage
rm ~/Applications/HotSeatAI*.AppImage

# Remove user data and models
rm -rf ~/HotSeatAI

# Remove app configuration
rm -rf ~/.config/HotSeatAI
```

---

<p align="center">
  <b>Built for job seekers who value their privacy.</b>
</p>

<table align="center">
<tr>
<td align="left">

🪴 **Planted by [FullStackGrower](https://github.com/fullstackgrower/)**

Conceived, architected, and curated by a human developer.

</td>
<td align="right">

🤖 **Grown via AI Collective**

Nurtured through the orchestrated intelligence of Claude, Gemini, and GPT.

</td>
</tr>
</table>

<p align="center">
  <sub>© 2025 FullStackGrower. MIT License.</sub>
</p>
