# Quick Start Guide

Get up and running with HotSeatAI in minutes. This guide covers installation, first-time setup, and your first practice session.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [First-Time Setup](#first-time-setup)
- [Your First Interview Session](#your-first-interview-session)
- [Key Features Overview](#key-features-overview)
- [Next Steps](#next-steps)

---

## Prerequisites

Before installing HotSeatAI, ensure your system meets these requirements:

| Requirement | Details |
|-------------|---------|
| **Operating System** | macOS 11+, Windows 10+, or Ubuntu 20.04+ |
| **Memory** | 8 GB RAM minimum (16 GB recommended) |
| **Storage** | 10 GB free space (for AI models) |
| **Microphone** | Built-in or external (required for voice input) |
| **Camera** | Optional (for body language analysis) |

### Recommended Hardware

- **Apple Silicon Mac** (M1/M2/M3): Best performance with Metal acceleration
- **NVIDIA GPU**: CUDA acceleration on Windows/Linux
- **16+ GB RAM**: Enables faster AI responses and larger models

---

## Installation

### Option 1: Download Pre-built Release (Recommended)

1. **Download** the latest release from [GitHub Releases](../../releases):
   - macOS (Apple Silicon): `HotSeatAI_x.x.x_aarch64.dmg`
   - macOS (Intel): `HotSeatAI_x.x.x_x64.dmg`
   - Windows: `HotSeatAI_x.x.x_x64-setup.msi`
   - Linux: `hotseat-ai_x.x.x_amd64.deb` or `.AppImage`

2. **Install**:

   **macOS:**
   - Open the `.dmg` file
   - Drag HotSeatAI to Applications
   - First launch: Right-click → Open (to bypass Gatekeeper)

   **Windows:**
   - Run the `.msi` installer
   - If SmartScreen appears: Click "More info" → "Run anyway"
   - Follow the installation wizard

   **Linux:**

   ```bash
   # Debian/Ubuntu
   sudo dpkg -i hotseat-ai_*.deb
   sudo apt-get install -f  # Fix dependencies if needed

   # AppImage
   chmod +x HotSeatAI-*.AppImage
   ./HotSeatAI-*.AppImage
   ```

3. **Launch** HotSeatAI

### Option 2: Run from Source (Development)

#### Prerequisites

| Tool | Version | Installation |
|------|---------|--------------|
| **Python** | 3.11+ | [python.org](https://python.org) |
| **Node.js** | 18+ | [nodejs.org](https://nodejs.org) |
| **Ollama** | Latest | [ollama.com](https://ollama.com) |

#### Setup Steps

**1. Clone and enter the repository:**

```bash
git clone https://github.com/fullstackgrower/fsg-hotseat-ai.git
cd fsg-hotseat-ai
```

**2. Set up and start Ollama (AI backend):**

```bash
# Install Ollama from https://ollama.com, then:
ollama serve  # Start Ollama server (runs on port 11434)
```

**Note:** You can download AI models either:

- **In-app:** Settings → AI Models → click Download button (recommended)
- **Terminal:** Pre-download before launching the app (optional)

If pre-downloading via terminal, choose based on your hardware:

| Option | Models | Total Size | Best For |
|--------|--------|------------|----------|
| **A (Recommended)** | `gemma2:9b` + `qwen2.5:7b` | ~9GB | Best quality, 16GB+ RAM |
| **B (Lightweight)** | `gemma3:4b` + `qwen2.5:3b` | ~5GB | Faster responses, 8GB RAM |

```bash
# Option A: Higher quality (recommended)
ollama pull gemma2:9b && ollama pull qwen2.5:7b

# Option B: Faster, lower memory
ollama pull gemma3:4b && ollama pull qwen2.5:3b
```

**3. Set up Python backend:**

```bash
cd backend
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**4. Start the backend server:**

```bash
# From the backend directory with venv activated:
python run_server.py
# Server runs on http://localhost:8000
```

**5. Set up and start frontend (in a new terminal):**

```bash
cd frontend
npm install
npm run dev
# Frontend runs on http://localhost:5173
```

**6. Open the app:**

Navigate to `http://localhost:5173` in your browser.

---

## First-Time Setup

When you first launch HotSeatAI, you'll go through a quick setup process:

### Step 1: Welcome & Storage Setup

Choose where to store your data:

- **Default location:** `~/HotSeatAI/`
- All models, profiles, and session data are stored here
- You can change this location or use the default

### Step 2: Service Startup

The app automatically starts necessary services:

- **Ollama** (AI inference engine) - started automatically
- **Backend server** - started automatically

Grant microphone permissions when prompted.

### Step 3: Create Your Profile

Navigate to your profile and enter your information:

- **Name**: How the interviewer will address you
- **Target Role**: Your desired job title (e.g., "Software Engineer")
- **Experience Level**: Junior, Mid, Senior, or Lead

### Step 4: Upload Resume (Optional)

Upload your resume for personalized practice:

- Supported formats: PDF, DOCX, TXT
- Enables resume-tailored questions
- Powers skill gap analysis

### AI Model Download (On-Demand)

Models are downloaded when you start your first interview:

| Model | Size | Purpose |
|-------|------|---------|
| Gemma 2 (9B) | ~5 GB | Question generation, evaluation (recommended) |
| Gemma 3 (4B) | ~3 GB | Lightweight option for 8GB RAM |

**Note:** You can also pre-download models via Settings → AI Models.

---

## Your First Interview Session

### Starting a Session

1. **Select Interview Mode**:

   | Mode | Best For |
   |------|----------|
   | **Quick Start** | General practice with template interviewers |
   | **Targeted** | Specific company/role preparation |
   | **Random** | Variety and adaptability practice |

2. **Configure Options**:
   - Duration: 10, 15, 20, or 30 minutes
   - Enable/disable video analysis
   - Select interviewer persona

3. **Add Job Description** (Optional):
   - Paste a job posting for tailored questions
   - Get skill match analysis

4. **Click "Start Interview"**

### During the Interview

1. **Greeting Phase**: The interviewer introduces themselves
2. **Q&A Phase**: Answer questions naturally
   - Click the microphone or press **Space** to respond
   - Speak clearly and at a natural pace
   - Release to submit your answer
3. **Candidate Questions**: Ask the interviewer questions
4. **Closing**: Interview wraps up

**Tips:**

- Take a breath before answering complex questions
- Use the STAR method for behavioral questions
- It's okay to ask for clarification

### Reviewing Your Report

After the session:

1. **Overall Score**: See your performance breakdown
2. **Category Scores**: Clarity, confidence, technical accuracy, etc.
3. **Q&A Review**: Detailed feedback on each answer
4. **Body Language** (if video enabled): Eye contact, posture analysis
5. **Improvement Suggestions**: Actionable tips for next time

---

## Key Features Overview

### Interview Practice

- **20+ AI Personas**: Engineering, product, HR, executive, healthcare, finance
- **Voice Conversations**: Natural dialogue with speech recognition
- **Body Language Analysis**: Real-time feedback on posture and eye contact
- **Multiple Modes**: Quick Start, Targeted, Random

### Resume Optimization

Access from **Jobs** → **Resumes** tab:

| Feature | Description |
|---------|-------------|
| **ATS Analysis** | Score and optimize for applicant tracking systems |
| **Tailor for Job** | Customize resume for specific job descriptions |
| **Keyword Analysis** | Identify missing keywords vs job requirements |
| **Get Critique** | Professional feedback with suggestions |

### Progress Tracking

Access from **Performance & Analytics**:

- **Session Feedback**: Review all past sessions
- **Interviews**: Track scores over time, behavioral competencies
- **Job Search**: Analytics for your job search activity

### Data Management

- **Export Profile**: Download all data as ZIP
- **Export Sessions**: Individual session reports as PDF
- **Delete Sessions**: Remove unwanted sessions
- **Clear All**: Complete data wipe

---

## Next Steps

Now that you're set up:

1. **Complete 3-5 sessions** to establish baseline performance
2. **Upload your resume** for personalized questions
3. **Add job descriptions** for roles you're targeting
4. **Review progress** weekly to track improvement
5. **Focus on weak areas** identified in reports

### Recommended Reading

- [ARCHITECTURE.md](ARCHITECTURE.md) - Understand how HotSeatAI works
- [LLM.md](LLM.md) - Deep dive into the AI interview engine
- [SECURITY.md](SECURITY.md) - Privacy and data handling details

---

## Troubleshooting

### Microphone Not Detected

1. Check system permissions (Settings → Privacy → Microphone)
2. Ensure microphone is not in use by another app
3. Try selecting a different input device in HotSeatAI settings

### Slow AI Responses

1. Close memory-intensive applications
2. Ensure at least 8 GB RAM is available
3. Check that Ollama is running (`ollama list` in terminal)

### Models Won't Download

1. Check internet connection
2. Verify firewall allows connections to huggingface.co
3. Ensure sufficient disk space (10+ GB free)

### App Won't Start (macOS)

1. Right-click the app → Open (bypasses Gatekeeper)
2. Or: System Settings → Privacy & Security → "Open Anyway"

For more help, see [INSTALL.md](INSTALL.md) or open an [issue](../../issues).
