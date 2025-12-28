# Data Model: AI Interview Practice Simulator

**Date**: 2025-12-26
**Branch**: `001-interview-simulator`

## Overview

This document defines the data model for hotseat-ai. All data is stored locally using SQLite for structured data and the filesystem for binary assets (recordings, snapshots).

---

## Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────────┐
│   UserProfile   │       │  InterviewerPersona │
├─────────────────┤       ├─────────────────────┤
│ id (PK)         │       │ id (PK)             │
│ name            │       │ name                │
│ resume_text     │       │ gender              │
│ resume_skills   │       │ role                │
│ preferences     │       │ avatar_path         │
│ storage_path    │       │ voice_model         │
│ created_at      │       │ created_at          │
│ updated_at      │       │ profile_id (FK)     │
└────────┬────────┘       └──────────┬──────────┘
         │                           │
         │ 1:N                       │ 1:N
         ▼                           ▼
┌─────────────────────────────────────────────┐
│              InterviewSession               │
├─────────────────────────────────────────────┤
│ id (PK)                                     │
│ profile_id (FK)                             │
│ persona_id (FK)                             │
│ job_description_id (FK, nullable)           │
│ session_folder                              │
│ duration_minutes                            │
│ actual_duration_seconds                     │
│ phase (greeting/qa/closing/completed)       │
│ status (active/paused/completed/abandoned)  │
│ audio_path                                  │
│ started_at                                  │
│ ended_at                                    │
│ created_at                                  │
└────────┬────────────────────────────────────┘
         │
         │ 1:1
         ▼
┌─────────────────────────────────────────────┐
│            PerformanceReport                │
├─────────────────────────────────────────────┤
│ id (PK)                                     │
│ session_id (FK, unique)                     │
│ overall_score                               │
│ clarity_score                               │
│ technical_accuracy_score                    │
│ confidence_score                            │
│ relevance_score                             │
│ feedback_items (JSON)                       │
│ nonverbal_feedback (JSON, nullable)         │
│ recommendations (JSON)                      │
│ generated_at                                │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│              JobDescription                 │
├─────────────────────────────────────────────┤
│ id (PK)                                     │
│ profile_id (FK)                             │
│ raw_text                                    │
│ title                                       │
│ company (nullable)                          │
│ seniority_level                             │
│ extracted_requirements (JSON)               │
│ key_skills (JSON)                           │
│ question_themes (JSON)                      │
│ created_at                                  │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│              SessionTranscript              │
├─────────────────────────────────────────────┤
│ id (PK)                                     │
│ session_id (FK)                             │
│ entries (JSON array)                        │
│ created_at                                  │
│ updated_at                                  │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│              VideoSnapshot                  │
├─────────────────────────────────────────────┤
│ id (PK)                                     │
│ session_id (FK)                             │
│ timestamp_ms                                │
│ file_path                                   │
│ analysis_result (JSON, nullable)            │
│ created_at                                  │
└─────────────────────────────────────────────┘
```

---

## Entity Definitions

### UserProfile

Represents a candidate practicing interviews. Multiple profiles can exist per installation.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| name | VARCHAR(100) | NOT NULL, UNIQUE | Display name for profile selection |
| resume_text | TEXT | NULLABLE | Raw resume text if uploaded |
| resume_skills | JSON | NULLABLE | Extracted skills array from resume |
| preferences | JSON | NOT NULL, DEFAULT '{}' | User preferences (duration, theme, etc.) |
| storage_path | VARCHAR(500) | NOT NULL | Custom storage location if set |
| created_at | TIMESTAMP | NOT NULL | Profile creation time |
| updated_at | TIMESTAMP | NOT NULL | Last modification time |

**Preferences JSON Schema:**
```json
{
  "default_duration_minutes": 30,
  "default_persona_id": "uuid",
  "video_enabled": true,
  "theme": "light",
  "auto_save_interval_seconds": 30
}
```

---

### InterviewerPersona

Configurable representation of the interviewer.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| name | VARCHAR(100) | NOT NULL | Interviewer display name |
| gender | ENUM | NOT NULL | 'male', 'female', 'neutral' |
| role | VARCHAR(200) | NOT NULL | Professional title (e.g., "Sr. VP of Engineering") |
| avatar_path | VARCHAR(500) | NULLABLE | Path to avatar image |
| voice_model | VARCHAR(100) | NOT NULL | Piper TTS voice model name |
| created_at | TIMESTAMP | NOT NULL | Creation time |
| profile_id | UUID | FK → UserProfile | Owning profile |

**Default Personas (seeded):**
- "Jessica Chen" / female / "Senior Director of Engineering" / en_US-amy-medium
- "Michael Torres" / male / "VP of Product" / en_US-joe-medium
- "Sarah Johnson" / female / "HR Manager" / en_US-amy-medium

---

### InterviewSession

A single practice interview instance.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| profile_id | UUID | FK → UserProfile, NOT NULL | Owning profile |
| persona_id | UUID | FK → InterviewerPersona, NOT NULL | Selected interviewer |
| job_description_id | UUID | FK → JobDescription, NULLABLE | Associated JD if provided |
| session_folder | VARCHAR(500) | NOT NULL | Folder name (timestamp format) |
| duration_minutes | INTEGER | NOT NULL | Configured duration |
| actual_duration_seconds | INTEGER | NULLABLE | Actual elapsed time |
| phase | ENUM | NOT NULL, DEFAULT 'greeting' | 'greeting', 'qa', 'closing', 'completed' |
| status | ENUM | NOT NULL, DEFAULT 'active' | 'active', 'paused', 'completed', 'abandoned' |
| audio_path | VARCHAR(500) | NULLABLE | Path to session recording |
| started_at | TIMESTAMP | NOT NULL | Session start time |
| ended_at | TIMESTAMP | NULLABLE | Session end time |
| created_at | TIMESTAMP | NOT NULL | Record creation time |

**State Transitions:**
```
active → paused → active (resume)
active → completed (normal end)
active → abandoned (browser close without save)
paused → abandoned (timeout)
```

---

### PerformanceReport

Analysis results for a completed session.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| session_id | UUID | FK → InterviewSession, UNIQUE | One report per session |
| overall_score | INTEGER | NOT NULL, CHECK 0-100 | Overall percentage score |
| clarity_score | INTEGER | NOT NULL, CHECK 0-100 | Response clarity subscore |
| technical_accuracy_score | INTEGER | NOT NULL, CHECK 0-100 | Technical accuracy subscore |
| confidence_score | INTEGER | NOT NULL, CHECK 0-100 | Confidence/delivery subscore |
| relevance_score | INTEGER | NOT NULL, CHECK 0-100 | Relevance to JD subscore |
| feedback_items | JSON | NOT NULL | Array of feedback items |
| nonverbal_feedback | JSON | NULLABLE | Body language analysis |
| recommendations | JSON | NOT NULL | Improvement suggestions |
| generated_at | TIMESTAMP | NOT NULL | Report generation time |

**feedback_items JSON Schema:**
```json
[
  {
    "timestamp_ms": 45000,
    "question": "Tell me about yourself",
    "response_excerpt": "I have 5 years of experience...",
    "category": "clarity",
    "score": 75,
    "feedback": "Good structure but could be more concise. Consider the 2-minute rule.",
    "suggestion": "Lead with your most relevant achievement for this role."
  }
]
```

**nonverbal_feedback JSON Schema:**
```json
{
  "eye_contact_percentage": 72,
  "observations": [
    {
      "timestamp_ms": 120000,
      "type": "eye_contact",
      "finding": "Looked away for 8 seconds",
      "suggestion": "Practice maintaining eye contact when thinking"
    }
  ],
  "posture_notes": "Generally good, slight slouching detected at 5:30"
}
```

---

### JobDescription

Analyzed job posting text.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| profile_id | UUID | FK → UserProfile, NOT NULL | Owning profile |
| raw_text | TEXT | NOT NULL | Original pasted JD text |
| title | VARCHAR(200) | NULLABLE | Extracted job title |
| company | VARCHAR(200) | NULLABLE | Extracted company name |
| seniority_level | ENUM | NULLABLE | 'entry', 'mid', 'senior', 'lead', 'executive' |
| extracted_requirements | JSON | NOT NULL | Parsed requirements |
| key_skills | JSON | NOT NULL | Identified skill keywords |
| question_themes | JSON | NOT NULL | Generated question categories |
| created_at | TIMESTAMP | NOT NULL | Creation time |

**extracted_requirements JSON Schema:**
```json
{
  "required": ["5+ years Python", "distributed systems experience"],
  "preferred": ["AWS certification", "Kubernetes"],
  "responsibilities": ["Lead team of 5 engineers", "Design system architecture"]
}
```

---

### SessionTranscript

Timestamped transcript of interview Q&A.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| session_id | UUID | FK → InterviewSession, NOT NULL | Parent session |
| entries | JSON | NOT NULL | Array of transcript entries |
| created_at | TIMESTAMP | NOT NULL | Creation time |
| updated_at | TIMESTAMP | NOT NULL | Last update time |

**entries JSON Schema:**
```json
[
  {
    "timestamp_ms": 0,
    "speaker": "interviewer",
    "text": "Hi, thank you for joining us today. Let's start with a brief introduction.",
    "phase": "greeting"
  },
  {
    "timestamp_ms": 5000,
    "speaker": "candidate",
    "text": "Thank you for having me. I'm excited to be here...",
    "phase": "greeting",
    "confidence_indicators": {
      "filler_words": 2,
      "pace_wpm": 145
    }
  }
]
```

---

### VideoSnapshot

Periodic video captures for body language analysis.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK | Unique identifier |
| session_id | UUID | FK → InterviewSession, NOT NULL | Parent session |
| timestamp_ms | INTEGER | NOT NULL | Capture timestamp in session |
| file_path | VARCHAR(500) | NOT NULL | Path to snapshot image |
| analysis_result | JSON | NULLABLE | MediaPipe analysis output |
| created_at | TIMESTAMP | NOT NULL | Capture time |

**analysis_result JSON Schema:**
```json
{
  "eye_contact": true,
  "gaze_deviation_degrees": 5.2,
  "head_pose": {
    "pitch": -2.1,
    "yaw": 3.5,
    "roll": 0.8
  },
  "hand_visibility": "both",
  "hand_movement_intensity": "low"
}
```

---

## Filesystem Structure

```
{storage_path}/                          # User-configurable, default: ~/.hotseat-ai
├── hotseat.db                           # SQLite database
├── models/                              # Downloaded AI models
│   ├── whisper-small.bin
│   ├── qwen2.5-3b-q4.gguf
│   └── piper-voices/
│       ├── en_US-amy-medium.onnx
│       └── en_US-joe-medium.onnx
└── profiles/
    └── {profile-name}/
        ├── avatars/                     # Custom persona avatars
        │   └── custom-interviewer.png
        ├── resumes/                     # Uploaded resume files
        │   └── resume.pdf
        └── sessions/
            └── {YYYY-MM-DD_HHMMSS}/     # Session folder (FR-033)
                ├── audio.webm           # Full session recording
                ├── transcript.json      # Cached transcript export
                ├── report.md            # Generated report (markdown)
                ├── report.pdf           # Exported PDF (if generated)
                └── snapshots/           # Video snapshots
                    ├── 000000.jpg       # Timestamp-named (ms)
                    ├── 005000.jpg
                    └── 010000.jpg
```

---

## Indexes

```sql
-- Performance indexes
CREATE INDEX idx_sessions_profile ON interview_sessions(profile_id);
CREATE INDEX idx_sessions_status ON interview_sessions(status);
CREATE INDEX idx_reports_session ON performance_reports(session_id);
CREATE INDEX idx_transcripts_session ON session_transcripts(session_id);
CREATE INDEX idx_snapshots_session ON video_snapshots(session_id);
CREATE INDEX idx_job_descriptions_profile ON job_descriptions(profile_id);

-- Unique constraints
CREATE UNIQUE INDEX idx_profiles_name ON user_profiles(name);
CREATE UNIQUE INDEX idx_reports_session_unique ON performance_reports(session_id);
```

---

## Data Validation Rules

### UserProfile
- `name`: 1-100 characters, alphanumeric with spaces/hyphens
- `storage_path`: Must be writable directory if custom

### InterviewSession
- `duration_minutes`: 5-60 (per FR-004)
- `session_folder`: Format `YYYY-MM-DD_HHMMSS` (per FR-033)

### PerformanceReport
- All scores: 0-100 inclusive (per clarification: 1-100 percentage scale)
- `feedback_items`: Non-empty array for completed sessions

### VideoSnapshot
- `timestamp_ms`: Non-negative, <= session duration
- Capture interval: 5000-10000ms (per US4 acceptance scenario)

---

## Migration Strategy

Initial schema creation via SQLAlchemy/Alembic migrations:

1. `001_initial_schema.py` - Create all tables
2. `002_seed_default_personas.py` - Insert default interviewer personas
3. Future migrations for schema evolution

Data export format for profile portability: JSON + folder archive.
