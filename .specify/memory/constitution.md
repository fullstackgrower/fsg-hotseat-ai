<!--
  SYNC IMPACT REPORT
  ====================
  Version change: N/A → 1.0.0 (Initial ratification)

  Added Principles:
  - I. Offline-First Architecture
  - II. Local Data Sovereignty
  - III. Multimodal Processing Pipeline
  - IV. Real-Time Feedback Loop
  - V. Privacy by Design
  - VI. Graceful Degradation

  Added Sections:
  - Technical Constraints (new)
  - Development Standards (new)
  - Governance (required)

  Removed Sections: None (initial creation)

  Templates Requiring Updates:
  - .specify/templates/plan-template.md ✅ No updates required (generic template)
  - .specify/templates/spec-template.md ✅ No updates required (generic template)
  - .specify/templates/tasks-template.md ✅ No updates required (generic template)
  - .specify/templates/checklist-template.md ✅ No updates required (generic template)
  - .specify/templates/agent-file-template.md ✅ No updates required (generic template)

  Deferred Items: None
-->

# Hotseat-AI Constitution

## Core Principles

### I. Offline-First Architecture

All application functionality MUST operate without internet connectivity after initial
component download. Network requests are permitted ONLY during:

- Initial model downloads from public repositories
- Optional model updates (user-initiated)
- Export operations explicitly requested by user

**Rationale**: Candidates may practice in environments without reliable internet (airplanes,
remote locations, privacy-conscious networks). The application MUST remain fully functional
in these scenarios.

### II. Local Data Sovereignty

All user data MUST be stored locally on the user's device. The system MUST NOT:

- Transmit interview recordings, transcripts, or feedback to external servers
- Require account creation or cloud authentication
- Store any data outside user-controlled directories

User data locations MUST be configurable and default to platform-standard directories
(e.g., `~/.hotseat-ai/` on Unix, `%APPDATA%\hotseat-ai\` on Windows).

**Rationale**: Interview practice involves sensitive personal information including voice,
video, and self-assessment data. Users MUST maintain complete control over this data.

### III. Multimodal Processing Pipeline

The system MUST support analysis across three input modalities:

- **Voice**: Speech recognition, tone analysis, filler word detection, pacing metrics
- **Text**: Response content analysis, structure evaluation, keyword extraction
- **Visual**: Body language cues, eye contact patterns, facial expression analysis

Each modality MUST function independently. Degraded functionality in one modality
MUST NOT prevent operation of others.

**Rationale**: Comprehensive interview feedback requires analysis beyond just verbal content.
Non-verbal communication significantly impacts interview success.

### IV. Real-Time Feedback Loop

Processing latency from input capture to feedback display MUST NOT exceed:

- Voice transcription: 2 seconds
- Text analysis: 500 milliseconds
- Visual analysis: 1 second per frame batch

Feedback MUST be actionable and specific. Generic statements like "improve your
communication" are insufficient. Feedback MUST reference specific moments and
provide concrete suggestions.

**Rationale**: Effective learning requires immediate feedback correlation with actions.
Delayed feedback reduces retention and learning effectiveness.

### V. Privacy by Design

All processing MUST occur on-device using locally-hosted SLMs. The system MUST:

- Use quantized models optimized for consumer hardware
- Support CPU-only inference (GPU acceleration optional)
- Provide clear model provenance documentation
- Never fingerprint or track user behavior

Models MUST be sourced from reputable public repositories (Hugging Face, Ollama
registry) with permissive licenses compatible with local deployment.

**Rationale**: Privacy is non-negotiable for a tool handling sensitive interview data.
Users MUST trust that their practice sessions remain completely private.

### VI. Graceful Degradation

When system resources are constrained, the application MUST:

- Prioritize core functionality (recording, basic transcription) over advanced analysis
- Provide clear user feedback about reduced functionality
- Queue non-critical processing for later completion
- Never crash or lose data due to resource constraints

Minimum viable operation MUST be possible on hardware with 8GB RAM and no discrete GPU.

**Rationale**: Users have varying hardware capabilities. The application MUST provide
value across the spectrum from budget laptops to high-end workstations.

## Technical Constraints

### Supported SLM Categories

| Capability | Model Type | Example Models | Size Target |
|------------|------------|----------------|-------------|
| Speech-to-Text | Whisper variants | whisper.cpp, faster-whisper | <1GB |
| Text Analysis | Small LLMs | Phi-3, Llama-3.2, Qwen2.5 | <4GB |
| Visual Analysis | Vision models | YOLO, MediaPipe | <500MB |

Total model footprint SHOULD NOT exceed 8GB to ensure broad hardware compatibility.

### Data Formats

- Interview recordings: WebM (VP9 + Opus) or MP4 (H.264 + AAC)
- Transcripts: JSON with timestamps and speaker diarization
- Feedback reports: Markdown with embedded metrics
- Session data: SQLite database with encryption-at-rest option

### Platform Support

Primary targets (MUST support):
- macOS 12+ (Intel and Apple Silicon)
- Windows 10+ (x64)
- Linux (Ubuntu 22.04+, Fedora 38+)

Secondary targets (SHOULD support):
- iOS 16+ (limited feature set)
- Android 12+ (limited feature set)

## Development Standards

### Testing Requirements

- Unit tests MUST cover all feedback generation logic
- Integration tests MUST verify multimodal pipeline coordination
- Performance tests MUST validate latency requirements on reference hardware
- Privacy tests MUST verify no network egress during normal operation

### Code Organization

```text
src/
├── core/           # Platform-agnostic processing logic
├── models/         # SLM integration and inference
├── capture/        # Audio/video/text input handling
├── analysis/       # Modality-specific analyzers
├── feedback/       # Feedback generation and formatting
├── storage/        # Local data persistence
└── ui/             # User interface components

tests/
├── unit/
├── integration/
└── performance/
```

### Documentation Standards

- All public APIs MUST include usage examples
- Model download and setup MUST be documented step-by-step
- Hardware requirements MUST be clearly stated with benchmarks

## Governance

This constitution establishes the foundational principles for hotseat-ai development.
All feature specifications, implementation plans, and code reviews MUST verify
compliance with these principles.

### Amendment Process

1. Proposed amendments MUST be documented with rationale
2. Amendments affecting core principles require explicit justification
3. Breaking changes to principles require migration documentation
4. All amendments MUST update the version and amendment date

### Versioning Policy

- **MAJOR**: Removal or fundamental redefinition of a principle
- **MINOR**: Addition of new principles or significant expansion of existing ones
- **PATCH**: Clarifications, typo fixes, non-semantic refinements

### Compliance Review

Every pull request MUST include a constitution compliance check verifying:
- No network calls during normal operation (Principle I)
- Data remains local (Principle II)
- Processing pipelines are modular (Principle III)
- Latency budgets are maintained (Principle IV)
- Privacy guarantees are preserved (Principle V)
- Graceful degradation is implemented (Principle VI)

**Version**: 1.0.0 | **Ratified**: 2025-12-26 | **Last Amended**: 2025-12-26
