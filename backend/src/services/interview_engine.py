"""Interview engine for orchestrating Q&A flow."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Optional

from src.ai.llm import LLMService, strip_quotes
from src.ai.speech_to_text import SpeechToText
from src.ai.text_to_speech import TextToSpeech
from src.models.persona import InterviewerPersona
from src.services.jd_analyzer import JDAnalysisResult, JDAnalyzer
from src.services.question_generator import (
    InterviewQuestion,
    QuestionDifficulty,
    QuestionGenerator,
    QuestionType,
)
from src.services.resume_parser import ResumeData, ResumeParser

logger = logging.getLogger(__name__)


class InterviewState(Enum):
    """Current state of the interview engine."""

    IDLE = "idle"
    GREETING = "greeting"
    INTERVIEWER_INTRO = "interviewer_intro"  # Interviewer introduces themselves
    ASKING = "asking"
    LISTENING = "listening"
    PROCESSING = "processing"
    RESPONDING = "responding"
    CANDIDATE_QUESTIONS = "candidate_questions"  # Candidate asks questions
    CLOSING = "closing"
    ENDED = "ended"


# Phase transition delay in seconds (between major phases)
PHASE_TRANSITION_DELAY = 2.5


@dataclass
class InterviewContext:
    """Context for the current interview."""

    session_id: str
    persona: InterviewerPersona
    job_description: Optional[str] = None
    resume_summary: Optional[str] = None
    questions_asked: list[str] = field(default_factory=list)
    answers_given: list[str] = field(default_factory=list)
    current_question: Optional[str] = None
    question_count: int = 0
    max_questions: int = 10
    # JD-tailored question support
    jd_analysis: Optional[JDAnalysisResult] = None
    resume_data: Optional[ResumeData] = None
    prepared_questions: list[InterviewQuestion] = field(default_factory=list)
    current_interview_question: Optional[InterviewQuestion] = None
    # Prepared content
    prepared_intro_question: Optional[str] = None
    # Prepared interviewer self-introduction
    prepared_interviewer_intro: Optional[str] = None
    # Prepared transition remark for candidate questions
    prepared_candidate_questions_transition: Optional[str] = None
    # State flags
    greeting_response_received: bool = False
    intro_question_asked: bool = False
    intro_response_received: bool = False
    in_candidate_questions_phase: bool = False
    candidate_questions_asked: list[str] = field(default_factory=list)


@dataclass
class InterviewEvent:
    """Event emitted by the interview engine."""

    type: str
    timestamp: datetime
    data: dict[str, Any]

    @classmethod
    def create(cls, event_type: str, **data) -> "InterviewEvent":
        return cls(
            type=event_type,
            timestamp=datetime.now(UTC),
            data=data,
        )


class InterviewEngine:
    """
    Orchestrates the interview Q&A flow.

    Manages state transitions, generates questions, processes answers,
    and coordinates with AI services.
    """

    def __init__(
        self,
        llm: Optional[LLMService] = None,
        stt: Optional[SpeechToText] = None,
        tts: Optional[TextToSpeech] = None,
    ):
        self.llm = llm or LLMService()
        self.stt = stt or SpeechToText()
        self.tts = tts or TextToSpeech()
        self.question_generator = QuestionGenerator(self.llm)
        self.jd_analyzer = JDAnalyzer(self.llm)
        self.resume_parser = ResumeParser(self.llm)

        self.state = InterviewState.IDLE
        self.context: Optional[InterviewContext] = None
        self._event_handlers: list[Callable[[InterviewEvent], None]] = []
        self._audio_buffer: bytearray = bytearray()
        self._interviewer_task: Optional[asyncio.Task] = None
        self._is_speaking: bool = False
        self._awaiting_follow_up_response: bool = (
            False  # Track if waiting for follow-up answer
        )
        self._awaiting_closing_thanks: bool = (
            False  # Track if waiting for candidate's final thanks
        )
        self._closing_timeout_task: Optional[asyncio.Task] = (
            None  # Timeout for closing response
        )

    def on_event(self, handler: Callable[[InterviewEvent], None]) -> None:
        """Register an event handler."""
        self._event_handlers.append(handler)

    def _emit(self, event: InterviewEvent) -> None:
        """Emit an event to all handlers."""
        for handler in self._event_handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(f"Event handler error: {e}")

    async def _interviewer_action(self, coro) -> None:
        """Run an interviewer action as a trackable task."""
        # Cancel any existing action
        if self._interviewer_task and not self._interviewer_task.done():
            logger.debug("Cancelling existing interviewer task")
            self._interviewer_task.cancel()
            try:
                await self._interviewer_task
            except asyncio.CancelledError:
                pass

        self._interviewer_task = asyncio.create_task(coro)
        try:
            await self._interviewer_task
        except asyncio.CancelledError:
            logger.debug("Interviewer task was cancelled")
            raise
        finally:
            self._interviewer_task = None

    async def start_interview_with_prepared_content(
        self,
        session_id: str,
        persona: InterviewerPersona,
        prepared_content: dict,
    ) -> None:
        """Start an interview using pre-prepared content (no regeneration)."""
        logger.info(
            f"Starting interview with prepared content for session: {session_id}"
        )
        logger.debug(f"Persona: {persona.name} ({persona.role})")
        logger.debug(f"Questions: {len(prepared_content.get('questions', []))}")
        logger.debug(
            f"Has intro question: {prepared_content.get('intro_question') is not None}"
        )
        logger.debug(
            f"Has interviewer intro: {prepared_content.get('interviewer_intro') is not None}"
        )
        logger.debug(
            f"Has candidate questions transition: {prepared_content.get('candidate_questions_transition') is not None}"
        )

        # Initialize context
        self.context = InterviewContext(
            session_id=session_id,
            persona=persona,
            max_questions=len(prepared_content.get("questions", [])),
        )

        # Store prepared questions as simple objects
        questions = prepared_content.get("questions", [])
        # Load interviewer self-introduction if available
        if prepared_content.get("interviewer_intro"):
            self.context.prepared_interviewer_intro = prepared_content[
                "interviewer_intro"
            ]
            logger.debug(
                f"Loaded interviewer intro: {self.context.prepared_interviewer_intro[:50]}..."
            )

        # Load intro question if available
        if prepared_content.get("intro_question"):
            self.context.prepared_intro_question = prepared_content["intro_question"]
            logger.debug(
                f"Loaded intro question: {self.context.prepared_intro_question[:50]}..."
            )

        # Load candidate questions transition if available
        if prepared_content.get("candidate_questions_transition"):
            self.context.prepared_candidate_questions_transition = prepared_content[
                "candidate_questions_transition"
            ]
            logger.debug(
                f"Loaded transition: {self.context.prepared_candidate_questions_transition[:50]}..."
            )

        # Store pre-prepared questions
        for i, q_text in enumerate(questions):
            # Create a simple question object
            question = InterviewQuestion(
                question=q_text,
                question_type=QuestionType.BEHAVIORAL,
                difficulty=QuestionDifficulty.MEDIUM,
                topic="general",
                follow_ups=[],
                evaluation_criteria=[],
                sample_answer_points=[],
                related_skills=[],
            )
            self.context.prepared_questions.append(question)

        self.state = InterviewState.GREETING

        self._emit(
            InterviewEvent.create(
                "interview_started",
                session_id=session_id,
                persona_name=persona.name,
            )
        )

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="greeting"))

        # Play the prepared greeting (no generation needed)
        logger.debug("Playing prepared greeting...")
        await self._interviewer_action(self._play_prepared_greeting(prepared_content))

    async def _play_prepared_greeting(self, prepared_content: dict) -> None:
        """Play the pre-prepared greeting."""
        if not self.context:
            logger.warning("No context, skipping greeting")
            return

        greeting = prepared_content.get("greeting", "")
        greeting = prepared_content.get("greeting", "")

        logger.debug(f"Playing greeting: {greeting[:100] if greeting else 'EMPTY'}...")

        if greeting:
            self._emit(
                InterviewEvent.create(
                    "interviewer_speaking",
                    text=greeting,
                    phase="greeting",
                )
            )

        logger.debug("Generating TTS for greeting on the fly...")
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(
            greeting or "Hello, welcome to this interview.", voice_model=voice_model
        )
        if tts_result and tts_result.audio_data:
            logger.debug(
                f"Generated fallback greeting audio, size: {len(tts_result.audio_data)} bytes"
            )
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 500) / 1000.0
            await asyncio.sleep(wait_time)
        else:
            logger.warning("Could not generate any greeting audio!")

        # Transition to listening for greeting response
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        logger.debug("Transitioning to LISTENING state for greeting response")
        self.state = InterviewState.LISTENING
        self._emit(
            InterviewEvent.create("listening_started", phase="greeting_response")
        )

    async def start_interview(
        self,
        session_id: str,
        persona: InterviewerPersona,
        job_description: Optional[str] = None,
        resume_summary: Optional[str] = None,
        max_questions: int = 10,
    ) -> None:
        """Start a new interview session (generates content on the fly)."""
        logger.info(f"Starting interview for session: {session_id}")
        logger.debug(f"Persona: {persona.name} ({persona.role})")
        logger.debug(f"Has JD: {job_description is not None}")
        logger.debug(f"Has Resume: {resume_summary is not None}")

        self.context = InterviewContext(
            session_id=session_id,
            persona=persona,
            job_description=job_description,
            resume_summary=resume_summary,
            max_questions=max_questions,
        )
        self.state = InterviewState.GREETING

        self._emit(
            InterviewEvent.create(
                "interview_started",
                session_id=session_id,
                persona_name=persona.name,
            )
        )

        # Analyze JD and resume if provided, then pre-generate tailored questions
        if job_description:
            logger.debug("Preparing tailored questions...")
            await self._prepare_tailored_questions(job_description, resume_summary)

        # Generate and speak greeting
        logger.debug("Generating greeting...")
        await self._interviewer_action(self._speak_greeting())

    async def _prepare_tailored_questions(
        self,
        job_description: str,
        resume_text: Optional[str] = None,
    ) -> None:
        """Analyze JD/resume and pre-generate tailored questions with TTS audio."""
        if not self.context:
            return

        # Analyze job description
        self.context.jd_analysis = await self.jd_analyzer.analyze(job_description)

        # Parse resume if provided
        if resume_text:
            self.context.resume_data = await self.resume_parser.parse(resume_text)

        # Generate tailored questions
        questions = await self.question_generator.generate_questions(
            jd_analysis=self.context.jd_analysis,
            resume_data=self.context.resume_data,
            persona_role=self.context.persona.role,
            num_questions=self.context.max_questions,
        )

        # Create ordered question set based on duration
        self.context.prepared_questions = self.question_generator.create_question_set(
            questions,
            duration_minutes=self.context.max_questions * 3,  # ~3 min per question
        )

        self._emit(
            InterviewEvent.create(
                "questions_prepared",
                count=len(self.context.prepared_questions),
                has_jd_analysis=self.context.jd_analysis is not None,
                has_resume=self.context.resume_data is not None,
                pregenerated_tts=0,
            )
        )

    async def _speak_greeting(self) -> None:
        """Generate and speak the interviewer greeting."""
        if not self.context:
            logger.warning("No context, skipping greeting")
            return

        logger.debug("Calling LLM to generate greeting...")
        greeting = await self.llm.generate_greeting(
            persona_name=self.context.persona.name,
            persona_role=self.context.persona.role,
            candidate_context=self.context.resume_summary,
        )
        logger.debug(f"Generated greeting: {greeting[:100]}...")

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=greeting,
                phase="greeting",
            )
        )

        # Generate audio using persona's voice model
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        logger.debug(
            f"Calling TTS to synthesize audio with voice: {voice_model or 'default'}..."
        )
        tts_result = await self.tts.synthesize(greeting, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            logger.debug(
                f"Generated audio, size: {len(tts_result.audio_data)} bytes, duration: {tts_result.duration_ms}ms"
            )
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            # Wait for greeting audio to finish before asking first question
            # Add a small buffer (500ms) for playback latency
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            logger.debug(f"Waiting {wait_time:.1f}s for greeting to finish...")
            await asyncio.sleep(wait_time)
        else:
            logger.warning("TTS returned no audio data!")

        # Transition to listening for greeting response (consistent with prepared content path)
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        logger.debug("Transitioning to LISTENING state for greeting response")
        self.state = InterviewState.LISTENING
        self._emit(
            InterviewEvent.create("listening_started", phase="greeting_response")
        )

    async def _ask_next_question(self) -> None:
        """Generate and ask the next interview question."""
        if not self.context:
            return

        # Check if we've asked enough questions
        if self.context.question_count >= self.context.max_questions:
            # Transition to candidate questions phase instead of closing directly
            await self._interviewer_action(self._transition_to_candidate_questions())
            return

        # Emit phase change to QA if this is the first real question after intro
        if self.context.question_count == 0:
            self._emit(InterviewEvent.create("phase_changed", phase="qa"))

        self.state = InterviewState.ASKING

        question: str
        interview_question: Optional[InterviewQuestion] = None

        # Use prepared questions if available
        if self.context.prepared_questions and self.context.question_count < len(
            self.context.prepared_questions
        ):
            logger.debug(
                f"Getting prepared question at index {self.context.question_count} of {len(self.context.prepared_questions)}"
            )
            interview_question = self.context.prepared_questions[
                self.context.question_count
            ]
            question = interview_question.question
            logger.debug(f"Question text: {question[:80]}...")
            self.context.current_interview_question = interview_question
        else:
            # Fall back to LLM generation
            # Emit event immediately so UI knows we're generating a question
            self._emit(
                InterviewEvent.create(
                    "generating_question",
                    question_number=self.context.question_count + 1,
                    message="Generating next question...",
                )
            )

            context = f"Role: {self.context.persona.role}"
            if self.context.job_description:
                context += f"\nJob: {self.context.job_description[:200]}"

            # Include previous Q&A if available
            previous_response = None
            if self.context.answers_given:
                previous_response = self.context.answers_given[-1]

            question_obj = await self.llm.generate_question(
                context=context,
                previous_response=previous_response,
                job_description=self.context.job_description,
                question_type="behavioral",
            )
            question = question_obj.text

        self.context.current_question = question
        self.context.question_count += 1
        self.context.questions_asked.append(question)
        logger.debug(
            f"Incremented question_count to {self.context.question_count}, total asked: {len(self.context.questions_asked)}"
        )

        # Emit question event with additional metadata if from prepared questions
        event_data = {
            "question": question,
            "question_number": self.context.question_count,
        }
        if interview_question:
            event_data.update(
                {
                    "question_type": interview_question.question_type.value,
                    "difficulty": interview_question.difficulty.value,
                    "topic": interview_question.topic,
                    "follow_ups": interview_question.follow_ups,
                }
            )

        self._emit(InterviewEvent.create("question_asked", **event_data))

        # Emit interviewer_speaking IMMEDIATELY so transcript shows the question right away
        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=question,
                phase="qa",
            )
        )

        # Generate audio using persona's voice model (on the fly)
        logger.debug(f"Generating TTS for Q{self.context.question_count} on the fly...")
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(question, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            # Wait for question audio to finish before listening
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            logger.debug(f"Waiting {wait_time:.1f}s for question to finish...")
            await asyncio.sleep(wait_time)

        # Transition to listening
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started"))

    async def process_audio_chunk(self, audio_data: bytes) -> None:
        """Process incoming audio chunk from the candidate."""
        if self.state != InterviewState.LISTENING:
            # Log occasionally when ignoring audio (every 2 seconds worth)
            if not hasattr(self, "_ignored_audio_bytes"):
                self._ignored_audio_bytes = 0
            self._ignored_audio_bytes += len(audio_data)
            if self._ignored_audio_bytes % 64000 < len(audio_data):
                logger.debug(
                    f"Ignoring audio - wrong state: {self.state.value}, total ignored: {self._ignored_audio_bytes} bytes"
                )
            return

        self._audio_buffer.extend(audio_data)

    async def process_speech_end(self) -> None:
        """Called when speech detection indicates end of utterance."""
        logger.debug(f"process_speech_end called, current state: {self.state}")
        if self.state != InterviewState.LISTENING:
            logger.debug(f"Cannot process speech_end - wrong state: {self.state}")
            return

        if not self._audio_buffer:
            logger.debug("No audio buffer to process")
            # No audio, handle based on current phase
            if self.context:
                if not self.context.greeting_response_received:
                    # Skip greeting response, ask intro question
                    logger.debug("Skipping greeting response, asking intro question")
                    self.context.greeting_response_received = True
                    await self._interviewer_action(self._ask_intro_question())
                    return
                elif not self.context.intro_response_received:
                    # Skip intro response, start main questions
                    logger.debug("Skipping intro response, starting main questions")
                    self.context.intro_response_received = True
                    await self._interviewer_action(self._ask_next_question())
                    return
            # Check if we're waiting for a follow-up response
            if getattr(self, "_awaiting_follow_up_response", False):
                logger.debug(
                    "No audio for follow-up response, remaining in LISTENING state"
                )
                self.state = InterviewState.LISTENING
                self._emit(
                    InterviewEvent.create(
                        "listening_started", phase="follow_up_response"
                    )
                )
                return

            if self.state == InterviewState.CLOSING and getattr(
                self, "_awaiting_closing_thanks", False
            ):
                logger.debug("No audio for closing thanks, ending interview.")
                # No closing thanks, just end the interview
                self.state = InterviewState.ENDED
                self._emit(InterviewEvent.create("interview_ended"))
                return

            # Normal case: move to next question
            await self._interviewer_action(self._ask_next_question())
            return

        self.state = InterviewState.PROCESSING
        self._emit(InterviewEvent.create("processing_started"))

        # Transcribe audio
        audio_bytes = bytes(self._audio_buffer)
        self._audio_buffer.clear()

        transcription = await self.stt.transcribe(audio_bytes)

        # Filter out empty transcriptions and Whisper's [BLANK_AUDIO] marker
        transcribed_text = transcription.text.strip() if transcription else ""
        if not transcribed_text or transcribed_text.upper() in [
            "[BLANK_AUDIO]",
            "(BLANK_AUDIO)",
            "[BLANK AUDIO]",
        ]:
            # No speech detected, go back to listening
            logger.debug(
                f"No valid speech detected (got: '{transcribed_text}'), returning to listening"
            )
            self._audio_buffer.clear()
            self.state = InterviewState.LISTENING
            self._emit(InterviewEvent.create("listening_started"))
            return

        self._emit(
            InterviewEvent.create(
                "transcription_complete",
                text=transcribed_text,
                confidence=transcription.confidence,
                phase=self.state.value if hasattr(self, "state") else "unknown",
            )
        )

        # Move to response processing
        await self._interviewer_action(self._respond_to_answer(transcribed_text))

    async def _respond_to_answer(self, answer: str) -> None:
        """Process candidate's input, handle clarifications, and move flow forward."""
        if not self.context:
            return

        # Check if we are in closing response phase BEFORE changing state
        if getattr(self, "_awaiting_closing_thanks", False):
            logger.debug(f"Received closing thanks from candidate: {answer[:50]}...")

            # Cancel the timeout task if it exists
            if self._closing_timeout_task and not self._closing_timeout_task.done():
                self._closing_timeout_task.cancel()
                self._closing_timeout_task = None

            # Generate a brief acknowledgment before ending
            await self._speak_closing_acknowledgment(answer)
            return

        self.state = InterviewState.RESPONDING

        # 1. Analyze if this is a clarification request or an answer
        # Identify the current "question" context for accurate classification
        if not self.context.greeting_response_received:
            ctx_q = "Greeting and introduction"
        elif not self.context.intro_response_received:
            ctx_q = self.context.prepared_intro_question or "Tell me about yourself"
        elif self.context.in_candidate_questions_phase:
            # Skip classification in candidate questions phase - everything is a question
            await self._interviewer_action(self._handle_candidate_question(answer))
            return
        else:
            ctx_q = self.context.current_question or "Interview question"

        # Check for clarifications or other meta-talk
        classification = await self.llm.classify_input(
            ctx_q,
            answer,
            persona_name=self.context.persona.name,
            persona_role=self.context.persona.role,
            company_name=getattr(self.context.persona, "company", None),
        )

        if classification.get("classification") in ["clarification", "other"]:
            suggested = classification.get("suggested_response")
            if suggested:
                logger.debug(
                    f"Detected {classification['classification']} request, responding accordingly"
                )
                await self._interviewer_action(self._speak_clarification(suggested))
                return  # Stay on the current question/phase

        # 2. It's a valid answer - proceed with flow
        # Store answer and trigger background analysis
        self.context.answers_given.append(answer)
        asyncio.create_task(self._analyze_response(answer))

        # Check which phase we're in
        if not self.context.greeting_response_received:
            # This is the response to the greeting - speak interviewer intro next
            logger.debug("Received greeting response, will speak interviewer intro")
            self.context.greeting_response_received = True

            # Add phase transition delay
            logger.debug(f"Phase transition delay: {PHASE_TRANSITION_DELAY}s")
            self._emit(
                InterviewEvent.create(
                    "phase_transition", from_phase="greeting", to_phase="introduction"
                )
            )
            await asyncio.sleep(PHASE_TRANSITION_DELAY)

            # Speak interviewer self-introduction, then ask intro question
            # Phase change event is emitted AFTER intro is spoken (in _speak_interviewer_introduction)
            await self._interviewer_action(self._speak_interviewer_introduction())
            return

        if not self.context.intro_response_received:
            # This is the response to the intro question - start with generated questions
            logger.debug("Received intro response, will start main questions")
            self.context.intro_response_received = True

            # Generate a brief acknowledgment for the intro response
            response = await self.llm.generate_response(
                persona_role=self.context.persona.role,
                question=self.context.prepared_intro_question
                or "Tell me about yourself",
                answer=answer,
            )
            if response:
                self._emit(
                    InterviewEvent.create(
                        "interviewer_speaking",
                        text=response,
                        phase="response",
                    )
                )
                voice_model = (
                    self.context.persona.voice_model
                    if hasattr(self.context.persona, "voice_model")
                    else None
                )
                tts_result = await self.tts.synthesize(
                    response, voice_model=voice_model
                )
                if tts_result and tts_result.audio_data:
                    self._emit(
                        InterviewEvent.create(
                            "audio_generated",
                            audio=tts_result.audio_data,
                        )
                    )
                    wait_time = (tts_result.duration_ms + 1000) / 1000.0
                    await asyncio.sleep(wait_time)

            # Add phase transition delay
            logger.debug(f"Phase transition delay: {PHASE_TRANSITION_DELAY}s")
            self._emit(
                InterviewEvent.create(
                    "phase_transition", from_phase="introduction", to_phase="qa"
                )
            )
            await asyncio.sleep(PHASE_TRANSITION_DELAY)

            # Now ask the first generated question
            await self._interviewer_action(self._ask_next_question())
            return

        # Check if we're in candidate questions phase
        if self.context.in_candidate_questions_phase:
            # This is a candidate question - generate response
            await self._interviewer_action(self._handle_candidate_question(answer))
            return

        # Normal question response handling
        # Track if we've already done a follow-up for this question
        is_follow_up_response = getattr(self, "_awaiting_follow_up_response", False)

        # Check if we should ask a follow-up based on the current question
        # Only ask follow-up if:
        # 1. We have follow-up questions available
        # 2. Answer is substantive (>50 chars)
        # 3. We haven't already asked a follow-up for this question
        should_follow_up = (
            not is_follow_up_response
            and self.context.current_interview_question
            and self.context.current_interview_question.follow_ups
            and len(answer) > 50  # Only follow up on substantive answers
        )

        if should_follow_up:
            # Use the question generator to create a contextual follow-up
            follow_up = await self.question_generator.generate_follow_up(
                original_question=self.context.current_question or "",
                candidate_answer=answer,
                depth="moderate",
            )

            if follow_up:
                logger.debug(f"Asking follow-up question: {follow_up[:50]}...")
                self.context.current_question = (
                    follow_up  # Update context for classification and analysis
                )
                self._emit(
                    InterviewEvent.create(
                        "interviewer_speaking",
                        text=follow_up,
                        phase="follow_up",
                        is_follow_up=True,
                    )
                )

                # Generate audio using persona's voice model
                voice_model = (
                    self.context.persona.voice_model
                    if hasattr(self.context.persona, "voice_model")
                    else None
                )
                tts_result = await self.tts.synthesize(
                    follow_up, voice_model=voice_model
                )
                if tts_result and tts_result.audio_data:
                    self._emit(
                        InterviewEvent.create(
                            "audio_generated",
                            audio=tts_result.audio_data,
                        )
                    )
                    # Wait for follow-up question to finish
                    wait_time = (tts_result.duration_ms + 1000) / 1000.0
                    await asyncio.sleep(wait_time)

                # Mark that we're awaiting follow-up response
                self._awaiting_follow_up_response = True

                # IMPORTANT: Transition to LISTENING to wait for follow-up response
                # Don't immediately move to next question!
                self._audio_buffer.clear()
                self.state = InterviewState.LISTENING
                self._emit(
                    InterviewEvent.create(
                        "listening_started", phase="follow_up_response"
                    )
                )
                return  # Wait for user to respond to follow-up

        # Clear follow-up flag since we're moving to next question
        self._awaiting_follow_up_response = False

        # Generate brief acknowledgment before moving to next question
        response = await self.llm.generate_response(
            persona_role=self.context.persona.role,
            question=self.context.current_question,
            answer=answer,
        )

        if response:
            self._emit(
                InterviewEvent.create(
                    "interviewer_speaking",
                    text=response,
                    phase="response",
                )
            )

            # Generate audio using persona's voice model
            voice_model = (
                self.context.persona.voice_model
                if hasattr(self.context.persona, "voice_model")
                else None
            )
            tts_result = await self.tts.synthesize(response, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(
                    InterviewEvent.create(
                        "audio_generated",
                        audio=tts_result.audio_data,
                    )
                )
                # Wait for response audio to finish before asking next question
                wait_time = (tts_result.duration_ms + 1500) / 1000.0
                await asyncio.sleep(wait_time)

        # Ask next question
        await self._interviewer_action(self._ask_next_question())

    async def _speak_interviewer_introduction(self) -> None:
        """Speak the interviewer's self-introduction, then ask intro question."""
        if not self.context:
            return

        self.state = InterviewState.INTERVIEWER_INTRO
        self.context.interviewer_intro_done = True

        # Emit phase change event NOW that we're actually in the introduction phase
        self._emit(InterviewEvent.create("phase_changed", phase="introduction"))

        intro_text = (
            self.context.prepared_interviewer_intro
            or f"Great to meet you! I'm {self.context.persona.name}, and I work as a {self.context.persona.role}. Today we'll go through some questions about your experience, and you'll have a chance to ask me questions at the end."
        )

        logger.debug(f"Speaking interviewer introduction: {intro_text[:50]}...")

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=intro_text,
                phase="interviewer_intro",
            )
        )

        # Generate audio on the fly
        logger.debug("Generating TTS for interviewer intro on the fly...")
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(intro_text, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            await asyncio.sleep(wait_time)

        # Now ask the intro question
        await self._interviewer_action(self._ask_intro_question())

    async def _ask_intro_question(self) -> None:
        """Ask the 'Tell me about yourself' intro question."""
        if not self.context:
            return

        self.state = InterviewState.ASKING
        self.context.intro_question_asked = True

        intro_question = (
            self.context.prepared_intro_question
            or "So, tell me a little about yourself and what brings you here today."
        )

        self._emit(
            InterviewEvent.create(
                "question_asked",
                question=intro_question,
                question_number=0,  # Intro question is question 0
                question_type="intro",
                is_intro=True,
            )
        )

        # Emit interviewer_speaking IMMEDIATELY so transcript shows the question right away
        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=intro_question,
                phase="intro",
            )
        )

        # Generate audio on the fly
        logger.debug("Generating TTS for intro question on the fly...")
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(intro_question, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            await asyncio.sleep(wait_time)

        # Transition to listening for intro response
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started", phase="intro_response"))

    async def _speak_clarification(self, text: str) -> None:
        """Speak a clarification response and return to listening for the SAME question."""
        if not self.context:
            return

        logger.debug(f"Speaking clarification: {text[:50]}...")

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=text,
                phase="clarification",
            )
        )

        # Generate audio using persona's voice model
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(text, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            # Wait for clarification audio to finish before listening
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            await asyncio.sleep(wait_time)

        # Transition back to listening for the actual answer
        # Clear audio buffer to prevent echo
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(
            InterviewEvent.create("listening_started", phase="clarification_response")
        )

    async def _analyze_response(self, answer: str) -> None:
        """Analyze the candidate's response in the background."""
        if not self.context:
            return

        # Capture context locally to prevent it from becoming None during await
        context = self.context
        current_question = context.current_question or ""
        job_description = context.job_description
        current_interview_question = context.current_interview_question

        analysis = await self.llm.analyze_response(
            question=current_question,
            response=answer,
            job_description=job_description,
        )

        # Re-check context just in case engine was cleaned up, though we used local vars for analysis
        if not self.context:
            return

        event_data = {
            "question": current_question,
            "answer": answer,
            "analysis": analysis,
        }

        # Include structured evaluation if available
        if current_interview_question:
            event_data["evaluation_criteria"] = (
                current_interview_question.evaluation_criteria
            )
            event_data["question_type"] = current_interview_question.question_type.value

        self._emit(InterviewEvent.create("response_analyzed", **event_data))

    async def _transition_to_candidate_questions(self) -> None:
        """Transition from Q/A to candidate questions phase."""
        if not self.context:
            return

        logger.info("Transitioning to candidate questions phase")

        # Add phase transition delay
        logger.debug(f"Phase transition delay: {PHASE_TRANSITION_DELAY}s")
        self._emit(
            InterviewEvent.create(
                "phase_transition", from_phase="qa", to_phase="candidate_questions"
            )
        )
        await asyncio.sleep(PHASE_TRANSITION_DELAY)

        self.state = InterviewState.CANDIDATE_QUESTIONS
        self.context.in_candidate_questions_phase = True

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="candidate_questions"))

        # Speak the transition remark
        transition_text = (
            self.context.prepared_candidate_questions_transition
            or "That's all the questions I have for you today. Do you have any questions for me about the role or the team?"
        )

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=transition_text,
                phase="candidate_questions_transition",
            )
        )

        # Generate audio on the fly
        logger.debug("Generating TTS for transition on the fly...")
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(transition_text, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            await asyncio.sleep(wait_time)

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="candidate_questions"))

        # Emit event for UI to show candidate question controls
        self._emit(InterviewEvent.create("candidate_questions_started"))

        # Transition to listening for candidate questions
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(
            InterviewEvent.create("listening_started", phase="candidate_questions")
        )

    async def _handle_candidate_question(self, question: str) -> None:
        """Handle a question asked by the candidate."""
        if not self.context:
            return

        # Validate question - filter out invalid inputs
        question_clean = question.strip()
        invalid_markers = [
            "[BLANK_AUDIO]",
            "(BLANK_AUDIO)",
            "[BLANK AUDIO]",
            "[SILENCE]",
            "(SILENCE)",
        ]
        if (
            not question_clean
            or len(question_clean) < 5
            or question_clean.upper() in invalid_markers
        ):
            logger.debug(
                f"Invalid candidate question ('{question_clean}'), returning to listening"
            )
            self._audio_buffer.clear()
            self.state = InterviewState.LISTENING
            self._emit(
                InterviewEvent.create("listening_started", phase="candidate_questions")
            )
            return

        logger.debug(f"Handling candidate question: {question_clean[:50]}...")
        self.context.candidate_questions_asked.append(question_clean)

        self.state = InterviewState.RESPONDING

        # Generate a brief, relevant response to the candidate's question
        response_prompt = f"""You are {self.context.persona.name}, a {self.context.persona.role}, answering a candidate's question during a job interview.
The candidate asked: "{question_clean}"
Give a brief, helpful, and professional answer (2-4 sentences). Be informative but concise.
Don't make up specific details about the company - keep it general.

TTS FORMATTING: Use periods for pauses. NEVER wrap your response in quotation marks. Use contractions naturally.

IMPORTANT: Output ONLY your response. No meta-commentary, no quotes around your answer."""

        response_obj = await self.llm.generate(response_prompt)
        response = strip_quotes(response_obj.text)

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=response,
                phase="candidate_question_response",
            )
        )

        # Generate audio for the response
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(response, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 1000) / 1000.0
            await asyncio.sleep(wait_time)

        # Emit event for UI to decide next action (another question or finish)
        self._emit(
            InterviewEvent.create(
                "candidate_question_answered",
                question=question,
                answer=response,
                question_number=len(self.context.candidate_questions_asked),
            )
        )

        # Go back to listening for more candidate questions
        # The UI will call finish_candidate_questions() when done
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(
            InterviewEvent.create("listening_started", phase="candidate_questions")
        )

    async def finish_candidate_questions(self) -> None:
        """Called when the candidate is done asking questions. Proceed to closing."""
        if not self.context:
            return

        logger.info("Candidate finished asking questions, proceeding to closing")
        self.context.candidate_questions_finished = True

        # Add phase transition delay
        logger.debug(f"Phase transition delay: {PHASE_TRANSITION_DELAY}s")
        self._emit(
            InterviewEvent.create(
                "phase_transition", from_phase="candidate_questions", to_phase="closing"
            )
        )
        await asyncio.sleep(PHASE_TRANSITION_DELAY)

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="closing"))

        # Proceed to closing
        await self._interviewer_action(self._end_interview())

    async def _end_interview(self) -> None:
        """End the interview and generate closing remarks."""
        if (
            not self.context
            or self.state == InterviewState.ENDED
            or self.state == InterviewState.CLOSING
        ):
            return

        self.state = InterviewState.CLOSING

        closing = await self.llm.generate_closing(
            persona_name=self.context.persona.name,
            persona_role=self.context.persona.role,
            questions_asked=len(self.context.questions_asked),
        )

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=closing,
                phase="closing",
            )
        )

        # Generate audio using persona's voice model
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(closing, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            # Wait for closing audio to finish
            wait_time = (tts_result.duration_ms + 1500) / 1000.0
            logger.debug(f"Waiting {wait_time:.1f}s for closing audio to finish...")
            await asyncio.sleep(wait_time)

        # Transition to final listening state for candidate's closing thanks
        logger.debug("Transitioning to final listening for candidate closing")
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._awaiting_closing_thanks = True
        self._emit(InterviewEvent.create("listening_started", phase="closing_response"))

        # Emit ready_to_end event for UI
        self._emit(InterviewEvent.create("ready_to_end"))

        # Start a timeout task - auto-end after 30 seconds if no response
        self._closing_timeout_task = asyncio.create_task(self._closing_timeout())

    async def _closing_timeout(self) -> None:
        """Auto-end the interview if candidate doesn't respond within timeout."""
        try:
            await asyncio.sleep(30)  # 30 second timeout for closing response

            # Only auto-end if we're still waiting for closing thanks
            if self._awaiting_closing_thanks and self.state == InterviewState.LISTENING:
                logger.info("Closing timeout reached, auto-ending interview")
                self._awaiting_closing_thanks = False
                self.state = InterviewState.ENDED
                self._emit(
                    InterviewEvent.create(
                        "interview_ended",
                        session_id=self.context.session_id if self.context else None,
                        total_questions=(
                            self.context.question_count if self.context else 0
                        ),
                        auto_ended=True,
                    )
                )
        except asyncio.CancelledError:
            # Timeout was cancelled because candidate responded
            logger.debug("Closing timeout cancelled - candidate responded")

    async def _speak_closing_acknowledgment(self, candidate_response: str) -> None:
        """Generate and speak a brief acknowledgment to candidate's closing response."""
        if not self.context:
            self.state = InterviewState.ENDED
            self._emit(InterviewEvent.create("interview_ended"))
            return

        self._awaiting_closing_thanks = False

        # Generate a brief, warm acknowledgment
        acknowledgment_prompt = f"""You are {self.context.persona.name}, a {self.context.persona.role}, wrapping up a job interview.
The candidate just said their closing remarks: "{candidate_response}"

Generate a very brief (1-2 sentences) warm acknowledgment and final goodbye. Be professional and encouraging.
Examples: Thank you so much, it was great meeting you! Best of luck. Thanks for your time today, take care!

TTS FORMATTING: Use periods for pauses. NEVER wrap your response in quotation marks.
Keep it natural and concise. Output ONLY the acknowledgment, no quotes."""

        try:
            response_obj = await self.llm.generate(acknowledgment_prompt)
            acknowledgment = strip_quotes(response_obj.text)
        except Exception as e:
            logger.error(f"Error generating acknowledgment: {e}")
            acknowledgment = "Thank you for your time today. Best of luck!"

        self._emit(
            InterviewEvent.create(
                "interviewer_speaking",
                text=acknowledgment,
                phase="closing_acknowledgment",
            )
        )

        # Generate audio for the acknowledgment
        voice_model = (
            self.context.persona.voice_model
            if hasattr(self.context.persona, "voice_model")
            else None
        )
        tts_result = await self.tts.synthesize(acknowledgment, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(
                InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                )
            )
            wait_time = (tts_result.duration_ms + 500) / 1000.0
            await asyncio.sleep(wait_time)

        # Now end the interview
        self.state = InterviewState.ENDED
        self._emit(
            InterviewEvent.create(
                "interview_ended",
                session_id=self.context.session_id,
                total_questions=self.context.question_count,
            )
        )

    async def skip_question(self) -> None:
        """Skip the current question and move to the next."""
        logger.debug(f"skip_question called, current state: {self.state}")

        # CRITICAL: Cancel any active interviewer action immediately
        if self._interviewer_task and not self._interviewer_task.done():
            logger.debug("Cancelling active task during skip")
            self._interviewer_task.cancel()
            try:
                await self._interviewer_task
            except asyncio.CancelledError:
                pass
            self._interviewer_task = None  # Ensure task is cleared

        if self.state not in (
            InterviewState.LISTENING,
            InterviewState.ASKING,
            InterviewState.CANDIDATE_QUESTIONS,
            InterviewState.RESPONDING,
        ):
            logger.debug(f"Cannot skip - wrong state: {self.state}")
            return

        logger.debug(
            f"Skipping current question, question_count: {self.context.question_count if self.context else 0}"
        )
        self._audio_buffer.clear()

        # Clear follow-up state when skipping
        self._awaiting_follow_up_response = False

        if self.context:
            # Handle based on current phase
            if not self.context.greeting_response_received:
                # Skip greeting response, proceed to interviewer intro
                logger.debug(
                    "Skipping greeting response, proceeding to interviewer intro"
                )
                self.context.greeting_response_received = True
                self._emit(InterviewEvent.create("question_skipped", phase="greeting"))

                # Add phase transition delay
                self._emit(
                    InterviewEvent.create(
                        "phase_transition",
                        from_phase="greeting",
                        to_phase="introduction",
                    )
                )
                await asyncio.sleep(PHASE_TRANSITION_DELAY)

                await self._interviewer_action(self._speak_interviewer_introduction())
                return
            elif not self.context.intro_response_received:
                # Skip intro response, start main questions
                logger.debug("Skipping intro response, starting main questions")
                self.context.intro_response_received = True
                self._emit(InterviewEvent.create("question_skipped", phase="intro"))

                # Add phase transition delay
                self._emit(
                    InterviewEvent.create(
                        "phase_transition", from_phase="introduction", to_phase="qa"
                    )
                )
                await asyncio.sleep(PHASE_TRANSITION_DELAY)
                self._emit(InterviewEvent.create("phase_changed", phase="qa"))

                await self._interviewer_action(self._ask_next_question())
                return
            elif self.context.in_candidate_questions_phase:
                # Skip candidate question, finish candidate questions phase
                logger.debug("Skipping candidate question, proceeding to closing")
                self._emit(
                    InterviewEvent.create(
                        "question_skipped", phase="candidate_questions"
                    )
                )
                await self._interviewer_action(self.finish_candidate_questions())
                return

            # Record empty answer for skipped question (only if not already recorded for follow-up skip)
            # Check if we need to record a skip - if last answer isn't already a skip
            if (
                not self.context.answers_given
                or self.context.answers_given[-1] != "[skipped]"
            ):
                self.context.answers_given.append("[skipped]")
            logger.debug(
                f"After skip, answers_given count: {len(self.context.answers_given)}, question_count: {self.context.question_count}"
            )

        self._emit(InterviewEvent.create("question_skipped"))
        await self._interviewer_action(self._ask_next_question())

    async def pause(self) -> None:
        """Pause the interview."""
        if self.state == InterviewState.ENDED:
            return

        self._emit(InterviewEvent.create("interview_paused"))

    async def resume(self) -> None:
        """Resume a paused interview."""
        if self.state == InterviewState.ENDED:
            return

        self._emit(InterviewEvent.create("interview_resumed"))

        # If we were listening, restart listening
        if self.state == InterviewState.LISTENING:
            self._emit(InterviewEvent.create("listening_started"))

    async def end_early(self) -> None:
        """End the interview early at user's request or final completion."""
        if self.state == InterviewState.ENDED:
            return

        # Cancel the timeout task if it exists
        if self._closing_timeout_task and not self._closing_timeout_task.done():
            self._closing_timeout_task.cancel()
            self._closing_timeout_task = None

        # If we are already in closing phase, just finish it up
        if self.state == InterviewState.CLOSING or getattr(
            self, "_awaiting_closing_thanks", False
        ):
            logger.debug("Finishing interview from closing/awaiting_thanks state")
            self._awaiting_closing_thanks = False
            self.state = InterviewState.ENDED
            self._emit(
                InterviewEvent.create(
                    "interview_ended",
                    session_id=self.context.session_id if self.context else None,
                    total_questions=self.context.question_count if self.context else 0,
                )
            )
            return

        await self._end_interview()

    def get_state(self) -> dict:
        """Get current interview state."""
        return {
            "state": self.state.value,
            "question_count": self.context.question_count if self.context else 0,
            "max_questions": self.context.max_questions if self.context else 0,
            "current_question": self.context.current_question if self.context else None,
        }

    async def cleanup(self) -> None:
        """Clean up all resources."""
        # Cancel the closing timeout task if it exists
        if self._closing_timeout_task and not self._closing_timeout_task.done():
            self._closing_timeout_task.cancel()
            self._closing_timeout_task = None

        self._event_handlers.clear()
        self._audio_buffer.clear()
        self._awaiting_closing_thanks = False
        self.context = None
        self.state = InterviewState.ENDED
