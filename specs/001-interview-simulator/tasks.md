# Tasks: AI Interview Practice Simulator

**Input**: Design documents from `/specs/001-interview-simulator/`
**Prerequisites**: plan.md (required), spec.md (required), data-model.md, contracts/openapi.yaml, research.md, quickstart.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/` for Python code, `backend/tests/` for tests
- **Frontend**: `frontend/src/` for React code, `frontend/tests/` for tests
- **Shared**: `shared/types/` for shared type definitions
- **Scripts**: `scripts/` for build and setup scripts
- **Docker**: `docker/` for container configuration

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create monorepo structure with backend/, frontend/, shared/, scripts/, docker/, docs/ directories
- [X] T002 [P] Initialize Python 3.11+ project with FastAPI in backend/pyproject.toml
- [X] T003 [P] Initialize Vite + React 18 + TypeScript project in frontend/package.json
- [X] T004 [P] Create docker/Dockerfile with multi-stage build for Python backend
- [X] T005 [P] Create docker/docker-compose.yml for local development
- [X] T006 [P] Create docker/docker-compose.dev.yml with hot reload for development
- [X] T007 Configure backend/src/__init__.py and package structure
- [X] T008 [P] Configure frontend ESLint, Prettier, and TypeScript in frontend/tsconfig.json
- [X] T009 [P] Create scripts/download-models.sh for AI model download automation
- [X] T010 [P] Create scripts/build.sh for production build
- [X] T011 Create shared/types/ directory structure for OpenAPI-generated types
- [X] T012 Generate TypeScript types from contracts/openapi.yaml to shared/types/api.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

### Database & Storage

- [X] T013 Create SQLAlchemy models base class in backend/src/models/base.py
- [X] T014 [P] Create UserProfile model in backend/src/models/user_profile.py
- [X] T015 [P] Create InterviewerPersona model in backend/src/models/persona.py
- [X] T016 [P] Create InterviewSession model in backend/src/models/session.py
- [X] T017 [P] Create PerformanceReport model in backend/src/models/report.py
- [X] T018 [P] Create JobDescription model in backend/src/models/job_description.py
- [X] T019 [P] Create SessionTranscript model in backend/src/models/transcript.py
- [X] T020 [P] Create VideoSnapshot model in backend/src/models/snapshot.py
- [X] T021 Create database initialization and migrations in backend/src/storage/database.py
- [X] T022 Create Alembic migration 001_initial_schema in backend/alembic/versions/
- [X] T023 Create storage service for filesystem operations in backend/src/storage/filesystem.py
- [X] T024 Seed default interviewer personas in backend/alembic/versions/002_seed_personas.py

### AI Integration Layer

- [X] T025 Create whisper.cpp wrapper for STT in backend/src/ai/speech_to_text.py
- [X] T026 [P] Create Ollama/llama.cpp wrapper for LLM in backend/src/ai/llm.py
- [X] T027 [P] Create Piper TTS wrapper in backend/src/ai/text_to_speech.py
- [X] T028 [P] Create MediaPipe wrapper for vision in backend/src/ai/vision.py
- [X] T029 Create AI model manager for download/status in backend/src/ai/model_manager.py
- [X] T030 Create AI service facade in backend/src/ai/__init__.py

### API Foundation

- [X] T031 Create FastAPI app with CORS and middleware in backend/src/main.py
- [X] T032 [P] Create error handling middleware in backend/src/api/middleware/error_handler.py
- [X] T033 [P] Create request validation middleware in backend/src/api/middleware/validation.py
- [X] T034 Create API router structure in backend/src/api/__init__.py
- [X] T035 Create WebSocket manager for real-time sessions in backend/src/api/websocket.py

### Frontend Foundation

- [X] T036 Create React Router setup with page routes in frontend/src/App.tsx
- [X] T037 [P] Create API client service in frontend/src/services/api.ts
- [X] T038 [P] Create WebSocket client service in frontend/src/services/websocket.ts
- [X] T039 [P] Create global state management with Zustand in frontend/src/services/store.ts
- [X] T040 [P] Create base UI components (Button, Card, Modal) in frontend/src/components/ui/
- [X] T041 [P] Create layout components (Header, Sidebar) in frontend/src/components/layout/

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Complete Interview Practice Session (Priority: P1)

**Goal**: Enable candidates to complete a full mock interview session and receive feedback

**Independent Test**: Run a complete interview session from profile creation to report generation

### Backend Services for US1

- [X] T042 [US1] Create ProfileService for profile CRUD in backend/src/services/profile_service.py
- [X] T043 [US1] Create PersonaService for persona management in backend/src/services/persona_service.py
- [X] T044 [US1] Create SessionService for session lifecycle in backend/src/services/session_service.py
- [X] T045 [US1] Create InterviewEngine for Q&A orchestration in backend/src/services/interview_engine.py
- [X] T046 [US1] Create TranscriptService for real-time transcription in backend/src/services/transcript_service.py
- [X] T047 [US1] Create ReportGenerator for performance analysis in backend/src/services/report_generator.py
- [X] T048 [US1] Create AudioRecorder service in backend/src/services/audio_recorder.py

### Backend API Endpoints for US1

- [X] T049 [US1] Implement POST /profiles endpoint in backend/src/api/routes/profiles.py
- [X] T050 [US1] Implement GET /profiles endpoint in backend/src/api/routes/profiles.py
- [X] T051 [US1] Implement GET /profiles/{id}/personas endpoint in backend/src/api/routes/personas.py
- [X] T052 [US1] Implement POST /profiles/{id}/sessions endpoint in backend/src/api/routes/sessions.py
- [X] T053 [US1] Implement POST /profiles/{id}/sessions/{id}/control endpoint in backend/src/api/routes/sessions.py
- [X] T054 [US1] Implement GET /profiles/{id}/sessions/{id}/report endpoint in backend/src/api/routes/reports.py
- [X] T055 [US1] Implement POST /profiles/{id}/sessions/{id}/report endpoint in backend/src/api/routes/reports.py
- [X] T056 [US1] Implement WebSocket handler for session in backend/src/api/routes/ws_session.py
- [X] T057 [US1] Implement GET /media/devices endpoint in backend/src/api/routes/media.py
- [X] T058 [US1] Implement POST /media/test endpoint in backend/src/api/routes/media.py

### Frontend Pages for US1

- [X] T059 [US1] Create ProfileSelectionPage in frontend/src/pages/ProfileSelectionPage.tsx
- [X] T060 [US1] Create ProfileCreationPage in frontend/src/pages/ProfileCreationPage.tsx
- [X] T061 [US1] Create SessionConfigPage in frontend/src/pages/SessionConfigPage.tsx
- [X] T062 [US1] Create InterviewSessionPage in frontend/src/pages/InterviewSessionPage.tsx
- [X] T063 [US1] Create ReportPage in frontend/src/pages/ReportPage.tsx

### Frontend Components for US1

- [X] T064 [P] [US1] Create ProfileCard component in frontend/src/components/profile/ProfileCard.tsx
- [X] T065 [P] [US1] Create PersonaSelector component in frontend/src/components/session/PersonaSelector.tsx
- [X] T066 [P] [US1] Create DurationSelector component in frontend/src/components/session/DurationSelector.tsx
- [X] T067 [P] [US1] Create DeviceSelector component in frontend/src/components/session/DeviceSelector.tsx
- [X] T068 [US1] Create VideoFeed component in frontend/src/components/session/VideoFeed.tsx
- [X] T069 [US1] Create InterviewerAvatar component in frontend/src/components/session/InterviewerAvatar.tsx
- [X] T070 [US1] Create SessionTimer component in frontend/src/components/session/SessionTimer.tsx
- [X] T071 [US1] Create SessionControls component in frontend/src/components/session/SessionControls.tsx
- [X] T072 [US1] Create TranscriptPanel component in frontend/src/components/session/TranscriptPanel.tsx
- [X] T073 [US1] Create ScoreCard component in frontend/src/components/report/ScoreCard.tsx
- [X] T074 [US1] Create FeedbackList component in frontend/src/components/report/FeedbackList.tsx

### Frontend Hooks for US1

- [X] T075 [US1] Create useMediaDevices hook in frontend/src/hooks/useMediaDevices.ts
- [X] T076 [US1] Create useAudioRecording hook in frontend/src/hooks/useAudioRecording.ts
- [X] T077 [US1] Create useWebSocket hook in frontend/src/hooks/useWebSocket.ts
- [X] T078 [US1] Create useSession hook in frontend/src/hooks/useSession.ts

### Integration for US1

- [X] T079 [US1] Connect ProfileSelectionPage to API and state management
- [X] T080 [US1] Connect SessionConfigPage with device selection and API
- [X] T081 [US1] Implement real-time audio streaming in InterviewSessionPage
- [X] T082 [US1] Implement session phase transitions (greeting → Q&A → closing)
- [X] T083 [US1] Connect ReportPage to fetch and display generated report

**Checkpoint**: User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Job Description Analysis and Tailored Questions (Priority: P2)

**Goal**: Analyze job descriptions and generate role-specific interview questions

**Independent Test**: Paste a JD, start session, verify questions match JD requirements

### Backend for US2

- [X] T084 [US2] Create JDAnalyzer service for parsing JDs in backend/src/services/jd_analyzer.py
- [X] T085 [US2] Create ResumeParser service in backend/src/services/resume_parser.py
- [X] T086 [US2] Create QuestionGenerator service for JD-tailored questions in backend/src/services/question_generator.py
- [X] T087 [US2] Implement POST /profiles/{id}/jobs endpoint in backend/src/api/routes/jobs.py
- [X] T088 [US2] Implement GET /profiles/{id}/jobs endpoint in backend/src/api/routes/jobs.py
- [X] T089 [US2] Implement GET /profiles/{id}/jobs/{id} endpoint in backend/src/api/routes/jobs.py
- [X] T090 [US2] Update SessionService to use JD-tailored questions
- [X] T091 [US2] Update ReportGenerator to compare responses against JD requirements

### Frontend for US2

- [X] T092 [US2] Create JobDescriptionInput component in frontend/src/components/setup/JobDescriptionInput.tsx
- [X] T093 [US2] Create JDAnalysisSummary component in frontend/src/components/setup/JDAnalysisSummary.tsx
- [X] T094 [US2] Create ResumeUpload component in frontend/src/components/setup/ResumeUpload.tsx
- [X] T095 [US2] Create SkillsMatchIndicator component in frontend/src/components/setup/SkillsMatchIndicator.tsx
- [X] T096 [US2] Update SessionConfigPage to include JD input and analysis
- [X] T097 [US2] Update ReportPage to show JD comparison section

**Checkpoint**: User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Session History and Progress Tracking (Priority: P3)

**Goal**: Track interview history and export reports as PDF

**Independent Test**: Complete multiple sessions, view history, export PDF report

### Backend for US3

- [X] T098 [US3] Create HistoryService for session history queries in backend/src/services/history_service.py
- [X] T099 [US3] Create ProgressAnalyzer for trend calculation in backend/src/services/progress_analyzer.py
- [X] T100 [US3] Create PDFExporter service in backend/src/services/pdf_exporter.py
- [X] T101 [US3] Implement GET /profiles/{id}/sessions with pagination in backend/src/api/routes/sessions.py
- [X] T102 [US3] Implement GET /profiles/{id}/progress endpoint in backend/src/api/routes/reports.py
- [X] T103 [US3] Implement GET /profiles/{id}/sessions/{id}/report/pdf endpoint in backend/src/api/routes/reports.py
- [X] T104 [US3] Implement DELETE /profiles/{id}/sessions/{id} endpoint in backend/src/api/routes/sessions.py

### Frontend for US3

- [X] T105 [US3] Create HistoryPage in frontend/src/pages/HistoryPage.tsx
- [X] T106 [US3] Create SessionHistoryList component in frontend/src/components/history/SessionHistoryList.tsx
- [X] T107 [US3] Create SessionCard component in frontend/src/components/history/SessionCard.tsx
- [X] T108 [US3] Create ProgressChart component in frontend/src/components/history/ProgressChart.tsx
- [X] T109 [US3] Create ExportPDFButton component in frontend/src/components/report/ExportPDFButton.tsx
- [X] T110 [US3] Create DeleteSessionDialog component in frontend/src/components/history/DeleteSessionDialog.tsx
- [X] T111 [US3] Add history navigation to layout header

**Checkpoint**: All user stories (1, 2, 3) should now be independently functional

---

## Phase 6: User Story 4 - Non-Verbal Communication Analysis (Priority: P4)

**Goal**: Analyze body language from video and include in reports

**Independent Test**: Complete session with video, verify report has body language feedback

### Backend for US4

- [X] T112 [US4] Create SnapshotCapture service in backend/src/services/snapshot_capture.py
- [X] T113 [US4] Create BodyLanguageAnalyzer using MediaPipe in backend/src/services/body_language_analyzer.py
- [X] T114 [US4] Create EyeContactTracker service in backend/src/services/eye_contact_tracker.py
- [X] T115 [US4] Update SessionService to capture periodic snapshots
- [X] T116 [US4] Update ReportGenerator to include nonverbal feedback section
- [X] T117 [US4] Create graceful degradation for video analysis failure

### Frontend for US4

- [X] T118 [US4] Create VideoCapture hook in frontend/src/hooks/useVideoCapture.ts
- [X] T119 [US4] Create BodyLanguageFeedback component in frontend/src/components/report/BodyLanguageFeedback.tsx
- [X] T120 [US4] Create EyeContactIndicator component in frontend/src/components/report/EyeContactIndicator.tsx
- [X] T121 [US4] Update VideoFeed component to handle snapshot capture
- [X] T122 [US4] Update ReportPage to display nonverbal analysis section
- [X] T123 [US4] Add video toggle to SessionConfigPage with hardware check

**Checkpoint**: All user stories (1-4) should be independently functional

---

## Phase 7: User Story 5 - One-Click Setup for Non-Technical Users (Priority: P5)

**Goal**: Provide easy installation and setup for non-technical users

**Independent Test**: Fresh install following PDF guide, complete interview session

### Build & Distribution

- [x] T124 [US5] Create Tauri project configuration in src-tauri/tauri.conf.json
- [x] T125 [US5] Create Python sidecar bundling with PyInstaller in scripts/package-backend.sh
- [x] T126 [US5] Create frontend production build script in scripts/build-frontend.sh
- [x] T127 [US5] Create cross-platform binary packaging in scripts/package.sh
- [x] T128 [US5] Create GitHub Actions workflow for release builds in .github/workflows/release.yml

### Model Download UI

- [x] T129 [US5] Implement GET /system/models endpoint in backend/src/api/routes/system.py
- [x] T130 [US5] Implement POST /system/models endpoint in backend/src/api/routes/system.py
- [x] T131 [US5] Implement GET /system/status endpoint in backend/src/api/routes/system.py
- [x] T132 [US5] Create ModelDownloadPage in frontend/src/pages/ModelDownloadPage.tsx
- [x] T133 [US5] Create ModelDownloadProgress component in frontend/src/components/setup/ModelDownloadProgress.tsx
- [x] T134 [US5] Create SystemRequirementsCheck component in frontend/src/components/setup/SystemRequirementsCheck.tsx

### Storage Configuration

- [x] T135 [US5] Implement GET /system/storage endpoint in backend/src/api/routes/system.py
- [x] T136 [US5] Implement PATCH /system/storage endpoint in backend/src/api/routes/system.py
- [x] T137 [US5] Create StorageSettingsPage in frontend/src/pages/StorageSettingsPage.tsx
- [x] T138 [US5] Create StorageLocationPicker component in frontend/src/components/settings/StorageLocationPicker.tsx

### Documentation

- [x] T139 [US5] Create docs/README.md with prerequisites and quick start
- [x] T140 [US5] Create docs/SECURITY.md with macOS Gatekeeper and Windows SmartScreen instructions
- [x] T141 [US5] Create docs/INSTALL.md source for PDF generation
- [x] T142 [US5] Create screenshot assets for PDF guide in docs/screenshots/
- [x] T143 [US5] Generate docs/INSTALL.pdf from markdown source

**Checkpoint**: All 5 user stories should now be independently functional

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

### Error Handling & Edge Cases

- [x] T144 [P] Implement microphone disconnect detection in frontend/src/hooks/useAudioRecording.ts
- [x] T145 [P] Implement disk space check before session start in backend/src/services/session_service.py
- [x] T146 [P] Implement session auto-save every 30 seconds in backend/src/services/session_service.py
- [x] T147 [P] Implement partial session recovery in backend/src/services/session_service.py
- [x] T148 [P] Implement performance degradation mode (disable video) in frontend/src/hooks/useSession.ts

### Data Management

- [x] T149 [P] Implement profile deletion with confirmation in frontend/src/components/profile/DeleteProfileDialog.tsx
- [x] T150 [P] Implement bulk data deletion in backend/src/services/data_manager.py
- [x] T151 Create data export/import for profile portability in backend/src/services/data_exporter.py

### UI/UX Polish

- [x] T152 [P] Add loading states to all async operations
- [x] T153 [P] Add error boundaries to React components in frontend/src/components/ErrorBoundary.tsx
- [x] T154 [P] Implement dark mode theme support in frontend/src/styles/theme.ts
- [x] T155 [P] Add keyboard shortcuts for session controls
- [x] T156 Add responsive design for tablet/mobile views

### Performance Optimization

- [x] T157 Optimize audio streaming buffer size in frontend/src/hooks/useAudioRecording.ts
- [x] T158 Implement LLM response caching in backend/src/ai/llm.py
- [x] T159 Add lazy loading for history page in frontend/src/pages/HistoryPage.tsx

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2 → P3 → P4 → P5)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1 but independently testable
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but independently testable
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Builds on US1 video infrastructure
- **User Story 5 (P5)**: Depends on US1-US4 being stable for packaging

### Within Each User Story

- Backend services before API endpoints
- API endpoints before frontend pages
- Frontend pages before integration tasks
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational database models (T014-T020) can run in parallel
- All AI wrappers (T025-T028) can run in parallel
- All frontend foundation components (T040-T041) can run in parallel
- Within each user story, [P] tasks can run in parallel

---

## Parallel Example: Foundational Phase

```bash
# Launch all database models together:
Task: "Create UserProfile model in backend/src/models/user_profile.py"
Task: "Create InterviewerPersona model in backend/src/models/persona.py"
Task: "Create InterviewSession model in backend/src/models/session.py"
Task: "Create PerformanceReport model in backend/src/models/report.py"
Task: "Create JobDescription model in backend/src/models/job_description.py"
Task: "Create SessionTranscript model in backend/src/models/transcript.py"
Task: "Create VideoSnapshot model in backend/src/models/snapshot.py"

# Launch all AI wrappers together:
Task: "Create whisper.cpp wrapper for STT in backend/src/ai/speech_to_text.py"
Task: "Create Ollama/llama.cpp wrapper for LLM in backend/src/ai/llm.py"
Task: "Create Piper TTS wrapper in backend/src/ai/text_to_speech.py"
Task: "Create MediaPipe wrapper for vision in backend/src/ai/vision.py"
```

---

## Parallel Example: User Story 1

```bash
# Launch all parallel frontend components for US1:
Task: "Create ProfileCard component in frontend/src/components/profile/ProfileCard.tsx"
Task: "Create PersonaSelector component in frontend/src/components/session/PersonaSelector.tsx"
Task: "Create DurationSelector component in frontend/src/components/session/DurationSelector.tsx"
Task: "Create DeviceSelector component in frontend/src/components/session/DeviceSelector.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy/demo if ready - This is the MVP!

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → MVP Complete
3. Add User Story 2 → Test independently → JD Analysis Added
4. Add User Story 3 → Test independently → History Added
5. Add User Story 4 → Test independently → Video Analysis Added
6. Add User Story 5 → Test independently → Easy Install Added
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (backend)
   - Developer B: User Story 1 (frontend)
3. After US1 complete:
   - Developer A: User Story 2
   - Developer B: User Story 3
4. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- Total tasks: 159
- MVP scope: Phase 1 (12 tasks) + Phase 2 (23 tasks) + Phase 3 (42 tasks) = 77 tasks
