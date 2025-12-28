# Implementation Plan: AI Interview Practice Simulator

**Branch**: `001-interview-simulator` | **Date**: 2025-12-26 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-interview-simulator/spec.md`

## Summary

Build a self-contained AI interview practice web application that enables candidates to simulate real-time Q&A sessions, receive multimodal feedback (voice, text, video), and track progress over time. The application runs entirely offline after initial setup, with all data stored locally. Distribution via self-contained binary (preferred) and Docker container.

## Technical Context

**Language/Version**: TypeScript 5.x (frontend), Python 3.11+ (backend/AI services)
**Primary Dependencies**: Vite + React 18 (frontend), FastAPI (backend), whisper.cpp (STT), Ollama (LLM), MediaPipe (vision)
**Storage**: SQLite (structured data), filesystem (recordings, snapshots)
**Testing**: Vitest (frontend), pytest (backend), Playwright (E2E)
**Target Platform**: macOS 12+, Windows 10+, Linux (Ubuntu 22.04+)
**Project Type**: Web application (frontend + backend in single deployable unit)
**Performance Goals**: <2s speech transcription, <500ms text analysis, <1s visual analysis per batch
**Constraints**: 8GB RAM minimum, CPU-only inference supported, fully offline after setup, <8GB total model footprint
**Scale/Scope**: Single-user local deployment, multiple profiles per installation

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Requirement | Status | Implementation Notes |
|-----------|-------------|--------|---------------------|
| I. Offline-First | No network after initial setup | ✅ PASS | All models embedded/downloaded at install; no runtime network calls |
| II. Local Data Sovereignty | All data on user device | ✅ PASS | SQLite + filesystem in user-configurable directory |
| III. Multimodal Processing | Voice/Text/Visual independent | ✅ PASS | Separate processing pipelines; video optional |
| IV. Real-Time Feedback | Latency budgets met | ✅ PASS | whisper.cpp <2s, Ollama <500ms, MediaPipe <1s |
| V. Privacy by Design | On-device processing only | ✅ PASS | All SLMs run locally via Ollama/whisper.cpp |
| VI. Graceful Degradation | Works on 8GB RAM, no GPU | ✅ PASS | Quantized models, video analysis optional |

**Gate Status**: PASS - All constitution principles satisfied.

## Project Structure

### Documentation (this feature)

```text
specs/001-interview-simulator/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (OpenAPI specs)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── models/          # Pydantic models, database schemas
│   ├── services/        # Business logic (interview, analysis, reports)
│   ├── api/             # FastAPI routes
│   ├── ai/              # SLM integration (whisper, ollama, mediapipe)
│   └── storage/         # SQLite + filesystem operations
├── tests/
│   ├── unit/
│   ├── integration/
│   └── performance/
└── requirements.txt

frontend/
├── src/
│   ├── components/      # React components
│   ├── pages/           # Route-based pages
│   ├── hooks/           # Custom React hooks (media, session)
│   ├── services/        # API client, state management
│   └── utils/           # Helpers, formatters
├── tests/
└── package.json

shared/
├── types/               # Shared TypeScript/Python type definitions
└── contracts/           # OpenAPI generated types

scripts/
├── build.sh             # Production build script
├── package.sh           # Create distributable binary/Docker
├── download-models.sh   # Model download automation
└── install-deps.sh      # Prerequisites installer

docker/
├── Dockerfile           # Multi-stage build
└── docker-compose.yml   # Local development/deployment

docs/
├── README.md            # Main documentation
├── INSTALL.pdf          # Non-technical setup guide
├── SECURITY.md          # macOS/Windows security notes
└── screenshots/         # PDF guide assets
```

**Structure Decision**: Web application architecture with Python backend (for AI/ML ecosystem compatibility) and React frontend (per user requirement for Vite/React). Single deployable unit via Tauri (binary) or Docker container.

## Complexity Tracking

No constitution violations requiring justification. Architecture is minimal and aligned with principles.
