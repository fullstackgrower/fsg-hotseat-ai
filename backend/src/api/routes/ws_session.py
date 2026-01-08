"""WebSocket handler for real-time interview sessions."""

import asyncio
import json
import logging
from datetime import UTC, datetime
from typing import Optional

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.routes.reports import _report_generation_in_progress
from src.api.routes.sessions import _prepared_sessions
from src.api.websocket import manager
from src.models.session import InterviewSession, SessionPhase, SessionStatus
from src.services.audio_recorder import AudioRecorder, SilenceDetector
from src.services.interview_engine import InterviewEngine, InterviewEvent
from src.services.persona_service import PersonaService
from src.services.report_generator import ReportGenerator
from src.services.session_service import SessionService
from src.services.transcript_service import TranscriptService
from src.storage.database import get_db, get_session

router = APIRouter(prefix="/ws", tags=["websocket"])

# Track active handlers by session ID to clean them up on reconnection
_active_handlers: dict[str, "SessionWebSocketHandler"] = {}


class SessionWebSocketHandler:
    """Handles WebSocket communication for an interview session."""

    def __init__(
        self,
        websocket: WebSocket,
        session_id: str,
        db: AsyncSession,
    ):
        self.websocket = websocket
        self.session_id = session_id
        self.db = db
        self.db_lock = asyncio.Lock()

        # Services
        self.session_service = SessionService(db)
        self.persona_service = PersonaService(db)
        self.transcript_service = TranscriptService(db)

        # Interview engine (created on start)
        self.engine: Optional[InterviewEngine] = None
        self.audio_recorder: Optional[AudioRecorder] = None
        self.silence_detector: Optional[SilenceDetector] = None

        # State
        self._is_active = False
        self._receive_task: Optional[asyncio.Task] = None

        # Event queue for sequential processing (prevents out-of-order event delivery)
        self._event_queue: asyncio.Queue[InterviewEvent] = asyncio.Queue()
        self._event_processor_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the WebSocket session handler."""
        logger.info(f"Starting session handler for session: {self.session_id}")

        # Validate session exists and is in correct state
        session = await self.session_service.get(self.session_id)
        if not session:
            logger.warning(f"Session not found: {self.session_id}")
            await self._send_error("Session not found")
            return

        logger.debug(f"Session status: {session.status}")
        # session.status is stored as string (.value) in database
        valid_statuses = (
            SessionStatus.CREATED.value,
            SessionStatus.ACTIVE.value,
            SessionStatus.PAUSED.value,
        )
        if session.status not in valid_statuses:
            await self._send_error(
                f"Session cannot be started (status: {session.status})"
            )
            return

        # Get persona
        persona = await self.persona_service.get(session.persona_id)
        if not persona:
            logger.warning(f"Persona not found: {session.persona_id}")
            await self._send_error("Persona not found")
            return

        logger.debug(f"Using persona: {persona.name} ({persona.role})")

        # Initialize audio recorder
        storage_path = await self.session_service.get_session_folder(self.session_id)
        self.audio_recorder = AudioRecorder(output_dir=storage_path)
        # Disable automatic silence detection - let user control flow with Next/Skip buttons
        # self.silence_detector = SilenceDetector()
        self.silence_detector = None

        # Check if this is a reconnection to an already-started interview BEFORE changing status
        is_reconnection = session.status in (
            SessionStatus.ACTIVE.value,
            SessionStatus.PAUSED.value,
        )

        # Initialize interview engine
        logger.debug("Initializing interview engine...")
        self.engine = InterviewEngine()
        self.engine.on_event(self._handle_engine_event)

        # Start session if not already active
        if session.status == SessionStatus.CREATED.value:
            async with self.db_lock:
                await self.session_service.start(self.session_id)

        self._is_active = True

        # Start event processor task to ensure sequential event delivery
        self._event_processor_task = asyncio.create_task(self._process_event_queue())

        # Send connection confirmation
        await self._send(
            {
                "type": "connected",
                "session_id": self.session_id,
                "persona": {
                    "id": persona.id,
                    "name": persona.name,
                    "role": persona.role,
                },
                "is_reconnection": is_reconnection,
            }
        )

        # For reconnections, check if we need to start the interview or just resume
        if is_reconnection:
            logger.info(f"Reconnection detected for session: {self.session_id}")
            # Check if the engine has actually started an interview
            # If engine is IDLE, we need to start the interview (it was never started)
            if self.engine.state.value == "idle":
                logger.debug(
                    "Engine is IDLE - interview was never started, will start now"
                )
                # Don't return - fall through to start the interview
            else:
                logger.debug(
                    f"Engine state is {self.engine.state.value} - resuming existing interview"
                )
                # Just start audio recording and go to listening mode
                logger.debug("Starting audio recording...")
                await self.audio_recorder.start("session_audio.wav")
                # Tell frontend we're ready to listen
                await self._send({"type": "listening_started"})
                return

        # Check if we have prepared content from the preparation phase
        logger.debug(f"Checking prepared content cache for session: {self.session_id}")
        logger.debug(f"Available sessions in cache: {list(_prepared_sessions.keys())}")
        prepared_content = _prepared_sessions.get(self.session_id)

        if prepared_content:
            logger.debug(f"Found prepared content for session: {self.session_id}")
            logger.debug(f"Prepared content keys: {list(prepared_content.keys())}")
            logger.debug(
                f"Prepared: greeting={bool(prepared_content.get('greeting'))}, "
                f"greeting_audio={bool(prepared_content.get('greeting_audio'))}, "
                f"greeting_duration_ms={prepared_content.get('greeting_duration_ms', 0)}, "
                f"questions={len(prepared_content.get('questions', []))}, "
                f"question_audio={len(prepared_content.get('question_audio', []))}, "
                f"closing={bool(prepared_content.get('closing'))}"
            )

            # Start interview with prepared content (no regeneration needed!)
            logger.debug("Starting interview with prepared content...")
            await self.engine.start_interview_with_prepared_content(
                session_id=self.session_id,
                persona=persona,
                prepared_content=prepared_content,
            )
        else:
            # Fallback: Get job description and generate content on the fly
            logger.debug("No prepared content found, generating on the fly...")
            job_description_text = None
            resume_text = None
            if session.job_description_id:
                logger.debug(f"Loading job description: {session.job_description_id}")
                from sqlalchemy import select

                from src.models.job_description import JobDescription

                result = await self.db.execute(
                    select(JobDescription).where(
                        JobDescription.id == session.job_description_id
                    )
                )
                jd = result.scalar_one_or_none()
                if jd:
                    job_description_text = jd.raw_text
                    logger.debug(
                        f"Loaded JD: {jd.title or 'Untitled'} ({len(job_description_text)} chars)"
                    )

            # Get resume from profile
            from sqlalchemy import select as sel

            from src.models.user_profile import UserProfile

            result = await self.db.execute(
                sel(UserProfile).where(UserProfile.id == session.profile_id)
            )
            profile = result.scalar_one_or_none()
            if profile and profile.resume_text:
                resume_text = profile.resume_text
                logger.debug(f"Loaded resume: {len(resume_text)} chars")

            # Start interview (generates content on the fly)
            logger.debug("Starting interview...")
            await self.engine.start_interview(
                session_id=self.session_id,
                persona=persona,
                job_description=job_description_text,
                resume_summary=resume_text,
                max_questions=10,
            )

        # Start audio recording
        logger.debug("Starting audio recording...")
        await self.audio_recorder.start("session_audio.wav")

    async def handle_messages(self) -> None:
        """Handle incoming WebSocket messages."""
        try:
            while self._is_active:
                data = await self.websocket.receive()

                if data["type"] == "websocket.disconnect":
                    logger.debug("Received disconnect message from client")
                    break

                if "bytes" in data:
                    # Binary message - audio data
                    await self._handle_audio(data["bytes"])
                elif "text" in data:
                    # Text message - control commands
                    message = json.loads(data["text"])
                    await self._handle_command(message)

            logger.debug(f"Message handler loop exited, is_active: {self._is_active}")
        except WebSocketDisconnect:
            logger.debug("WebSocketDisconnect exception raised")
            await self._handle_disconnect()
        except Exception as e:
            logger.error(f"Exception in message handler: {e}")
            await self._send_error(f"Error: {str(e)}")
            await self._handle_disconnect()

    async def _handle_audio(self, audio_data: bytes) -> None:
        """Process incoming audio data."""
        if not self.engine or not self._is_active:
            return

        # Write to recorder
        if self.audio_recorder:
            await self.audio_recorder.write_chunk(audio_data)

        # Log engine state and audio buffer size periodically (every ~2 seconds worth of audio at 16kHz)
        if len(self.engine._audio_buffer) % 64000 < len(audio_data):
            logger.debug(
                f"Audio: Engine state: {self.engine.state.value}, buffer size: {len(self.engine._audio_buffer)} bytes"
            )

        # Send to engine for processing
        await self.engine.process_audio_chunk(audio_data)

        # Check for silence (end of speech)
        if self.silence_detector:
            energy = self.silence_detector._calculate_energy(audio_data)
            is_silence = self.silence_detector.process(audio_data)
            if is_silence:
                logger.debug(
                    f"Audio: Silence detected! Energy: {energy:.4f}, triggering speech end"
                )
                await self.engine.process_speech_end()
                self.silence_detector.reset()

    async def _handle_command(self, message: dict) -> None:
        """Handle control commands from client."""
        msg_type = message.get("type")

        # Handle CONTROL message type from frontend WebSocket client
        if msg_type == "CONTROL":
            command = message.get("payload", {}).get("action")
        else:
            # Fallback for direct command type (e.g., "skip", "pause")
            command = msg_type

        logger.debug(f"Received command: {command} (msg_type={msg_type})")

        if command == "pause":
            await self._pause_session()
        elif command == "resume":
            await self._resume_session()
        elif command == "stop":
            await self._stop_session()
        elif command == "skip":
            logger.debug(
                f"Processing skip command, engine state: {self.engine.state if self.engine else 'no engine'}"
            )
            await self._skip_question()
        elif command == "speech_end":
            # Client-side speech detection
            logger.debug(
                f"Processing speech_end command, engine state: {self.engine.state if self.engine else 'no engine'}"
            )
            if self.engine:
                await self.engine.process_speech_end()
        elif command == "finish_candidate_questions":
            # Candidate is done asking questions, proceed to closing
            logger.debug("Processing finish_candidate_questions command")
            if self.engine:
                await self.engine.finish_candidate_questions()
        elif command == "ping":
            await self._send(
                {"type": "pong", "timestamp": datetime.now(UTC).isoformat()}
            )

    async def _pause_session(self) -> None:
        """Pause the interview session."""
        async with self.db_lock:
            session = await self.session_service.pause(self.session_id)
        if session:
            if self.engine:
                await self.engine.pause()
            await self._send({"type": "paused"})

    async def _resume_session(self) -> None:
        """Resume the interview session."""
        async with self.db_lock:
            session = await self.session_service.resume(self.session_id)
        if session:
            if self.engine:
                await self.engine.resume()
            await self._send({"type": "resumed"})

    async def _stop_session(self) -> None:
        """Stop the interview session."""
        if self.engine:
            await self.engine.end_early()

        async with self.db_lock:
            session = await self.session_service.complete(self.session_id)
        if session:
            await self._send({"type": "stopped", "session_id": self.session_id})

            # Generate report in background using shared method
            asyncio.create_task(self._generate_report_background(self.session_id))

        self._is_active = False

    async def _generate_report_background(self, session_id: str) -> None:
        """Generate report in background after interview ends.

        Uses shared deduplication set with reports.py to prevent duplicate generation
        if user navigates to Reports page while generation is in progress.
        """
        # Check if generation is already in progress (prevent duplicates)
        if session_id in _report_generation_in_progress:
            logger.debug(
                f"Report generation already in progress for session {session_id}, skipping"
            )
            return

        # Mark as in progress
        _report_generation_in_progress.add(session_id)
        logger.info(f"Starting background report generation for session {session_id}")

        try:
            async with get_session() as bg_db:
                # Check if report already exists (race condition prevention)
                from src.models.report import PerformanceReport

                existing_result = await bg_db.execute(
                    select(PerformanceReport).where(
                        PerformanceReport.session_id == session_id
                    )
                )
                if existing_result.scalar_one_or_none():
                    logger.debug(
                        f"Report already exists for session {session_id}, skipping"
                    )
                    return

                # Re-fetch session in new db context
                session_result = await bg_db.execute(
                    select(InterviewSession).where(InterviewSession.id == session_id)
                )
                bg_session = session_result.scalar_one_or_none()
                if bg_session:
                    generator = ReportGenerator(bg_db)
                    await generator.generate(bg_session)
                    logger.info(f"Background report generated for session {session_id}")
        except Exception as e:
            logger.error(
                f"Error generating background report for session {session_id}: {e}"
            )
            import traceback

            traceback.print_exc()
        finally:
            # Always remove from in-progress set when done
            _report_generation_in_progress.discard(session_id)
            logger.debug(
                f"Removed session {session_id} from report generation in-progress set"
            )

    async def _skip_question(self) -> None:
        """Skip the current question."""
        if self.engine:
            async with self.db_lock:
                await self.engine.skip_question()

    def _handle_engine_event(self, event: InterviewEvent) -> None:
        """Handle events from the interview engine."""
        logger.debug(f"Engine Event: Type: {event.type}")
        # Add to queue for sequential processing (prevents out-of-order delivery)
        self._event_queue.put_nowait(event)

    async def _process_event_queue(self) -> None:
        """Process events from the queue sequentially to maintain order."""
        while self._is_active:
            try:
                event = await asyncio.wait_for(self._event_queue.get(), timeout=1.0)
                await self._send_engine_event(event)
                self._event_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing event queue: {e}")

    async def _send_engine_event(self, event: InterviewEvent) -> None:
        """Send engine event to client."""
        # Don't send if session is no longer active
        if not self._is_active:
            return

        # Extract audio data BEFORE constructing message (audio is binary, not JSON serializable)
        audio_data = None
        if event.type == "audio_generated" and "audio" in event.data:
            audio_data = event.data.pop("audio")

        logger.debug(
            f"Send: Event type: {event.type}, data keys: {list(event.data.keys())}"
        )
        message = {
            "type": event.type,
            "timestamp": event.timestamp.isoformat(),
            **event.data,
        }

        # Handle special event types
        try:
            if event.type == "transcription_complete":
                # Also add to transcript
                async with self.db_lock:
                    await self.transcript_service.add_entry(
                        session_id=self.session_id,
                        speaker="candidate",
                        text=event.data.get("text", ""),
                        confidence=event.data.get("confidence"),
                        phase=event.data.get("phase"),
                    )

            elif event.type == "question_asked":
                # IMPORTANT: Send message to client IMMEDIATELY before DB operations
                await self._send(message)

                # Add question to transcript in background (errors won't affect message delivery)
                try:
                    async with self.db_lock:
                        await self.transcript_service.add_entry(
                            session_id=self.session_id,
                            speaker="interviewer",
                            text=event.data.get("question", ""),
                            phase=event.data.get("phase", "qa"),
                        )
                        # Update session question count
                        await self.session_service.increment_question_count(
                            self.session_id
                        )
                except Exception as e:
                    logger.error(f"Error adding question to transcript: {e}")
                return  # Already sent message above

            elif event.type == "generating_question":
                # Add placeholder to transcript so UI shows immediate feedback
                async with self.db_lock:
                    await self.transcript_service.add_entry(
                        session_id=self.session_id,
                        speaker="system",
                        text=event.data.get("message", "Generating next question..."),
                        phase="generating",
                    )

            elif event.type == "interviewer_speaking":
                # IMPORTANT: Send message to client IMMEDIATELY before DB operations
                # This ensures the text appears in the UI before/with the audio
                await self._send(message)

                # Now do DB operations in background (errors won't affect message delivery)
                try:
                    phase = event.data.get("phase")
                    async with self.db_lock:
                        if phase == "greeting":
                            await self.session_service.update_phase(
                                self.session_id, SessionPhase.GREETING
                            )
                        elif phase == "closing":
                            await self.session_service.update_phase(
                                self.session_id, SessionPhase.CLOSING
                            )

                        # Add to transcript
                        await self.transcript_service.add_entry(
                            session_id=self.session_id,
                            speaker="interviewer",
                            text=event.data.get("text", ""),
                            phase=phase,
                        )
                except Exception as e:
                    logger.error(f"Error adding interviewer speech to transcript: {e}")
                return  # Already sent message above

            elif event.type == "interview_ended":
                # Complete session
                async with self.db_lock:
                    await self.session_service.complete(self.session_id)
                # Send the interview_ended message but don't close yet
                # Give frontend time to receive the closing audio and message
                await self._send(message)

                # Start background report generation immediately
                session_id = self.session_id
                asyncio.create_task(self._generate_report_background(session_id))

                # Wait a bit for the message to be delivered before closing
                await asyncio.sleep(2.0)
                self._is_active = False
                return  # Skip the default send below since we already sent

        except Exception as e:
            logger.error(f"Error updating transcript or session in background: {e}")
            # We don't raise here, we want to try to send the message to the client anyway

        # Handle audio data separately (binary)
        if event.type == "audio_generated" and audio_data is not None:
            if not self._is_active:
                logger.debug("Audio: Skipping audio send - session inactive")
                return
            logger.debug(
                f"Audio: Sending audio, size: {len(audio_data)} bytes, is_active: {self._is_active}"
            )
            try:
                # Send text message first
                logger.debug("Audio: Sending text message...")
                await self._send(message)
                logger.debug(f"Audio: Text message sent, is_active: {self._is_active}")
                # Then send binary audio
                if self._is_active:
                    logger.debug("Audio: Sending binary audio...")
                    await self.websocket.send_bytes(audio_data)
                    logger.debug("Audio: Audio sent successfully")
                else:
                    logger.debug("Audio: Session became inactive before binary send")
            except Exception as e:
                logger.error(f"Audio: Failed to send audio: {e}")
                self._is_active = False
            return

        await self._send(message)

    async def _handle_disconnect(self) -> None:
        """Handle client disconnect."""
        self._is_active = False

        # Pause session (don't abandon - allow reconnection)
        session = await self.session_service.get(self.session_id)
        if session and session.status == SessionStatus.ACTIVE.value:
            async with self.db_lock:
                await self.session_service.pause(self.session_id)

    async def cleanup(self) -> None:
        """Clean up all resources. Must be called in finally block."""
        logger.debug(f"Cleaning up session handler for: {self.session_id}")
        self._is_active = False

        # Cancel event processor task
        if self._event_processor_task and not self._event_processor_task.done():
            self._event_processor_task.cancel()
            try:
                await self._event_processor_task
            except asyncio.CancelledError:
                pass

        # Always stop and close audio recorder
        if self.audio_recorder:
            try:
                if self.audio_recorder.is_recording:
                    logger.debug("Stopping audio recorder...")
                    await self.audio_recorder.stop()
                    logger.debug("Audio recorder stopped")
            except Exception as e:
                logger.error(f"Error stopping audio recorder: {e}")
            finally:
                self.audio_recorder = None

        # Clean up engine
        if self.engine:
            try:
                if hasattr(self.engine, "cleanup"):
                    await self.engine.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up engine: {e}")
            finally:
                self.engine = None

        logger.debug(f"Cleanup complete for: {self.session_id}")

    async def _send(self, message: dict) -> None:
        """Send a JSON message to the client."""
        if not self._is_active:
            logger.debug(
                f"Send: Skipping send - session inactive, message type: {message.get('type')}"
            )
            return
        try:
            await self.websocket.send_json(message)
        except Exception as e:
            logger.error(
                f"Send: Failed to send message type {message.get('type')}: {e}"
            )
            self._is_active = False  # Mark as inactive on send failure

    async def _send_error(self, error: str) -> None:
        """Send an error message to the client."""
        await self._send({"type": "error", "error": error})


@router.websocket("/session/{session_id}")
async def websocket_session(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """WebSocket endpoint for interview sessions."""
    # Clean up any existing handler for this session first
    if session_id in _active_handlers:
        logger.debug(f"Cleaning up existing handler for session: {session_id}")
        old_handler = _active_handlers[session_id]
        await old_handler.cleanup()
        del _active_handlers[session_id]

    await manager.connect(websocket, session_id)

    handler = SessionWebSocketHandler(websocket, session_id, db)
    _active_handlers[session_id] = handler

    try:
        await handler.start()
        await handler.handle_messages()
    except WebSocketDisconnect:
        await handler._handle_disconnect()
    except Exception as e:
        logger.error(f"Session error: {e}")
    finally:
        # Always clean up resources
        await handler.cleanup()
        if session_id in _active_handlers and _active_handlers[session_id] is handler:
            del _active_handlers[session_id]
        await manager.disconnect(session_id)


@router.websocket("/session/{session_id}/audio")
async def websocket_audio_only(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Audio-only WebSocket for streaming audio data.

    This is a simpler endpoint for clients that only need to stream
    audio without full session control.
    """
    await manager.connect(websocket, session_id)

    session_service = SessionService(db)
    session = await session_service.get(session_id)

    if not session:
        await websocket.send_json({"type": "error", "error": "Session not found"})
        await websocket.close()
        return

    storage_path = await session_service.get_session_folder(session_id)
    recorder = AudioRecorder(output_dir=storage_path)
    await recorder.start("audio_stream.wav")

    try:
        while True:
            data = await websocket.receive()

            if data["type"] == "websocket.disconnect":
                break

            if "bytes" in data:
                await recorder.write_chunk(data["bytes"])
                # Echo back acknowledgment
                await websocket.send_json(
                    {
                        "type": "chunk_received",
                        "bytes": len(data["bytes"]),
                    }
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"Audio: Error: {e}")
    finally:
        # Always stop the recorder to close the file handle
        try:
            stats = await recorder.stop()
            if stats:
                try:
                    await websocket.send_json(
                        {
                            "type": "recording_complete",
                            "duration_seconds": stats.duration_seconds,
                            "total_bytes": stats.total_bytes,
                        }
                    )
                except Exception:
                    pass  # Client may have disconnected
        except Exception as e:
            logger.error(f"Audio: Error stopping recorder: {e}")
        await manager.disconnect(session_id)
