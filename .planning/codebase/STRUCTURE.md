# Codebase Structure

**Analysis Date:** 2026-01-07

## Directory Layout

```text
hotseat-ai/
├── frontend/              # React + TypeScript frontend
│   ├── src/
│   │   ├── components/   # Reusable UI components
│   │   ├── pages/        # Route pages
│   │   ├── hooks/        # Custom React hooks
│   │   ├── services/     # API, state management
│   │   ├── styles/       # CSS and theme
│   │   └── utils/        # Utility functions
│   ├── package.json      # npm dependencies
│   ├── vite.config.ts    # Build configuration
│   └── tsconfig.json     # TypeScript config
├── backend/               # FastAPI Python backend
│   ├── src/
│   │   ├── api/          # REST and WebSocket endpoints
│   │   ├── ai/           # AI/ML integrations
│   │   ├── models/       # SQLAlchemy ORM models
│   │   ├── services/     # Business logic
│   │   ├── storage/      # Database and file storage
│   │   └── prompts/      # AI prompt templates
│   ├── tests/            # Test files (empty)
│   ├── pyproject.toml    # Python dependencies
│   └── requirements.txt  # Pinned dependencies
├── src-tauri/             # Tauri desktop shell (Rust)
│   └── src/main.rs       # Desktop app entry
├── shared/                # Shared type definitions
│   └── types/api.ts      # API contracts
├── docker/                # Docker configuration
│   └── docker-compose.yml
├── scripts/               # Build and packaging scripts
└── .planning/             # Project planning docs
```

## Directory Purposes

### frontend/src/components/

- Purpose: Reusable UI components organized by feature
- Contains: React component files (.tsx)
- Key subdirs:
  - `ui/` - Primitives: Button, Card, Modal, Input, Select, Tabs, Spinner
  - `layout/` - Page structure: Header, Sidebar, PageContainer
  - `session/` - Interview UI: VideoFeed, SessionTimer, TranscriptPanel
  - `report/` - Report visualization: ScoreCard, RadarChart, STARAnalysis
  - `history/` - Session history: SessionCard, ProgressChart
  - `setup/` - Onboarding: JobDescriptionInput, ResumeUpload
  - `profile/` - Profile management: ProfileCard, DeleteProfileDialog
  - `resume/` - Resume tools: ResumeCritiqueModal, ATSOptimizationModal
  - `testing/` - Device testing: MicrophoneTestCard, SpeakerTestCard

### frontend/src/pages/

- Purpose: Full-page components for routes
- Contains: Page components (.tsx)
- Key files: SetupWizardPage, ProfileSelectionPage, SessionConfigPage, InterviewSessionPage, ReportPage, HistoryPage, SettingsPage

### frontend/src/hooks/

- Purpose: Custom React hooks for complex logic
- Contains: Hook files (.ts)
- Key files: useSession, useWebSocket, useVideoCapture, useAudioRecording, useMediaDevices, usePCMAudioCapture

### frontend/src/services/

- Purpose: API clients and state management
- Contains: Service files (.ts)
- Key files:
  - `api.ts` - FastAPI REST client
  - `store.ts` - Zustand state stores
  - `websocket.ts` - WebSocket client
  - `logger.ts` - Logging service

### backend/src/api/

- Purpose: HTTP and WebSocket endpoints
- Contains: Route handlers and middleware
- Key subdirs:
  - `routes/` - REST endpoints: profiles, sessions, reports, jobs, media
  - `middleware/` - Error handling, validation
- Key files: `__init__.py` (router aggregation), `websocket.py` (WS manager)

### backend/src/services/

- Purpose: Core business logic
- Contains: Service modules (.py)
- Key files:
  - `interview_engine.py` - Interview flow orchestration
  - `question_generator.py` - AI question generation
  - `report_generator.py` - Performance analysis
  - `resume_parser.py` - Resume text parsing
  - `body_language_analyzer.py` - Posture/gesture analysis
  - `session_service.py` - Session CRUD

### backend/src/ai/

- Purpose: AI/ML model integration
- Contains: AI wrapper modules (.py)
- Key files:
  - `model_manager.py` - Model download and lifecycle
  - `llm.py` - Ollama LLM wrapper with caching
  - `speech_to_text.py` - whisper.cpp STT
  - `text_to_speech.py` - Piper TTS
  - `vision.py` - MediaPipe vision analysis

### backend/src/models/

- Purpose: SQLAlchemy ORM models
- Contains: Model definitions (.py)
- Key files: session.py, user_profile.py, persona.py, report.py, transcript.py, job_description.py

### backend/src/storage/

- Purpose: Data persistence
- Contains: Database and file storage (.py)
- Key files: `database.py` (SQLite + SQLAlchemy), `filesystem.py` (file storage)

### backend/src/prompts/

- Purpose: AI prompt templates
- Contains: Prompt modules (.py)
- Key files: conversation.py, question_generation.py, response_analysis.py, grading.py

## Key File Locations

**Entry Points:**

- `src-tauri/src/main.rs` - Desktop app entry (Tauri)
- `frontend/src/main.tsx` - React entry point
- `frontend/src/App.tsx` - React router and app shell
- `backend/src/main.py` - FastAPI app entry

**Configuration:**

- `frontend/vite.config.ts` - Vite build config with API proxy
- `frontend/tsconfig.json` - TypeScript compiler options
- `backend/pyproject.toml` - Python project config
- `docker/docker-compose.yml` - Container orchestration

**Core Logic:**

- `backend/src/services/interview_engine.py` - Interview orchestration
- `backend/src/services/report_generator.py` - Performance scoring
- `backend/src/ai/llm.py` - LLM integration
- `backend/src/api/routes/ws_session.py` - WebSocket handler

**Testing:**

- `backend/tests/unit/` - Unit tests (empty)
- `backend/tests/integration/` - Integration tests (empty)
- Frontend: No test directory (Vitest configured but no tests)

**Documentation:**

- `README.md` - User-facing installation guide
- `CLAUDE.md` - AI assistant instructions

## Naming Conventions

**Files:**

- PascalCase.tsx: React components (`Button.tsx`, `ReportPage.tsx`)
- camelCase.ts: TypeScript utilities/services (`store.ts`, `api.ts`)
- snake_case.py: Python modules (`interview_engine.py`, `llm.py`)
- UPPERCASE.md: Important docs (`README.md`, `CLAUDE.md`)

**Directories:**

- kebab-case: All directories
- Plural for collections: `components/`, `pages/`, `hooks/`, `services/`

**Special Patterns:**

- `index.ts` / `__init__.py`: Barrel exports
- `*.test.ts` / `*_test.py`: Test files (co-located)
- `use*.ts`: Custom React hooks

## Where to Add New Code

**New Feature:**

- Frontend components: `frontend/src/components/{feature}/`
- Frontend pages: `frontend/src/pages/{FeatureName}Page.tsx`
- Backend service: `backend/src/services/{feature_name}.py`
- Backend route: `backend/src/api/routes/{feature}.py`
- Tests: `backend/tests/unit/test_{feature}.py`

**New Component/Module:**

- React component: `frontend/src/components/{category}/{ComponentName}.tsx`
- React hook: `frontend/src/hooks/use{HookName}.ts`
- Python service: `backend/src/services/{service_name}.py`
- Python model: `backend/src/models/{model_name}.py`

**New Route/Endpoint:**

- REST route: `backend/src/api/routes/{resource}.py`
- Register in: `backend/src/api/__init__.py`
- WebSocket: Extend `backend/src/api/routes/ws_session.py`

**Utilities:**

- Frontend: `frontend/src/utils/{utility}.ts`
- Backend: `backend/src/utils/{utility}.py` (create if needed)

## Special Directories

### shared/types/

- Purpose: TypeScript type definitions shared between frontend/backend
- Contains: `api.ts` with API contracts (enums, interfaces)
- Committed: Yes

### docker/

- Purpose: Container configuration
- Contains: `docker-compose.yml`
- Committed: Yes

### scripts/

- Purpose: Build and packaging scripts
- Contains: Shell scripts for packaging, icon generation
- Committed: Yes

### .planning/

- Purpose: Project planning and codebase documentation
- Contains: Roadmap, plans, codebase analysis
- Committed: Yes

---

*Structure analysis: 2026-01-07*
*Update when directory structure changes*
