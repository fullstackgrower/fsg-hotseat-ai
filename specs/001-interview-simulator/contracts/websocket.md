# WebSocket API: Real-Time Interview Session

**Endpoint**: `ws://localhost:8000/ws/session/{sessionId}`

## Overview

The WebSocket connection provides real-time bidirectional communication during an interview session. It handles:

- Live audio streaming and transcription
- AI-generated questions and follow-ups
- Session state updates
- Video snapshot notifications

## Connection Flow

```
1. Client connects: ws://localhost:8000/ws/session/{sessionId}
2. Server sends: SESSION_STATE (current state)
3. Client sends: AUDIO_CHUNK (continuous during session)
4. Server sends: TRANSCRIPTION (as speech is processed)
5. Server sends: QUESTION (when AI generates question)
6. Client sends: CONTROL (pause/resume/next/stop)
7. Server sends: SESSION_END (when session completes)
8. Connection closes
```

## Message Format

All messages are JSON with the following structure:

```json
{
  "type": "MESSAGE_TYPE",
  "timestamp": 1735228800000,
  "payload": { ... }
}
```

## Client → Server Messages

### AUDIO_CHUNK

Send audio data for transcription.

```json
{
  "type": "AUDIO_CHUNK",
  "timestamp": 1735228800000,
  "payload": {
    "data": "<base64-encoded-audio>",
    "format": "webm",
    "sampleRate": 16000,
    "channels": 1,
    "durationMs": 500
  }
}
```

**Notes**:
- Send chunks every 500ms for optimal latency
- WebM Opus or raw PCM formats supported
- 16kHz sample rate recommended for whisper.cpp

### VIDEO_FRAME

Send video frame for analysis (if real-time analysis enabled).

```json
{
  "type": "VIDEO_FRAME",
  "timestamp": 1735228800000,
  "payload": {
    "data": "<base64-encoded-jpeg>",
    "width": 640,
    "height": 480
  }
}
```

**Notes**:
- Send every 5-10 seconds (configurable)
- JPEG format, 480p or lower resolution
- Optional: server may request frames via REQUEST_FRAME

### CONTROL

Session control commands.

```json
{
  "type": "CONTROL",
  "timestamp": 1735228800000,
  "payload": {
    "action": "next_question"
  }
}
```

**Actions**:
- `pause` - Pause session timer and recording
- `resume` - Resume from pause
- `next_question` - Request next question (FR-013)
- `stop` - End session (FR-014)
- `skip_greeting` - Skip to Q&A phase

### CANDIDATE_RESPONSE

Signal that candidate has finished responding (silence detection fallback).

```json
{
  "type": "CANDIDATE_RESPONSE",
  "timestamp": 1735228800000,
  "payload": {
    "endOfResponse": true
  }
}
```

## Server → Client Messages

### SESSION_STATE

Current session state (sent on connect and after state changes).

```json
{
  "type": "SESSION_STATE",
  "timestamp": 1735228800000,
  "payload": {
    "sessionId": "uuid",
    "status": "active",
    "phase": "qa",
    "elapsedSeconds": 120,
    "remainingSeconds": 1680,
    "currentQuestion": "Tell me about a challenging project you led.",
    "questionNumber": 3,
    "totalQuestions": 10,
    "persona": {
      "name": "Jessica Chen",
      "role": "Senior Director of Engineering"
    }
  }
}
```

### TRANSCRIPTION

Real-time speech-to-text result.

```json
{
  "type": "TRANSCRIPTION",
  "timestamp": 1735228800000,
  "payload": {
    "text": "I led a team of five engineers to build...",
    "isFinal": false,
    "confidence": 0.92,
    "startMs": 120000,
    "endMs": 125000,
    "speaker": "candidate"
  }
}
```

**Notes**:
- `isFinal: false` = partial/streaming result
- `isFinal: true` = complete utterance
- Latency target: <2 seconds (FR-019)

### QUESTION

AI-generated interview question.

```json
{
  "type": "QUESTION",
  "timestamp": 1735228800000,
  "payload": {
    "text": "Can you tell me more about the technical challenges you faced?",
    "questionNumber": 4,
    "isFollowUp": true,
    "category": "technical",
    "audioUrl": "/api/v1/audio/question-4.wav"
  }
}
```

**Notes**:
- `audioUrl` points to TTS-generated audio file
- `isFollowUp: true` = generated based on candidate's last response (FR-020)
- Client should play audio and display text

### QUESTION_AUDIO

Pre-generated TTS audio for the question (alternative to audioUrl).

```json
{
  "type": "QUESTION_AUDIO",
  "timestamp": 1735228800000,
  "payload": {
    "questionNumber": 4,
    "audioData": "<base64-encoded-wav>",
    "durationMs": 3500
  }
}
```

### PHASE_CHANGE

Interview phase transition.

```json
{
  "type": "PHASE_CHANGE",
  "timestamp": 1735228800000,
  "payload": {
    "previousPhase": "greeting",
    "newPhase": "qa",
    "message": "Great, let's move on to some questions about your experience."
  }
}
```

### VIDEO_ANALYSIS

Body language analysis result (periodic).

```json
{
  "type": "VIDEO_ANALYSIS",
  "timestamp": 1735228800000,
  "payload": {
    "frameTimestampMs": 120000,
    "eyeContact": true,
    "gazeDeviationDegrees": 3.2,
    "headPose": {
      "pitch": -1.5,
      "yaw": 2.0,
      "roll": 0.5
    },
    "handVisibility": "both",
    "confidence": 0.95
  }
}
```

### WARNING

System warning (e.g., microphone issue, low disk space).

```json
{
  "type": "WARNING",
  "timestamp": 1735228800000,
  "payload": {
    "code": "MICROPHONE_MUTED",
    "message": "No audio detected. Please check your microphone.",
    "severity": "high"
  }
}
```

**Warning Codes**:
- `MICROPHONE_MUTED` - No audio input detected
- `MICROPHONE_DISCONNECTED` - Device disconnected
- `LOW_DISK_SPACE` - <1GB available
- `HIGH_LATENCY` - Processing delays detected
- `VIDEO_UNAVAILABLE` - Camera access lost

### SESSION_END

Session completed.

```json
{
  "type": "SESSION_END",
  "timestamp": 1735228800000,
  "payload": {
    "reason": "completed",
    "totalDurationSeconds": 1800,
    "questionCount": 12,
    "reportGenerating": true,
    "estimatedReportSeconds": 25
  }
}
```

**Reasons**:
- `completed` - Timer ended or user stopped
- `abandoned` - Connection lost
- `error` - System error

### ERROR

Error message.

```json
{
  "type": "ERROR",
  "timestamp": 1735228800000,
  "payload": {
    "code": "TRANSCRIPTION_FAILED",
    "message": "Speech recognition temporarily unavailable",
    "recoverable": true
  }
}
```

## Connection Lifecycle

### Reconnection

If connection drops during active session:

1. Client reconnects within 30 seconds
2. Server sends `SESSION_STATE` with current state
3. Session resumes from pause state
4. Recording gap noted in transcript

### Auto-Save

Server auto-saves session state every 30 seconds (per edge case requirement):

- Transcript entries
- Video snapshots
- Session metadata

### Timeout

- Idle timeout: 5 minutes of no audio
- Pause timeout: 10 minutes
- Connection timeout: 30 seconds

## Example Session Flow

```
Client                              Server
   |                                   |
   |-- CONNECT -----------------------→|
   |←-- SESSION_STATE (greeting) ------|
   |←-- QUESTION (greeting) -----------|
   |←-- QUESTION_AUDIO ----------------|
   |                                   |
   |-- AUDIO_CHUNK ------------------→|
   |-- AUDIO_CHUNK ------------------→|
   |←-- TRANSCRIPTION (partial) ------|
   |-- AUDIO_CHUNK ------------------→|
   |←-- TRANSCRIPTION (final) --------|
   |                                   |
   |←-- PHASE_CHANGE (qa) ------------|
   |←-- QUESTION (Q1) -----------------|
   |←-- QUESTION_AUDIO ----------------|
   |                                   |
   |-- AUDIO_CHUNK ------------------→|
   |-- VIDEO_FRAME ------------------→|
   |←-- TRANSCRIPTION ----------------|
   |←-- VIDEO_ANALYSIS ----------------|
   |                                   |
   |←-- QUESTION (follow-up) ----------|
   |                                   |
   |-- CONTROL (next_question) ------→|
   |←-- QUESTION (Q2) -----------------|
   |                                   |
   |-- CONTROL (stop) ---------------→|
   |←-- SESSION_END -------------------|
   |                                   |
   X-- DISCONNECT                      |
```

## Error Handling

### Client-Side

1. Buffer audio chunks if send fails
2. Reconnect with exponential backoff
3. Show warning UI for recoverable errors
4. Trigger local save on connection loss

### Server-Side

1. Queue transcription results during client reconnect
2. Maintain session state in memory + periodic disk save
3. Graceful degradation if AI models overloaded
