# Changelog

## Bugs Fixed

1. **Ollama model detection failing** - Fixed Python Ollama library returning objects instead of dictionaries by using `hasattr()` and `getattr()` for proper attribute access.

2. **Question count jumping (0/5 → 5/4 → 3/3)** - Fixed inconsistent question counting during preparation by ensuring `create_question_set()` preserves all questions and using consistent 1-indexed counts.

3. **Question count overflow (6/5)** - Removed erroneous +1 increment in frontend since backend already sends 1-indexed question counts.

4. **Audio format mismatch** - Created new `usePCMAudioCapture` hook to send raw 16-bit PCM at 16kHz instead of compressed webm/opus, matching whisper.cpp requirements.

5. **Questions being dropped during preparation** - Fixed `create_question_set()` to preserve all generated questions instead of limiting based on duration.

6. **Report not generated after session ends** - Added automatic report generation trigger when session is stopped via the control API.

7. **PerformanceReport.profile_id AttributeError** - Fixed `progress_analyzer.py` to join through `InterviewSession` table since `PerformanceReport` doesn't have a `profile_id` column.

8. **Report generation race condition** - Fixed 400 error when session already stopped by WebSocket; now handles already-completed sessions gracefully and still triggers report generation.

9. **Background task database session issue** - Fixed background report generation tasks to use new database sessions via `get_session()` instead of the request-scoped session that closes after the response.

10. **Report not generated via WebSocket stop** - Added report generation to the WebSocket `_stop_session()` handler since the Finish button sends the stop command via WebSocket, not the REST API.

11. **Missing reports for old sessions** - GET report endpoint now auto-triggers report generation for completed sessions that don't have a report, allowing users to generate reports for previously completed interviews.

12. **LLMService.generate_summary missing** - Fixed `report_generator.py` to use the existing `generate()` method with a proper prompt instead of the non-existent `generate_summary()` method.

13. **PerformanceReport creation with invalid profile_id** - Removed `profile_id=session.profile_id` from report creation since `PerformanceReport` model doesn't have this column (it's accessed via the session relationship).

14. **analyze_response wrong parameter names** - Fixed call to `llm.analyze_response()` using `response=` instead of `answer=` and removed unsupported `evaluation_context` parameter.

15. **LLMService.generate_recommendations missing** - Added the missing `generate_recommendations()` method to `LLMService` for generating personalized improvement recommendations.

16. **Score key mismatch in report generator** - Fixed `report_generator.py` to map LLM response keys (`clarity_score`) to internal keys (`clarity`) correctly.

17. **InterviewSession.video_enabled missing** - Fixed `report_generator.py` to check for video snapshots instead of non-existent `video_enabled` attribute on the session model.

18. **PerformanceReport missing columns** - Added `strengths`, `areas_for_improvement`, and `transcript_summary` columns to the model and created migration `004_add_report_columns.py`.

19. **Report generation race condition** - Added double-check for existing reports to prevent UNIQUE constraint violations when multiple concurrent requests try to generate the same report.

20. **LLM JSON parsing failure** - Fixed `analyze_response` to strip markdown code blocks (```json) that LLMs sometimes wrap around JSON responses.

21. **Job Description view not showing original text** - Fixed `ExtractedRequirements` type to use `{text, keywords}` objects and updated `JobCard` rendering to use `req.text` instead of rendering objects directly.

22. **ResumeParser TECH_SKILLS AttributeError** - Fixed `_extract_technical_skills` to use the new `SKILL_TAXONOMY` dictionary after refactoring skill categories.

23. **Skill Match Analysis returning 0% for valid matches** - The skill matching was using exact string comparison, causing "GCP" to not match "Google Cloud" and "Compliance Standards" to not match "compliance". Implemented flexible matching with:
    - **Skill synonyms**: 100+ synonym mappings (e.g., GCP ↔ Google Cloud, K8s ↔ Kubernetes)
    - **Partial matching**: "compliance" now matches "compliance standards"
    - **Word overlap**: Multi-word skills match if they share significant words

---

## Features Added

1. **Gemma 3 4B LLM Support** - Added Gemma 3 4B as an alternative to Qwen 2.5 3B with UI model switching and on-demand download capability.

2. **Intro Question ("Tell me about yourself")** - Added a structured intro question phase after the greeting, with proper phase tracking in the interview engine.

3. **Microphone Test** - Added live audio level meter in device settings to test microphone input with visual feedback and auto-stop after 5 seconds.

4. **Speaker Test** - Added three-tone playback test (A4, C5, E5) in device settings to verify audio output.

5. **Raw PCM Audio Capture** - Created `usePCMAudioCapture.ts` hook using AudioWorklet with ScriptProcessor fallback for proper real-time audio streaming.

6. **Finish Button** - Added "Finish" button next to "Skip" in session controls for cleanly ending the interview session.

7. **Cleaner Session Header** - Removed redundant "End Session" button from header, keeping only connection status and elapsed time.

8. **Report Generation Polling** - Added automatic polling in ReportPage that waits for report generation with an animated "Analyzing Your Interview" loading screen.

9. **Clear All Sessions** - Added "Clear All" button in History page with confirmation dialog to delete all interview sessions and their associated data.

10. **Enhanced Resume Parsing with Universal Skill Taxonomy** - Comprehensive improvements to resume parsing:
    - Added 30+ skill categories covering all industries (tech, sales, science, finance, healthcare, creative, etc.)
    - Implemented proficiency detection (beginner/intermediate/advanced/expert) from context clues
    - Added achievement extraction with action verbs and quantifiable metrics
    - Created universal skill taxonomy with 500+ skills across all industries
    - Added resume data caching in `UserProfile.resume_data_cache` to avoid re-parsing
    - Created migration `010_add_resume_data_cache.py`

11. **Enhanced Resume Display in Frontend** - Updated `ResumeUpload.tsx` with:
    - Category color-coded skill badges (Programming, Data Science, Sales, etc.)
    - Proficiency indicators using visual icons (○ ◐ ◕ ●)
    - Key achievements display with expandable section
    - Detected industry and experience level badges

12. **Interview Mode Configuration** - Added interview mode support with:
    - Quick Start, Targeted, and Random modes
    - Session configuration options for gap question tone and question distribution
    - Template personas by category for quick start mode

---

## Database Migrations

| Migration | Description |
|-----------|-------------|
| 001 | Initial schema |
| 002 | Add session fields |
| 003 | Add transcript tables |
| 004 | Add report columns (strengths, areas_for_improvement, transcript_summary) |
| 005 | Add video snapshots |
| 006 | Add job descriptions |
| 007 | Enhanced report metrics (v2) |
| 008 | Add skill match analysis |
| 009 | Add interview mode and persona fields |
| 010 | Add resume_data_cache to user_profiles |

---

## Future Development

### Cross-Platform Binary Distribution

The application requires compilation and distribution across MacOS, Windows, and Linux. Current analysis reveals the following gaps that need to be addressed:

#### Critical Gaps

1. **PyInstaller Hidden Imports Missing**
   - `pyinstaller.spec` lacks hidden imports for AI libraries
   - Missing: `whisper`, `ollama`, `mediapipe`, `torch`, `transformers`
   - These libraries use dynamic imports that PyInstaller cannot detect automatically

2. **No Compiled Binaries Exist**
   - `src-tauri/binaries/` directory is empty
   - PyInstaller build has never been successfully run
   - No platform-specific binaries have been generated

3. **No Code Signing**
   - No Apple Developer certificate for macOS notarization
   - No Windows code signing certificate
   - Users will see security warnings on all platforms

4. **Models Not Bundled**
   - Whisper model (~1.5 GB) downloaded at runtime
   - Ollama models (~2-4 GB each) downloaded at runtime
   - Total first-run download: 5+ GB
   - No offline-first capability

5. **No CI/CD Pipeline**
   - No GitHub Actions workflow for automated builds
   - No release automation
   - Manual builds required for each platform

#### Required Actions

1. **Update PyInstaller Configuration**
   ```python
   # Add to pyinstaller.spec
   hiddenimports=[
       'whisper', 'whisper.audio', 'whisper.model',
       'ollama', 'ollama._client',
       'mediapipe', 'mediapipe.python',
       'torch', 'torch.nn', 'torch.cuda',
       'transformers',
       'numpy', 'scipy', 'sklearn',
   ]
   ```

2. **Create Build Scripts**
   - `scripts/build-macos.sh` - Build and sign for macOS
   - `scripts/build-windows.ps1` - Build and sign for Windows
   - `scripts/build-linux.sh` - Build AppImage for Linux

3. **Implement Model Bundling Strategy**
   - Option A: Bundle models in release (large download, works offline)
   - Option B: Download models on first run (small download, requires internet)
   - Option C: Hybrid - bundle small model, download larger ones

4. **Set Up Code Signing**
   - Obtain Apple Developer account for macOS
   - Obtain Windows code signing certificate
   - Configure Tauri for signed builds

5. **Create CI/CD Pipeline**
   ```yaml
   # .github/workflows/release.yml
   - Build on macOS, Windows, Linux runners
   - Sign binaries per platform
   - Upload to GitHub Releases
   - Generate checksums
   ```

#### Estimated Effort

| Task | Complexity |
|------|------------|
| PyInstaller hidden imports | Low |
| Build scripts | Medium |
| Code signing setup | High (requires certificates) |
| Model bundling strategy | Medium |
| CI/CD pipeline | Medium |

#### Priority Order

1. Fix PyInstaller hidden imports (blocking)
2. Create basic build scripts (blocking)
3. Test builds on all platforms (blocking)
4. Model bundling strategy (important for UX)
5. Code signing (important for distribution)
6. CI/CD automation (nice to have)
