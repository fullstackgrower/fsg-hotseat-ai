# External Integrations

**Analysis Date:** 2026-01-07

## APIs & External Services

**Payment Processing:**

- Not detected - No payment processing in codebase

**Email/SMS:**

- Not detected - No email/SMS services

**External APIs:**

- None - Application is fully local-first with no external API dependencies

## AI/ML Services (Local)

**LLM - Ollama:**

- Purpose: Interview question generation, response analysis, grading
- Integration: HTTP API via `ollama` Python package
- Location: `backend/src/ai/llm.py`
- Connection: `http://localhost:11434` (configurable)
- Auth: None (local service)
- Models: Qwen2.5-3B (4-bit quantized)
- Features:
  - Response caching with 1-hour TTL
  - Async generation
  - Temperature and token limit configuration

**Speech-to-Text - whisper.cpp:**

- Purpose: Real-time transcription of candidate speech
- Integration: `pywhispercpp` Python bindings
- Location: `backend/src/ai/speech_to_text.py`
- Connection: Local binary execution
- Model: whisper-small.bin (~500MB)
- Features:
  - Batch and streaming transcription
  - Language detection

**Text-to-Speech - Piper:**

- Purpose: Voice synthesis for interviewer responses
- Integration: `piper-tts` Python package
- Location: `backend/src/ai/text_to_speech.py`
- Connection: Local binary execution
- Features:
  - Text normalization
  - Multiple voice options

**Computer Vision - MediaPipe:**

- Purpose: Body language analysis (eye contact, posture, gestures)
- Integration: `mediapipe` Python package
- Location: `backend/src/ai/vision.py`
- Connection: Local processing
- Features:
  - Gaze detection
  - Head pose estimation
  - Hand visibility tracking

## Data Storage

**Databases:**

- SQLite - Primary data store (embedded)
  - Connection: File-based at `~/.hotseat-ai/hotseat.db`
  - Client: SQLAlchemy 2.0+ with async support (`backend/src/storage/database.py`)
  - Driver: aiosqlite for async operations
  - Migrations: Alembic (`backend/alembic/`)

**File Storage:**

- Local filesystem - User data, recordings, reports
  - Location: `~/.hotseat-ai/` (configurable via `HOTSEAT_DATA_DIR`)
  - Structure:
    - `sessions/` - Session recordings and transcripts
    - `models/` - AI model files
    - `reports/` - Generated PDF reports
  - Manager: `backend/src/storage/filesystem.py`

**Caching:**

- In-memory LLM response cache
  - Location: `backend/src/ai/llm.py` (lines 42-43)
  - TTL: 1 hour
  - Issue: Not persisted, session-specific

## Authentication & Identity

**Auth Provider:**

- None - No authentication (single-user desktop app)

**OAuth Integrations:**

- Not detected

## Monitoring & Observability

**Error Tracking:**

- None - No external error tracking (Sentry, etc.)

**Analytics:**

- None - No analytics or telemetry ("Complete Privacy" design)

**Logs:**

- Local logging only (stdout/file)
- Configured via `HOTSEAT_LOG_LEVEL`

## CI/CD & Deployment

**Hosting:**

- Desktop: Tauri bundles for macOS, Windows, Linux
- Container: Docker with `docker/docker-compose.yml`

**CI Pipeline:**

- GitHub Actions
  - Workflows: `.github/workflows/`
  - Tests: Python and TypeScript linting/testing
  - Build: Tauri cross-platform builds

**Container Configuration:**

```yaml
# docker/docker-compose.yml
services:
  hotseat-ai:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/data
      - ./data/models:/data/models
    deploy:
      resources:
        reservations:
          memory: 4G
        limits:
          memory: 8G
```

## Environment Configuration

**Development:**

- Required env vars:
  - `HOTSEAT_DATA_DIR` - Data storage path (optional, default: `~/.hotseat-ai`)
  - `HOTSEAT_MODEL_DIR` - Model storage path
  - `HOTSEAT_HOST` / `HOTSEAT_PORT` - Server binding
- Frontend: `VITE_BACKEND_HOST` for API URL

**Staging:**

- Not applicable (desktop app)

**Production:**

- Environment-based configuration
- No secrets required (no external services)

## Webhooks & Callbacks

**Incoming:**

- Not detected - No webhook endpoints

**Outgoing:**

- Not detected - No outgoing webhooks

## Design Philosophy

**"Complete Privacy" - All Processing Local:**

- Zero cloud API dependencies
- No telemetry or analytics
- All AI inference runs locally
- Data never leaves user's machine
- No authentication required (single-user)

**Not Detected (Intentionally):**

- No OpenAI/Anthropic API
- No cloud database (PostgreSQL, MongoDB)
- No authentication services (Auth0, Supabase)
- No payment processing (Stripe)
- No email services (SendGrid)
- No CDN services
- No monitoring services

---

*Integration audit: 2026-01-07*
*Update when adding/removing external services*
