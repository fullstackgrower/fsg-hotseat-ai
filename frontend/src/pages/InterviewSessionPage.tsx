import { useEffect, useState, useCallback, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSessionStore, useTranscriptStore } from '@/services/store';
import { personas, sessions, type PreparationProgressEvent } from '@/services/api';
import { useSession } from '@/hooks/useSession';
import { Button } from '@/components/ui';
import { VideoFeed } from '@/components/session/VideoFeed';
import { PhaseTimeline, CandidateQuestionsControls } from '@/components/session';
import { AudioLevelMeter } from '@/hooks/useAudioRecording';
import type { InterviewerPersona } from '../../shared/types/api';

type PagePhase = 'preparing' | 'ready' | 'interviewing';

export default function InterviewSessionPage() {
  const navigate = useNavigate();
  const { profileId, sessionId } = useParams<{ profileId: string; sessionId: string }>();
  const { currentSession } = useSessionStore();
  const { entries: transcriptEntries } = useTranscriptStore();
  const [persona, setPersona] = useState<InterviewerPersona | null>(null);
  const [videoEnabled, setVideoEnabled] = useState(true);

  // Page phase state
  const [pagePhase, setPagePhase] = useState<PagePhase>('preparing');

  // Preparation state
  const [preparationProgress, setPreparationProgress] = useState(0);
  const [preparationMessage, setPreparationMessage] = useState('Starting preparation...');
  const [totalQuestions, setTotalQuestions] = useState(0);
  const [questionsGenerated, setQuestionsGenerated] = useState(0);  // Text generated
  const [questionsReady, setQuestionsReady] = useState(0);  // Audio generated
  const [preparationError, setPreparationError] = useState<string | null>(null);
  const [isPrepared, setIsPrepared] = useState(false);

  // Ready phase state
  const [isReadyToStart, setIsReadyToStart] = useState(false);

  // Audio context ref for user interaction
  const audioContextRef = useRef<AudioContext | null>(null);

  // Ref for auto-scrolling transcript
  const transcriptEndRef = useRef<HTMLDivElement | null>(null);

  // Use the session hook for all interview functionality
  const session = useSession({
    profileId: profileId!,
    sessionId: sessionId,
    persona: persona || undefined,
    videoEnabled,
    autoConnect: false,  // Don't auto-connect - we control when to connect
    onSessionEnd: (id) => {
      navigate(`/profiles/${profileId}/session/${id}/report`);
    },
    onError: (error) => {
      console.error('Session error:', error);
    },
    onMicrophoneDisconnected: () => {
      console.warn('Microphone disconnected');
    },
  });

  // Fetch session data if not in store (e.g., direct navigation or mock interview)
  useEffect(() => {
    if (!profileId || !sessionId) return;

    // If session is already in store, use it
    if (currentSession?.id === sessionId) return;

    // Fetch session data
    sessions.get(profileId, sessionId)
      .then((sessionData) => {
        console.log('[InterviewSessionPage] Fetched session data:', sessionData.id);
        useSessionStore.getState().setCurrentSession(sessionData);
      })
      .catch((err) => {
        console.error('[InterviewSessionPage] Failed to fetch session:', err);
      });
  }, [profileId, sessionId, currentSession?.id]);

  // Fetch persona details
  useEffect(() => {
    if (profileId && currentSession?.persona_id) {
      personas.get(profileId, currentSession.persona_id)
        .then(setPersona)
        .catch(console.error);
    }
  }, [profileId, currentSession?.persona_id]);

  // Start preparation when page loads (or skip if already prepared)
  useEffect(() => {
    if (!profileId || !sessionId) return;

    // Calculate expected questions based on session duration
    const duration = currentSession?.duration_minutes || 30;
    setTotalQuestions(Math.max(3, Math.floor(duration / 3)));

    // First check if content is already prepared (e.g., from mock preparation)
    sessions.getPreparationStatus(profileId, sessionId)
      .then((status) => {
        if (status.status === 'ready') {
          // Already prepared (mock interview or previously prepared)
          console.log('[InterviewSessionPage] Content already prepared, skipping preparation');
          setPreparationProgress(100);
          setPreparationMessage('Ready to begin!');
          setTotalQuestions(status.total_questions);
          setQuestionsGenerated(status.total_questions);
          setQuestionsReady(status.questions_prepared);
          setIsPrepared(true);
          return;
        }

        // Not prepared yet, start preparation
        sessions.prepare(
          profileId,
          sessionId,
          (event: PreparationProgressEvent) => {
            setPreparationProgress(event.progress);
            setPreparationMessage(event.message);

            // Track questions generated (text) vs audio prepared
            if (event.step === 'question_text' && event.questions_generated !== undefined) {
              setQuestionsGenerated(event.questions_generated);  // Backend sends 1-indexed count
            }
            if (event.step === 'questions_ordering' && event.questions_generated !== undefined) {
              setQuestionsGenerated(event.questions_generated);
            }
            if (event.questions_prepared !== undefined) {
              setQuestionsReady(event.questions_prepared);
            }
            if (event.total_questions !== undefined) {
              setTotalQuestions(event.total_questions);
            }
          },
          () => {
            // Preparation complete
            setPreparationProgress(100);
            setPreparationMessage('Preparation complete!');
            // Use callback form to get latest values
            setTotalQuestions(prev => {
              setQuestionsGenerated(prev);
              setQuestionsReady(prev);
              return prev;
            });
            setIsPrepared(true);
          },
          (error: string) => {
            setPreparationError(error);
            setPreparationMessage(`Error: ${error}`);
          }
        );
      })
      .catch((err) => {
        console.error('[InterviewSessionPage] Failed to check preparation status:', err);
        // Fall back to starting preparation
        sessions.prepare(
          profileId,
          sessionId,
          (event: PreparationProgressEvent) => {
            setPreparationProgress(event.progress);
            setPreparationMessage(event.message);
            if (event.questions_generated !== undefined) {
              setQuestionsGenerated(event.questions_generated);
            }
            if (event.questions_prepared !== undefined) {
              setQuestionsReady(event.questions_prepared);
            }
            if (event.total_questions !== undefined) {
              setTotalQuestions(event.total_questions);
            }
          },
          () => {
            setPreparationProgress(100);
            setPreparationMessage('Preparation complete!');
            setIsPrepared(true);
          },
          (error: string) => {
            setPreparationError(error);
            setPreparationMessage(`Error: ${error}`);
          }
        );
      });
  }, [profileId, sessionId, currentSession?.duration_minutes]);  // Don't include totalQuestions - it gets updated during preparation!

  // Auto-scroll transcript to bottom when new entries are added
  useEffect(() => {
    if (transcriptEndRef.current) {
      transcriptEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [transcriptEntries]);

  // Handle clicking "Begin Interview" button
  const handleBeginInterview = useCallback(async () => {
    // Initialize AudioContext during user interaction
    if (!audioContextRef.current) {
      audioContextRef.current = new AudioContext();
    }
    if (audioContextRef.current.state === 'suspended') {
      await audioContextRef.current.resume();
    }

    // Move to ready phase
    setPagePhase('ready');
    setIsReadyToStart(true);
  }, []);

  // Handle clicking "START" button
  const handleStartInterview = useCallback(async () => {
    // Start the actual interview
    setPagePhase('interviewing');
    await session.startSession();
  }, [session]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const getInterviewerStateText = () => {
    switch (session.interviewerState) {
      case 'speaking':
        return 'Speaking...';
      case 'listening':
        return 'Listening...';
      case 'thinking':
        return 'Thinking...';
      default:
        return 'Ready';
    }
  };

  const getInterviewerStateColor = () => {
    switch (session.interviewerState) {
      case 'speaking':
        return 'bg-blue-500';
      case 'listening':
        return 'bg-green-500';
      case 'thinking':
        return 'bg-yellow-500';
      default:
        return 'bg-gray-500';
    }
  };

  // ============= PREPARATION PHASE =============
  if (pagePhase === 'preparing') {
    return (
      <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center max-w-2xl mx-auto px-6">
          {/* Persona Info */}
          <div className="mb-8">
            <div className="w-24 h-24 mx-auto rounded-full bg-gray-700 flex items-center justify-center text-5xl mb-4">
              {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
            </div>
            <h1 className="text-2xl font-bold mb-2">{persona?.name || 'Loading interviewer...'}</h1>
            <p className="text-gray-400">{persona?.role || ''}</p>
          </div>

          {/* Before You Begin Section */}
          <div className="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 className="font-semibold mb-4">Before you begin:</h2>
            <ul className="text-left text-gray-300 space-y-2 mb-6">
              <li className="flex items-start gap-2">
                <span className="text-green-400 mt-0.5">✓</span>
                Make sure your microphone is connected and working
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-400 mt-0.5">✓</span>
                Find a quiet environment for best results
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-400 mt-0.5">✓</span>
                Speak clearly when answering questions
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-400 mt-0.5">ℹ</span>
                Click "Next" when done answering, or "Skip" to pass
              </li>
            </ul>
          </div>

          {/* Preparation Progress */}
          <div className="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 className="font-semibold mb-4">Interview Preparation</h2>

            {/* Progress Bar */}
            <div className="mb-4">
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-400">{preparationMessage}</span>
                <span className="text-gray-400">{preparationProgress}%</span>
              </div>
              <div className="h-3 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-300 ${preparationError ? 'bg-red-500' : 'bg-green-500'}`}
                  style={{ width: `${preparationProgress}%` }}
                />
              </div>
            </div>

            {/* Detailed Progress */}
            <div className="grid grid-cols-4 gap-3 text-center">
              <div className={`p-3 rounded-lg ${preparationProgress >= 10 ? 'bg-green-900/30' : 'bg-gray-700/50'}`}>
                <div className="text-2xl mb-1">
                  {preparationProgress >= 10 ? '✓' : '○'}
                </div>
                <div className="text-xs text-gray-400">Greeting</div>
              </div>
              <div className={`p-3 rounded-lg ${questionsGenerated >= totalQuestions ? 'bg-green-900/30' : 'bg-gray-700/50'}`}>
                <div className="text-2xl mb-1">
                  {questionsGenerated}/{totalQuestions}
                </div>
                <div className="text-xs text-gray-400">Q Text</div>
              </div>
              <div className={`p-3 rounded-lg ${questionsReady >= totalQuestions ? 'bg-green-900/30' : 'bg-gray-700/50'}`}>
                <div className="text-2xl mb-1">
                  {questionsReady}/{totalQuestions}
                </div>
                <div className="text-xs text-gray-400">Q Audio</div>
              </div>
              <div className={`p-3 rounded-lg ${preparationProgress >= 100 ? 'bg-green-900/30' : 'bg-gray-700/50'}`}>
                <div className="text-2xl mb-1">
                  {preparationProgress >= 100 ? '✓' : '○'}
                </div>
                <div className="text-xs text-gray-400">Closing</div>
              </div>
            </div>

            {preparationError && (
              <div className="mt-4 p-3 bg-red-900/30 border border-red-700 rounded-lg text-red-300 text-sm">
                {preparationError}
              </div>
            )}
          </div>

          {/* Begin Interview Button */}
          <Button
            onClick={handleBeginInterview}
            variant="primary"
            className={`text-lg px-8 py-3 ${isPrepared ? 'bg-green-600 hover:bg-green-700' : 'bg-gray-600 cursor-not-allowed'}`}
            disabled={!isPrepared}
          >
            {isPrepared ? 'Begin Interview' : 'Preparing...'}
          </Button>

          {!isPrepared && (
            <p className="text-gray-500 text-sm mt-4">
              Please wait while we prepare your personalized interview...
            </p>
          )}
        </div>
      </div>
    );
  }

  // ============= READY PHASE =============
  if (pagePhase === 'ready') {
    return (
      <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center max-w-lg mx-auto px-6">
          {/* Persona with READY state */}
          <div className="mb-8">
            <div className="w-32 h-32 mx-auto rounded-full bg-gray-700 flex items-center justify-center text-6xl mb-4 ring-4 ring-green-500 ring-offset-4 ring-offset-gray-900">
              {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
            </div>
            <h1 className="text-2xl font-bold mb-2">{persona?.name}</h1>
            <p className="text-gray-400 mb-4">{persona?.role}</p>

            {/* READY Status */}
            <div className="inline-flex items-center gap-2 px-6 py-3 bg-green-900/50 border-2 border-green-500 rounded-full">
              <span className="relative flex h-3 w-3">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
              </span>
              <span className="text-green-400 font-semibold text-lg">READY</span>
            </div>
          </div>

          <p className="text-gray-300 mb-8">
            Your interviewer is ready to begin. Click START when you're prepared to answer questions.
          </p>

          <Button
            onClick={handleStartInterview}
            variant="primary"
            className="bg-green-600 hover:bg-green-700 text-xl px-12 py-4 font-bold"
          >
            START
          </Button>

          <p className="text-gray-500 text-sm mt-6">
            The interview will begin immediately after you click START
          </p>
        </div>
      </div>
    );
  }

  // ============= INTERVIEWING PHASE =============
  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700 px-6 py-3">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-sm text-gray-400">Interview Session</span>
            <h1 className="text-xl font-semibold">
              {session.phase === 'greeting' && 'Greeting'}
              {session.phase === 'introduction' && 'Introductions'}
              {session.phase === 'qa' && 'Questions & Answers'}
              {session.phase === 'candidate_questions' && 'Your Questions'}
              {session.phase === 'closing' && 'Closing'}
              {session.phase === 'starting' && 'Starting...'}
              {session.phase === 'idle' && 'Preparing...'}
              {session.phase === 'error' && 'Error'}
              {session.phase === 'ended' && 'Session Ended'}
            </h1>
          </div>
          <div className="flex items-center gap-6">
            {/* Connection Status */}
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${session.isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
              <span className="text-xs text-gray-400">
                {session.isConnected ? 'Connected' : 'Disconnected'}
              </span>
            </div>

            {/* Timer */}
            <div className="text-center">
              <span className="text-3xl font-mono">{formatTime(session.elapsedSeconds)}</span>
              <p className="text-xs text-gray-400">Elapsed</p>
            </div>
          </div>
        </div>

        {/* Phase Timeline */}
        <div className="mt-3 pt-3 border-t border-gray-700">
          <PhaseTimeline
            currentPhase={session.phase}
            isTransitioning={session.isPhaseTransitioning}
          />
        </div>
      </header>

      {/* Candidate Questions Controls */}
      <CandidateQuestionsControls
        isVisible={session.inCandidateQuestionsPhase}
        isListening={session.interviewerState === 'listening'}
        questionCount={session.candidateQuestionCount}
        onAskAnother={() => session.nextQuestion()}
        onFinish={() => session.finishCandidateQuestions()}
      />

      {/* Main Content */}
      <main className="container mx-auto px-4 sm:px-6 py-4 sm:py-6">
        <div className="flex flex-col lg:flex-row gap-4 lg:gap-6">
          {/* Main Interview Content */}
          <div className="flex-1 min-w-0 order-2 lg:order-1">
            {/* Video Feed - Responsive: smaller on desktop, full-width on mobile */}
            <div className="mb-4 sm:mb-6">
              <div className="max-w-md mx-auto lg:mx-0 lg:max-w-sm xl:max-w-md">
                <VideoFeed
                  isActive={videoEnabled && !session.isVideoDegraded}
                  showOverlay={true}
                  className="aspect-video w-full"
                  onError={(err) => console.error('Video error:', err)}
                />
              </div>
            </div>

            {/* Current Question */}
            <div className="mt-6 bg-gray-800 rounded-lg p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold">Current Question</h3>
                {session.questionCount > 0 && (
                  <span className="text-sm text-gray-500">
                    Question {session.questionCount}
                  </span>
                )}
              </div>
              <div className="border-t border-gray-700 pt-4">
                <p className="text-lg font-normal italic text-gray-200">
                  {session.currentQuestion || (
                    session.phase === 'greeting'
                      ? 'Interviewer is greeting you...'
                      : session.phase === 'introduction'
                      ? 'Interviewer is introducing themselves...'
                      : session.phase === 'candidate_questions'
                      ? 'Your turn to ask questions!'
                      : session.phase === 'closing'
                      ? 'Wrapping up the interview...'
                      : 'Waiting for next question...'
                  )}
                </p>
              </div>
            </div>

            {/* Microphone Status */}
            {!session.isMicrophoneConnected && (
              <div className="mt-4 bg-red-900/50 border border-red-700 rounded-lg p-4 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <svg className="w-5 h-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                  <span className="text-red-300">Microphone disconnected</span>
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => session.reconnectMicrophone()}
                >
                  Reconnect
                </Button>
              </div>
            )}

            {/* Live Transcript - compact, ~5 lines */}
            {transcriptEntries.length > 0 && (
              <div className="mt-4 bg-gray-800 rounded-lg p-4">
                <h3 className="text-sm font-medium text-gray-400 mb-2">Live Transcript</h3>
                <div className="space-y-2 max-h-32 overflow-y-auto text-sm">
                  {transcriptEntries.slice(-5).map((entry, index) => (
                    <div
                      key={index}
                      className={`py-1 px-2 rounded ${
                        entry.speaker === 'interviewer'
                          ? 'bg-blue-900/30 border-l-2 border-blue-500'
                          : 'bg-green-900/30 border-l-2 border-green-500'
                      }`}
                    >
                      <span className={`font-medium ${
                        entry.speaker === 'interviewer' ? 'text-blue-400' : 'text-green-400'
                      }`}>
                        {entry.speaker === 'interviewer' ? (persona?.name?.split(' ')[0] || 'Interviewer') : 'You'}:
                      </span>{' '}
                      <span className="text-gray-300">
                        {entry.text.length > 100 ? entry.text.slice(0, 100) + '...' : entry.text}
                      </span>
                    </div>
                  ))}
                  <div ref={transcriptEndRef} />
                </div>
              </div>
            )}
          </div>

          {/* Sidebar - Fixed width on large screens */}
          <div className="w-full lg:w-80 xl:w-96 flex-shrink-0 space-y-4 sm:space-y-6 order-1 lg:order-2">
            {/* Interviewer */}
            <div className="bg-gray-800 rounded-lg p-6">
              <div className="flex items-center gap-4 mb-4">
                <div className="w-16 h-16 rounded-full bg-gray-700 flex items-center justify-center text-3xl">
                  {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
                </div>
                <div>
                  <h3 className="font-semibold">{persona?.name || 'Loading...'}</h3>
                  <p className="text-sm text-gray-400">{persona?.role || ''}</p>
                </div>
              </div>

              {/* Prominent Speaking/Listening Status Indicator */}
              <div className={`mt-4 p-4 rounded-lg border-2 transition-all duration-300 ${
                session.interviewerState === 'speaking'
                  ? 'bg-blue-900/50 border-blue-500'
                  : session.interviewerState === 'listening'
                  ? 'bg-green-900/50 border-green-500'
                  : session.interviewerState === 'thinking'
                  ? 'bg-yellow-900/50 border-yellow-500'
                  : 'bg-gray-700/50 border-gray-600'
              }`}>
                <div className="flex items-center justify-center gap-3">
                  {/* Animated indicator */}
                  <div className="relative">
                    <span className={`inline-block w-4 h-4 rounded-full ${getInterviewerStateColor()}`}></span>
                    {(session.interviewerState === 'speaking' || session.interviewerState === 'listening') && (
                      <span className={`absolute inset-0 w-4 h-4 rounded-full ${getInterviewerStateColor()} animate-ping opacity-75`}></span>
                    )}
                  </div>
                  <span className={`text-lg font-semibold ${
                    session.interviewerState === 'speaking'
                      ? 'text-blue-300'
                      : session.interviewerState === 'listening'
                      ? 'text-green-300'
                      : session.interviewerState === 'thinking'
                      ? 'text-yellow-300'
                      : 'text-gray-400'
                  }`}>
                    {getInterviewerStateText()}
                  </span>
                </div>
                {session.interviewerState === 'listening' && (
                  <p className="text-center text-sm text-green-400 mt-2">Your turn to speak</p>
                )}
                {session.interviewerState === 'speaking' && (
                  <p className="text-center text-sm text-blue-400 mt-2">Please wait...</p>
                )}
              </div>
            </div>

            {/* Recording & Transcription Status */}
            <div className="bg-gray-800 rounded-lg p-6">
              <h3 className="font-semibold mb-4">Your Audio</h3>

              {/* Recording Status Indicator */}
              <div className={`mb-4 p-3 rounded-lg border-2 transition-all duration-300 ${
                session.interviewerState === 'listening' && session.isMicrophoneConnected
                  ? 'bg-red-900/30 border-red-500'
                  : 'bg-gray-700/30 border-gray-600'
              }`}>
                <div className="flex items-center gap-3">
                  {session.interviewerState === 'listening' && session.isMicrophoneConnected ? (
                    <>
                      <span className="relative flex h-3 w-3">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
                      </span>
                      <span className="text-red-300 font-medium">Recording</span>
                      <svg className="w-4 h-4 text-red-400 ml-auto" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                        <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
                      </svg>
                    </>
                  ) : (
                    <>
                      <span className="inline-flex rounded-full h-3 w-3 bg-gray-500"></span>
                      <span className="text-gray-400">Not Recording</span>
                      <svg className="w-4 h-4 text-gray-500 ml-auto" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/>
                        <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/>
                      </svg>
                    </>
                  )}
                </div>
              </div>

              {/* Transcription Status Indicator */}
              <div className={`mb-4 p-3 rounded-lg border-2 transition-all duration-300 ${
                session.interviewerState === 'thinking'
                  ? 'bg-purple-900/30 border-purple-500'
                  : 'bg-gray-700/30 border-gray-600'
              }`}>
                <div className="flex items-center gap-3">
                  {session.interviewerState === 'thinking' ? (
                    <>
                      <svg className="animate-spin h-4 w-4 text-purple-400" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                      </svg>
                      <span className="text-purple-300 font-medium">Transcribing...</span>
                      <svg className="w-4 h-4 text-purple-400 ml-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    </>
                  ) : (
                    <>
                      <span className="inline-flex rounded-full h-3 w-3 bg-gray-500"></span>
                      <span className="text-gray-400">Transcription Idle</span>
                      <svg className="w-4 h-4 text-gray-500 ml-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                    </>
                  )}
                </div>
              </div>

              {/* Audio Level Meter */}
              <div className="flex items-center gap-4">
                <AudioLevelMeter level={session.audioLevel} className="flex-1" />
                <span className={`text-sm ${session.isMicrophoneConnected ? 'text-green-400' : 'text-red-400'}`}>
                  {session.isMicrophoneConnected ? 'Mic OK' : 'No Mic'}
                </span>
              </div>

              {/* Visual hint when listening */}
              {session.interviewerState === 'listening' && session.audioLevel > 0.1 && (
                <p className="text-center text-xs text-green-400 mt-3 animate-pulse">
                  Voice detected - speak clearly
                </p>
              )}
            </div>

            {/* Session Controls */}
            <div className="bg-gray-800 rounded-lg p-6">
              <h3 className="font-semibold mb-4">Controls</h3>
              <div className="space-y-3">
                {session.isPaused ? (
                  <Button
                    variant="secondary"
                    className="w-full bg-green-700 hover:bg-green-600 border-green-600"
                    onClick={() => session.resumeSession()}
                  >
                    Resume
                  </Button>
                ) : (
                  <Button
                    variant="secondary"
                    className="w-full bg-gray-700 hover:bg-gray-600 border-gray-600"
                    onClick={() => session.pauseSession()}
                    disabled={!session.isActive}
                  >
                    Pause
                  </Button>
                )}
                <div className="grid grid-cols-3 gap-2">
                  <Button
                    variant="secondary"
                    className="bg-blue-700 hover:bg-blue-600 border-blue-600"
                    onClick={() => session.nextQuestion()}
                    disabled={!session.isActive || session.phase !== 'qa' || session.interviewerState !== 'listening'}
                    title="Submit your answer and move to next question"
                  >
                    Next
                  </Button>
                  <Button
                    variant="secondary"
                    className="bg-gray-700 hover:bg-gray-600 border-gray-600"
                    onClick={() => session.skipQuestion()}
                    disabled={!session.isActive || session.phase !== 'qa'}
                    title="Skip this question without answering"
                  >
                    Skip
                  </Button>
                  <Button
                    variant="secondary"
                    className="bg-green-700 hover:bg-green-600 border-green-600"
                    onClick={() => session.endSession()}
                    disabled={!session.isActive}
                    title="Finish the interview session"
                  >
                    Finish
                  </Button>
                </div>
                {videoEnabled && !session.isVideoDegraded ? (
                  <Button
                    variant="secondary"
                    className="w-full bg-gray-700 hover:bg-gray-600 border-gray-600"
                    onClick={() => {
                      setVideoEnabled(false);
                      session.disableVideo();
                    }}
                  >
                    Disable Camera
                  </Button>
                ) : (
                  <Button
                    variant="secondary"
                    className="w-full bg-gray-700 hover:bg-gray-600 border-gray-600"
                    onClick={() => {
                      setVideoEnabled(true);
                      session.enableVideo();
                    }}
                  >
                    Enable Camera
                  </Button>
                )}
              </div>
            </div>

            {/* Session Info */}
            <div className="bg-gray-800 rounded-lg p-6">
              <h3 className="font-semibold mb-4">Session Info</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-400">Status</span>
                  <span className={session.isPaused ? 'text-yellow-400' : 'text-green-400'}>
                    {session.isPaused ? 'Paused' : 'Active'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Phase</span>
                  <span className="capitalize">{session.phase}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Questions</span>
                  <span>{session.questionCount}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

      </main>
    </div>
  );
}
