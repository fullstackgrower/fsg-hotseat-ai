---
phase: 03-graceful-shutdown
plan: 01
type: summary
status: complete
completed: 2026-01-07
---

# Phase 3 Plan 01 Summary: Graceful Shutdown

## Objective

Ensure all processes (Ollama, backend) terminate cleanly when the app closes, preventing orphan processes that consume resources after app quit.

## Completed Tasks

### Task 1: Add window close handler in Tauri

**Files modified:** `src-tauri/src/main.rs`

Added comprehensive `on_window_event` handler that:

- Matches on `WindowEvent::CloseRequested` and `WindowEvent::Destroyed`
- Stops backend process first via handle kill
- Then stops Ollama process via handle kill
- Uses `tauri::async_runtime::block_on` to await async cleanup
- Added fallback `kill_process_on_port()` calls for ports 8000 and 11434
- Logs shutdown progress to log file

Key fix: Required explicit `MutexGuard` type annotations for Rust type inference and `Manager` trait import for `app_handle()` access.

### Task 2: Add download cancellation to backend shutdown

**Files modified:** `backend/src/main.py`

Enhanced FastAPI lifespan shutdown to:

- Import and call `model_manager.cancel_all()` during shutdown
- Log number of cancelled downloads
- Added brief sleep (0.2s) to allow cancellation to propagate

### Task 3: Human Verification Checkpoint

User verified:

- Started app and began model download
- Closed app with Cmd+Q
- Confirmed `lsof -i :8000` returns nothing (backend stopped)
- Confirmed `lsof -i :11434` returns nothing (Ollama stopped)
- No orphan processes remain

## Technical Decisions

1. **Dual-layer shutdown approach**: Process handle kill + port-based fallback ensures reliability even when child processes spawn their own children (like Ollama model processes)

2. **Shutdown order**: Backend stopped before Ollama since backend may depend on Ollama for active operations

3. **Async in sync context**: Used `tauri::async_runtime::block_on` since `on_window_event` handler is synchronous

4. **Graceful timing**: 300ms delay after kills before fallback, 200ms delay in backend after download cancellation

## Verification Results

- `cargo check` passes
- `ruff check backend/src/main.py` passes
- App starts and stops cleanly
- No orphan processes after Cmd+Q
- Shutdown logged to ~/HotSeatAI/logs/

## Commits

- `0effc9c` - feat: add graceful shutdown on window close
- `ab4bba8` - feat: cancel active downloads during backend shutdown
- `b6c7dd4` - fix: add fallback port kill for reliable shutdown

## Issues Encountered

1. **Rust type inference**: Compiler couldn't infer `MutexGuard` type - fixed with explicit annotation
2. **Missing trait import**: `app_handle()` method required `Manager` trait import
3. **Incomplete process cleanup**: Initial implementation didn't kill child processes of sidecars - fixed with port-based fallback

## Next Steps

Phase 3 complete. Proceed to Phase 4 (Logging & Exceptions).
