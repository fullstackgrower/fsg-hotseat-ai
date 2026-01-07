# Codebase Concerns

**Analysis Date:** 2026-01-07

## Tech Debt

**Missing Test Coverage:**

- Issue: Test directories exist but contain no tests
- Files: `backend/tests/unit/`, `backend/tests/integration/`, frontend has no tests
- Why: MVP development prioritized features over testing
- Impact: No automated verification of core functionality, regressions go unnoticed
- Fix approach: Add unit tests for critical services starting with `interview_engine.py`, `report_generator.py`

**Print Statements Instead of Logging:**

- Issue: 211+ `print()` statements used instead of logger
- Files:
  - `backend/src/services/report_generator.py` (lines 55, 60, 69, 77, 81, 82, 90, 94, 98)
  - `backend/src/api/routes/sessions.py` (lines 435, 446, 448, 483, 485, 553, 730, 738, 745, 750, 755, 975)
  - `backend/src/api/routes/jobs.py` (lines 190, 338, 340)
  - `backend/src/api/routes/reports.py` (lines 135, 148, 159, 170)
  - `backend/src/ai/llm.py` (line 721)
- Why: Quick debugging during development
- Impact: Logs uncontrollable, not captured in log infrastructure, clutters production output
- Fix approach: Replace all `print()` with `logger.debug()` or `logger.info()`

**In-Memory Session Cache:**

- Issue: Prepared session content stored in global dict, not persisted
- File: `backend/src/api/routes/sessions.py` (lines 65-67)
- Why: Quick implementation for session preparation
- Impact: Data loss on restart, not thread-safe, explicit TODO comment in code
- Fix approach: Move to database or Redis

**Large Complex Files:**

- Issue: Several files exceed 1000 lines
- Files:
  - `backend/src/services/question_generator.py` (1497 lines)
  - `backend/src/services/report_generator.py` (1467 lines)
  - `backend/src/api/routes/sessions.py` (1448 lines)
  - `backend/src/services/resume_parser.py` (1372 lines)
  - `backend/src/ai/llm.py` (1315 lines)
  - `backend/src/services/interview_engine.py` (1281 lines)
- Why: Features added incrementally without refactoring
- Impact: Hard to understand, test, and maintain
- Fix approach: Extract smaller focused modules, apply single responsibility principle

## Known Bugs

**Silent Exception Handling:**

- Symptoms: Errors swallowed without logging, operations fail silently
- Trigger: Various error conditions in services
- Files:
  - `backend/src/services/snapshot_capture.py` (lines 99, 245)
  - `backend/src/services/audio_recorder.py` (lines 91, 143, 148)
  - `backend/src/services/pdf_exporter.py` (lines 29, 36, 398, 415)
  - `backend/src/services/question_generator.py` (lines 63, 86, 113, 1168)
  - `backend/src/api/websocket.py` (lines 103, 188)
- Workaround: Add verbose logging manually
- Root cause: `except Exception: pass` patterns
- Fix: Add proper error logging before pass or re-raise

**Robust JSON Parse Failures:**

- Symptoms: LLM responses fail to parse, returns None without indication
- Trigger: Malformed LLM JSON output
- File: `backend/src/services/question_generator.py` (lines 15-113)
- Workaround: Multiple fallback attempts, but no logging
- Root cause: Silent `except json.JSONDecodeError: pass` at lines 62, 85, 112
- Fix: Log parse failures with original content for debugging

## Security Considerations

**Conditional Error Detail Exposure:**

- Risk: Internal error details exposed when logger level is DEBUG
- File: `backend/src/api/middleware/error_handler.py` (lines 120, 131)
- Current mitigation: Controlled by logger level
- Recommendations: Use explicit environment variable (HOTSEAT_DEV_MODE) instead of logger level

**No Input Validation on Large Text:**

- Risk: Very large resume/JD text could cause performance issues
- Files: `backend/src/services/resume_parser.py`, `backend/src/services/jd_analyzer.py`
- Current mitigation: None
- Recommendations: Add input size limits, streaming for large content

## Performance Bottlenecks

**Memory in Long Sessions:**

- Problem: Audio chunks stored in memory without limits
- File: `backend/src/services/audio_recorder.py`
- Measurement: Not measured, concern is theoretical
- Cause: Chunks accumulated in list for entire session
- Improvement path: Stream to disk, implement memory limits

**LLM Response Caching:**

- Problem: Cache not shared between sessions
- File: `backend/src/ai/llm.py` (lines 42-43)
- Measurement: Cache hit rate unknown
- Cause: In-memory dict resets on restart
- Improvement path: Persist cache to SQLite or Redis

## Fragile Areas

**Hardcoded TTS Paths:**

- File: `backend/src/ai/text_to_speech.py` (line 243)
- Why fragile: Comment: "Piper has hardcoded paths to espeak-ng data that don't exist in bundled apps"
- Common failures: TTS fails in packaged app
- Safe modification: Need to bundle espeak-ng data or find alternative
- Test coverage: No tests

**WebSocket Handler:**

- File: `backend/src/api/routes/ws_session.py`
- Why fragile: Complex state machine with multiple message types
- Common failures: State synchronization issues between client/server
- Safe modification: Add comprehensive logging, state validation
- Test coverage: No tests

**Question Generator JSON Parsing:**

- File: `backend/src/services/question_generator.py`
- Why fragile: Multiple fallback parsing attempts with silent failures
- Common failures: LLM output format changes break parsing
- Safe modification: Add structured output validation, log parse attempts
- Test coverage: No tests

## Scaling Limits

**SQLite Database:**

- Current capacity: Single-user desktop app, adequate for hundreds of sessions
- Limit: Concurrent writes, very large datasets
- Symptoms at limit: Lock contention, slow queries
- Scaling path: Not needed for single-user app

## Dependencies at Risk

**react-hot-toast:**

- Risk: Not detected in package.json, but if used elsewhere, often unmaintained
- Impact: N/A if not used
- Migration plan: N/A

**Note:** All major dependencies appear actively maintained.

## Missing Critical Features

**Automated Testing:**

- Problem: No tests implemented
- Current workaround: Manual testing
- Blocks: CI/CD confidence, refactoring safety
- Implementation complexity: Medium (infrastructure ready)

**Centralized Logging:**

- Problem: Mix of print() and logger calls
- Current workaround: Manual log review
- Blocks: Production debugging, log aggregation
- Implementation complexity: Low (replace print with logger)

## Test Coverage Gaps

**Interview Engine:**

- What's not tested: Core interview flow, phase transitions
- File: `backend/src/services/interview_engine.py`
- Risk: Interview logic could break silently
- Priority: Critical
- Difficulty to test: Medium (needs mocking of LLM, TTS, STT)

**Report Generation:**

- What's not tested: Score calculation, feedback generation
- File: `backend/src/services/report_generator.py`
- Risk: Incorrect scores, missing feedback
- Priority: High
- Difficulty to test: Medium (needs test data fixtures)

**WebSocket Communication:**

- What's not tested: Message handling, state sync
- File: `backend/src/api/routes/ws_session.py`
- Risk: Real-time communication failures
- Priority: High
- Difficulty to test: High (needs WebSocket test client)

**Resume Parsing:**

- What's not tested: Text extraction, skill identification
- File: `backend/src/services/resume_parser.py`
- Risk: Incorrect candidate data extraction
- Priority: Medium
- Difficulty to test: Low (pure function with sample resumes)

---

*Concerns audit: 2026-01-07*
*Update as issues are fixed or new ones discovered*
