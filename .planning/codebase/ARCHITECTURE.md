# Architecture

**Analysis Date:** 2026-01-07

## Pattern Overview

**Overall:** Hybrid Desktop + Backend Application with Microservices-Inspired Modular Architecture

**Key Characteristics:**

- Desktop application (Tauri) orchestrating backend services
- Client-server separation with real-time WebSocket communication
- Local-first AI processing (no cloud dependencies)
- SQLite for persistence with async access

## Layers

**Presentation Layer (Frontend):**

- Purpose: User interface for interview practice
- Contains: React components, pages, hooks, state stores
- Location: `frontend/src/`
- Depends on: Backend API via REST and WebSocket
- Used by: End users via Tauri desktop app

**API Layer (Backend):**

- Purpose: REST and WebSocket endpoints for frontend communication
- Contains: Route handlers, request/response validation, middleware
- Location: `backend/src/api/`
- Depends on: Service layer for business logic
- Used by: Frontend via HTTP/WebSocket

**Service Layer (Backend):**

- Purpose: Core business logic and orchestration
- Contains: Interview engine, report generator, parsers, analyzers
- Location: `backend/src/services/`
- Depends on: AI layer, storage layer
- Used by: API routes

**AI Layer (Backend):**

- Purpose: AI/ML model integration (LLM, STT, TTS, Vision)
- Contains: Model manager, LLM wrapper, speech processors, vision analyzer
- Location: `backend/src/ai/`
- Depends on: Ollama, whisper.cpp, Piper, MediaPipe
- Used by: Service layer

**Data Layer (Backend):**

- Purpose: Data persistence and storage
- Contains: SQLAlchemy models, database connection, file storage
- Location: `backend/src/models/`, `backend/src/storage/`
- Depends on: SQLite, filesystem
- Used by: Service layer

**Desktop Shell (Tauri):**

- Purpose: Desktop app lifecycle, subprocess management
- Contains: Rust commands for service orchestration
- Location: `src-tauri/src/`
- Depends on: Ollama binary, Python backend
- Used by: Frontend via Tauri commands

## Data Flow

**Interview Session Flow:**

1. User starts app (Tauri checks `is_setup_required()`)
2. Tauri spawns Ollama + Backend services
3. User configures session (profile, persona, duration, JD)
4. Frontend: `POST /api/v1/sessions` → creates InterviewSession
5. Frontend: `GET /api/v1/sessions/{id}/prepare` → triggers preparation
6. Backend: Analyzes JD, generates questions, prepares data
7. Frontend connects WebSocket: `/ws/session/{sessionId}`
8. Real-time flow:
   - Audio → `AUDIO_CHUNK` → Backend (STT)
   - Video → `VIDEO_FRAME` → Backend (vision analysis)
   - Interviewer response ← Backend (LLM + TTS) → Frontend
   - Transcript updates ← Backend → Frontend
9. Session finishes: `POST /api/v1/sessions/{id}/finalize`
10. Report generated via `GET /api/v1/reports/{id}`

**State Management:**

- Frontend: Zustand stores with localStorage persistence
- Backend: SQLite database at `~/.hotseat-ai/hotseat.db`
- Session: In-memory cache for prepared content (should be moved to DB)

## Key Abstractions

**Service:**

- Purpose: Encapsulate business logic for a domain
- Examples: `InterviewEngine`, `ReportGenerator`, `QuestionGenerator`, `ResumeParser`
- Location: `backend/src/services/*.py`
- Pattern: Singleton-like (imported as modules)

**API Router:**

- Purpose: REST endpoint definition
- Examples: `sessions.router`, `profiles.router`, `reports.router`
- Location: `backend/src/api/routes/*.py`
- Pattern: FastAPI APIRouter with Pydantic validation

**WebSocket Handler:**

- Purpose: Real-time interview session management
- Examples: `SessionWebSocketHandler`
- Location: `backend/src/api/routes/ws_session.py`
- Pattern: Async message processing with typed messages

**Zustand Store:**

- Purpose: Frontend state management
- Examples: `useProfileStore`, `useSessionStore`, `useTranscriptStore`
- Location: `frontend/src/services/store.ts`
- Pattern: Zustand with persist middleware

**React Hook:**

- Purpose: Encapsulate complex frontend logic
- Examples: `useSession`, `useWebSocket`, `useVideoCapture`, `useAudioRecording`
- Location: `frontend/src/hooks/*.ts`
- Pattern: Custom hooks with state and effects

## Entry Points

**Desktop App Entry:**

- Location: `src-tauri/src/main.rs`
- Triggers: User launches app
- Responsibilities: Manage Tauri app lifecycle, spawn sidecars (Ollama, Backend)

**Frontend Entry:**

- Location: `frontend/src/main.tsx` → `frontend/src/App.tsx`
- Triggers: App load, route navigation
- Responsibilities: React DOM render, router setup, service initialization

**Backend Entry:**

- Location: `backend/src/main.py`
- Triggers: Tauri spawns backend process
- Responsibilities: FastAPI app setup, database connection, route registration

**WebSocket Entry:**

- Location: `backend/src/api/routes/ws_session.py`
- Triggers: Frontend connects to `/ws/session/{session_id}`
- Responsibilities: Real-time interview flow orchestration

## Error Handling

**Strategy:** Global middleware catches exceptions, services throw domain errors

**Patterns:**

- Backend: Global error handler at `backend/src/api/middleware/error_handler.py`
- Frontend: React error boundaries (need implementation)
- WebSocket: Try/catch in message handlers with graceful disconnection
- AI layer: Fallback responses when models fail

**Error Response Format:**

```json
{
  "error": true,
  "message": "Human-readable error message",
  "detail": "Technical details (debug mode only)"
}
```

## Cross-Cutting Concerns

**Logging:**

- Backend: Python `logging` module, configured via `HOTSEAT_LOG_LEVEL`
- Frontend: `frontend/src/services/logger.ts`
- Issue: Many `print()` statements should be converted to logger

**Validation:**

- API boundary: Pydantic models for request/response validation
- Frontend: Form validation in components
- Database: SQLAlchemy model constraints

**State Persistence:**

- Backend: SQLAlchemy with SQLite
- Frontend: Zustand with localStorage persistence
- Files: `~/.hotseat-ai/` directory for data, models, recordings

---

*Architecture analysis: 2026-01-07*
*Update when major patterns change*
