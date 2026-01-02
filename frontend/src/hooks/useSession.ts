import { useState, useCallback, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { sessions } from '@/services/api';
import { useSessionStore, useTranscriptStore } from '@/services/store';
import { useSessionWebSocket } from './useWebSocket';
import { usePCMAudioCapture } from './usePCMAudioCapture';
import type { InterviewSession, InterviewerPersona } from '../../shared/types/api';

export type SessionPhase = 'idle' | 'starting' | 'greeting' | 'introduction' | 'qa' | 'candidate_questions' | 'closing' | 'ended' | 'error';

export interface UseSessionOptions {
  profileId: string;
  sessionId?: string;
  persona?: InterviewerPersona;
  durationMinutes?: number;
  videoEnabled?: boolean;
  autoConnect?: boolean;  // Whether to auto-connect WebSocket (default: false)
  onSessionStart?: (session: InterviewSession) => void;
  onSessionEnd?: (sessionId: string) => void;
  onError?: (error: Error) => void;
  onPerformanceDegradation?: (reason: string) => void;
  onMicrophoneDisconnected?: () => void;
}

export interface UseSessionReturn {
  session: InterviewSession | null;
  phase: SessionPhase;
  isActive: boolean;
  isPaused: boolean;
  isConnected: boolean;
  isMicrophoneConnected: boolean;
  isVideoDegraded: boolean;
  elapsedSeconds: number;
  questionCount: number;
  currentQuestion: string | null;
  interviewerState: 'idle' | 'speaking' | 'listening' | 'thinking';
  audioLevel: number;
  isTranscribing: boolean;
  inCandidateQuestionsPhase: boolean;
  isPhaseTransitioning: boolean;
  candidateQuestionCount: number;
  createSession: () => Promise<InterviewSession | null>;
  startSession: () => Promise<void>;
  pauseSession: () => void;
  resumeSession: () => void;
  endSession: () => Promise<void>;
  skipQuestion: () => void;
  nextQuestion: () => void;
  finishCandidateQuestions: () => void;
  disableVideo: () => void;
  enableVideo: () => void;
  reconnectMicrophone: () => Promise<void>;
}

export function useSession(options: UseSessionOptions): UseSessionReturn {
  const {
    profileId,
    sessionId: initialSessionId,
    persona,
    durationMinutes = 30,
    videoEnabled = false,
    autoConnect = false,  // Don't auto-connect by default - wait for user interaction
    onSessionStart,
    onSessionEnd,
    onError,
    onPerformanceDegradation,
    onMicrophoneDisconnected,
  } = options;

  // Track if we should connect WebSocket (only after user clicks start)
  const [shouldConnect, setShouldConnect] = useState(autoConnect);

  const navigate = useNavigate();
  const { setCurrentSession, clearSession } = useSessionStore();
  const { addEntry, clear: clearEntries } = useTranscriptStore();

  const [session, setSession] = useState<InterviewSession | null>(null);
  const [phase, setPhase] = useState<SessionPhase>('idle');
  const [isPaused, setIsPaused] = useState(false);
  const [isVideoDegraded, setIsVideoDegraded] = useState(false);
  const [isMicrophoneConnected, setIsMicrophoneConnected] = useState(true);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [questionCount, setQuestionCount] = useState(0);
  const [currentQuestion, setCurrentQuestion] = useState<string | null>(null);
  const [interviewerState, setInterviewerState] = useState<'idle' | 'speaking' | 'listening' | 'thinking'>('idle');
  const [inCandidateQuestionsPhase, setInCandidateQuestionsPhase] = useState(false);
  const [isPhaseTransitioning, setIsPhaseTransitioning] = useState(false);
  const [candidateQuestionCount, setCandidateQuestionCount] = useState(0);
  const [isTranscribing, setIsTranscribing] = useState(false);

  const elapsedIntervalRef = useRef<number | null>(null);
  const transcribingTimeoutRef = useRef<number | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const audioQueueRef = useRef<ArrayBuffer[]>([]);
  const isPlayingAudioRef = useRef<boolean>(false);
  const performanceCheckRef = useRef<number | null>(null);
  const frameDropCountRef = useRef<number>(0);
  const lastFrameTimeRef = useRef<number>(0);
  const isStartingRef = useRef<boolean>(false);

  // Refs for values that need to be accessed in callbacks without stale closures
  const wsConnectedRef = useRef<boolean>(false);
  const isPausedRef = useRef<boolean>(false);
  const isListeningRef = useRef<boolean>(false);  // Only send audio when interviewer is listening
  const sendAudioRef = useRef<((data: ArrayBuffer) => void) | null>(null);

  // WebSocket connection - only connect when shouldConnect is true (after user clicks start)
  const wsSessionId = session?.id || initialSessionId || '';

  const ws = useSessionWebSocket({
    sessionId: wsSessionId,
    autoConnect: shouldConnect,
    onTranscription: (text, _confidence) => {
      // Set transcribing active and reset timeout
      setIsTranscribing(true);
      if (transcribingTimeoutRef.current) {
        clearTimeout(transcribingTimeoutRef.current);
      }
      // Clear transcribing state after 1.5s of no new transcription
      transcribingTimeoutRef.current = window.setTimeout(() => {
        setIsTranscribing(false);
      }, 1500);

      addEntry({
        timestamp_ms: Date.now(),
        speaker: 'candidate',
        text,
        isFinal: true,
      });
    },
    onQuestion: (question, questionNumber) => {
      // Only update state here - transcript entry is added by onInterviewerSpeaking
      // which has the correct phase (qa, intro, etc.)
      setCurrentQuestion(question);
      setQuestionCount(questionNumber);
      // Set to 'thinking' while TTS is being generated - will change to 'speaking' when audio plays
      setInterviewerState('thinking');
    },
    onInterviewerSpeaking: (text, phaseStr, metadata) => {
      // Set to 'thinking' while TTS is being generated
      // State will change to 'speaking' when audio actually starts playing (in onAudioGenerated)
      setInterviewerState('thinking');

      // Update current question for follow-ups or other substantive interviewer speech
      if (metadata?.is_follow_up || phaseStr === 'interviewer_intro' || phaseStr === 'candidate_question_response' || phaseStr === 'follow_up' || phaseStr === 'clarification') {
        setCurrentQuestion(text);
      }

      let entryType = 'response';
      if (phaseStr === 'greeting') {
        setPhase('greeting');
        entryType = 'greeting';
      } else if (phaseStr === 'interviewer_intro') {
        setPhase('introduction');
        entryType = 'intro';
      } else if (phaseStr === 'intro') {
        // Intro question ("tell me about yourself")
        setPhase('introduction');
        entryType = 'intro';
      } else if (phaseStr === 'qa') {
        // Main interview questions
        setPhase('qa');
        entryType = 'question';
      } else if (phaseStr === 'closing') {
        setPhase('closing');
        entryType = 'closing';
      } else if (phaseStr === 'candidate_questions_transition') {
        setPhase('candidate_questions');
        entryType = 'transition';
      } else if (phaseStr === 'candidate_question_response') {
        setPhase('candidate_questions');
        entryType = 'candidate_question_response';
      }
      addEntry({
        timestamp_ms: Date.now(),
        speaker: 'interviewer',
        text,
        isFinal: true,
        entryType,
        phase: phaseStr,
      });
    },
    onAudioGenerated: async (audioBuffer) => {
      // Queue audio and play with AudioContext for reliable playback
      console.log('[Audio] Received audio buffer, size:', audioBuffer.byteLength);

      // Add to queue
      audioQueueRef.current.push(audioBuffer);

      // Process queue if not already playing
      if (!isPlayingAudioRef.current) {
        processAudioQueue();
      }

      async function processAudioQueue() {
        if (audioQueueRef.current.length === 0) {
          isPlayingAudioRef.current = false;
          // Transition to listening when done speaking
          setInterviewerState(prev => {
            // If we were speaking or thinking, transition to listening
            if (prev === 'speaking' || prev === 'thinking') return 'listening';
            return prev;
          });
          return;
        }

        isPlayingAudioRef.current = true;
        const buffer = audioQueueRef.current.shift()!;

        try {
          if (!audioContextRef.current) {
            audioContextRef.current = new AudioContext();
          }

          if (audioContextRef.current.state === 'suspended') {
            await audioContextRef.current.resume();
          }

          const decodedAudio = await audioContextRef.current.decodeAudioData(buffer.slice(0));

          const source = audioContextRef.current.createBufferSource();
          source.buffer = decodedAudio;
          source.connect(audioContextRef.current.destination);

          // Ensure state is 'speaking' while audio is actually playing
          setInterviewerState('speaking');

          source.onended = () => {
            // Add small delay between audio segments to prevent clipping
            setTimeout(() => {
              processAudioQueue();
            }, 200);
          };

          source.start();
        } catch (e) {
          console.error('[Audio] AudioContext playback failed:', e);
          processAudioQueue();
        }
      }
    },
    onStateChange: (state) => {
      switch (state) {
        case 'interview_started':
          break;
        case 'listening_started':
          // Only set to listening if not currently playing audio
          if (!isPlayingAudioRef.current) {
            setInterviewerState('listening');
          }
          break;
        case 'paused':
          setIsPaused(true);
          break;
        case 'resumed':
          setIsPaused(false);
          break;
        case 'interview_ended':
          setPhase('ended');
          setInterviewerState('idle');
          setIsTranscribing(false);
          // Stop elapsed timer
          if (elapsedIntervalRef.current) {
            clearInterval(elapsedIntervalRef.current);
            elapsedIntervalRef.current = null;
          }
          break;
        case 'question_skipped':
          // After skip, engine will generate next question - show thinking state
          setInterviewerState('thinking');
          break;
        case 'processing_started':
          setInterviewerState('thinking');
          break;
        case 'generating_question':
          // Show thinking state while LLM generates the question
          setInterviewerState('thinking');
          break;
      }
    },
    onPhaseChange: (newPhase) => {
      console.log('[Session] Phase changed to:', newPhase);
      setIsPhaseTransitioning(false);
      if (newPhase === 'greeting') {
        setPhase('greeting');
      } else if (newPhase === 'introduction') {
        setPhase('introduction');
      } else if (newPhase === 'qa') {
        setPhase('qa');
      } else if (newPhase === 'candidate_questions') {
        setPhase('candidate_questions');
        setInCandidateQuestionsPhase(true);
        // Ensure we are in listening mode for candidate questions
        if (!isPlayingAudioRef.current) {
          setInterviewerState('listening');
        }
      } else if (newPhase === 'closing') {
        setPhase('closing');
        setInCandidateQuestionsPhase(false);
      }
    },
    onPhaseTransition: (fromPhase, toPhase) => {
      console.log('[Session] Phase transition:', fromPhase, '->', toPhase);
      setIsPhaseTransitioning(true);
      // Also update the phase immediately to ensure UI reflects the transition
      if (toPhase === 'introduction') {
        setPhase('introduction');
      } else if (toPhase === 'qa') {
        setPhase('qa');
      } else if (toPhase === 'candidate_questions') {
        setPhase('candidate_questions');
      } else if (toPhase === 'closing') {
        setPhase('closing');
        setInCandidateQuestionsPhase(false);
      }
    },
    onCandidateQuestionsStarted: () => {
      console.log('[Session] Candidate questions phase started');
      setInCandidateQuestionsPhase(true);
      setCandidateQuestionCount(0);
    },
    onCandidateQuestionAnswered: (_question, _answer, questionNumber) => {
      console.log('[Session] Candidate question answered, count:', questionNumber);
      setCandidateQuestionCount(questionNumber);
    },
    onError: (error) => {
      setPhase('error');
      onError?.(new Error(error));
    },
  });

  // Note: WebSocket auto-connects via useSessionWebSocket when sessionId is available
  // No need for manual connect call here - it caused connection floods

  // Keep refs in sync with current values to avoid stale closures in callbacks
  useEffect(() => {
    wsConnectedRef.current = ws.isConnected;
  }, [ws.isConnected]);

  useEffect(() => {
    isPausedRef.current = isPaused;
  }, [isPaused]);

  useEffect(() => {
    sendAudioRef.current = ws.sendAudio;
  }, [ws.sendAudio]);

  // Track interviewer state in a ref for the delayed audio capture check
  const interviewerStateRef = useRef(interviewerState);
  useEffect(() => {
    interviewerStateRef.current = interviewerState;
  }, [interviewerState]);

  useEffect(() => {
    // Add delay before enabling audio capture when transitioning to 'listening'
    // This prevents capturing echo/reverb from interviewer's audio still playing
    if (interviewerState === 'listening') {
      const timeoutId = setTimeout(() => {
        // Only enable if still in listening state after delay (check ref for current value)
        if (interviewerStateRef.current === 'listening') {
          isListeningRef.current = true;
        }
      }, 600); // 600ms delay for echo to dissipate
      return () => clearTimeout(timeoutId);
    } else {
      // Immediately disable when not listening
      isListeningRef.current = false;
    }
  }, [interviewerState]);

  // PCM Audio capture with disconnect detection (T144, T148)
  // Uses raw PCM format (16-bit, 16kHz) instead of compressed webm/opus
  // This is required for proper speech-to-text processing with whisper.cpp
  const audioCapture = usePCMAudioCapture({
    onAudioData: (pcmData) => {
      // Use refs to get current values, avoiding stale closure issues
      // Only send audio when interviewer is listening (waiting for candidate response)
      // This prevents echo from capturing interviewer's speech through the mic
      if (wsConnectedRef.current && !isPausedRef.current && isListeningRef.current) {
        sendAudioRef.current?.(pcmData);
      }
    },
    onError: (error) => {
      console.error('Audio capture error:', error);
    },
    onDeviceDisconnected: () => {
      setIsMicrophoneConnected(false);
      onMicrophoneDisconnected?.();
    },
    onDeviceReconnected: () => {
      setIsMicrophoneConnected(true);
    },
  });

  // Performance monitoring for degradation mode (T148)
  useEffect(() => {
    if (!videoEnabled || isVideoDegraded || phase === 'idle' || phase === 'ended') {
      return;
    }

    const checkPerformance = () => {
      const now = performance.now();
      const frameTime = now - lastFrameTimeRef.current;
      lastFrameTimeRef.current = now;

      // Check for frame drops (> 100ms between frames indicates issues)
      if (frameTime > 100) {
        frameDropCountRef.current++;

        // If 10+ frame drops in monitoring period, degrade video
        if (frameDropCountRef.current >= 10) {
          setIsVideoDegraded(true);
          onPerformanceDegradation?.('High frame drop rate detected. Video analysis disabled.');
          if (performanceCheckRef.current) {
            cancelAnimationFrame(performanceCheckRef.current);
          }
          return;
        }
      }

      performanceCheckRef.current = requestAnimationFrame(checkPerformance);
    };

    // Reset counters every 5 seconds
    const resetInterval = window.setInterval(() => {
      frameDropCountRef.current = 0;
    }, 5000);

    lastFrameTimeRef.current = performance.now();
    performanceCheckRef.current = requestAnimationFrame(checkPerformance);

    return () => {
      if (performanceCheckRef.current) {
        cancelAnimationFrame(performanceCheckRef.current);
      }
      clearInterval(resetInterval);
    };
  }, [videoEnabled, isVideoDegraded, phase, onPerformanceDegradation]);

  // Create a new session
  const createSession = useCallback(async (): Promise<InterviewSession | null> => {
    if (!persona) {
      onError?.(new Error('No persona selected'));
      return null;
    }

    try {
      setPhase('starting');
      const newSession = await sessions.create(profileId, {
        persona_id: persona.id,
        duration_minutes: durationMinutes,
        video_enabled: videoEnabled,
      });

      setSession(newSession);
      setCurrentSession(newSession);
      clearEntries();

      return newSession;
    } catch (err) {
      setPhase('error');
      onError?.(err instanceof Error ? err : new Error('Failed to create session'));
      return null;
    }
  }, [profileId, persona, durationMinutes, videoEnabled, setCurrentSession, clearEntries, onError]);

  // Start the session
  const startSession = useCallback(async () => {
    // Prevent multiple concurrent starts
    if (isStartingRef.current) {
      console.log('[Session] Start already in progress, skipping');
      return;
    }

    isStartingRef.current = true;

    try {
      // Initialize AudioContext during user interaction to bypass autoplay policies
      if (!audioContextRef.current) {
        console.log('[Session] Initializing AudioContext on user interaction...');
        audioContextRef.current = new AudioContext();
      }
      // Resume if suspended
      if (audioContextRef.current.state === 'suspended') {
        console.log('[Session] Resuming AudioContext...');
        await audioContextRef.current.resume();
      }
      console.log('[Session] AudioContext ready, state:', audioContextRef.current.state);

      // If we don't have a session yet, create one
      if (!session) {
        const newSession = await createSession();
        if (!newSession) {
          isStartingRef.current = false;
          return;
        }
      }

      // Enable WebSocket connection - this triggers the interview to start on backend
      console.log('[Session] Enabling WebSocket connection... session.id=', session?.id, 'initialSessionId=', initialSessionId);
      setShouldConnect(true);
      console.log('[Session] shouldConnect set to true');

      // Start audio recording
      await audioCapture.start();

      // Start elapsed time tracking
      elapsedIntervalRef.current = window.setInterval(() => {
        if (!isPaused) {
          setElapsedSeconds((prev) => prev + 1);
        }
      }, 1000);

      setPhase('greeting');
      onSessionStart?.(session!);
    } catch (err) {
      setPhase('error');
      onError?.(err instanceof Error ? err : new Error('Failed to start session'));
    } finally {
      isStartingRef.current = false;
    }
  }, [session, createSession, audioCapture, isPaused, onSessionStart, onError]);

  // Pause the session
  const pauseSession = useCallback(() => {
    setIsPaused(true);
    audioCapture.pause();
    ws.sendControl('pause');
  }, [audioCapture, ws]);

  // Resume the session
  const resumeSession = useCallback(() => {
    setIsPaused(false);
    audioCapture.resume();
    ws.sendControl('resume');
  }, [audioCapture, ws]);

  // End the session
  const endSession = useCallback(async () => {
    const sessionId = session?.id || initialSessionId;

    try {
      // Stop recording
      audioCapture.stop();
    } catch (err) {
      console.error('Error stopping audio recording:', err);
    }

    // Stop elapsed timer
    if (elapsedIntervalRef.current) {
      clearInterval(elapsedIntervalRef.current);
      elapsedIntervalRef.current = null;
    }

    // Disconnect WebSocket
    try {
      ws.sendControl('stop');
      ws.disconnect();
    } catch (err) {
      console.error('Error disconnecting WebSocket:', err);
    }

    // Close audio context
    if (audioContextRef.current) {
      try {
        audioContextRef.current.close();
      } catch (err) {
        console.error('Error closing audio context:', err);
      }
      audioContextRef.current = null;
    }

    // Update session status via API
    if (sessionId) {
      try {
        await sessions.control(profileId, sessionId, { action: 'stop' });
      } catch (err) {
        console.error('Error stopping session via API:', err);
      }
      onSessionEnd?.(sessionId);
    }

    setPhase('ended');
    clearSession();

    // Navigate to session history
    navigate(`/profiles/${profileId}/history`);
  }, [session, initialSessionId, profileId, audioCapture, ws, navigate, clearSession, onSessionEnd]);

  // Skip current question
  const skipQuestion = useCallback(() => {
    ws.sendControl('skip');
  }, [ws]);

  // Move to next question (submit current answer)
  const nextQuestion = useCallback(() => {
    // Signal end of speech to process current answer and move to next question
    ws.sendControl('speech_end');
  }, [ws]);

  // Finish candidate questions phase and proceed to closing
  const finishCandidateQuestions = useCallback(() => {
    ws.sendControl('finish_candidate_questions');
    setInCandidateQuestionsPhase(false);
  }, [ws]);

  // Manually disable video for performance (T148)
  const disableVideo = useCallback(() => {
    setIsVideoDegraded(true);
    onPerformanceDegradation?.('Video analysis manually disabled.');
  }, [onPerformanceDegradation]);

  // Re-enable video
  const enableVideo = useCallback(() => {
    setIsVideoDegraded(false);
  }, []);

  // Reconnect microphone after disconnect (T144)
  const reconnectMicrophone = useCallback(async () => {
    // PCM capture doesn't have reconnect - just restart
    audioCapture.stop();
    await audioCapture.start();
    setIsMicrophoneConnected(true);
  }, [audioCapture]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (elapsedIntervalRef.current) {
        clearInterval(elapsedIntervalRef.current);
      }
      if (transcribingTimeoutRef.current) {
        clearTimeout(transcribingTimeoutRef.current);
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
      if (performanceCheckRef.current) {
        cancelAnimationFrame(performanceCheckRef.current);
      }
    };
  }, []);

  // Load existing session
  useEffect(() => {
    if (initialSessionId && profileId) {
      sessions.get(profileId, initialSessionId).then((data) => {
        setSession(data);
        setCurrentSession(data);
      }).catch(console.error);
    }
  }, [profileId, initialSessionId, setCurrentSession]);

  return {
    session,
    phase,
    isActive: phase !== 'idle' && phase !== 'ended' && phase !== 'error',
    isPaused,
    isConnected: ws.isConnected,
    isMicrophoneConnected,
    isVideoDegraded,
    elapsedSeconds,
    questionCount,
    currentQuestion,
    interviewerState,
    audioLevel: audioCapture.audioLevel.current,
    isTranscribing,
    inCandidateQuestionsPhase,
    isPhaseTransitioning,
    candidateQuestionCount,
    createSession,
    startSession,
    pauseSession,
    resumeSession,
    endSession,
    skipQuestion,
    nextQuestion,
    finishCandidateQuestions,
    disableVideo,
    enableVideo,
    reconnectMicrophone,
  };
}
