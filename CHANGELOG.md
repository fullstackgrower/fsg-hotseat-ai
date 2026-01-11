# Changelog

All notable changes to HotSeatAI will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.9.0] - 2025-01-10

### Added

- **Interview Practice**: Voice-based conversations with 20+ AI interviewer personas
- **Speech Recognition**: Real-time transcription using whisper.cpp
- **Text-to-Speech**: Natural voice responses with Kokoro TTS
- **Body Language Analysis**: Webcam-based posture and eye contact feedback via MediaPipe
- **Performance Reports**: Detailed scoring on clarity, confidence, technical accuracy, and STAR method
- **Resume Optimization**: ATS compatibility scoring, job-specific tailoring, and keyword analysis
- **Progress Analytics**: Track improvement over time with trend charts and behavioral insights
- **Job Search Tools**: Paste job descriptions for targeted practice and skill gap analysis
- **Multi-Platform Support**: Native apps for macOS (Apple Silicon & Intel), Windows, and Linux
- **100% Local Processing**: All AI inference runs on-device via Ollama
- **Privacy First**: No telemetry, no cloud dependencies, complete data ownership

### Technical

- React 18 + TypeScript frontend with Vite and Tailwind CSS
- FastAPI backend with SQLite database and WebSocket support
- Tauri (Rust) desktop wrapper with sidecar process management
- Hybrid CI/CD with self-hosted macOS runners and GitHub-hosted Linux/Windows runners

---

*This is the first official release of HotSeatAI.*
