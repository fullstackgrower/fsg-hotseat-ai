"""Interview engine for orchestrating Q&A flow."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Callable, Any
from uuid import uuid4

from src.ai.llm import LLMService
from src.ai.speech_to_text import SpeechToText
from src.ai.text_to_speech import TextToSpeech
from src.models.session import SessionPhase
from src.models.persona import InterviewerPersona
from src.services.jd_analyzer import JDAnalyzer, JDAnalysisResult
from src.services.resume_parser import ResumeParser, ResumeData
from src.services.question_generator import QuestionGenerator, InterviewQuestion, QuestionType, QuestionDifficulty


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
    # Pre-generated TTS audio for questions (index -> audio bytes)
    pregenerated_audio: dict[int, bytes] = field(default_factory=dict)
    pregenerated_durations: dict[int, int] = field(default_factory=dict)  # index -> duration_ms
    # Interview phase tracking
    greeting_response_received: bool = False
    interviewer_intro_done: bool = False  # New: interviewer has introduced themselves
    intro_question_asked: bool = False
    intro_response_received: bool = False
    # Candidate questions phase
    in_candidate_questions_phase: bool = False
    candidate_questions_asked: list[str] = field(default_factory=list)
    candidate_questions_finished: bool = False
    # Prepared content
    prepared_intro_question: Optional[str] = None
    prepared_intro_audio: Optional[bytes] = None
    prepared_intro_duration_ms: int = 0
    # Prepared interviewer self-introduction
    prepared_interviewer_intro: Optional[str] = None
    prepared_interviewer_intro_audio: Optional[bytes] = None
    prepared_interviewer_intro_duration_ms: int = 0
    # Prepared transition remark for candidate questions
    prepared_candidate_questions_transition: Optional[str] = None
    prepared_candidate_questions_transition_audio: Optional[bytes] = None
    prepared_candidate_questions_transition_duration_ms: int = 0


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
            timestamp=datetime.now(timezone.utc),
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
        self._is_speaking: bool = False
        self._awaiting_follow_up_response: bool = False  # Track if waiting for follow-up answer

    def on_event(self, handler: Callable[[InterviewEvent], None]) -> None:
        """Register an event handler."""
        self._event_handlers.append(handler)

    def _emit(self, event: InterviewEvent) -> None:
        """Emit an event to all handlers."""
        for handler in self._event_handlers:
            try:
                handler(event)
            except Exception as e:
                print(f"Event handler error: {e}")

    async def start_interview_with_prepared_content(
        self,
        session_id: str,
        persona: InterviewerPersona,
        prepared_content: dict,
    ) -> None:
        """Start an interview using pre-prepared content (no regeneration)."""
        print(f"[InterviewEngine] Starting interview with prepared content for session: {session_id}")
        print(f"[InterviewEngine] Persona: {persona.name} ({persona.role})")
        print(f"[InterviewEngine] Questions: {len(prepared_content.get('questions', []))}")
        print(f"[InterviewEngine] Has intro question: {prepared_content.get('intro_question') is not None}")
        print(f"[InterviewEngine] Has interviewer intro: {prepared_content.get('interviewer_intro') is not None}")
        print(f"[InterviewEngine] Has candidate questions transition: {prepared_content.get('candidate_questions_transition') is not None}")

        # Store prepared questions as simple objects
        questions = prepared_content.get("questions", [])
        question_audio = prepared_content.get("question_audio", [])

        self.context = InterviewContext(
            session_id=session_id,
            persona=persona,
            max_questions=len(questions),
        )

        # Load interviewer self-introduction if available
        if prepared_content.get("interviewer_intro"):
            self.context.prepared_interviewer_intro = prepared_content["interviewer_intro"]
            if prepared_content.get("interviewer_intro_audio"):
                import base64
                self.context.prepared_interviewer_intro_audio = base64.b64decode(prepared_content["interviewer_intro_audio"])
                self.context.prepared_interviewer_intro_duration_ms = prepared_content.get("interviewer_intro_duration_ms", 3000)
            print(f"[InterviewEngine] Loaded interviewer intro: {self.context.prepared_interviewer_intro[:50]}...")

        # Load intro question if available
        if prepared_content.get("intro_question"):
            self.context.prepared_intro_question = prepared_content["intro_question"]
            if prepared_content.get("intro_audio"):
                import base64
                self.context.prepared_intro_audio = base64.b64decode(prepared_content["intro_audio"])
                self.context.prepared_intro_duration_ms = prepared_content.get("intro_duration_ms", 3000)
            print(f"[InterviewEngine] Loaded intro question: {self.context.prepared_intro_question[:50]}...")

        # Load candidate questions transition if available
        if prepared_content.get("candidate_questions_transition"):
            self.context.prepared_candidate_questions_transition = prepared_content["candidate_questions_transition"]
            if prepared_content.get("candidate_questions_transition_audio"):
                import base64
                self.context.prepared_candidate_questions_transition_audio = base64.b64decode(prepared_content["candidate_questions_transition_audio"])
                self.context.prepared_candidate_questions_transition_duration_ms = prepared_content.get("candidate_questions_transition_duration_ms", 3000)
            print(f"[InterviewEngine] Loaded transition: {self.context.prepared_candidate_questions_transition[:50]}...")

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

            # Store pre-generated audio if available
            if i < len(question_audio) and question_audio[i]:
                import base64
                audio_data = base64.b64decode(question_audio[i]["audio"])
                self.context.pregenerated_audio[i] = audio_data
                self.context.pregenerated_durations[i] = question_audio[i].get("duration_ms", 3000)

        self.state = InterviewState.GREETING

        self._emit(InterviewEvent.create(
            "interview_started",
            session_id=session_id,
            persona_name=persona.name,
        ))

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="greeting"))

        # Play the prepared greeting (no generation needed)
        print("[InterviewEngine] Playing prepared greeting...")
        await self._play_prepared_greeting(prepared_content)

    async def _play_prepared_greeting(self, prepared_content: dict) -> None:
        """Play the pre-prepared greeting."""
        if not self.context:
            print("[InterviewEngine] No context, skipping greeting")
            return

        greeting = prepared_content.get("greeting", "")
        greeting_audio = prepared_content.get("greeting_audio")
        greeting_duration_ms = prepared_content.get("greeting_duration_ms", 3000)

        print(f"[InterviewEngine] Playing greeting: {greeting[:100] if greeting else 'EMPTY'}...")
        print(f"[InterviewEngine] Has greeting audio: {bool(greeting_audio)}, duration: {greeting_duration_ms}ms")

        if greeting:
            self._emit(InterviewEvent.create(
                "interviewer_speaking",
                text=greeting,
                phase="greeting",
            ))

        # Play pre-generated audio
        if greeting_audio:
            import base64
            try:
                audio_data = base64.b64decode(greeting_audio)
                print(f"[InterviewEngine] Decoded greeting audio, size: {len(audio_data)} bytes")
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=audio_data,
                ))
                # Wait for greeting audio to finish
                wait_time = (greeting_duration_ms + 500) / 1000.0
                print(f"[InterviewEngine] Waiting {wait_time:.1f}s for greeting to finish...")
                await asyncio.sleep(wait_time)
                print("[InterviewEngine] Greeting wait complete")
            except Exception as e:
                print(f"[InterviewEngine] Error decoding greeting audio: {e}")
        else:
            print("[InterviewEngine] No pre-generated greeting audio, generating on the fly...")
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(greeting or "Hello, welcome to this interview.", voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                print(f"[InterviewEngine] Generated fallback greeting audio, size: {len(tts_result.audio_data)} bytes")
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                await asyncio.sleep(wait_time)
            else:
                print("[InterviewEngine] WARNING: Could not generate any greeting audio!")

        # Transition to listening for greeting response
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        print("[InterviewEngine] Transitioning to LISTENING state for greeting response")
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started", phase="greeting_response"))

    async def start_interview(
        self,
        session_id: str,
        persona: InterviewerPersona,
        job_description: Optional[str] = None,
        resume_summary: Optional[str] = None,
        max_questions: int = 10,
    ) -> None:
        """Start a new interview session (generates content on the fly)."""
        print(f"[InterviewEngine] Starting interview for session: {session_id}")
        print(f"[InterviewEngine] Persona: {persona.name} ({persona.role})")
        print(f"[InterviewEngine] Has JD: {job_description is not None}")
        print(f"[InterviewEngine] Has Resume: {resume_summary is not None}")

        self.context = InterviewContext(
            session_id=session_id,
            persona=persona,
            job_description=job_description,
            resume_summary=resume_summary,
            max_questions=max_questions,
        )
        self.state = InterviewState.GREETING

        self._emit(InterviewEvent.create(
            "interview_started",
            session_id=session_id,
            persona_name=persona.name,
        ))

        # Analyze JD and resume if provided, then pre-generate tailored questions
        if job_description:
            print("[InterviewEngine] Preparing tailored questions...")
            await self._prepare_tailored_questions(job_description, resume_summary)

        # Generate and speak greeting
        print("[InterviewEngine] Generating greeting...")
        await self._speak_greeting()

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

        # Pre-generate TTS audio for all questions concurrently for lower latency
        print(f"[InterviewEngine] Pre-generating TTS for {len(self.context.prepared_questions)} questions...")
        voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None

        async def generate_tts_for_question(idx: int, q: InterviewQuestion):
            try:
                result = await self.tts.synthesize(q.question, voice_model=voice_model)
                if result and result.audio_data:
                    self.context.pregenerated_audio[idx] = result.audio_data
                    self.context.pregenerated_durations[idx] = result.duration_ms
                    print(f"[InterviewEngine] Pre-generated TTS for Q{idx+1}: {result.duration_ms}ms")
            except Exception as e:
                print(f"[InterviewEngine] Failed to pre-generate TTS for Q{idx+1}: {e}")

        # Run TTS generation concurrently for all questions
        await asyncio.gather(*[
            generate_tts_for_question(i, q)
            for i, q in enumerate(self.context.prepared_questions)
        ])

        print(f"[InterviewEngine] Pre-generated {len(self.context.pregenerated_audio)} TTS audio clips")

        self._emit(InterviewEvent.create(
            "questions_prepared",
            count=len(self.context.prepared_questions),
            has_jd_analysis=self.context.jd_analysis is not None,
            has_resume=self.context.resume_data is not None,
            pregenerated_tts=len(self.context.pregenerated_audio),
        ))

    async def _speak_greeting(self) -> None:
        """Generate and speak the interviewer greeting."""
        if not self.context:
            print("[InterviewEngine] No context, skipping greeting")
            return

        print("[InterviewEngine] Calling LLM to generate greeting...")
        greeting = await self.llm.generate_greeting(
            persona_name=self.context.persona.name,
            persona_role=self.context.persona.role,
            candidate_context=self.context.resume_summary,
        )
        print(f"[InterviewEngine] Generated greeting: {greeting[:100]}...")

        self._emit(InterviewEvent.create(
            "interviewer_speaking",
            text=greeting,
            phase="greeting",
        ))

        # Generate audio using persona's voice model
        voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
        print(f"[InterviewEngine] Calling TTS to synthesize audio with voice: {voice_model or 'default'}...")
        tts_result = await self.tts.synthesize(greeting, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            print(f"[InterviewEngine] Generated audio, size: {len(tts_result.audio_data)} bytes, duration: {tts_result.duration_ms}ms")
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=tts_result.audio_data,
            ))
            # Wait for greeting audio to finish before asking first question
            # Add a small buffer (500ms) for playback latency
            wait_time = (tts_result.duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for greeting to finish...")
            await asyncio.sleep(wait_time)
        else:
            print("[InterviewEngine] TTS returned no audio data!")

        # Transition to asking first question
        self.state = InterviewState.ASKING
        await self._ask_next_question()

    async def _ask_next_question(self) -> None:
        """Generate and ask the next interview question."""
        if not self.context:
            return

        # Check if we've asked enough questions
        if self.context.question_count >= self.context.max_questions:
            # Transition to candidate questions phase instead of closing directly
            await self._transition_to_candidate_questions()
            return

        self.state = InterviewState.ASKING

        question: str
        interview_question: Optional[InterviewQuestion] = None

        # Use prepared questions if available
        if self.context.prepared_questions and self.context.question_count < len(self.context.prepared_questions):
            print(f"[InterviewEngine] Getting prepared question at index {self.context.question_count} of {len(self.context.prepared_questions)}")
            interview_question = self.context.prepared_questions[self.context.question_count]
            question = interview_question.question
            print(f"[InterviewEngine] Question text: {question[:80]}...")
            self.context.current_interview_question = interview_question
        else:
            # Fall back to LLM generation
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
        print(f"[InterviewEngine] Incremented question_count to {self.context.question_count}, total asked: {len(self.context.questions_asked)}")

        # Emit question event with additional metadata if from prepared questions
        event_data = {
            "question": question,
            "question_number": self.context.question_count,
        }
        if interview_question:
            event_data.update({
                "question_type": interview_question.question_type.value,
                "difficulty": interview_question.difficulty.value,
                "topic": interview_question.topic,
                "follow_ups": interview_question.follow_ups,
            })

        self._emit(InterviewEvent.create("question_asked", **event_data))

        # Use pre-generated audio if available, otherwise generate on the fly
        question_idx = self.context.question_count - 1  # Already incremented above
        if question_idx in self.context.pregenerated_audio:
            print(f"[InterviewEngine] Using pre-generated audio for Q{self.context.question_count}")
            audio_data = self.context.pregenerated_audio[question_idx]
            duration_ms = self.context.pregenerated_durations.get(question_idx, 3000)
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=audio_data,
            ))
            # Wait for audio to finish
            wait_time = (duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for question to finish...")
            await asyncio.sleep(wait_time)
        else:
            # Generate audio using persona's voice model (fallback)
            print(f"[InterviewEngine] Generating TTS for Q{self.context.question_count} on the fly...")
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(question, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                # Wait for question audio to finish before listening
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                print(f"[InterviewEngine] Waiting {wait_time:.1f}s for question to finish...")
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
            if not hasattr(self, '_ignored_audio_bytes'):
                self._ignored_audio_bytes = 0
            self._ignored_audio_bytes += len(audio_data)
            if self._ignored_audio_bytes % 64000 < len(audio_data):
                print(f"[InterviewEngine] Ignoring audio - wrong state: {self.state.value}, total ignored: {self._ignored_audio_bytes} bytes")
            return

        self._audio_buffer.extend(audio_data)

    async def process_speech_end(self) -> None:
        """Called when speech detection indicates end of utterance."""
        print(f"[InterviewEngine] process_speech_end called, current state: {self.state}")
        if self.state != InterviewState.LISTENING:
            print(f"[InterviewEngine] Cannot process speech_end - wrong state: {self.state}")
            return

        if not self._audio_buffer:
            print("[InterviewEngine] No audio buffer to process")
            # No audio, handle based on current phase
            if self.context:
                if not self.context.greeting_response_received:
                    # Skip greeting response, ask intro question
                    print("[InterviewEngine] Skipping greeting response, asking intro question")
                    self.context.greeting_response_received = True
                    await self._ask_intro_question()
                    return
                elif not self.context.intro_response_received:
                    # Skip intro response, start main questions
                    print("[InterviewEngine] Skipping intro response, starting main questions")
                    self.context.intro_response_received = True
                    await self._ask_next_question()
                    return
            # Normal case: move to next question
            await self._ask_next_question()
            return

        self.state = InterviewState.PROCESSING
        self._emit(InterviewEvent.create("processing_started"))

        # Transcribe audio
        audio_bytes = bytes(self._audio_buffer)
        self._audio_buffer.clear()

        transcription = await self.stt.transcribe(audio_bytes)

        if not transcription or not transcription.text.strip():
            # No speech detected, go back to listening
            # Clear audio buffer to prevent echo
            self._audio_buffer.clear()
            self.state = InterviewState.LISTENING
            self._emit(InterviewEvent.create("listening_started"))
            return

        self._emit(InterviewEvent.create(
            "transcription_complete",
            text=transcription.text,
            confidence=transcription.confidence,
        ))

        # Store answer
        if self.context:
            self.context.answers_given.append(transcription.text)

        # Analyze response (in background)
        asyncio.create_task(self._analyze_response(transcription.text))

        # Move to next question or response
        await self._respond_to_answer(transcription.text)

    async def _respond_to_answer(self, answer: str) -> None:
        """Generate a brief response to the candidate's answer."""
        if not self.context:
            return

        self.state = InterviewState.RESPONDING

        # Check which phase we're in
        if not self.context.greeting_response_received:
            # This is the response to the greeting - speak interviewer intro next
            print("[InterviewEngine] Received greeting response, will speak interviewer intro")
            self.context.greeting_response_received = True

            # Add phase transition delay
            print(f"[InterviewEngine] Phase transition delay: {PHASE_TRANSITION_DELAY}s")
            self._emit(InterviewEvent.create("phase_transition", from_phase="greeting", to_phase="introduction"))
            await asyncio.sleep(PHASE_TRANSITION_DELAY)

            # Speak interviewer self-introduction, then ask intro question
            # Phase change event is emitted AFTER intro is spoken (in _speak_interviewer_introduction)
            await self._speak_interviewer_introduction()
            return

        if not self.context.intro_response_received:
            # This is the response to the intro question - start with generated questions
            print("[InterviewEngine] Received intro response, will start main questions")
            self.context.intro_response_received = True

            # Generate a brief acknowledgment for the intro response
            response = await self.llm.generate_response(
                persona_role=self.context.persona.role,
                question=self.context.prepared_intro_question or "Tell me about yourself",
                answer=answer,
            )
            if response:
                self._emit(InterviewEvent.create(
                    "interviewer_speaking",
                    text=response,
                    phase="response",
                ))
                voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
                tts_result = await self.tts.synthesize(response, voice_model=voice_model)
                if tts_result and tts_result.audio_data:
                    self._emit(InterviewEvent.create(
                        "audio_generated",
                        audio=tts_result.audio_data,
                    ))
                    wait_time = (tts_result.duration_ms + 500) / 1000.0
                    await asyncio.sleep(wait_time)

            # Add phase transition delay
            print(f"[InterviewEngine] Phase transition delay: {PHASE_TRANSITION_DELAY}s")
            self._emit(InterviewEvent.create("phase_transition", from_phase="introduction", to_phase="qa"))
            await asyncio.sleep(PHASE_TRANSITION_DELAY)

            # Emit phase change event AFTER transition delay, right before first question
            self._emit(InterviewEvent.create("phase_changed", phase="qa"))

            # Now ask the first generated question
            await self._ask_next_question()
            return

        # Check if we're in candidate questions phase
        if self.context.in_candidate_questions_phase:
            # This is a candidate question - generate response
            await self._handle_candidate_question(answer)
            return

        # Normal question response handling
        # Track if we've already done a follow-up for this question
        is_follow_up_response = getattr(self, '_awaiting_follow_up_response', False)

        # Check if we should ask a follow-up based on the current question
        # Only ask follow-up if:
        # 1. We have follow-up questions available
        # 2. Answer is substantive (>50 chars)
        # 3. We haven't already asked a follow-up for this question
        should_follow_up = (
            not is_follow_up_response and
            self.context.current_interview_question and
            self.context.current_interview_question.follow_ups and
            len(answer) > 50  # Only follow up on substantive answers
        )

        if should_follow_up:
            # Use the question generator to create a contextual follow-up
            follow_up = await self.question_generator.generate_follow_up(
                original_question=self.context.current_question or "",
                candidate_answer=answer,
                depth="moderate",
            )

            if follow_up:
                print(f"[InterviewEngine] Asking follow-up question: {follow_up[:50]}...")
                self._emit(InterviewEvent.create(
                    "interviewer_speaking",
                    text=follow_up,
                    phase="follow_up",
                    is_follow_up=True,
                ))

                # Generate audio using persona's voice model
                voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
                tts_result = await self.tts.synthesize(follow_up, voice_model=voice_model)
                if tts_result and tts_result.audio_data:
                    self._emit(InterviewEvent.create(
                        "audio_generated",
                        audio=tts_result.audio_data,
                    ))
                    # Wait for follow-up question to finish
                    wait_time = (tts_result.duration_ms + 500) / 1000.0
                    await asyncio.sleep(wait_time)

                # Mark that we're awaiting follow-up response
                self._awaiting_follow_up_response = True

                # IMPORTANT: Transition to LISTENING to wait for follow-up response
                # Don't immediately move to next question!
                self._audio_buffer.clear()
                self.state = InterviewState.LISTENING
                self._emit(InterviewEvent.create("listening_started", phase="follow_up_response"))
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
            self._emit(InterviewEvent.create(
                "interviewer_speaking",
                text=response,
                phase="response",
            ))

            # Generate audio using persona's voice model
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(response, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                # Wait for response audio to finish before asking next question
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                await asyncio.sleep(wait_time)

        # Ask next question
        await self._ask_next_question()

    async def _speak_interviewer_introduction(self) -> None:
        """Speak the interviewer's self-introduction, then ask intro question."""
        if not self.context:
            return

        self.state = InterviewState.INTERVIEWER_INTRO
        self.context.interviewer_intro_done = True

        # Emit phase change event NOW that we're actually in the introduction phase
        self._emit(InterviewEvent.create("phase_changed", phase="introduction"))

        intro_text = self.context.prepared_interviewer_intro or f"Great to meet you! I'm {self.context.persona.name}, and I work as a {self.context.persona.role}. Today we'll go through some questions about your experience, and you'll have a chance to ask me questions at the end."

        print(f"[InterviewEngine] Speaking interviewer introduction: {intro_text[:50]}...")

        self._emit(InterviewEvent.create(
            "interviewer_speaking",
            text=intro_text,
            phase="interviewer_intro",
        ))

        # Use pre-generated audio if available
        if self.context.prepared_interviewer_intro_audio:
            print("[InterviewEngine] Using pre-generated audio for interviewer intro")
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=self.context.prepared_interviewer_intro_audio,
            ))
            wait_time = (self.context.prepared_interviewer_intro_duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for interviewer intro to finish...")
            await asyncio.sleep(wait_time)
        else:
            # Generate audio on the fly
            print("[InterviewEngine] Generating TTS for interviewer intro on the fly...")
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(intro_text, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                await asyncio.sleep(wait_time)

        # Now ask the intro question
        await self._ask_intro_question()

    async def _ask_intro_question(self) -> None:
        """Ask the 'Tell me about yourself' intro question."""
        if not self.context:
            return

        self.state = InterviewState.ASKING
        self.context.intro_question_asked = True

        intro_question = self.context.prepared_intro_question or "So, tell me a little about yourself and what brings you here today."

        self._emit(InterviewEvent.create(
            "question_asked",
            question=intro_question,
            question_number=0,  # Intro question is question 0
            question_type="intro",
            is_intro=True,
        ))

        # Use pre-generated audio if available
        if self.context.prepared_intro_audio:
            print(f"[InterviewEngine] Using pre-generated audio for intro question")
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=self.context.prepared_intro_audio,
            ))
            wait_time = (self.context.prepared_intro_duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for intro question to finish...")
            await asyncio.sleep(wait_time)
        else:
            # Generate audio on the fly
            print("[InterviewEngine] Generating TTS for intro question on the fly...")
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(intro_question, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                await asyncio.sleep(wait_time)

        # Transition to listening for intro response
        # Clear audio buffer to prevent echo from interviewer's audio
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started", phase="intro_response"))

    async def _analyze_response(self, answer: str) -> None:
        """Analyze the candidate's response in the background."""
        if not self.context:
            return

        analysis = await self.llm.analyze_response(
            question=self.context.current_question or "",
            response=answer,
            job_description=self.context.job_description,
        )

        event_data = {
            "question": self.context.current_question,
            "answer": answer,
            "analysis": analysis,
        }

        # Include structured evaluation if available
        if self.context.current_interview_question:
            event_data["evaluation_criteria"] = self.context.current_interview_question.evaluation_criteria
            event_data["question_type"] = self.context.current_interview_question.question_type.value

        self._emit(InterviewEvent.create("response_analyzed", **event_data))

    async def _transition_to_candidate_questions(self) -> None:
        """Transition from Q/A to candidate questions phase."""
        if not self.context:
            return

        print("[InterviewEngine] Transitioning to candidate questions phase")

        # Add phase transition delay
        print(f"[InterviewEngine] Phase transition delay: {PHASE_TRANSITION_DELAY}s")
        self._emit(InterviewEvent.create("phase_transition", from_phase="qa", to_phase="candidate_questions"))
        await asyncio.sleep(PHASE_TRANSITION_DELAY)

        self.state = InterviewState.CANDIDATE_QUESTIONS
        self.context.in_candidate_questions_phase = True

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="candidate_questions"))

        # Speak the transition remark
        transition_text = self.context.prepared_candidate_questions_transition or "That's all the questions I have for you today. Do you have any questions for me about the role or the team?"

        self._emit(InterviewEvent.create(
            "interviewer_speaking",
            text=transition_text,
            phase="candidate_questions_transition",
        ))

        # Use pre-generated audio if available
        if self.context.prepared_candidate_questions_transition_audio:
            print("[InterviewEngine] Using pre-generated audio for transition")
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=self.context.prepared_candidate_questions_transition_audio,
            ))
            wait_time = (self.context.prepared_candidate_questions_transition_duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for transition to finish...")
            await asyncio.sleep(wait_time)
        else:
            # Generate audio on the fly
            print("[InterviewEngine] Generating TTS for transition on the fly...")
            voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
            tts_result = await self.tts.synthesize(transition_text, voice_model=voice_model)
            if tts_result and tts_result.audio_data:
                self._emit(InterviewEvent.create(
                    "audio_generated",
                    audio=tts_result.audio_data,
                ))
                wait_time = (tts_result.duration_ms + 500) / 1000.0
                await asyncio.sleep(wait_time)

        # Emit event for UI to show candidate question controls
        self._emit(InterviewEvent.create("candidate_questions_started"))

        # Transition to listening for candidate questions
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started", phase="candidate_questions"))

    async def _handle_candidate_question(self, question: str) -> None:
        """Handle a question asked by the candidate."""
        if not self.context:
            return

        print(f"[InterviewEngine] Handling candidate question: {question[:50]}...")
        self.context.candidate_questions_asked.append(question)

        self.state = InterviewState.RESPONDING

        # Generate a brief, relevant response to the candidate's question
        response_prompt = f"""You are {self.context.persona.name}, a {self.context.persona.role}, answering a candidate's question during a job interview.
The candidate asked: "{question}"
Give a brief, helpful, and professional answer (2-4 sentences). Be informative but concise.
Don't make up specific details about the company - keep it general."""

        response_obj = await self.llm.generate(response_prompt)
        response = response_obj.text.strip()

        self._emit(InterviewEvent.create(
            "interviewer_speaking",
            text=response,
            phase="candidate_question_response",
        ))

        # Generate audio for the response
        voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
        tts_result = await self.tts.synthesize(response, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=tts_result.audio_data,
            ))
            wait_time = (tts_result.duration_ms + 500) / 1000.0
            await asyncio.sleep(wait_time)

        # Emit event for UI to decide next action (another question or finish)
        self._emit(InterviewEvent.create(
            "candidate_question_answered",
            question=question,
            answer=response,
            question_number=len(self.context.candidate_questions_asked),
        ))

        # Go back to listening for more candidate questions
        # The UI will call finish_candidate_questions() when done
        self._audio_buffer.clear()
        self.state = InterviewState.LISTENING
        self._emit(InterviewEvent.create("listening_started", phase="candidate_questions"))

    async def finish_candidate_questions(self) -> None:
        """Called when the candidate is done asking questions. Proceed to closing."""
        if not self.context:
            return

        print("[InterviewEngine] Candidate finished asking questions, proceeding to closing")
        self.context.candidate_questions_finished = True

        # Add phase transition delay
        print(f"[InterviewEngine] Phase transition delay: {PHASE_TRANSITION_DELAY}s")
        self._emit(InterviewEvent.create("phase_transition", from_phase="candidate_questions", to_phase="closing"))
        await asyncio.sleep(PHASE_TRANSITION_DELAY)

        # Emit phase change event
        self._emit(InterviewEvent.create("phase_changed", phase="closing"))

        # Proceed to closing
        await self._end_interview()

    async def _end_interview(self) -> None:
        """End the interview and generate closing remarks."""
        if not self.context:
            return

        self.state = InterviewState.CLOSING

        closing = await self.llm.generate_closing(
            persona_name=self.context.persona.name,
            persona_role=self.context.persona.role,
            questions_asked=len(self.context.questions_asked),
        )

        self._emit(InterviewEvent.create(
            "interviewer_speaking",
            text=closing,
            phase="closing",
        ))

        # Generate audio using persona's voice model
        voice_model = self.context.persona.voice_model if hasattr(self.context.persona, 'voice_model') else None
        tts_result = await self.tts.synthesize(closing, voice_model=voice_model)
        if tts_result and tts_result.audio_data:
            self._emit(InterviewEvent.create(
                "audio_generated",
                audio=tts_result.audio_data,
            ))
            # Wait for closing audio to finish before ending
            wait_time = (tts_result.duration_ms + 500) / 1000.0
            print(f"[InterviewEngine] Waiting {wait_time:.1f}s for closing audio to finish...")
            await asyncio.sleep(wait_time)

        self.state = InterviewState.ENDED
        self._emit(InterviewEvent.create(
            "interview_ended",
            session_id=self.context.session_id,
            total_questions=self.context.question_count,
        ))

    async def skip_question(self) -> None:
        """Skip the current question and move to the next."""
        print(f"[InterviewEngine] skip_question called, current state: {self.state}")
        print(f"[InterviewEngine] Awaiting follow-up response: {self._awaiting_follow_up_response}")

        if self.state not in (InterviewState.LISTENING, InterviewState.ASKING, InterviewState.CANDIDATE_QUESTIONS, InterviewState.RESPONDING):
            print(f"[InterviewEngine] Cannot skip - wrong state: {self.state}")
            return

        print(f"[InterviewEngine] Skipping current question, question_count: {self.context.question_count if self.context else 0}")
        self._audio_buffer.clear()

        # Clear follow-up state when skipping
        self._awaiting_follow_up_response = False

        if self.context:
            # Handle based on current phase
            if not self.context.greeting_response_received:
                # Skip greeting response, proceed to interviewer intro
                print("[InterviewEngine] Skipping greeting response, proceeding to interviewer intro")
                self.context.greeting_response_received = True
                self._emit(InterviewEvent.create("question_skipped", phase="greeting"))

                # Add phase transition delay
                self._emit(InterviewEvent.create("phase_transition", from_phase="greeting", to_phase="introduction"))
                await asyncio.sleep(PHASE_TRANSITION_DELAY)

                await self._speak_interviewer_introduction()
                return
            elif not self.context.intro_response_received:
                # Skip intro response, start main questions
                print("[InterviewEngine] Skipping intro response, starting main questions")
                self.context.intro_response_received = True
                self._emit(InterviewEvent.create("question_skipped", phase="intro"))

                # Add phase transition delay
                self._emit(InterviewEvent.create("phase_transition", from_phase="introduction", to_phase="qa"))
                await asyncio.sleep(PHASE_TRANSITION_DELAY)
                self._emit(InterviewEvent.create("phase_changed", phase="qa"))

                await self._ask_next_question()
                return
            elif self.context.in_candidate_questions_phase:
                # Skip candidate question, finish candidate questions phase
                print("[InterviewEngine] Skipping candidate question, proceeding to closing")
                self._emit(InterviewEvent.create("question_skipped", phase="candidate_questions"))
                await self.finish_candidate_questions()
                return

            # Record empty answer for skipped question (only if not already recorded for follow-up skip)
            # Check if we need to record a skip - if last answer isn't already a skip
            if not self.context.answers_given or self.context.answers_given[-1] != "[skipped]":
                self.context.answers_given.append("[skipped]")
            print(f"[InterviewEngine] After skip, answers_given count: {len(self.context.answers_given)}, question_count: {self.context.question_count}")

        self._emit(InterviewEvent.create("question_skipped"))
        await self._ask_next_question()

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
        """End the interview early at user's request."""
        if self.state == InterviewState.ENDED:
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
        self._event_handlers.clear()
        self._audio_buffer.clear()
        self.context = None
        self.state = InterviewState.ENDED
