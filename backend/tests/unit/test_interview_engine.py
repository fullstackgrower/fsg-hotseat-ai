"""Unit tests for interview_engine.py."""

from dataclasses import fields
from unittest.mock import MagicMock

import pytest

from src.models.persona import InterviewerPersona
from src.services.interview_engine import (
    InterviewContext,
    InterviewEngine,
    InterviewEvent,
    InterviewState,
)


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_persona():
    """Create a mock interviewer persona."""
    # Create a mock instead of actual ORM object to avoid DB dependencies
    from unittest.mock import MagicMock

    persona = MagicMock(spec=InterviewerPersona)
    persona.id = "test-persona"
    persona.name = "Test Interviewer"
    persona.gender = "neutral"
    persona.role = "Senior Engineer"
    persona.company = "TechCo"
    persona.voice_model = "en_US-amy-medium"
    return persona


@pytest.fixture
def mock_engine(mock_llm, mock_stt, mock_tts):
    """Create InterviewEngine with mock services."""
    return InterviewEngine(llm=mock_llm, stt=mock_stt, tts=mock_tts)


@pytest.fixture
def engine_with_context(mock_engine, mock_persona):
    """Create engine with initialized context."""
    mock_engine.context = InterviewContext(
        session_id="test-session-123",
        persona=mock_persona,
        max_questions=5,
    )
    return mock_engine


# =============================================================================
# Task 1: Test Data Classes
# =============================================================================


class TestInterviewDataClasses:
    """Tests for InterviewState, InterviewContext, InterviewEvent."""

    def test_interview_state_values(self):
        """Verify all expected states exist."""
        expected_states = [
            "idle",
            "greeting",
            "interviewer_intro",
            "asking",
            "listening",
            "processing",
            "responding",
            "candidate_questions",
            "closing",
            "ended",
        ]
        actual_states = [s.value for s in InterviewState]
        for expected in expected_states:
            assert expected in actual_states, f"Missing state: {expected}"

    def test_interview_state_enum_access(self):
        """Access states by name."""
        assert InterviewState.IDLE.value == "idle"
        assert InterviewState.ASKING.value == "asking"
        assert InterviewState.ENDED.value == "ended"

    def test_interview_context_defaults(self, mock_persona):
        """Context initializes with sensible defaults."""
        ctx = InterviewContext(
            session_id="test-123",
            persona=mock_persona,
        )
        assert ctx.session_id == "test-123"
        assert ctx.persona == mock_persona
        assert ctx.job_description is None
        assert ctx.resume_summary is None
        assert ctx.questions_asked == []
        assert ctx.answers_given == []
        assert ctx.current_question is None
        assert ctx.question_count == 0
        assert ctx.max_questions == 10  # Default

    def test_interview_context_custom_max_questions(self, mock_persona):
        """Context respects custom max_questions."""
        ctx = InterviewContext(
            session_id="test-123",
            persona=mock_persona,
            max_questions=15,
        )
        assert ctx.max_questions == 15

    def test_interview_context_has_expected_fields(self, mock_persona):
        """Context has all expected fields."""
        ctx = InterviewContext(
            session_id="test-123",
            persona=mock_persona,
        )
        field_names = [f.name for f in fields(ctx)]
        expected_fields = [
            "session_id",
            "persona",
            "job_description",
            "resume_summary",
            "questions_asked",
            "answers_given",
            "current_question",
            "question_count",
            "max_questions",
        ]
        for expected in expected_fields:
            assert expected in field_names, f"Missing field: {expected}"

    def test_interview_event_create(self):
        """Create event with type and data."""
        event = InterviewEvent.create("test_event", key="value", count=42)
        assert event.type == "test_event"
        assert event.data["key"] == "value"
        assert event.data["count"] == 42
        assert event.timestamp is not None

    def test_interview_event_create_no_data(self):
        """Create event with type only."""
        event = InterviewEvent.create("simple_event")
        assert event.type == "simple_event"
        assert event.data == {}

    def test_interview_event_timestamp_is_utc(self):
        """Event timestamp uses UTC."""
        event = InterviewEvent.create("test_event")
        # Timestamp should be timezone-aware UTC
        assert event.timestamp.tzinfo is not None


# =============================================================================
# Task 2: Test Event Handling
# =============================================================================


class TestEventHandling:
    """Tests for event emission and handler registration."""

    def test_on_event_registers_handler(self, mock_engine):
        """Register event handler callback."""
        handler = MagicMock()
        mock_engine.on_event(handler)
        assert handler in mock_engine._event_handlers

    def test_on_event_multiple_handlers(self, mock_engine):
        """Register multiple handlers."""
        handler1 = MagicMock()
        handler2 = MagicMock()
        mock_engine.on_event(handler1)
        mock_engine.on_event(handler2)
        assert len(mock_engine._event_handlers) == 2

    def test_emit_calls_registered_handlers(self, mock_engine):
        """Emit triggers all registered handlers."""
        handler1 = MagicMock()
        handler2 = MagicMock()
        mock_engine.on_event(handler1)
        mock_engine.on_event(handler2)

        event = InterviewEvent.create("test_event")
        mock_engine._emit(event)

        handler1.assert_called_once_with(event)
        handler2.assert_called_once_with(event)

    def test_emit_passes_event_data(self, mock_engine):
        """Handler receives full event data."""
        received_events = []

        def handler(event):
            received_events.append(event)

        mock_engine.on_event(handler)
        event = InterviewEvent.create("data_event", message="hello", count=5)
        mock_engine._emit(event)

        assert len(received_events) == 1
        assert received_events[0].type == "data_event"
        assert received_events[0].data["message"] == "hello"
        assert received_events[0].data["count"] == 5

    def test_emit_handles_handler_exception(self, mock_engine):
        """Emit continues even if handler raises exception."""

        def failing_handler(event):
            raise ValueError("Handler error")

        successful_handler = MagicMock()

        mock_engine.on_event(failing_handler)
        mock_engine.on_event(successful_handler)

        event = InterviewEvent.create("test_event")
        # Should not raise, continues to next handler
        mock_engine._emit(event)

        # Second handler still called
        successful_handler.assert_called_once_with(event)


# =============================================================================
# Task 3: Test State Management
# =============================================================================


class TestStateManagement:
    """Tests for get_state() and state tracking."""

    def test_initial_state_is_idle(self, mock_engine):
        """Initial state is IDLE."""
        assert mock_engine.state == InterviewState.IDLE

    def test_get_state_idle_no_context(self, mock_engine):
        """get_state returns defaults when no context."""
        state = mock_engine.get_state()
        assert state["state"] == "idle"
        assert state["question_count"] == 0
        assert state["max_questions"] == 0
        assert state["current_question"] is None

    def test_get_state_includes_context(self, engine_with_context):
        """State dict includes relevant context."""
        state = engine_with_context.get_state()
        assert state["state"] == "idle"
        assert state["max_questions"] == 5

    def test_get_state_includes_progress(self, engine_with_context):
        """State includes question progress info."""
        engine_with_context.context.question_count = 3
        engine_with_context.context.current_question = "Tell me about yourself."

        state = engine_with_context.get_state()
        assert state["question_count"] == 3
        assert state["current_question"] == "Tell me about yourself."

    def test_state_transition_updates_value(self, mock_engine):
        """State transition changes state value."""
        mock_engine.state = InterviewState.ASKING
        assert mock_engine.state == InterviewState.ASKING
        assert mock_engine.get_state()["state"] == "asking"

    def test_get_state_after_multiple_transitions(self, mock_engine):
        """get_state reflects current state after transitions."""
        mock_engine.state = InterviewState.GREETING
        assert mock_engine.get_state()["state"] == "greeting"

        mock_engine.state = InterviewState.LISTENING
        assert mock_engine.get_state()["state"] == "listening"

        mock_engine.state = InterviewState.ENDED
        assert mock_engine.get_state()["state"] == "ended"


# =============================================================================
# Task 4: Test Interview Controls
# =============================================================================


class TestInterviewControls:
    """Tests for pause, resume, skip, end_early methods."""

    @pytest.mark.asyncio
    async def test_pause_emits_event(self, engine_with_context):
        """Pause emits interview_paused event."""
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.pause()

        assert len(received_events) == 1
        assert received_events[0].type == "interview_paused"

    @pytest.mark.asyncio
    async def test_pause_no_effect_when_ended(self, engine_with_context):
        """Pause has no effect when interview ended."""
        engine_with_context.state = InterviewState.ENDED
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.pause()

        assert len(received_events) == 0

    @pytest.mark.asyncio
    async def test_resume_emits_event(self, engine_with_context):
        """Resume emits interview_resumed event."""
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.resume()

        assert len(received_events) == 1
        assert received_events[0].type == "interview_resumed"

    @pytest.mark.asyncio
    async def test_resume_emits_listening_when_in_listening_state(
        self, engine_with_context
    ):
        """Resume emits listening_started when in LISTENING state."""
        engine_with_context.state = InterviewState.LISTENING
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.resume()

        assert len(received_events) == 2
        assert received_events[0].type == "interview_resumed"
        assert received_events[1].type == "listening_started"

    @pytest.mark.asyncio
    async def test_resume_no_effect_when_ended(self, engine_with_context):
        """Resume has no effect when interview ended."""
        engine_with_context.state = InterviewState.ENDED
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.resume()

        assert len(received_events) == 0

    @pytest.mark.asyncio
    async def test_end_early_transitions_to_ended_from_closing(
        self, engine_with_context
    ):
        """End early moves to ENDED when already in CLOSING."""
        engine_with_context.state = InterviewState.CLOSING
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.end_early()

        assert engine_with_context.state == InterviewState.ENDED
        assert any(e.type == "interview_ended" for e in received_events)

    @pytest.mark.asyncio
    async def test_end_early_no_effect_when_ended(self, engine_with_context):
        """End early has no effect when already ended."""
        engine_with_context.state = InterviewState.ENDED
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.end_early()

        # No events emitted
        assert len(received_events) == 0

    @pytest.mark.asyncio
    async def test_end_early_includes_session_id(self, engine_with_context):
        """End early event includes session_id."""
        engine_with_context.state = InterviewState.CLOSING
        received_events = []
        engine_with_context.on_event(lambda e: received_events.append(e))

        await engine_with_context.end_early()

        ended_event = next(e for e in received_events if e.type == "interview_ended")
        assert ended_event.data["session_id"] == "test-session-123"


# =============================================================================
# Task 5: Test Cleanup
# =============================================================================


class TestCleanup:
    """Tests for cleanup method."""

    @pytest.mark.asyncio
    async def test_cleanup_clears_event_handlers(self, engine_with_context):
        """Cleanup clears all event handlers."""
        engine_with_context.on_event(lambda e: None)
        engine_with_context.on_event(lambda e: None)
        assert len(engine_with_context._event_handlers) == 2

        await engine_with_context.cleanup()

        assert len(engine_with_context._event_handlers) == 0

    @pytest.mark.asyncio
    async def test_cleanup_clears_audio_buffer(self, engine_with_context):
        """Cleanup clears audio buffer."""
        engine_with_context._audio_buffer.extend(b"\x00" * 1000)
        assert len(engine_with_context._audio_buffer) > 0

        await engine_with_context.cleanup()

        assert len(engine_with_context._audio_buffer) == 0

    @pytest.mark.asyncio
    async def test_cleanup_clears_context(self, engine_with_context):
        """Cleanup clears context."""
        assert engine_with_context.context is not None

        await engine_with_context.cleanup()

        assert engine_with_context.context is None

    @pytest.mark.asyncio
    async def test_cleanup_sets_state_to_ended(self, engine_with_context):
        """Cleanup sets state to ENDED."""
        engine_with_context.state = InterviewState.ASKING

        await engine_with_context.cleanup()

        assert engine_with_context.state == InterviewState.ENDED

    @pytest.mark.asyncio
    async def test_cleanup_resets_awaiting_flags(self, engine_with_context):
        """Cleanup resets awaiting flags."""
        engine_with_context._awaiting_closing_thanks = True

        await engine_with_context.cleanup()

        assert engine_with_context._awaiting_closing_thanks is False
