# Technology Stack

**Analysis Date:** 2026-01-07

## Languages

**Primary:**

- TypeScript 5.2.2 - All frontend application code (`frontend/package.json`)
- Python 3.11+ - All backend application code (`backend/pyproject.toml`)

**Secondary:**

- Rust - Desktop shell (Tauri) (`src-tauri/src/main.rs`)
- JavaScript - Build scripts, config files

## Runtime

**Environment:**

- Node.js - Frontend build tooling (`frontend/package.json`)
- Python 3.11+ - Backend runtime (`backend/pyproject.toml`)
- Tauri 1.6.x - Desktop app runtime (`frontend/package.json`)

**Package Manager:**

- npm - Frontend dependencies
- pip/uv - Python dependencies
- Lockfile: `package-lock.json` present, `requirements.txt` pinned versions

## Frameworks

**Core:**

- React 18.2.0 - UI framework (`frontend/package.json`)
- FastAPI 0.109.0+ - Async web framework (`backend/pyproject.toml`)
- Tauri 1.6.x - Desktop app framework for cross-platform packaging

**Testing:**

- Vitest 1.1.0 - Frontend unit tests (`frontend/package.json`)
- @testing-library/react 14.1.0 - React testing utilities
- pytest 7.4.0+ - Backend unit tests (`backend/pyproject.toml`)
- pytest-asyncio 0.23.0+ - Async test support

**Build/Dev:**

- Vite 5.0.8 - Frontend bundling and dev server (`frontend/vite.config.ts`)
- TypeScript 5.2.2 - Type checking and compilation
- Uvicorn 0.27.0+ - ASGI server for FastAPI

## Key Dependencies

**Critical (Frontend):**

- Zustand 4.4.0 - State management (`frontend/src/services/store.ts`)
- React Router DOM 6.21.0 - Client-side routing
- TailwindCSS 3.4.0 - Utility-first CSS framework
- Lucide React 0.562.0 - Icon library

**Critical (Backend):**

- SQLAlchemy 2.0.0+ - ORM (`backend/src/storage/database.py`)
- Pydantic 2.5.0+ - Data validation
- WebSockets 12.0+ - Real-time communication for interview sessions
- Alembic 1.13.0+ - Database migrations

**AI/ML Stack:**

- Ollama 0.1.0+ - Local LLM inference engine (`backend/src/ai/llm.py`)
- pywhispercpp 1.2.0+ - Local STT via whisper.cpp (`backend/src/ai/speech_to_text.py`)
- Piper TTS 1.2.0+ - Local speech synthesis (`backend/src/ai/text_to_speech.py`)
- MediaPipe 0.10.0+ - Vision analysis (`backend/src/ai/vision.py`)
- OpenCV 4.9.0+ - Computer vision library
- NumPy 1.26.0+ - Numerical computing

**Infrastructure:**

- aiosqlite 0.19.0+ - Async SQLite driver
- httpx 0.26.0+ - Async HTTP client
- aiofiles 23.2.0+ - Async file operations

## Configuration

**Environment:**

- Environment variables for runtime configuration:
  - `HOTSEAT_DATA_DIR` - Data storage directory (default: `~/.hotseat-ai`)
  - `HOTSEAT_MODEL_DIR` - AI models directory
  - `HOTSEAT_HOST` / `HOTSEAT_PORT` - Server binding
  - `HOTSEAT_LOG_LEVEL` - Logging level
  - `HOTSEAT_DEV_MODE` - Development mode flag
- Frontend: `VITE_BACKEND_HOST` for backend URL

**Build:**

- `frontend/vite.config.ts` - Vite build configuration with API proxy
- `frontend/tsconfig.json` - TypeScript compiler options with path aliases
- `backend/pyproject.toml` - Python project configuration

## Platform Requirements

**Development:**

- macOS/Linux/Windows (any platform with Node.js + Python)
- Docker optional for containerized development

**Production:**

- Desktop: Tauri bundles for macOS, Windows, Linux
- Container: Docker with `docker/docker-compose.yml`
  - Memory: 4GB reserved, 8GB limit
  - Data persistence via volumes

**AI Model Requirements:**

- Ollama running on localhost:11434
- Whisper small model (~500MB)
- Piper TTS model

---

*Stack analysis: 2026-01-07*
*Update after major dependency changes*
