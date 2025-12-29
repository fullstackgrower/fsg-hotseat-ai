import { useEffect, useState, useCallback, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSessionStore, useTranscriptStore } from '@/services/store';
import { personas, sessions, type PreparationProgressEvent } from '@/services/api';
import { useSession } from '@/hooks/useSession';
import { useVideoCapture, useFrameUpload } from '@/hooks/useVideoCapture';
import { Button } from '@/components/ui';
import { VideoFeed } from '@/components/session/VideoFeed';
import { PhaseTimeline } from '@/components/session';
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

  // Video capture for body language analysis
  const videoElementRef = useRef<HTMLVideoElement | null>(null);
  const [isVideoReady, setIsVideoReady] = useState(false);
  const videoCapture = useVideoCapture({
    captureInterval: 5000, // Capture every 5 seconds
    maxCaptures: 100,
    quality: 0.7,
    enabled: videoEnabled,
  });
  const frameUpload = useFrameUpload({
    profileId: profileId || '',
    sessionId: sessionId || '',
    onUploadComplete: (snapshotId) => {
      console.log('[VideoCapture] Frame uploaded:', snapshotId);
    },
    onUploadError: (error) => {
      console.warn('[VideoCapture] Upload failed:', error.message);
    },
  });

  // Handle video element ready for capture
  const handleVideoReady = useCallback((video: HTMLVideoElement) => {
    videoElementRef.current = video;
    setIsVideoReady(true);
    console.log('[VideoCapture] Video element ready for capture', {
      videoWidth: video.videoWidth,
      videoHeight: video.videoHeight,
      readyState: video.readyState
    });
  }, []);

  // Upload frames when captured
  useEffect(() => {
    if (videoCapture.lastCapture && pagePhase === 'interviewing' && videoEnabled) {
      frameUpload.uploadFrame(videoCapture.lastCapture.blob);
    }
  }, [videoCapture.lastCapture, pagePhase, videoEnabled]);

  // Start/stop video capture based on interview phase
  useEffect(() => {
    const video = videoElementRef.current;
    console.log('[VideoCapture] Effect check:', {
      pagePhase,
      videoEnabled,
      isVideoReady,
      hasVideo: !!video,
      isCapturing: videoCapture.isCapturing
    });

    if (pagePhase === 'interviewing' && videoEnabled && isVideoReady && video && !videoCapture.isCapturing) {
      console.log('[VideoCapture] Starting periodic frame capture');
      videoCapture.startCapture(video);
    } else if ((pagePhase !== 'interviewing' || !videoEnabled) && videoCapture.isCapturing) {
      console.log('[VideoCapture] Stopping frame capture');
      videoCapture.stopCapture();
    }
  }, [pagePhase, videoEnabled, isVideoReady, videoCapture.isCapturing, videoCapture.startCapture, videoCapture.stopCapture]);

  // Clean up capture on unmount
  useEffect(() => {
    return () => {
      if (videoCapture.isCapturing) {
        videoCapture.stopCapture();
      }
    };
  }, []);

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
            // Only update progress if it's moving forward (prevent regression)
            setPreparationProgress(prev => Math.max(prev, event.progress));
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
            // Only update progress if it's moving forward (prevent regression)
            setPreparationProgress(prev => Math.max(prev, event.progress));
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

      {/* Main Content - Responsive Grid Layout */}
      <main className="container mx-auto px-3 sm:px-4 py-3 sm:py-4 max-w-7xl">
        {/* Microphone Disconnected Warning */}
        {!session.isMicrophoneConnected && (
          <div className="mb-3 bg-red-900/50 border border-red-700 rounded-lg p-3 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <svg className="w-5 h-5 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
              <span className="text-red-300 text-sm">Microphone disconnected</span>
            </div>
            <Button variant="secondary" size="sm" onClick={() => session.reconnectMicrophone()}>
              Reconnect
            </Button>
          </div>
        )}

        {/* Row 1: Interviewer | Video | Your Audio */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
          {/* Interviewer Info */}
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="flex items-center gap-3 mb-3">
              <div className="w-12 h-12 rounded-full bg-gray-700 flex items-center justify-center text-2xl flex-shrink-0">
                {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
              </div>
              <div className="min-w-0">
                <h3 className="font-semibold text-sm truncate">{persona?.name || 'Loading...'}</h3>
                <p className="text-xs text-gray-400 truncate">{persona?.role || ''}</p>
              </div>
            </div>
            {/* Status Indicator */}
            <div className={`p-3 rounded-lg border-2 transition-all duration-300 ${
              session.interviewerState === 'speaking'
                ? 'bg-blue-900/50 border-blue-500'
                : session.interviewerState === 'listening'
                ? 'bg-green-900/50 border-green-500'
                : session.interviewerState === 'thinking'
                ? 'bg-yellow-900/50 border-yellow-500'
                : 'bg-gray-700/50 border-gray-600'
            }`}>
              <div className="flex items-center justify-center gap-2">
                <div className="relative">
                  <span className={`inline-block w-3 h-3 rounded-full ${getInterviewerStateColor()}`}></span>
                  {(session.interviewerState === 'speaking' || session.interviewerState === 'listening') && (
                    <span className={`absolute inset-0 w-3 h-3 rounded-full ${getInterviewerStateColor()} animate-ping opacity-75`}></span>
                  )}
                </div>
                <span className={`font-semibold text-sm ${
                  session.interviewerState === 'speaking' ? 'text-blue-300'
                    : session.interviewerState === 'listening' ? 'text-green-300'
                    : session.interviewerState === 'thinking' ? 'text-yellow-300'
                    : 'text-gray-400'
                }`}>
                  {getInterviewerStateText()}
                </span>
              </div>
              {session.interviewerState === 'listening' && (
                <p className="text-center text-xs text-green-400 mt-1">Your turn</p>
              )}
            </div>
          </div>

          {/* Video Feed */}
          <div className="bg-gray-800 rounded-lg p-2">
            <VideoFeed
              isActive={videoEnabled && !session.isVideoDegraded}
              showOverlay={true}
              className="aspect-video w-full rounded"
              onVideoReady={handleVideoReady}
              onError={(err) => console.error('Video error:', err)}
            />
            {/* Video capture status indicator */}
            {videoCapture.isCapturing && (
              <div className="mt-1 text-xs text-gray-400 text-center">
                Capturing for analysis ({frameUpload.uploadCount} frames)
              </div>
            )}
          </div>

          {/* Your Audio */}
          <div className="bg-gray-800 rounded-lg p-4">
            <h3 className="font-semibold text-sm mb-3">Your Audio</h3>
            {/* Recording Status */}
            <div className={`mb-2 p-2 rounded border transition-all ${
              session.interviewerState === 'listening' && session.isMicrophoneConnected
                ? 'bg-red-900/30 border-red-500' : 'bg-gray-700/30 border-gray-600'
            }`}>
              <div className="flex items-center gap-2 text-xs">
                {session.interviewerState === 'listening' && session.isMicrophoneConnected ? (
                  <>
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute h-full w-full rounded-full bg-red-400 opacity-75"></span>
                      <span className="relative rounded-full h-2 w-2 bg-red-500"></span>
                    </span>
                    <span className="text-red-300 font-medium">Recording</span>
                  </>
                ) : (
                  <>
                    <span className="rounded-full h-2 w-2 bg-gray-500"></span>
                    <span className="text-gray-400">Not Recording</span>
                  </>
                )}
              </div>
            </div>
            {/* Transcription Status */}
            <div className={`mb-2 p-2 rounded border transition-all ${
              session.isTranscribing ? 'bg-purple-900/30 border-purple-500' : 'bg-gray-700/30 border-gray-600'
            }`}>
              <div className="flex items-center gap-2 text-xs">
                {session.isTranscribing ? (
                  <>
                    <svg className="animate-spin h-3 w-3 text-purple-400" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    <span className="text-purple-300 font-medium">Transcribing...</span>
                  </>
                ) : (
                  <>
                    <span className="rounded-full h-2 w-2 bg-gray-500"></span>
                    <span className="text-gray-400">Transcription Idle</span>
                  </>
                )}
              </div>
            </div>
            {/* Audio Level */}
            <div className="flex items-center gap-2">
              <AudioLevelMeter level={session.audioLevel} className="flex-1" />
              <span className={`text-xs ${session.isMicrophoneConnected ? 'text-green-400' : 'text-red-400'}`}>
                {session.isMicrophoneConnected ? 'OK' : 'No Mic'}
              </span>
            </div>
          </div>
        </div>

        {/* Row 2: Current Question (2 cols) | Controls (1 col) */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
          {/* Current Question */}
          <div className="md:col-span-2 bg-gray-800 rounded-lg p-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="font-semibold text-sm">Current Question</h3>
              {session.questionCount > 0 && (
                <span className="text-xs text-gray-500">Q{session.questionCount}</span>
              )}
            </div>
            <p className="text-base italic text-gray-200">
              {session.currentQuestion || (
                session.phase === 'greeting' ? 'Interviewer is greeting you...'
                  : session.phase === 'introduction' ? 'Interviewer is introducing themselves...'
                  : session.phase === 'candidate_questions' ? 'Your turn to ask questions!'
                  : session.phase === 'closing' ? 'Wrapping up the interview...'
                  : 'Waiting for next question...'
              )}
            </p>
          </div>

          {/* Controls */}
          <div className="bg-gray-800 rounded-lg p-4">
            <h3 className="font-semibold text-sm mb-3">Controls</h3>
            <div className="space-y-2">
              <div className="grid grid-cols-3 gap-1">
                <Button
                  variant="secondary"
                  size="sm"
                  className="bg-blue-700 hover:bg-blue-600 border-blue-600 text-xs px-2"
                  onClick={() => session.nextQuestion()}
                  disabled={!session.isActive || session.phase !== 'qa' || session.interviewerState !== 'listening'}
                >
                  Next
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  className="bg-gray-700 hover:bg-gray-600 border-gray-600 text-xs px-2"
                  onClick={() => session.skipQuestion()}
                  disabled={!session.isActive || session.phase !== 'qa'}
                >
                  Skip
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  className="bg-green-700 hover:bg-green-600 border-green-600 text-xs px-2"
                  onClick={() => session.endSession()}
                  disabled={!session.isActive}
                >
                  End
                </Button>
              </div>
              <div className="grid grid-cols-2 gap-1">
                {session.isPaused ? (
                  <Button variant="secondary" size="sm" className="bg-green-700 hover:bg-green-600 border-green-600 text-xs" onClick={() => session.resumeSession()}>
                    Resume
                  </Button>
                ) : (
                  <Button variant="secondary" size="sm" className="bg-gray-700 hover:bg-gray-600 border-gray-600 text-xs" onClick={() => session.pauseSession()} disabled={!session.isActive}>
                    Pause
                  </Button>
                )}
                <Button
                  variant="secondary"
                  size="sm"
                  className="bg-gray-700 hover:bg-gray-600 border-gray-600 text-xs"
                  onClick={() => {
                    if (videoEnabled && !session.isVideoDegraded) {
                      setVideoEnabled(false);
                      setIsVideoReady(false); // Reset for when re-enabled
                      session.disableVideo();
                    } else {
                      setVideoEnabled(true);
                      session.enableVideo();
                    }
                  }}
                >
                  {videoEnabled && !session.isVideoDegraded ? 'Cam Off' : 'Cam On'}
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Row 3: Live Transcript (2 cols) | Your Questions + Session Info (1 col) */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {/* Live Transcript - spans 2 columns */}
          <div className="md:col-span-2 bg-gray-800 rounded-lg p-4">
            <h3 className="font-semibold text-sm mb-2">Live Transcript</h3>
            <div className="space-y-2 max-h-48 overflow-y-auto text-sm">
              {transcriptEntries.length > 0 ? (
                transcriptEntries.map((entry, index) => (
                  <div
                    key={index}
                    className={`py-2 px-3 rounded ${
                      entry.speaker === 'interviewer'
                        ? 'bg-blue-900/30 border-l-2 border-blue-500'
                        : 'bg-green-900/30 border-l-2 border-green-500'
                    }`}
                  >
                    <span className={`font-medium ${entry.speaker === 'interviewer' ? 'text-blue-400' : 'text-green-400'}`}>
                      {entry.speaker === 'interviewer' ? (persona?.name?.split(' ')[0] || 'Interviewer') : 'You'}:
                    </span>{' '}
                    <span className="text-gray-300">{entry.text}</span>
                  </div>
                ))
              ) : (
                <p className="text-gray-500 text-sm italic">Transcript will appear here...</p>
              )}
              <div ref={transcriptEndRef} />
            </div>
          </div>

          {/* Right column: Your Questions + Session Info */}
          <div className="space-y-3">
            {/* Your Questions (for candidate_questions phase) */}
            <div className={`bg-gray-800 rounded-lg p-4 transition-all ${
              session.inCandidateQuestionsPhase ? 'ring-2 ring-blue-500 ring-opacity-50' : ''
            }`}>
              <h3 className="font-semibold text-sm mb-2 flex items-center gap-2">
                Your Questions
                {session.inCandidateQuestionsPhase && (
                  <span className="text-xs bg-blue-600 px-2 py-0.5 rounded-full">Active</span>
                )}
              </h3>
              {session.inCandidateQuestionsPhase ? (
                <div className="space-y-3">
                  <p className="text-xs text-gray-300">
                    {session.candidateQuestionCount === 0
                      ? "It's your turn to ask questions!"
                      : `Asked: ${session.candidateQuestionCount} question${session.candidateQuestionCount !== 1 ? 's' : ''}`
                    }
                  </p>
                  <p className="text-xs text-gray-500">
                    {session.interviewerState === 'listening' ? 'Speak your question...' : 'Waiting for response...'}
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="secondary"
                      size="sm"
                      className="flex-1 bg-blue-700 hover:bg-blue-600 border-blue-600 text-xs"
                      onClick={() => session.nextQuestion()}
                      disabled={session.interviewerState !== 'listening'}
                    >
                      Ask Question
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      className="flex-1 bg-green-700 hover:bg-green-600 border-green-600 text-xs"
                      onClick={() => session.finishCandidateQuestions()}
                    >
                      Done
                    </Button>
                  </div>
                </div>
              ) : (
                <p className="text-xs text-gray-500 italic">
                  Available after Q&A phase
                </p>
              )}
            </div>

            {/* Session Info */}
            <div className="bg-gray-800 rounded-lg p-4">
              <h3 className="font-semibold text-sm mb-2">Session Info</h3>
              <div className="space-y-1 text-xs">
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
