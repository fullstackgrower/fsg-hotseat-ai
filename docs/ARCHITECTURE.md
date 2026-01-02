# Architecture

This document describes the technical architecture of HotSeat AI, covering both development and production environments.

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Development Environment](#development-environment)
- [Production Binary](#production-binary)
- [Directory Structure](#directory-structure)
- [Data Flow](#data-flow)
- [Technology Stack](#technology-stack)

---

## Overview

HotSeat AI is a desktop application that provides AI-powered interview practice. The architecture prioritizes:

- **Privacy**: All processing happens locally - no data leaves your machine
- **Performance**: Native desktop app with GPU acceleration support
- **Modularity**: Clean separation between frontend, backend, and AI services

<p align="center">
  <img src="diagrams/architecture-overview.svg" alt="Architecture Overview" width="800">
</p>

---

## System Architecture

### High-Level Components

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Frontend** | React 18 + TypeScript | User interface, state management |
| **Backend** | FastAPI (Python) | Business logic, API endpoints |
| **AI Services** | Ollama, whisper.cpp, Kokoro | LLM, speech processing |
| **Storage** | SQLite + File System | Persistent data storage |
| **Desktop Shell** | Tauri (Rust) | Native window, system integration |

### Component Responsibilities

#### Frontend (`/frontend`)

- **Pages**: Route-based views (Session, Report, Jobs, History, etc.)
- **Components**: Reusable UI elements organized by domain
- **Hooks**: Custom React hooks for session management, WebSocket, etc.
- **Services**: API client, state store (Zustand)
- **MediaPipe Integration**: Client-side body language analysis

#### Backend (`/backend`)

- **API Routes**: REST endpoints and WebSocket handlers
- **Services**: Core business logic
  - `InterviewEngine`: Orchestrates Q&A flow
  - `QuestionGenerator`: Creates tailored interview questions
  - `ReportGenerator`: Produces performance analysis
  - `ResumeOptimizer`: ATS analysis and optimization
- **Models**: SQLAlchemy ORM models with Alembic migrations
- **AI Integration**: LLM wrapper, speech services

#### AI Services

- **Ollama**: Local LLM runtime (Gemma 2, Qwen 2.5)
- **whisper.cpp**: Speech-to-text transcription
- **Kokoro TTS**: Text-to-speech synthesis
- **MediaPipe**: Body language and eye contact analysis (runs in browser)

---

## Development Environment

In development, the application runs as separate processes for rapid iteration:

```mermaid
flowchart TB
    subgraph Browser["Browser"]
        B[localhost:5173]
    end

    subgraph Vite["Vite Dev Server :5173"]
        V1[React + HMR]
        V2[TypeScript]
    end

    subgraph FastAPI["FastAPI Dev Server :8000"]
        F1[REST API]
        F2[WebSocket]
    end

    subgraph Files["File Watchers"]
        FW1["frontend/src/**/*.{ts,tsx}"]
        FW2["backend/src/**/*.py"]
    end

    subgraph AI["Ollama :11434"]
        O[LLM Runtime]
    end

    Browser --> Vite
    Vite -.->|Proxy /api| FastAPI
    Vite --> FW1
    FastAPI --> FW2
    FastAPI --> AI
```

### Running in Development

```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate
uvicorn src.api:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev

# Terminal 3: Ollama (if not running as service)
ollama serve
```

### Development Features

| Feature | Description |
|---------|-------------|
| **Hot Module Replacement** | Frontend updates without page reload |
| **Auto-reload** | Backend restarts on Python file changes |
| **API Proxy** | Vite proxies `/api` to FastAPI backend |
| **Debug Logging** | Verbose logging enabled by default |

### Development URLs

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| Ollama | http://localhost:11434 |

---

## Production Binary

In production, HotSeat AI is distributed as a single desktop application using Tauri:

<p align="center">
  <img src="diagrams/production-binary.svg" alt="Production Binary" width="800">
</p>

### Build Process

```bash
# Full production build
./scripts/package.sh --release

# Output locations by platform
# macOS:   src-tauri/target/release/bundle/dmg/
# Windows: src-tauri/target/release/bundle/msi/
# Linux:   src-tauri/target/release/bundle/deb/
```

### Bundle Contents

| Component | Format | Notes |
|-----------|--------|-------|
| Tauri Core | Native binary | Rust-compiled, ~5 MB |
| React App | Static assets | Bundled JS/CSS/HTML |
| Python Backend | PyInstaller | Self-contained Python runtime |
| Dependencies | Bundled | All Python packages included |

### Platform-Specific Notes

#### macOS
- Universal binary (Intel + Apple Silicon)
- Code signing optional (Gatekeeper bypass required without it)
- Uses WebKit for WebView

#### Windows
- 64-bit only
- Uses WebView2 (Edge Chromium)
- MSI installer with optional components

#### Linux
- AppImage for universal compatibility
- DEB package for Debian/Ubuntu
- Uses WebKitGTK

---

## Directory Structure

```
hotseat-ai/
├── frontend/                 # React frontend
│   ├── src/
│   │   ├── pages/           # Route components
│   │   ├── components/      # Reusable components
│   │   │   ├── ui/          # Base UI components
│   │   │   ├── session/     # Interview session components
│   │   │   ├── report/      # Report display components
│   │   │   ├── resume/      # Resume optimization components
│   │   │   └── history/     # Progress/history components
│   │   ├── hooks/           # Custom React hooks
│   │   ├── services/        # API client, state store
│   │   └── styles/          # Global styles
│   └── package.json
│
├── backend/                  # Python backend
│   ├── src/
│   │   ├── api/             # FastAPI routes
│   │   │   ├── routes/      # Endpoint handlers
│   │   │   └── middleware/  # Request middleware
│   │   ├── models/          # SQLAlchemy models
│   │   ├── services/        # Business logic
│   │   ├── ai/              # AI service wrappers
│   │   ├── prompts/         # LLM prompt templates
│   │   └── data/            # Static data (roles, benchmarks)
│   ├── alembic/             # Database migrations
│   └── requirements.txt
│
├── shared/                   # Shared TypeScript types
│   └── types/
│       └── api.ts           # API type definitions
│
├── src-tauri/               # Tauri desktop shell (production)
│   ├── src/                 # Rust source
│   └── tauri.conf.json      # Tauri configuration
│
├── docs/                    # Documentation
│   ├── diagrams/            # Architecture diagrams
│   └── screenshots/         # App screenshots
│
└── scripts/                 # Build scripts
```

---

## Data Flow

### Interview Session Flow

```mermaid
flowchart LR
    A[User Speaks] --> B[Microphone]
    B --> C[whisper.cpp]
    C --> D[Text]
    D --> E[InterviewEngine]
    E --> F[QuestionGenerator - LLM]
    F --> G[Response Text]
    G --> H[Kokoro TTS]
    H --> I[Audio]
    I --> J[Speakers]
```

### Real-Time Communication

```mermaid
flowchart LR
    A[Frontend] <-->|WebSocket| B[Backend]
    B -->|Events| C[question, feedback, phase_change]
    C -->|State Updates| A
```

### Data Persistence

```mermaid
flowchart TB
    A[Session Data] --> B[(SQLite Database)]
    C[Audio Files] --> D[File System - sessions/id/]
    E[AI Models] --> F[File System - models/]
```

---

## Technology Stack

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.x | UI framework |
| TypeScript | 5.x | Type safety |
| Vite | 5.x | Build tool |
| Tailwind CSS | 3.x | Styling |
| Zustand | 4.x | State management |
| React Router | 6.x | Client-side routing |
| Recharts | 2.x | Charts and graphs |
| MediaPipe | 0.10.x | Body language analysis |

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.109+ | Web framework |
| SQLAlchemy | 2.x | ORM |
| Alembic | 1.x | Migrations |
| Pydantic | 2.x | Data validation |
| aiofiles | - | Async file I/O |
| httpx | - | HTTP client |

### AI & Speech

| Technology | Purpose |
|------------|---------|
| Ollama | Local LLM runtime |
| Gemma 2 (9B) | Primary LLM for analysis |
| Qwen 2.5 (7B) | Fast LLM for conversation |
| whisper.cpp | Speech-to-text |
| Kokoro TTS | Text-to-speech |
| MediaPipe | Vision analysis |

### Desktop & Build

| Technology | Purpose |
|------------|---------|
| Tauri | Desktop framework |
| Rust | Native shell |
| PyInstaller | Python bundling |

---

## See Also

- [LLM.md](LLM.md) - Detailed AI/LLM integration and interview flow
- [QUICK-START.md](QUICK-START.md) - Getting started guide
- [INSTALL.md](INSTALL.md) - Detailed installation instructions
