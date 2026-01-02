import { useEffect, useState, useCallback, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useSessionStore, useTranscriptStore, useSettingsStore } from '@/services/store';
import { personas, sessions, type PreparationProgressEvent } from '@/services/api';
import { useSession } from '@/hooks/useSession';
import { useVideoCapture, useFrameUpload } from '@/hooks/useVideoCapture';
import { Button } from '@/components/ui';
import { VideoFeed } from '@/components/session/VideoFeed';
import { PhaseTimeline } from '@/components/session';
import type { InterviewerPersona } from '../../shared/types/api';

type PagePhase = 'preparing' | 'ready' | 'interviewing';

export default function InterviewSessionPage() {
  const navigate = useNavigate();
  const { profileId, sessionId } = useParams<{ profileId: string; sessionId: string }>();
  const { currentSession } = useSessionStore();
  const { entries: transcriptEntries } = useTranscriptStore();
  const { defaultCompanyName, videoCaptureInterval, maxVideoCaptures, videoCaptureQuality } = useSettingsStore();
  const [persona, setPersona] = useState<InterviewerPersona | null>(null);
  const [videoEnabled, setVideoEnabled] = useState(true);

  // Page phase state
  const [pagePhase, setPagePhase] = useState<PagePhase>('preparing');

  // Preparation state
  const [preparationProgress, setPreparationProgress] = useState(0);
  const [preparationMessage, setPreparationMessage] = useState('Starting preparation...');
  const [_totalQuestions, setTotalQuestions] = useState(0);
  const [_questionsGenerated, setQuestionsGenerated] = useState(0);  // Text generated

  const [preparationError, setPreparationError] = useState<string | null>(null);
  const [isPrepared, setIsPrepared] = useState(false);

  // Ready phase state
  const [_isReadyToStart, _setIsReadyToStart] = useState(false);

  // Audio context ref for user interaction
  const audioContextRef = useRef<AudioContext | null>(null);

  // Ref for auto-scrolling transcript
  const transcriptEndRef = useRef<HTMLDivElement | null>(null);

  // Video capture for body language analysis
  const videoElementRef = useRef<HTMLVideoElement | null>(null);
  const [isVideoReady, setIsVideoReady] = useState(false);
  const videoCapture = useVideoCapture({
    captureInterval: videoCaptureInterval,
    maxCaptures: maxVideoCaptures,
    quality: videoCaptureQuality,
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
  }, []);

  // Use the session hook for all interview functionality
  const session = useSession({
    profileId: profileId!,
    sessionId: sessionId,
    persona: persona || undefined,
    videoEnabled,
    autoConnect: false,
    onSessionEnd: (id) => {
      console.log('[InterviewSessionPage] Session ended, navigating to report:', id);
      navigate(`/profiles/${profileId}/session/${id}/report`);
    },
    onError: (error) => {
      console.error('Session error:', error);
    },
    onMicrophoneDisconnected: () => {
      console.warn('Microphone disconnected');
    },
  });

  // Upload frames when captured
  useEffect(() => {
    if (videoCapture.lastCapture && pagePhase === 'interviewing' && videoEnabled && !session.isPaused) {
      frameUpload.uploadFrame(videoCapture.lastCapture.blob);
    }
  }, [videoCapture.lastCapture, pagePhase, videoEnabled, session.isPaused]);

  // Start/stop video capture based on interview phase and pause state
  useEffect(() => {
    const video = videoElementRef.current;
    const shouldCapture =
      pagePhase === 'interviewing' &&
      videoEnabled &&
      isVideoReady &&
      video &&
      !session.isPaused;

    if (shouldCapture && !videoCapture.isCapturing) {
      videoCapture.startCapture(video);
    } else if (!shouldCapture && videoCapture.isCapturing) {
      videoCapture.stopCapture();
    }
  }, [pagePhase, videoEnabled, isVideoReady, session.isPaused, videoCapture.isCapturing, videoCapture.startCapture, videoCapture.stopCapture]);

  // Fetch session data if not in store
  useEffect(() => {
    if (!profileId || !sessionId) return;
    if (currentSession?.id === sessionId) return;

    sessions.get(profileId, sessionId)
      .then((sessionData) => {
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

  // Start preparation when page loads
  useEffect(() => {
    if (!profileId || !sessionId) return;

    const duration = currentSession?.duration_minutes || 30;
    setTotalQuestions(Math.max(5, Math.floor(duration / 3)));

    sessions.getPreparationStatus(profileId, sessionId)
      .then((status) => {
        if (status.status === 'ready') {
          setPreparationProgress(100);
          setPreparationMessage('Ready to begin!');
          setTotalQuestions(status.total_questions);
          setQuestionsGenerated(status.total_questions);
          setIsPrepared(true);
          return;
        }

        sessions.prepare(
          profileId,
          sessionId,
          (event: PreparationProgressEvent) => {
            setPreparationProgress(prev => Math.max(prev, event.progress));
            setPreparationMessage(event.message);
            if (event.step === 'question_text' && event.questions_generated !== undefined) {
              setQuestionsGenerated(event.questions_generated);
            }
            if (event.step === 'questions_ordering' && event.questions_generated !== undefined) {
              setQuestionsGenerated(event.questions_generated);
            }
            if (event.total_questions !== undefined) {
              setTotalQuestions(event.total_questions);
            }
          },
          () => {
            setPreparationProgress(100);
            setPreparationMessage('Preparation complete!');
            setTotalQuestions(prev => {
              setQuestionsGenerated(prev);
              return prev;
            });
            setIsPrepared(true);
          },
          (error: string) => {
            setPreparationError(error);
            setPreparationMessage(`Error: ${error}`);
          },
          defaultCompanyName
        );
      })
      .catch((err) => {
        console.error('[InterviewSessionPage] Failed to check preparation status:', err);
        sessions.prepare(profileId, sessionId, (event) => {
          setPreparationProgress(prev => Math.max(prev, event.progress));
          setPreparationMessage(event.message);
        }, () => {
          setPreparationProgress(100);
          setIsPrepared(true);
        }, (error) => {
          setPreparationError(error);
        }, defaultCompanyName);
      });
  }, [profileId, sessionId, currentSession?.duration_minutes, defaultCompanyName]);

  // Auto-scroll transcript to bottom
  useEffect(() => {
    if (transcriptEndRef.current) {
      transcriptEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [transcriptEntries]);

  const handleBeginInterview = useCallback(async () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new AudioContext();
    }
    if (audioContextRef.current.state === 'suspended') {
      await audioContextRef.current.resume();
    }
    setPagePhase('interviewing');
    await session.startSession();
  }, [session]);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  // ============= PREPARATION PHASE =============
  if (pagePhase === 'preparing') {
    return (
      <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
        <div className="text-center max-w-2xl mx-auto px-6">
          <div className="mb-8">
            <div className="w-24 h-24 mx-auto rounded-full bg-gray-700 flex items-center justify-center text-5xl mb-4">
              {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
            </div>
            <h1 className="text-2xl font-bold mb-2">{persona?.name || 'Preparing Interviewer...'}</h1>
            <p className="text-gray-400">{persona?.role || ''}</p>
          </div>

          <div className="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 className="font-semibold mb-4">Before you begin:</h2>
            <ul className="text-left text-gray-300 space-y-2 mb-6">
              <li className="flex items-start gap-2">
                <span className="text-green-400 mt-0.5">✓</span>
                Check your microphone connection
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-400 mt-0.5">✓</span>
                Find a quiet space for best results
              </li>
              <li className="flex items-start gap-2">
                <span className="text-blue-400 mt-0.5">ℹ</span>
                Click "Submit Answer" when you're finished speaking
              </li>
            </ul>
          </div>

          <div className="bg-gray-800 rounded-lg p-6 mb-8">
            <h2 className="font-semibold mb-4">Preparing Your Session</h2>
            <div className="mb-4">
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-400">{preparationMessage}</span>
                <span className="text-gray-400">{preparationProgress}%</span>
              </div>
              <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-300 ${preparationError ? 'bg-red-500' : 'bg-blue-500'}`}
                  style={{ width: `${preparationProgress}%` }}
                />
              </div>
            </div>
          </div>

          <Button
            onClick={handleBeginInterview}
            variant="primary"
            className={`text-lg px-10 py-4 transition-all ${isPrepared ? 'bg-blue-600 hover:bg-blue-700 shadow-lg' : 'bg-gray-600 cursor-not-allowed'}`}
            disabled={!isPrepared}
          >
            {isPrepared ? 'Start Interview' : 'Preparing...'}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen bg-slate-950 text-slate-50 flex flex-col overflow-hidden">
      {/* Header */}
      <header className="bg-slate-900 border-b border-slate-800 px-6 py-4 flex-shrink-0 z-10">
        <div className="flex items-center justify-between">
          <div className="flex flex-col">
            <span className="text-[10px] font-bold text-blue-400 uppercase tracking-widest mb-1">Interview Session</span>
            <h1 className="text-xl font-bold">
              {session.phase === 'greeting' && 'Greeting'}
              {session.phase === 'introduction' && 'Introduction'}
              {session.phase === 'qa' && 'Q&A Session'}
              {session.phase === 'candidate_questions' && 'Candidate Inquiry'}
              {session.phase === 'closing' && 'Closing Remarks'}
              {session.phase === 'starting' && 'Initializing...'}
              {session.phase === 'ended' && 'Session Ended'}
              {session.phase === 'error' && 'System Error'}
            </h1>
          </div>

          <div className="flex-1 flex justify-center max-w-xl mx-8">
            <PhaseTimeline
              currentPhase={session.phase}
              isTransitioning={session.isPhaseTransitioning}
            />
          </div>

          <div className="flex items-center gap-6">
            <div className="flex flex-col items-end">
              <span className="text-[10px] text-slate-500 uppercase font-medium">Duration</span>
              <span className="text-xl font-mono font-semibold text-blue-400">{formatTime(session.elapsedSeconds)}</span>
            </div>
            <div className="h-8 w-px bg-slate-800" />
            <div className="flex items-center gap-3">
              <span className={`w-2.5 h-2.5 rounded-full ${session.isConnected ? 'bg-green-500' : 'bg-red-500'} animate-pulse`} />
              <span className="text-xs font-semibold text-slate-400">{session.isConnected ? 'Live' : 'Offline'}</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Layout */}
      <main className="flex-1 flex overflow-hidden p-6 gap-6">
        {/* Sidebar */}
        <aside className="w-80 flex flex-col gap-6 overflow-y-auto scrollbar-hide">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
            <div className="flex items-center gap-4 mb-6">
              <div className="w-14 h-14 rounded-2xl bg-blue-900/20 border border-blue-500/20 flex items-center justify-center text-4xl">
                {persona?.gender === 'male' ? '👨‍💼' : persona?.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
              </div>
              <div className="min-w-0">
                <h3 className="font-bold text-lg truncate">{persona?.name || 'Interviewer'}</h3>
                <p className="text-xs text-blue-400 font-medium uppercase tracking-wider">{persona?.role || 'AI Interviewer'}</p>
              </div>
            </div>

            <div className="space-y-4">
              <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase tracking-widest mb-1">
                <span>Interviewer Status</span>
              </div>
              <div className="grid grid-cols-1 gap-2">
                <StatusPill
                  label="Interviewer Speaking"
                  active={session.interviewerState === 'speaking'}
                  color="blue"
                />
                <StatusPill
                  label="Listening to You"
                  active={session.interviewerState === 'listening'}
                  color="green"
                />
                <StatusPill
                  label="Analyzing Response"
                  active={session.interviewerState === 'thinking'}
                  color="yellow"
                />
              </div>

              {/* Simple Metrics */}
              <div className="grid grid-cols-2 gap-3 pt-4">
                <div className="bg-slate-950 rounded-xl p-3 border border-slate-800/50 flex flex-col items-center">
                  <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider mb-1">Visual Feed</span>
                  <span className="text-sm font-semibold">{frameUpload.uploadCount} ok</span>
                </div>
                <div className="bg-slate-950 rounded-xl p-3 border border-slate-800/50 flex flex-col items-center">
                  <span className="text-[9px] font-bold text-slate-500 uppercase tracking-wider mb-1">Vocal Stream</span>
                  <span className={`text-[9px] font-bold ${session.isTranscribing ? 'text-green-400' : 'text-slate-600'}`}>
                    {session.isTranscribing ? 'ACTIVE' : 'READY'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </aside>

        {/* Content Area */}
        <div className="flex-1 flex flex-col gap-6 overflow-hidden">
          <div className="grid grid-cols-2 gap-6 h-1/2 min-h-[300px]">
            {/* Video Feed */}
            <div className="bg-slate-950 rounded-3xl overflow-hidden border border-slate-800 shadow-inner relative group">
              <VideoFeed
                isActive={videoEnabled && !session.isVideoDegraded}
                showOverlay={false}
                className="w-full h-full object-cover"
                onVideoReady={handleVideoReady}
                onError={(err) => console.error('Video error:', err)}
              />
              <div className="absolute top-4 left-4 flex items-center gap-2 bg-black/40 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/10">
                <div className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                <span className="text-[10px] font-bold tracking-widest text-white/80 uppercase">Live Feed</span>
              </div>
            </div>

            {/* Control Panel */}
            <div className="bg-slate-900 border border-slate-800 rounded-3xl p-8 flex flex-col justify-center">
              <div className="max-w-xs mx-auto w-full space-y-6">
                <div className="text-center mb-6">
                  <h3 className="text-xs font-bold text-slate-500 uppercase tracking-[0.2em]">Interview Controls</h3>
                </div>

                {/* Main Action Buttons */}
                <div className="grid grid-cols-1 gap-4">
                  {session.phase === 'candidate_questions' ? (
                    <div className="space-y-4 p-6 bg-blue-900/10 border border-blue-500/20 rounded-2xl">
                      <h4 className="text-sm font-bold text-center text-blue-400 uppercase tracking-wider">Your Question Phase</h4>
                      <p className="text-xs text-slate-400 text-center mb-4">Ask the interviewer anything about the role or company.</p>
                      <Button
                        variant="primary"
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-5 rounded-xl shadow-lg ring-1 ring-blue-400/30"
                        onClick={() => session.nextQuestion()}
                        disabled={!session.isActive || session.interviewerState !== 'listening'}
                      >
                        SUBMIT QUESTION
                      </Button>
                      <Button
                        variant="secondary"
                        className="w-full bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-300 font-bold py-4 rounded-xl"
                        onClick={() => session.finishCandidateQuestions()}
                      >
                        FINISHED ASKING
                      </Button>
                    </div>
                  ) : (
                    <>
                      <Button
                        variant="primary"
                        className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-6 rounded-2xl shadow-lg ring-1 ring-blue-400/30 text-lg uppercase tracking-widest"
                        onClick={() => session.nextQuestion()}
                        disabled={!session.isActive || session.interviewerState !== 'listening'}
                      >
                        Submit Answer
                      </Button>
                      <Button
                        variant="secondary"
                        className="w-full bg-slate-800/50 hover:bg-slate-800 border-slate-700 text-slate-400 font-bold py-4 rounded-xl text-sm"
                        onClick={() => session.skipQuestion()}
                        disabled={!session.isActive || session.phase === 'closing'}
                      >
                        Skip Question
                      </Button>
                    </>
                  )}
                </div>

                <div className="pt-4 space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <ControlButton
                      onClick={() => session.isPaused ? session.resumeSession() : session.pauseSession()}
                      active={session.isPaused}
                      label={session.isPaused ? 'Resume' : 'Pause'}
                      disabled={!session.isActive}
                    />
                    <ControlButton
                      onClick={() => {
                        if (videoEnabled && !session.isVideoDegraded) {
                          setVideoEnabled(false);
                          setIsVideoReady(false);
                          session.disableVideo();
                        } else {
                          setVideoEnabled(true);
                          session.enableVideo();
                        }
                      }}
                      active={!videoEnabled || session.isVideoDegraded}
                      label={videoEnabled && !session.isVideoDegraded ? 'Video On' : 'Video Off'}
                    />
                  </div>
                  <Button
                    variant="secondary"
                    className={`w-full font-bold py-4 rounded-xl border transition-all ${session.phase === 'closing'
                      ? 'bg-green-600 hover:bg-green-500 border-green-500 text-white'
                      : 'bg-transparent hover:bg-red-900/10 border-red-900/30 text-red-500'
                      }`}
                    onClick={() => session.endSession()}
                  >
                    {session.phase === 'closing' ? 'Complete Session' : 'Exit Interview'}
                  </Button>
                </div>
              </div>
            </div>
          </div>

          {/* Transcript Area */}
          <div className="flex-1 bg-slate-900 border border-slate-800 rounded-3xl flex flex-col overflow-hidden shadow-lg">
            <div className="px-8 py-5 border-b border-slate-800 flex justify-between items-center bg-slate-900/50">
              <div className="flex items-center gap-3">
                <div className="w-2 h-2 rounded-full bg-blue-500" />
                <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest">Conversation Transcript</h3>
              </div>
              <span className="text-[10px] text-slate-500 font-medium">
                {transcriptEntries.length} messages
              </span>
            </div>

            <div className="flex-1 overflow-y-auto p-8 space-y-6">
              {transcriptEntries.length > 0 ? (
                transcriptEntries.map((entry, index) => (
                  <div
                    key={index}
                    className={`flex flex-col gap-2 max-w-[85%] animate-in fade-in slide-in-from-bottom-2 duration-500 ${entry.speaker === 'interviewer' ? 'mr-auto' : 'ml-auto items-end'}`}
                  >
                    <div className={`flex items-center gap-3 px-1 ${entry.speaker === 'interviewer' ? 'flex-row' : 'flex-row-reverse'}`}>
                      <span className={`text-[10px] font-bold uppercase tracking-wider ${entry.speaker === 'interviewer' ? 'text-blue-400' : 'text-emerald-400'}`}>
                        {entry.speaker === 'interviewer' ? (persona?.name || 'Interviewer') : 'You'}
                      </span>
                      <span className="text-[10px] text-slate-600 font-medium">
                        {new Date(entry.timestamp_ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>

                    <div className={`py-4 px-6 rounded-2xl text-[15px] leading-relaxed ${entry.speaker === 'interviewer'
                      ? 'bg-slate-800 text-slate-100 rounded-tl-none border border-slate-700/50 shadow-sm'
                      : 'bg-emerald-900/10 text-emerald-50 rounded-tr-none border border-emerald-500/10 text-right'
                      }`}>
                      {entry.text}
                    </div>
                  </div>
                ))
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-slate-700 space-y-4">
                  <div className="w-12 h-12 rounded-full border border-slate-800 border-t-blue-500 animate-spin" />
                  <p className="text-[11px] font-bold uppercase tracking-widest opacity-50">Connecting to stream...</p>
                </div>
              )}
              <div ref={transcriptEndRef} />
            </div>

            {session.isTranscribing && (
              <div className="bg-emerald-500/5 px-8 py-3 border-t border-slate-800/50 flex items-center gap-4">
                <div className="flex gap-1.5">
                  <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                  <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                  <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce"></span>
                </div>
                <span className="text-[10px] font-bold text-emerald-500/80 uppercase tracking-widest">Listening...</span>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

// Helper Components
function StatusPill({ label, active, color }: { label: string; active: boolean; color: 'blue' | 'green' | 'yellow' }) {
  const styles = {
    blue: active ? 'bg-blue-500/10 text-blue-400 border-blue-500/30' : 'bg-transparent text-slate-600 border-slate-800',
    green: active ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' : 'bg-transparent text-slate-600 border-slate-800',
    yellow: active ? 'bg-yellow-500/10 text-yellow-500 border-yellow-500/30' : 'bg-transparent text-slate-600 border-slate-800',
  };

  return (
    <div className={`py-2 px-3 rounded-xl border text-[11px] font-semibold transition-all duration-300 flex items-center gap-2 ${styles[color]}`}>
      <div className={`w-1.5 h-1.5 rounded-full ${active ? (color === 'blue' ? 'bg-blue-400' : color === 'green' ? 'bg-emerald-400' : 'bg-yellow-500') : 'bg-slate-800'} ${active && 'animate-pulse'}`} />
      {label}
    </div>
  );
}

function ControlButton({ onClick, active, label, disabled }: { onClick: () => void; active: boolean; label: string; disabled?: boolean }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`text-[11px] font-bold py-2.5 px-4 rounded-xl border transition-all ${active
        ? 'bg-blue-500 text-white border-blue-400 shadow-md shadow-blue-900/20'
        : 'bg-slate-800/50 border-slate-700 text-slate-400 hover:text-slate-300 hover:bg-slate-800'
        } disabled:opacity-30`}
    >
      {label}
    </button>
  );
}
