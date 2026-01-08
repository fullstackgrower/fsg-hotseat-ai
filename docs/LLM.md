# LLM Integration & Interview Flow

This document details how HotSeatAI uses Large Language Models (LLMs) to power the interview experience, including question generation, response analysis, and performance evaluation.

## Table of Contents

- [Overview](#overview)
- [AI Models](#ai-models)
- [Interview Engine](#interview-engine)
- [Question Generator](#question-generator)
- [Response Analysis](#response-analysis)
- [Prompt Engineering](#prompt-engineering)
- [Performance Optimization](#performance-optimization)

---

## Overview

HotSeatAI uses locally-running LLMs via Ollama to power all AI features:

| Feature | Model | Purpose |
|---------|-------|---------|
| Question Generation | Gemma 2 (9B) | Create interview questions |
| Response Analysis | Gemma 2 (9B) | Evaluate answer quality |
| Real-time Conversation | Qwen 2.5 (7B) | Follow-up questions, acknowledgments |
| Resume Optimization | Gemma 2 (9B) | ATS analysis, tailoring |
| STAR Analysis | Gemma 2 (9B) | Behavioral answer evaluation |

All AI processing happens locally. No data is sent to external services.

---

## AI Models

### Model Selection

HotSeatAI uses two LLM models optimized for different tasks. Choose based on your hardware:

#### Recommended Configuration (16GB+ RAM)

| Role | Model | Size | Response Time |
|------|-------|------|---------------|
| **Primary** | Gemma 2 (9B) | ~5 GB | ~3-5s |
| **Fast** | Qwen 2.5 (7B) | ~4 GB | ~1-2s |

```bash
ollama pull gemma2:9b && ollama pull qwen2.5:7b
```

#### Lightweight Configuration (8GB RAM)

| Role | Model | Size | Response Time |
|------|-------|------|---------------|
| **Primary** | Gemma 3 (4B) | ~3 GB | ~1-3s |
| **Fast** | Qwen 2.5 (3B) | ~2 GB | ~0.5-1s |

```bash
ollama pull gemma3:4b && ollama pull qwen2.5:3b
```

### Model Roles

#### Primary Model (Gemma)
- Question generation
- Answer evaluation
- Report generation
- Resume analysis

#### Fast Model (Qwen)
- Real-time acknowledgments
- Follow-up questions
- Quick conversation turns

### Model Configuration

```python
@dataclass
class LLMConfig:
    model_name: str = ""  # Set dynamically from model_manager
    base_url: str = "http://localhost:11434"
    temperature: float = 0.7
    max_tokens: int = 512
    timeout: float = 30.0
```

### Ollama Integration

HotSeatAI communicates with Ollama via its REST API:

```python
async def generate(self, prompt: str, system_prompt: str = None) -> LLMResponse:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{self.config.base_url}/api/generate",
            json={
                "model": self.config.model_name,
                "prompt": prompt,
                "system": system_prompt,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                }
            }
        )
```

---

## Interview Engine

The Interview Engine orchestrates the entire interview session, managing state transitions, coordinating with AI services, and handling user interactions.

### State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> GREETING: start()
    GREETING --> INTERVIEWER_INTRO: user responds
    INTERVIEWER_INTRO --> ASKING: intro complete

    state "Q&A Phase (loops until max questions)" as QA {
        ASKING --> LISTENING: TTS done
        LISTENING --> PROCESSING: user speaks
        PROCESSING --> RESPONDING: transcribed
        RESPONDING --> ASKING: next question
    }

    RESPONDING --> CANDIDATE_QUESTIONS: questions done
    CANDIDATE_QUESTIONS --> CLOSING: done
    CLOSING --> ENDED
    ENDED --> [*]
```

### States Explained

| State | Description | Next States |
|-------|-------------|-------------|
| `IDLE` | Engine initialized, waiting to start | `GREETING` |
| `GREETING` | Interviewer greets the candidate | `INTERVIEWER_INTRO` |
| `INTERVIEWER_INTRO` | Interviewer introduces themselves | `ASKING` |
| `ASKING` | Interviewer asks a question (TTS) | `LISTENING` |
| `LISTENING` | Waiting for user's voice response | `PROCESSING` |
| `PROCESSING` | Transcribing and analyzing response | `RESPONDING` |
| `RESPONDING` | Generating follow-up or acknowledgment | `ASKING` or `CANDIDATE_QUESTIONS` |
| `CANDIDATE_QUESTIONS` | User asks questions to interviewer | `CLOSING` |
| `CLOSING` | Interview wrap-up | `ENDED` |
| `ENDED` | Session complete | - |

### Interview Context

The engine maintains context throughout the session:

```python
@dataclass
class InterviewContext:
    session_id: str
    persona: InterviewerPersona
    job_description: Optional[str] = None
    resume_summary: Optional[str] = None
    questions_asked: list[str] = field(default_factory=list)
    answers_given: list[str] = field(default_factory=list)
    current_question: Optional[str] = None
    question_count: int = 0
    max_questions: int = 10
    jd_analysis: Optional[JDAnalysisResult] = None
    prepared_questions: list[InterviewQuestion] = field(default_factory=list)
```

### Event System

The engine emits events for the frontend to react to:

```python
@dataclass
class InterviewEvent:
    type: str  # e.g., "question", "feedback", "phase_change"
    timestamp: datetime
    data: dict[str, Any]
```

Event types include:
- `session_started` - Session initialized
- `phase_changed` - Interview phase transition
- `question_asked` - New question generated
- `transcription_complete` - User response transcribed
- `feedback_generated` - Answer feedback ready
- `session_ended` - Interview complete

---

## Question Generator

The Question Generator creates contextually relevant interview questions based on the job description, resume, and session context.

### Generation Flow

<p align="center">
  <img src="diagrams/question-generator-flow.svg" alt="Question Generator Flow" width="750">
</p>

### Question Types

HotSeatAI generates various question types, distributed based on configuration:

| Type | Default Weight | Description |
|------|----------------|-------------|
| `BEHAVIORAL` | 25% | STAR-method questions about past experiences |
| `TECHNICAL` | 20% | Role-specific technical knowledge |
| `SITUATIONAL` | 15% | Hypothetical scenarios |
| `EXPERIENCE` | 15% | Resume-based deep dives |
| `CULTURAL_FIT` | 10% | Values and team fit |
| `PROBLEM_SOLVING` | 15% | Analytical thinking |

Additional skill-based types when JD is provided:
- `DEPTH_VERIFICATION` - Probe matched skills
- `GAP_ASSESSMENT` - Explore skill gaps
- `RESUME_DEEP_DIVE` - Specific experience questions

### Question Structure

```python
@dataclass
class InterviewQuestion:
    question: str
    question_type: QuestionType
    difficulty: QuestionDifficulty  # EASY, MEDIUM, HARD
    topic: str
    follow_ups: list[str] = field(default_factory=list)
    evaluation_criteria: list[str] = field(default_factory=list)
    sample_answer_points: list[str] = field(default_factory=list)
    related_skills: list[str] = field(default_factory=list)
```

### Skill Match Integration

When a job description is provided:

1. **JD Analyzer** extracts required skills and qualifications
2. **Resume Parser** identifies candidate's skills and experiences
3. **Skill Match Analysis** compares requirements vs capabilities
4. **Gap Identification** highlights areas to probe

This enables targeted questions like:
- *"I see you have experience with React. Can you walk me through how you'd architect a complex state management solution?"* (depth verification)
- *"The role requires Kubernetes experience. While that's not on your resume, how would you approach learning container orchestration?"* (gap assessment)

---

## Response Analysis

After each answer, HotSeatAI analyzes the response across multiple dimensions.

### Analysis Flow

```mermaid
flowchart TB
    subgraph Input["SESSION DATA"]
        I1[Q&A Transcript]
        I2[Audio Recordings]
        I3[Video Snapshots]
        I4[Job Description]
        I5[Persona]
    end

    subgraph Analysis["PARALLEL ANALYSIS"]
        subgraph Answer["Answer Analysis - LLM"]
            A1[Per-Answer Scoring]
            A2["• Clarity 0-100
            • Technical Accuracy 0-100
            • Confidence 0-100
            • Relevance 0-100"]
        end

        subgraph Body["Body Language"]
            B1[MediaPipe Analysis]
            B2["• Eye Contact %
            • Posture Score
            • Facial Expressions
            • Movement Analysis"]
        end

        subgraph STAR["STAR Analysis - LLM"]
            S1[Behavioral Question Check]
            S2["• Situation Present?
            • Task Defined?
            • Actions Described?
            • Results Quantified?"]
        end
    end

    subgraph Agg["SCORE AGGREGATION"]
        AG1[Weighted Overall Score]
        AG2[Phase-by-Phase Breakdown]
        AG3[Percentile vs Benchmarks]
    end

    subgraph Output["OUTPUT: PerformanceReport"]
        O1["overall_score | category_scores | qa_details[]"]
        O2["star_analysis | body_language | improvements[]"]
    end

    Input --> Analysis
    A1 --> A2
    B1 --> B2
    S1 --> S2
    Analysis --> Agg
    Agg --> Output
```

### Scoring Dimensions

Each answer is scored on:

| Dimension | Weight | What It Measures |
|-----------|--------|------------------|
| **Clarity** | 25% | Structure, articulation, coherence |
| **Technical Accuracy** | 25% | Correctness of technical content |
| **Confidence** | 20% | Assertiveness, conviction |
| **Relevance** | 30% | Alignment with question asked |

### STAR Method Analysis

For behavioral questions, the engine evaluates STAR components:

```python
@dataclass
class STARComponent:
    present: bool
    score: int  # 0-100
    excerpt: str | None  # Quote from answer
    feedback: str

@dataclass
class STARQuestionAnalysis:
    question_number: int
    is_behavioral: bool
    situation: STARComponent
    task: STARComponent
    action: STARComponent
    result: STARComponent
    star_complete: bool
    overall_star_score: int
    improvement_suggestion: str
```

### Body Language Analysis

MediaPipe (running in the browser) analyzes:

- **Eye Contact**: Percentage of time looking at camera
- **Posture**: Body positioning and stability
- **Facial Expressions**: Engagement, confidence indicators
- **Gestures**: Hand movements and their appropriateness

### Final Report Generation

The ReportGenerator aggregates all analysis into a comprehensive report:

```python
class PerformanceReport:
    overall_score: float
    clarity_score: float
    technical_accuracy_score: float
    confidence_score: float
    relevance_score: float
    communication_score: float
    problem_solving_score: float
    leadership_score: float
    qa_details: list[QADetail]
    star_analysis: STARAnalysis
    body_language_summary: BodyLanguageSummary
    improvement_areas: list[str]
    strengths: list[str]
    benchmark_comparison: dict  # Percentile vs role
```

---

## Prompt Engineering

HotSeatAI uses carefully crafted prompts organized by function:

### Prompt Organization

```
backend/src/prompts/
├── __init__.py
├── question_generation.py   # Question creation prompts
├── response_analysis.py     # Answer evaluation prompts
├── conversation.py          # Real-time dialogue prompts
├── grading.py              # Scoring rubrics
└── resume_optimization.py   # Resume analysis prompts
```

### Question Generation Prompt Example

```python
QUESTION_GENERATION_PROMPT = """
You are an experienced interviewer conducting a {interview_type} interview
for a {role} position.

Context:
- Candidate: {candidate_name}
- Experience Level: {experience_level}
- Job Requirements: {requirements}
- Skills Match: {skill_match}
- Previous Questions: {previous_questions}

Generate the next interview question. Requirements:
1. Question type: {question_type}
2. Difficulty: {difficulty}
3. Focus area: {topic}
4. Avoid repeating topics already covered

Return JSON:
{{
    "question": "Your question here",
    "follow_ups": ["Follow-up 1", "Follow-up 2"],
    "evaluation_criteria": ["What to look for in the answer"],
    "topic": "Main topic"
}}
"""
```

### Response Analysis Prompt Example

```python
RESPONSE_ANALYSIS_PROMPT = """
Evaluate this interview answer:

Question: {question}
Answer: {answer}

Score each dimension (0-100):
1. Clarity - Is the answer well-structured and articulate?
2. Technical Accuracy - Are technical details correct?
3. Confidence - Does the candidate sound confident?
4. Relevance - Does the answer address the question?

Provide specific, actionable feedback.

Return JSON:
{{
    "scores": {{
        "clarity": 0-100,
        "technical_accuracy": 0-100,
        "confidence": 0-100,
        "relevance": 0-100
    }},
    "feedback": "Overall feedback",
    "suggestion": "One specific improvement"
}}
"""
```

### Robust JSON Parsing

LLM outputs can be inconsistent. HotSeatAI uses robust parsing:

```python
def _robust_json_parse(text: str) -> Optional[dict]:
    """
    Handles:
    - Markdown code blocks
    - Trailing commas
    - Unterminated strings
    - Incomplete JSON
    - Control characters
    """
    # Strip markdown code blocks
    if text.startswith("```json"):
        text = text[7:]
    # ... additional cleanup

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Fallback: extract specific fields with regex
        pass
```

---

## Performance Optimization

### Response Caching

Frequently used prompts are cached to reduce LLM calls:

```python
class ResponseCache:
    def __init__(self, ttl_seconds: int = 3600, max_size: int = 100):
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._cache: dict[str, CacheEntry] = {}
```

Cache is used for:
- Intro questions (same persona/role combination)
- Common acknowledgments
- Standard greetings

### Parallel Processing

Where possible, operations run in parallel:

```python
async def prepare_session(self):
    # Prepare multiple elements concurrently
    await asyncio.gather(
        self._generate_intro_question(),
        self._prepare_interviewer_intro(),
        self._pregenerate_initial_questions(),
    )
```

### Streaming Responses

For real-time feel, LLM responses can stream:

```python
async def generate_stream(self, prompt: str) -> AsyncGenerator[str, None]:
    async with httpx.AsyncClient() as client:
        async with client.stream("POST", url, json=payload) as response:
            async for chunk in response.aiter_lines():
                data = json.loads(chunk)
                if "response" in data:
                    yield data["response"]
```

### Model Switching

For time-sensitive operations, the fast model is used:

```python
async def generate_acknowledgment(self, answer: str) -> str:
    # Use fast model for quick responses
    with model_manager.use_fast_model():
        return await self.llm.generate(
            prompt=f"Acknowledge this answer briefly: {answer}"
        )
```

---

## See Also

- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture overview
- [QUICK-START.md](QUICK-START.md) - Getting started guide
- [backend/src/prompts/](../backend/src/prompts/) - Full prompt implementations
