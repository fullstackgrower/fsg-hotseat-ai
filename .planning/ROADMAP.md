# Roadmap: fsg-hotseat-ai

## Overview

Prepare HotSeat AI for public release on GitHub. This milestone focuses on polish and stability: consolidating data storage, ensuring reliable model downloads, fixing shutdown behavior, addressing technical debt (logging, tests, large files), and updating all documentation for the new repository name.

## Domain Expertise

None

## Phases

- [x] **Phase 1: Data Consolidation** - Unify storage to ~/HotSeatAI/
- [x] **Phase 2: Model Downloads** - Verify stop/resume for large models
- [x] **Phase 3: Graceful Shutdown** - Clean process termination on close
- [x] **Phase 4: Logging & Exceptions** - Replace prints, fix silent catches
- [x] **Phase 5: Test Coverage** - Add tests for critical services
- [x] **Phase 6: Code Refactoring** - Break up 1000+ line files
- [x] **Phase 7: Docs & Rename** - Update to fsg-hotseat-ai (1 plan)

## Phase Details

### Phase 1: Data Consolidation

**Goal**: Consolidate all app data to visible ~/HotSeatAI/ folder
**Depends on**: Nothing (first phase)
**Research**: Likely (Tauri config paths, cross-platform storage)
**Research topics**: Tauri app data directory APIs, ~/.hotseat-ai usage patterns
**Plans**: 2 plans

Plans:

- [x] 01-01: Update default paths to ~/HotSeatAI, add legacy detection
- [x] 01-02: Frontend integration and Settings page update

Key work:

- Audit current .hotseat-ai usage in backend and Tauri
- Update backend storage paths to use ~/HotSeatAI/
- Update Tauri configuration for visible data folder
- Handle migration of existing user data
- Test on macOS (primary), verify cross-platform compatibility

### Phase 2: Model Downloads

**Goal**: Reliable stop/resume for large AI model downloads
**Depends on**: Phase 1
**Research**: Likely (Ollama download API)
**Research topics**: Ollama model pull interruption, resume capabilities, progress tracking
**Plans**: 2 plans

Plans:

- [x] 02-01: Add download cancellation capability
- [x] 02-02: Verify and improve resume behavior

Key work:

- Test current stop/resume behavior with Gemma (large model)
- Investigate Ollama API for download management
- Implement robust progress tracking
- Add error recovery for interrupted downloads
- Verify UI reflects accurate download state

### Phase 3: Graceful Shutdown

**Goal**: All processes terminate cleanly when app closes
**Depends on**: Phase 1
**Research**: Likely (Tauri sidecar lifecycle)
**Research topics**: Tauri process management, sidecar shutdown signals, FastAPI graceful shutdown
**Plans**: 1 plan

Plans:

- [x] 03-01: Add window close handler with dual-layer shutdown

Key work:

- Audit current shutdown flow (Tauri → Backend → AI services)
- Identify orphan process scenarios
- Implement proper shutdown signals from Tauri
- Add graceful shutdown handlers to FastAPI
- Verify no orphan processes after quit

### Phase 4: Logging & Exceptions

**Goal**: Replace 211+ print statements, fix silent exception patterns
**Depends on**: Nothing (can run parallel with other phases)
**Research**: Unlikely (internal patterns)
**Plans**: 3 plans

Plans:

- [x] 04-01: Convert core services (interview_engine, report_generator, question_generator)
- [x] 04-02: Convert API routes (ws_session, sessions, reports, jobs)
- [x] 04-03: Convert remaining files + fix silent exception handlers

Key work:

- Replace all print() calls with logger.debug/info/warning
- Fix silent `except Exception: pass` patterns with proper logging
- Ensure errors are captured before being swallowed
- Standardize logging format across backend

Files by print count:

- interview_engine.py (79 prints)
- ws_session.py (64 prints)
- report_generator.py (31 prints)
- sessions.py (12 prints)
- question_generator.py (8 prints)
- reports.py (6 prints)
- jd_analyzer.py (5 prints)
- jobs.py (3 prints)
- Plus 3 more files with 1 each

### Phase 5: Test Coverage

**Goal**: Add tests for critical services
**Depends on**: Phase 4 (logging helps debugging)
**Research**: Unlikely (test infrastructure exists)
**Plans**: 4 plans

Plans:

- [x] 05-01: Test infrastructure setup (conftest.py, mock services)
- [x] 05-02: Question generator tests (JSON parsing, templates)
- [x] 05-03: Report generator tests (scoring, analysis)
- [x] 05-04: Interview engine tests (state machine, controls)

Key work:

- Set up pytest with async support and mock fixtures
- Add unit tests for question_generator.py (JSON parsing, templates)
- Add unit tests for report_generator.py (scoring, analysis)
- Add unit tests for interview_engine.py (state machine, controls)
- Mock LLM, TTS, STT for isolated testing
- Target: Core business logic covered

### Phase 6: Code Refactoring

**Goal**: Break up files exceeding 1000 lines
**Depends on**: Phase 5 (tests provide safety net)
**Research**: Unlikely (internal restructuring)
**Plans**: 2 plans

Plans:

- [x] 06-01: Refactor question_generator.py (extract json_utils, question_prompts)
- [x] 06-02: Refactor report_generator.py (extract report_scoring, report_feedback)

Key work completed:

- question_generator.py: 1795 → 1078 lines (40% reduction)
  - Extracted json_utils.py (122 lines) - JSON parsing utilities
  - Extracted question_prompts.py (571 lines) - templates, scenarios, personas
- report_generator.py: 1781 → 1454 lines (18% reduction)
  - Extracted report_scoring.py (212 lines) - scoring calculations
  - Extracted report_feedback.py (229 lines) - feedback generation

Note: Original targets (<500 lines) were too aggressive. Complex orchestration logic in core files is tightly coupled and difficult to extract further without creating fragmented modules.

### Phase 7: Docs & Rename

**Goal**: Update all references to fsg-hotseat-ai, finalize docs
**Depends on**: All other phases (final polish)
**Research**: Unlikely (documentation updates)
**Plans**: 1 plan

Plans:

- [x] 07-01: Update repository name and references

Key work:

- Rename repository to fsg-hotseat-ai
- Update README.md with new repo name
- Update scripts with correct repository references
- Update setup instructions
- Verify all internal references updated
- Prepare release notes

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Consolidation | 2/2 | Complete | 2026-01-07 |
| 2. Model Downloads | 2/2 | Complete | 2026-01-07 |
| 3. Graceful Shutdown | 1/1 | Complete | 2026-01-07 |
| 4. Logging & Exceptions | 3/3 | Complete | 2026-01-07 |
| 5. Test Coverage | 4/4 | Complete | 2026-01-07 |
| 6. Code Refactoring | 2/2 | Complete | 2026-01-07 |
| 7. Docs & Rename | 1/1 | Complete | 2026-01-07 |
