"""Shared pytest fixtures for HotSeat AI tests."""

import uuid
from dataclasses import dataclass

import pytest

# =============================================================================
# Mock LLM Service
# =============================================================================


@dataclass
class MockLLMResponse:
    """Mock response from LLM."""

    text: str
    model: str = "mock-model"
    tokens_used: int = 100
    latency_ms: float = 50.0


class MockLLMService:
    """Mock LLMService for testing without actual AI calls."""

    def __init__(self):
        self._generate_response = "This is a mock LLM response."
        self._generate_json_response = {}
        self._is_available = True

    def set_response(self, text: str) -> None:
        """Configure the text response for generate()."""
        self._generate_response = text

    def set_json_response(self, data: dict) -> None:
        """Configure the response for generate_json()."""
        self._generate_json_response = data

    def is_available(self) -> bool:
        """Check if service is available."""
        return self._is_available

    async def initialize(self) -> bool:
        """Initialize the mock service."""
        return True

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs,
    ) -> MockLLMResponse:
        """Generate a mock text response."""
        return MockLLMResponse(text=self._generate_response)

    async def generate_json(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs,
    ) -> dict:
        """Generate a mock JSON response."""
        return self._generate_json_response

    async def generate_stream(self, prompt: str, **kwargs):
        """Generate streaming response (yields chunks)."""
        for word in self._generate_response.split():
            yield word + " "

    def get_cache_stats(self) -> dict | None:
        """Return mock cache stats."""
        return {"hits": 0, "misses": 0, "size": 0}

    async def clear_cache(self) -> None:
        """Clear mock cache."""
        pass

    async def analyze_response(
        self,
        question: str,
        response: str,
        job_description: str | None = None,
        grading_scale: str = "normal",
        **kwargs,
    ) -> dict:
        """Analyze interview response."""
        return {
            "clarity_score": 75,
            "technical_accuracy_score": 70,
            "confidence_score": 72,
            "relevance_score": 68,
            "feedback": "Good response with clear structure.",
            "suggestion": "Consider adding more specific examples.",
            "category": "general",
            "skills_demonstrated": ["communication", "problem-solving"],
        }

    async def generate_recommendations(
        self,
        feedback_items: list[dict],
        scores: dict,
        jd_context: dict | None = None,
        **kwargs,
    ) -> list[str]:
        """Generate recommendations."""
        return [
            "Practice answering behavioral questions with STAR method.",
            "Prepare specific examples of past achievements.",
        ]


@pytest.fixture
def mock_llm():
    """Fixture providing a mock LLM service."""
    return MockLLMService()


# =============================================================================
# Mock Speech-to-Text Service
# =============================================================================


@dataclass
class MockTranscriptionResult:
    """Mock transcription result."""

    text: str
    confidence: float = 0.95
    language: str = "en"
    duration_ms: float = 1000.0


class MockSpeechToText:
    """Mock SpeechToText service for testing."""

    def __init__(self):
        self._transcription_text = "This is a mock transcription."
        self._is_available = True

    def set_transcription(self, text: str) -> None:
        """Configure the transcription result."""
        self._transcription_text = text

    def is_available(self) -> bool:
        """Check if service is available."""
        return self._is_available

    async def initialize(self) -> bool:
        """Initialize the mock service."""
        return True

    async def transcribe(
        self,
        audio_data: bytes,
        language: str = "en",
        **kwargs,
    ) -> MockTranscriptionResult:
        """Transcribe audio data."""
        return MockTranscriptionResult(text=self._transcription_text)

    async def transcribe_stream(self, audio_chunks, **kwargs):
        """Transcribe streaming audio."""
        yield MockTranscriptionResult(text=self._transcription_text)

    async def shutdown(self) -> None:
        """Shutdown the mock service."""
        pass


@pytest.fixture
def mock_stt():
    """Fixture providing a mock speech-to-text service."""
    return MockSpeechToText()


# =============================================================================
# Mock Text-to-Speech Service
# =============================================================================


@dataclass
class MockTTSResult:
    """Mock TTS result."""

    audio_data: bytes = b"\x00" * 1000
    duration_ms: float = 1000.0
    sample_rate: int = 22050


class MockTextToSpeech:
    """Mock TextToSpeech service for testing."""

    def __init__(self):
        self._is_available = True
        self.spoken_texts: list[str] = []

    def is_available(self) -> bool:
        """Check if service is available."""
        return self._is_available

    def list_available_voices(self) -> list[str]:
        """List available voice models."""
        return ["mock-voice-1", "mock-voice-2"]

    async def initialize(self, voice_model: str | None = None) -> bool:
        """Initialize the mock service."""
        return True

    async def synthesize(self, text: str, **kwargs) -> MockTTSResult:
        """Synthesize speech from text."""
        self.spoken_texts.append(text)
        return MockTTSResult()

    async def synthesize_to_file(
        self,
        text: str,
        output_path: str,
        **kwargs,
    ) -> bool:
        """Synthesize speech to file."""
        self.spoken_texts.append(text)
        return True

    async def shutdown(self) -> None:
        """Shutdown the mock service."""
        pass


@pytest.fixture
def mock_tts():
    """Fixture providing a mock text-to-speech service."""
    return MockTextToSpeech()


# =============================================================================
# Session Fixtures
# =============================================================================


@pytest.fixture
def test_session_id():
    """Generate a unique test session ID."""
    return f"test-session-{uuid.uuid4().hex[:8]}"


@pytest.fixture
def sample_session_id():
    """Provide a consistent session ID for tests that need repeatability."""
    return "test-session-12345678"


# =============================================================================
# Sample Data Fixtures
# =============================================================================


@pytest.fixture
def sample_resume_data():
    """Sample resume data for testing."""
    return {
        "id": "resume-test-001",
        "raw_text": "John Doe\nSoftware Engineer\n5 years experience",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-123-4567",
        "location": "San Francisco, CA",
        "summary": "Experienced software engineer with 5 years in Python and JavaScript.",
        "technical_skills": ["Python", "JavaScript", "React", "FastAPI", "PostgreSQL"],
        "soft_skills": ["Communication", "Leadership", "Problem Solving"],
        "certifications": ["AWS Solutions Architect"],
        "work_experience": [
            {
                "company": "Tech Corp",
                "title": "Senior Software Engineer",
                "start_date": "2020-01",
                "end_date": "2024-12",
                "description": "Led development of microservices architecture.",
            },
            {
                "company": "Startup Inc",
                "title": "Software Engineer",
                "start_date": "2018-06",
                "end_date": "2019-12",
                "description": "Built web applications using React and Node.js.",
            },
        ],
        "education": [
            {
                "institution": "University of California",
                "degree": "Bachelor of Science",
                "field": "Computer Science",
                "graduation_year": "2018",
            }
        ],
        "experience_level": "senior",
    }


@pytest.fixture
def sample_jd_data():
    """Sample job description data for testing."""
    return {
        "id": "jd-test-001",
        "raw_text": "Senior Software Engineer at TechCo...",
        "job_title": "Senior Software Engineer",
        "company": "TechCo",
        "location": "Remote",
        "experience_years": "5+",
        "technical_skills": [
            {
                "requirement": "Python",
                "keywords": ["Python", "FastAPI"],
                "importance": "required",
            },
            {
                "requirement": "React",
                "keywords": ["React", "TypeScript"],
                "importance": "required",
            },
            {
                "requirement": "AWS",
                "keywords": ["AWS", "cloud"],
                "importance": "preferred",
            },
        ],
        "soft_skills": [
            {
                "requirement": "Communication",
                "keywords": ["communication"],
                "importance": "required",
            },
            {
                "requirement": "Leadership",
                "keywords": ["leadership", "mentoring"],
                "importance": "preferred",
            },
        ],
        "key_technologies": ["Python", "React", "AWS", "PostgreSQL"],
        "interview_focus_areas": [
            "System Design",
            "Python Expertise",
            "Team Collaboration",
        ],
    }


@pytest.fixture
def sample_transcript():
    """Sample interview transcript for testing."""
    return [
        {
            "role": "interviewer",
            "text": "Tell me about your experience with Python.",
            "timestamp": 0,
        },
        {
            "role": "candidate",
            "text": "I have 5 years of experience with Python, primarily using FastAPI for backend development.",
            "timestamp": 5000,
        },
        {
            "role": "interviewer",
            "text": "Can you describe a challenging project you worked on?",
            "timestamp": 15000,
        },
        {
            "role": "candidate",
            "text": "I led a migration from a monolith to microservices, which involved redesigning the architecture and coordinating with multiple teams.",
            "timestamp": 20000,
        },
    ]


# =============================================================================
# Question Generator Fixtures
# =============================================================================


@pytest.fixture
def sample_question():
    """Sample interview question for testing."""
    return {
        "text": "Tell me about a time when you had to solve a complex technical problem.",
        "type": "behavioral",
        "difficulty": "medium",
        "topic": "problem_solving",
        "follow_up_prompts": [
            "What was the outcome?",
            "What would you do differently?",
        ],
    }


# =============================================================================
# Report Generator Fixtures
# =============================================================================


@pytest.fixture
def sample_scores():
    """Sample scoring data for testing."""
    return {
        "technical_accuracy": 85,
        "communication": 90,
        "problem_solving": 80,
        "behavioral_fit": 88,
        "overall": 86,
    }


@pytest.fixture
def sample_analysis():
    """Sample analysis data for testing."""
    return {
        "strengths": [
            "Strong Python expertise",
            "Clear communication style",
            "Good problem-solving approach",
        ],
        "improvements": [
            "Could provide more specific examples",
            "Consider using STAR method more consistently",
        ],
        "recommendations": [
            "Practice behavioral questions with STAR format",
            "Prepare 2-3 specific project examples",
        ],
    }
