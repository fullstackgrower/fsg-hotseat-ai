# Hotseat AI - Interview Practice Simulator

A desktop application for practicing job interviews with AI-powered feedback. Practice answering questions, receive real-time analysis, and improve your interview skills - all running locally on your machine for complete privacy.

## Features

- **AI-Powered Interview Practice**: Get realistic interview questions tailored to your target role
- **Job Description Analysis**: Paste a job posting and get targeted practice questions
- **Voice Input**: Natural voice-based responses with speech-to-text
- **Real-Time Feedback**: Get instant feedback on your answers
- **Body Language Analysis**: Optional video analysis for posture and eye contact (requires camera)
- **Session History**: Track your progress over time with detailed analytics
- **Complete Privacy**: All processing happens locally - your data never leaves your computer

## System Requirements

### Minimum Requirements

- **Operating System**: macOS 11+, Windows 10+, or Ubuntu 20.04+
- **Memory**: 8 GB RAM (16 GB recommended for larger AI models)
- **Storage**: 10 GB free space (for AI models and session data)
- **Processor**: 64-bit processor with AVX support

### Recommended Hardware

- **Memory**: 16+ GB RAM for faster AI responses
- **GPU**: Apple Silicon (M1/M2/M3) or NVIDIA GPU for accelerated inference
- **Microphone**: Built-in or external microphone for voice input
- **Camera**: Optional, for body language analysis

## Quick Start

### Download and Install

1. Download the latest release for your platform from the [Releases page](../../releases)
2. Install the application:
   - **macOS**: Open the `.dmg` file and drag to Applications
   - **Windows**: Run the `.msi` installer
   - **Linux**: Install the `.deb` package or run the `.AppImage`

3. Launch Hotseat AI

### First Run Setup

1. **System Check**: The app will verify your system meets requirements
2. **Download AI Models**: Required models will be downloaded (~3-5 GB)
3. **Create Profile**: Enter your name and target role
4. **Start Practicing**: Begin your first interview session

## Usage Guide

### Starting a Practice Session

1. Select or create a profile
2. Choose session type:
   - **General Practice**: Common interview questions for your role
   - **Job-Specific**: Paste a job description for targeted questions
3. Configure options (duration, difficulty, video analysis)
4. Click "Start Session"

### During the Session

- Listen to each question (or read it on screen)
- Click the microphone button or press Space to respond
- Speak your answer naturally
- Release to submit and receive feedback

### After the Session

- Review your overall performance score
- Read detailed feedback on each answer
- Check body language analysis (if video was enabled)
- View suggestions for improvement

### Reviewing Progress

- Access "History" from the main menu
- View performance trends over time
- Export session reports as PDF
- Delete old sessions as needed

## Configuration

### Storage Location

By default, data is stored in:
- **macOS**: `~/Library/Application Support/hotseat-ai/`
- **Windows**: `%APPDATA%\hotseat-ai\`
- **Linux**: `~/.config/hotseat-ai/`

You can change this in Settings > Storage.

### AI Models

Available models:
- **Whisper (Required)**: Speech-to-text transcription
- **Llama/Mistral (Required)**: Interview question generation and evaluation
- **MediaPipe (Optional)**: Body language and eye contact analysis

Manage models in Settings > AI Models.

## Troubleshooting

### App Won't Start

1. Check that your system meets minimum requirements
2. Verify you have enough disk space
3. See [SECURITY.md](./SECURITY.md) for platform-specific security settings

### Microphone Not Working

1. Ensure microphone permissions are granted
2. Check your system's privacy settings
3. Try selecting a different input device in Settings

### Slow AI Responses

1. Close other memory-intensive applications
2. Consider using a smaller AI model
3. Ensure you have at least 8 GB RAM available

### Models Failed to Download

1. Check your internet connection
2. Verify sufficient disk space
3. Try downloading one model at a time
4. Check firewall settings

## Building from Source

See [INSTALL.md](./INSTALL.md) for detailed build instructions.

### Quick Build

```bash
# Clone the repository
git clone https://github.com/your-org/hotseat-ai.git
cd hotseat-ai

# Install dependencies
cd backend && pip install -r requirements.txt && cd ..
cd frontend && npm install && cd ..

# Development mode
cd frontend && npm run tauri dev

# Production build
./scripts/package.sh --release
```

## Privacy & Security

Hotseat AI is designed with privacy as a core principle:

- **100% Local Processing**: All AI inference runs on your machine
- **No Cloud Dependencies**: Works completely offline after initial setup
- **No Telemetry**: We don't collect any usage data
- **Your Data, Your Control**: All recordings and analysis stay on your computer

See [SECURITY.md](./SECURITY.md) for security-related information.

## License

MIT License - See [LICENSE](../LICENSE) for details.

## Support

- [Issue Tracker](../../issues)
- [Discussions](../../discussions)
- [Documentation](./docs/)
