# Research: AI Interview Practice Simulator

**Date**: 2025-12-26
**Branch**: `001-interview-simulator`

## Executive Summary

This document captures research findings for key technical decisions in the hotseat-ai interview practice application. All decisions prioritize offline operation, CPU-only inference, and permissive licensing.

---

## 1. Speech-to-Text (STT)

### Decision: whisper.cpp (small model)

**Rationale**: Best accuracy-to-size ratio for interview transcription where quality matters. The small model (466 MB) achieves ~3-4% Word Error Rate while meeting the <2s latency requirement on modern CPUs.

### Alternatives Considered

| Solution | Size | WER | CPU Latency | License | Verdict |
|----------|------|-----|-------------|---------|---------|
| **whisper.cpp (small)** | 466 MB | 3-4% | <2s | MIT | Selected |
| whisper.cpp (base) | 142 MB | 4-5% | <1s | MIT | Fallback option |
| faster-whisper | ~500 MB | 3-4% | ~2s | MIT | Python-based, harder to embed |
| Vosk | 50 MB | 10-15% | <1s | Apache 2.0 | Poor accuracy with accents/noise |

### Implementation Notes

- Use whisper.cpp C++ library for embedding
- Enable AVX2/NEON acceleration for best performance
- Apple Silicon achieves ~0.3s for 11s of audio
- Models downloadable from Hugging Face without registration

---

## 2. Text Analysis / LLM

### Decision: Qwen2.5-3B-Instruct (GGUF Q4 quantized)

**Rationale**: Best combination of instruction-following quality, permissive licensing (Apache 2.0), and reasonable size (~2GB). Excellent for interview Q&A generation and response analysis.

### Alternatives Considered

| Model | Size (Q4) | License | Context | Verdict |
|-------|-----------|---------|---------|---------|
| **Qwen2.5-3B** | ~2 GB | Apache 2.0 | 128K | Selected - best license + quality |
| Phi-3-mini | ~2.5 GB | MIT | 128K | Good alternative, higher RAM |
| Llama 3.2-3B | ~2 GB | Community | 128K | License restricts commercial use |
| Mistral-7B | ~4 GB | Apache 2.0 | 32K | Exceeds size target |

### Implementation Notes

- Use llama.cpp or Ollama for inference
- Q4_K_M quantization: 75% memory reduction, 95%+ quality retention
- Expected: 8-15 tokens/second on modern CPUs
- Response time <500ms for short prompts achievable

---

## 3. Vision / Body Language Analysis

### Decision: MediaPipe (Pose + Face + Hands)

**Rationale**: Only solution meeting all requirements: <500MB, real-time on CPU, offline, Apache 2.0 license. Provides comprehensive body language analysis including eye contact via iris tracking.

### Alternatives Considered

| Framework | Size | CPU FPS | License | Verdict |
|-----------|------|---------|---------|---------|
| **MediaPipe** | <50 MB | 16-18 | Apache 2.0 | Selected - CPU optimized |
| YOLO Pose | 20-40 MB | 4-5 | AGPL-3.0 | Copyleft license issue |
| OpenPose | 200+ MB | Poor | Non-commercial | License prohibitive |

### Capabilities for Interview Feedback

- **Pose Landmarker**: 33 keypoints for posture/hand movement
- **Face Landmarker**: 478 points including iris for eye contact
- **Hand Landmarker**: 21 keypoints per hand for gesture detection

### Eye Contact Detection Approach

1. Extract iris landmarks (469-472, 474-477)
2. Compute gaze vector from iris position
3. Calculate deviation from camera center
4. Apply threshold for "looking at camera" classification

---

## 4. Text-to-Speech (TTS)

### Decision: Piper TTS (medium quality voices)

**Rationale**: Best balance of voice naturalness and CPU performance. Real-time factor ~0.2 on modern CPUs, MIT license, multiple male/female voices available.

### Alternatives Considered

| Solution | Quality | Size | CPU Latency | License | Verdict |
|----------|---------|------|-------------|---------|---------|
| **Piper TTS** | Natural | 30-60 MB | <500ms | MIT | Selected |
| Coqui VITS | Natural | 100-500 MB | ~1s | MPL 2.0 | Slower on CPU |
| XTTS | Excellent | 1.5-2 GB | Needs GPU | Non-commercial | Doesn't meet requirements |
| eSpeak-ng | Robotic | 13 MB | <50ms | GPL 3.0 | Poor quality |
| Edge TTS | N/A | N/A | N/A | Cloud-only | Not offline capable |

### Recommended Voices

- **Female persona**: en_US-amy-medium (~40 MB)
- **Male persona**: en_US-joe-medium (~40 MB)
- Use voices trained on libritts/vctk datasets for CC BY 4.0 licensing

---

## 5. Application Packaging

### Decision: Tauri + Python Sidecar (primary), Docker (fallback)

**Rationale**: Smallest bundle size (~40-60 MB) using native WebView, built-in auto-update, cross-platform support including future mobile. Docker provides reliable fallback for users who prefer containerized deployment.

### Alternatives Considered

| Approach | Bundle Size | Complexity | Auto-update | Verdict |
|----------|-------------|------------|-------------|---------|
| **Tauri + Python** | 40-60 MB | High | Built-in | Selected - smallest size |
| Electron + Python | 150-200 MB | Medium | Built-in | Too large |
| pywebview + PyInstaller | 30-70 MB | Low | Manual | Fallback for simple deployment |
| Neutralino | 35-55 MB | Medium | Limited | Less mature ecosystem |

### Architecture

```
hotseat-ai/
├── Tauri Shell (2-5 MB)
│   └── React Frontend (bundled)
├── Python Backend (PyInstaller sidecar, 30-50 MB)
│   ├── FastAPI server
│   ├── whisper.cpp bindings
│   ├── Ollama/llama.cpp integration
│   └── MediaPipe processing
└── AI Models
    └── Downloaded on first run with progress UI
```

### Code Signing Requirements

**macOS**:
- Apple Developer Account ($99/year)
- Code signing + notarization required
- Include Gatekeeper instructions in PDF guide

**Windows**:
- EV Certificate recommended ($600-700/year) for instant SmartScreen reputation
- OR OV Certificate ($400-500/year) builds reputation over time
- Include SmartScreen bypass instructions in PDF guide

---

## 6. Model Download Strategy

### Decision: Download on First Run with Progress UI

**Rationale**: Total model footprint (~5-6 GB) is too large to embed in binary. Following patterns from LM Studio and Jan.ai for user-friendly first-run experience.

### Model Sizes

| Model | Size | Download Time (50 Mbps) |
|-------|------|------------------------|
| whisper.cpp small | 466 MB | ~1 min |
| Qwen2.5-3B Q4 | 2 GB | ~5 min |
| Piper voices (2) | 80 MB | <30 sec |
| MediaPipe | Bundled | N/A |
| **Total** | ~2.5 GB | ~7 min |

### Implementation

1. Show storage requirements upfront before download
2. Display per-model progress with ETA
3. Support download resume on interruption
4. Verify integrity via SHA256 checksums
5. Store in user-configurable directory (default: app data folder)

---

## 7. Data Storage

### Decision: SQLite + Filesystem

**Rationale**: SQLite for structured data (profiles, sessions, reports), filesystem for binary data (recordings, snapshots). Both work offline and are easily portable.

### Storage Structure

```
~/HotSeatAI/                      # Default location (configurable)
├── hotseat.db                    # SQLite database
├── models/                       # Downloaded AI models
│   ├── whisper-small.bin
│   ├── qwen2.5-3b-q4.gguf
│   └── piper-voices/
└── profiles/
    └── {profile-name}/
        └── sessions/
            └── {YYYY-MM-DD_HHMMSS}/
                ├── audio.webm
                ├── snapshots/
                ├── transcript.json
                └── report.md
```

---

## Final Technology Stack

| Component | Technology | Size/Footprint |
|-----------|------------|----------------|
| Frontend | Vite + React 18 | ~2 MB (bundled) |
| Backend | Python 3.11 + FastAPI | ~30 MB (sidecar) |
| STT | whisper.cpp (small) | 466 MB |
| LLM | Qwen2.5-3B-Instruct Q4 | 2 GB |
| TTS | Piper TTS | 80 MB (2 voices) |
| Vision | MediaPipe | <50 MB |
| Storage | SQLite + filesystem | N/A |
| Packaging | Tauri + Docker | 40-60 MB (app only) |

**Total Model Download**: ~2.5 GB
**Total App Size**: ~40-60 MB (excluding models)
**RAM Requirement**: 6-8 GB (with models loaded)

---

## Constitution Compliance Verification

| Principle | Requirement | Status |
|-----------|-------------|--------|
| I. Offline-First | All models run locally | ✅ Verified |
| II. Local Data Sovereignty | SQLite + filesystem storage | ✅ Verified |
| III. Multimodal Processing | whisper + Qwen + MediaPipe independent | ✅ Verified |
| IV. Real-Time Feedback | <2s STT, <500ms LLM, <1s vision | ✅ Verified |
| V. Privacy by Design | No network calls after setup | ✅ Verified |
| VI. Graceful Degradation | CPU-only, 8GB RAM minimum | ✅ Verified |
