---
phase: 01-data-consolidation
plan: 01
type: summary
status: completed
---

# Plan 01-01: Backend & Tauri Path Updates - Summary

## Overview

Consolidated all HotSeatAI data storage to visible `~/HotSeatAI/` folder across all platforms, replacing the previous hidden platform-specific directories.

## Tasks Completed

### Task 1: Update default data directory paths

**Files modified:**

- `backend/src/storage/database.py`: Changed `DEFAULT_DATA_DIR` from `~/.hotseat-ai` to `~/HotSeatAI`
- `src-tauri/src/config.rs`: Replaced platform-specific `get_default_data_dir()` with unified `~/HotSeatAI/`
- `backend/src/ai/speech_to_text.py`: Updated whisper model path fallback
- `backend/src/ai/model_manager.py`: Updated model directory fallback
- `backend/src/ai/text_to_speech.py`: Updated piper voices path fallback
- `backend/src/ai/llm.py`: Updated LLM model directory fallback
- `backend/alembic/env.py`: Updated migration database path fallback

**Commit:** `f0b9d67 feat(01-01): update default data directory to ~/HotSeatAI`

### Task 2: Add legacy data detection

**Files modified:**

- `src-tauri/src/config.rs`:
  - Added `get_legacy_data_dirs()`: Returns all legacy paths to check
  - Added `find_legacy_data()`: Detects if migration is needed
- `src-tauri/src/main.rs`:
  - Added `check_legacy_data` Tauri command for frontend access
  - Registered command in invoke_handler

**Commit:** `707ca33 feat(01-01): add legacy data detection for migration support`

## Verification Results

| Check | Status |
|-------|--------|
| `cargo check` | ✅ Pass |
| `cargo test` | ✅ Pass (2 tests) |
| `ruff check backend/` | ✅ Pass (only pre-existing warnings) |
| Default paths to ~/HotSeatAI | ✅ Verified |
| Legacy detection compiles | ✅ Verified |

## Breaking Changes

None. The `HOTSEAT_DATA_DIR` and `HOTSEAT_MODEL_DIR` environment variables still override defaults, so existing setups with custom paths are unaffected.

## Notes

- Pre-commit hooks have pre-existing bandit warnings about MD5 usage (used for non-security cache keys) - these are unrelated to this change
- Config file location remains platform-specific (small file, doesn't need user visibility)
- Actual data migration (copying files) will be handled by frontend in Plan 01-02
