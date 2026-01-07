# fsg-hotseat-ai

**Status:** Release Preparation
**Created:** 2026-01-07

## Vision

HotSeat AI is a fully local, privacy-first AI interview practice simulator. The app helps users prepare for job interviews through realistic mock sessions with AI interviewers, real-time feedback, and comprehensive performance reports - all running locally without any cloud dependencies.

## Target Users

- Job seekers preparing for technical and behavioral interviews
- Career changers practicing new industry interview formats
- Anyone wanting to improve interview skills in a private, judgment-free environment

## Core Value Proposition

"Complete Privacy" - All AI processing (LLM, speech-to-text, text-to-speech, vision analysis) runs locally. No data leaves the user's machine. No subscriptions, no API keys, no cloud dependencies.

## Validated Requirements (Existing)

Based on codebase analysis:

1. **Interview Simulation** - Conduct realistic mock interviews with AI personas
2. **Local AI Stack** - Ollama (LLM), whisper.cpp (STT), Piper (TTS), MediaPipe (vision)
3. **Performance Reports** - Detailed feedback with STAR analysis and scoring
4. **Resume Integration** - Parse resumes for personalized interview questions
5. **Job Description Analysis** - Tailor questions to specific roles
6. **Session History** - Track progress across multiple practice sessions
7. **Cross-Platform Desktop** - Tauri-based app for macOS, Windows, Linux

## Active Requirements (Release Prep)

### 1. Repository Rename

- Rename project to `fsg-hotseat-ai` (fsg = fullstackgrower GitHub handle)
- Update all documentation, scripts, and setup instructions
- Prepare for public GitHub release

### 2. Data Folder Consolidation

- Current: Mixed usage of `.hotseat-ai` (hidden) across components
- Target: `~/HotSeatAI/` (visible folder in home directory)
- Consolidate Tauri config and backend storage to single location

### 3. Model Download Reliability

- Verify stop/resume functionality for large model downloads (especially Gemma)
- Ensure robust handling of interrupted downloads
- Clear progress indication and error recovery

### 4. Graceful Shutdown

- Confirm app closure properly stops all processes
- Backend server, AI services, audio/video capture must terminate cleanly
- No orphan processes after quit

### 5. Documentation Updates

- Update README for new repo name
- Update scripts with correct repository references
- Ensure setup instructions are accurate and complete

### 6. Technical Debt (Critical + High)

Priority items from CONCERNS.md:

- **Missing Tests**: Add tests for critical services (interview_engine, report_generator)
- **Silent Exceptions**: Fix `except Exception: pass` patterns with proper logging
- **In-Memory Cache**: Move session cache from memory to database
- **Print Statements**: Replace 211+ print() calls with logger
- **Large Files**: Refactor files exceeding 1000 lines

## Out of Scope

- New features or functionality
- UI redesign or theme changes
- Cloud/remote features (stays fully local)
- External API integrations

## Technical Context

- **Frontend**: React 18 + TypeScript 5.2.2 + Vite + TailwindCSS
- **Backend**: FastAPI + Python 3.11+ + SQLAlchemy + SQLite
- **Desktop**: Tauri 1.6.x (Rust shell)
- **AI**: Ollama, pywhispercpp, Piper TTS, MediaPipe
- **State**: Zustand (frontend), SQLite (backend)
- **Real-time**: WebSocket for interview sessions

## Constraints

- None specified - standard release preparation scope

## Success Criteria

1. Repository successfully renamed and all references updated
2. Data storage consolidated to visible `~/HotSeatAI/` folder
3. Model downloads can be stopped and resumed reliably
4. App shutdown terminates all processes cleanly
5. All Critical and High priority tech debt addressed
6. Ready for public GitHub release with accurate documentation

---

Project initialized: 2026-01-07
