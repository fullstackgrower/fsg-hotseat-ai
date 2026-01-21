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
    const { defaultCandidateName, defaultCandidateTitle, defaultCompanyName, videoCaptureInterval, maxVideoCaptures, videoCaptureQuality } = useSettingsStore();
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
                    defaultCompanyName,
                    defaultCandidateTitle,
                    defaultCandidateName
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
                }, defaultCompanyName, defaultCandidateTitle, defaultCandidateName);
            });
    }, [profileId, sessionId, currentSession?.duration_minutes, defaultCompanyName, defaultCandidateTitle, defaultCandidateName]);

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
            <div className="min-h-screen bg-gradient-to-b from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-950 text-gray-900 dark:text-white flex flex-col">
                {/* Header Section */}
                <div className="pt-12 pb-6 text-center px-6">
                    <h1 className="text-3xl font-bold mb-8 text-gray-900 dark:text-white">Preparing Your Session</h1>

                    {/* Interviewer Card */}
                    <div className="max-w-md mx-auto mb-6">
                        <p className="text-gray-400 dark:text-gray-500 text-sm mb-3 uppercase tracking-wide">with</p>
                        <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-xl p-5 shadow-sm">
                            <div className="flex items-center gap-4">
                                <div className="w-14 h-14 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white font-bold text-xl flex-shrink-0">
                                    {(persona?.name || 'I').charAt(0)}
                                </div>
                                <div className="text-left">
                                    <h2 className="text-lg font-semibold text-gray-900 dark:text-white">{persona?.name || 'Interviewer'}</h2>
                                    <p className="text-gray-500 dark:text-gray-400 text-sm">{persona?.role || 'AI Interviewer'}</p>
                                    <p className="text-gray-400 dark:text-gray-500 text-xs">{persona?.company || defaultCompanyName || 'Interview Practice'}</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Target Role Card */}
                    {currentSession?.target_role && (
                        <div className="max-w-md mx-auto">
                            <p className="text-gray-400 dark:text-gray-500 text-sm mb-3 uppercase tracking-wide">for</p>
                            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 border border-blue-200 dark:border-blue-800 rounded-xl p-4">
                                <div className="flex items-center justify-center gap-3">
                                    <svg className="w-5 h-5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                                    </svg>
                                    <span className="text-blue-700 dark:text-blue-300 font-medium">{formatTargetRole(currentSession.target_role)}</span>
                                </div>
                            </div>
                        </div>
                    )}
                </div>

                {/* Main content - centered */}
                <div className="flex-1 flex items-center justify-center px-6">
                    <div className="w-full max-w-2xl">
                        <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-2xl p-8 mb-8 shadow-sm">
                            <h2 className="font-semibold mb-6 text-lg text-gray-900 dark:text-white">Before you begin:</h2>
                            <ul className="text-left text-gray-600 dark:text-gray-300 space-y-4">
                                <li className="flex items-start gap-3">
                                    <span className="text-green-500 dark:text-green-400 mt-0.5 text-lg">✓</span>
                                    <span>Check your microphone connection</span>
                                </li>
                                <li className="flex items-start gap-3">
                                    <span className="text-green-500 dark:text-green-400 mt-0.5 text-lg">✓</span>
                                    <span>Find a quiet space for best results</span>
                                </li>
                                <li className="flex items-start gap-3">
                                    <span className="text-blue-500 dark:text-blue-400 mt-0.5 text-lg">ℹ</span>
                                    <span>Click "Submit Answer" when you're finished speaking</span>
                                </li>
                            </ul>
                        </div>
                    </div>
                </div>

                {/* Progress bar and button at bottom */}
                <div className="pb-16 px-6">
                    <div className="max-w-2xl mx-auto">
                        <div className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-2xl p-6 mb-6 shadow-sm">
                            <div className="flex justify-between text-sm mb-3">
                                <span className="text-gray-600 dark:text-gray-400">{preparationMessage}</span>
                                <span className="text-gray-600 dark:text-gray-400 font-mono">{preparationProgress}%</span>
                            </div>
                            <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                                <div
                                    className={`h-full transition-all duration-500 ease-out rounded-full ${preparationError ? 'bg-red-500' : 'bg-blue-500'}`}
                                    style={{ width: `${preparationProgress}%` }}
                                />
                            </div>
                        </div>

                        <Button
                            onClick={handleBeginInterview}
                            variant="primary"
                            className={`w-full text-lg py-5 rounded-xl font-bold transition-all ${isPrepared
                                ? 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg'
                                : 'bg-gray-300 dark:bg-gray-700 text-gray-500 cursor-not-allowed'}`}
                            disabled={!isPrepared}
                        >
                            {isPrepared ? 'Start Interview' : 'Preparing...'}
                        </Button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="h-screen bg-gray-100 dark:bg-gray-950 text-gray-900 dark:text-gray-50 flex flex-col overflow-hidden">
            {/* Header */}
            <header className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 px-6 py-4 flex-shrink-0 z-10">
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
                            <span className="text-[10px] text-gray-500 dark:text-gray-500 uppercase font-medium">Duration</span>
                            <span className="text-xl font-mono font-semibold text-blue-600 dark:text-blue-400">{formatTime(session.elapsedSeconds)}</span>
                        </div>
                        <div className="h-8 w-px bg-gray-200 dark:bg-gray-800" />
                        <div className="flex items-center gap-3">
                            <span className={`w-2.5 h-2.5 rounded-full ${
                                session.phase === 'ended' ? 'bg-gray-400 dark:bg-gray-500' :
                                session.isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'
                            }`} />
                            <span className="text-xs font-semibold text-gray-500 dark:text-gray-400">
                                {session.phase === 'ended' ? 'Ended' : session.isConnected ? 'Live' : 'Offline'}
                            </span>
                        </div>
                    </div>
                </div>
            </header>

            {/* Main Layout - Grid Structure */}
            <main className="flex-1 p-6 overflow-hidden">
                <div className="h-full grid grid-cols-12 gap-4" style={{ gridTemplateRows: '60fr 40fr' }}>

                    {/* ROW 1: Interviewer Engine | Live Video | Candidate Session Controls */}

                    {/* Interviewer Engine (Left - 3 cols) */}
                    <aside className="col-span-3 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 flex flex-col">
                        {/* Name, Role, and Company - Centered */}
                        <div className="text-center border-b border-gray-200 dark:border-gray-800 pb-4 mb-4">
                            <h3 className="font-bold text-xl">{persona?.name || 'Interviewer'}</h3>
                            <p className="text-sm text-gray-500 dark:text-gray-400 uppercase tracking-wider">{persona?.role || 'AI Interviewer'}</p>
                            <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">{persona?.company || defaultCompanyName || 'Interview Practice'}</p>
                        </div>

                        {/* Interview Role Info */}
                        {currentSession?.target_role && (
                            <div className="bg-gray-100 dark:bg-gray-800/50 rounded-xl p-3 mb-4 border border-gray-200 dark:border-gray-700/50">
                                <div className="text-[10px] font-bold text-gray-500 dark:text-gray-500 uppercase tracking-widest mb-1">Candidate Interview</div>
                                <p className="text-sm text-gray-700 dark:text-gray-300">
                                    <span className="font-semibold">{defaultCandidateName || 'Candidate'}</span>
                                    <span className="text-gray-500 dark:text-gray-400"> for </span>
                                    <span className="font-semibold">{formatTargetRole(currentSession.target_role)}</span>
                                </p>
                            </div>
                        )}

                        {/* STATUS Label */}
                        <div className="text-xs font-bold text-gray-500 dark:text-gray-500 uppercase tracking-widest mb-3">Status</div>

                        {/* 2x2 Status Grid */}
                        <div className="grid grid-cols-2 gap-3 flex-1">
                            <StatusPill
                                label="Speaking"
                                active={session.interviewerState === 'speaking'}
                                color="blue"
                            />
                            <StatusPill
                                label="Listening"
                                active={session.interviewerState === 'listening'}
                                color="green"
                            />
                            <StatusPill
                                label="Thinking"
                                active={session.interviewerState === 'thinking'}
                                color="yellow"
                            />
                            <StatusPill
                                label="Transcribing"
                                active={session.isTranscribing}
                                color="green"
                            />
                        </div>

                        {/* Video / Audio Row */}
                        <div className="grid grid-cols-2 gap-3 pt-4 mt-auto border-t border-gray-200 dark:border-gray-800">
                            <div className="bg-gray-50 dark:bg-gray-950 rounded-lg p-3 border border-gray-200 dark:border-gray-800/50 text-center">
                                <span className="text-sm font-semibold block">Video</span>
                                <span className={`text-xs ${videoEnabled ? 'text-green-500 dark:text-green-400' : 'text-gray-400 dark:text-gray-500'}`}>
                                    {videoEnabled ? 'ON' : 'OFF'}
                                </span>
                            </div>
                            <div className="bg-gray-50 dark:bg-gray-950 rounded-lg p-3 border border-gray-200 dark:border-gray-800/50 text-center">
                                <span className="text-sm font-semibold block">Audio</span>
                                <span className={`text-xs ${session.isTranscribing ? 'text-green-500 dark:text-green-400' : 'text-gray-400 dark:text-gray-500'}`}>
                                    {session.isTranscribing ? 'ON' : 'OFF'}
                                </span>
                            </div>
                        </div>
                    </aside>

                    {/* Live Video (Center - 6 cols) */}
                    <div className="col-span-6 row-span-1 bg-gray-900 dark:bg-gray-950 rounded-2xl overflow-hidden border border-gray-300 dark:border-gray-800 shadow-inner relative">
                        <VideoFeed
                            isActive={videoEnabled && !session.isVideoDegraded}
                            showOverlay={false}
                            className="w-full h-full object-cover"
                            onVideoReady={handleVideoReady}
                            onError={(err) => console.error('Video error:', err)}
                        />
                        {/* YOUR LIVE VIDEO indicator */}
                        <div className="absolute top-3 left-3 flex items-center gap-2 bg-black/50 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/10">
                            <div className="w-1.5 h-1.5 rounded-full bg-red-500 animate-pulse" />
                            <span className="text-[10px] font-bold tracking-widest text-white/80 uppercase">Your Live Video</span>
                        </div>
                        {/* User name */}
                        {defaultCandidateName && (
                            <div className="absolute bottom-3 right-3 bg-black/50 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/10">
                                <span className="text-xs font-medium text-white/90">{defaultCandidateName}</span>
                            </div>
                        )}
                    </div>

                    {/* Candidate Session Controls (Right - 3 cols) */}
                    <div className="col-span-3 row-span-1 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 flex flex-col">
                        <h3 className="text-sm font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4 text-center">Candidate Session Controls</h3>

                        <div className="flex-1 flex flex-col justify-center space-y-3">
                            {/* Main interview controls - always show Submit Answer / Skip Question */}
                            {/* Candidate questions phase uses the dedicated Candidate Questions section */}
                            <Button
                                variant="primary"
                                className={`w-full font-bold py-5 rounded-xl text-base uppercase tracking-wide ${
                                    session.phase === 'candidate_questions'
                                        ? 'bg-gray-300 dark:bg-gray-700 text-gray-500 dark:text-gray-500 cursor-not-allowed'
                                        : 'bg-blue-600 hover:bg-blue-500 text-white'
                                }`}
                                onClick={() => session.nextQuestion()}
                                disabled={!session.isActive || session.interviewerState !== 'listening' || session.phase === 'candidate_questions'}
                            >
                                Submit Answer
                            </Button>
                            <Button
                                variant="secondary"
                                className={`w-full font-bold py-3 rounded-xl text-sm ${
                                    session.phase === 'candidate_questions'
                                        ? 'bg-gray-100 dark:bg-gray-800/30 border-gray-300 dark:border-gray-700 text-gray-400 dark:text-gray-600 cursor-not-allowed'
                                        : 'bg-gray-100 dark:bg-gray-800/50 hover:bg-gray-200 dark:hover:bg-gray-800 border-gray-300 dark:border-gray-700 text-gray-600 dark:text-gray-400'
                                }`}
                                onClick={() => session.skipQuestion()}
                                disabled={!session.isActive || session.phase === 'closing' || session.phase === 'candidate_questions'}
                            >
                                Skip Question
                            </Button>

                            <div className="grid grid-cols-2 gap-2 pt-2">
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
                                className={`w-full font-bold py-3 rounded-xl border transition-all text-sm ${session.phase === 'closing'
                                    ? 'bg-green-600 hover:bg-green-500 border-green-500 text-white'
                                    : 'bg-transparent hover:bg-red-900/10 border-red-900/30 text-red-500'
                                    }`}
                                onClick={() => session.endSession()}
                            >
                                {session.phase === 'closing' ? 'Complete Session' : 'Exit Interview'}
                            </Button>
                        </div>
                    </div>

                    {/* ROW 2: Live Transcription Log | Candidate Questions */}

                    {/* Live Transcription Log (Left - 9 cols) */}
                    <div className="col-span-9 row-span-1 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl flex flex-col overflow-hidden">
                        <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-800 flex justify-between items-center bg-gray-50 dark:bg-gray-900/50">
                            <div className="flex items-center gap-3">
                                <div className="w-2 h-2 rounded-full bg-blue-500" />
                                <h3 className="text-sm font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Live Transcription Log</h3>
                            </div>
                            <span className="text-[10px] text-gray-400 dark:text-gray-500 font-medium">
                                {transcriptEntries.length} messages
                            </span>
                        </div>

                        <div className="flex-1 overflow-y-auto p-6 space-y-4">
                            {transcriptEntries.length > 0 ? (
                                transcriptEntries.map((entry, index) => {
                                    // Check if we need a phase separator
                                    const prevEntry = index > 0 ? transcriptEntries[index - 1] : null;
                                    const currentPhaseGroup = getPhaseGroup(entry.phase || entry.entryType);
                                    const prevPhaseGroup = prevEntry ? getPhaseGroup(prevEntry.phase || prevEntry.entryType) : null;
                                    const showSeparator = currentPhaseGroup && currentPhaseGroup !== prevPhaseGroup;

                                    return (
                                        <div key={index}>
                                            {showSeparator && (
                                                <div className="flex items-center gap-3 my-4">
                                                    <div className="flex-1 h-px bg-gray-200 dark:bg-gray-700" />
                                                    <span className="text-[10px] font-bold text-gray-400 dark:text-gray-500 uppercase tracking-widest">
                                                        {currentPhaseGroup}
                                                    </span>
                                                    <div className="flex-1 h-px bg-gray-200 dark:bg-gray-700" />
                                                </div>
                                            )}
                                            <div
                                                className={`flex flex-col gap-1 max-w-[80%] ${entry.speaker === 'interviewer' ? 'mr-auto' : 'ml-auto items-end'}`}
                                            >
                                                <div className={`flex items-center gap-2 px-1 ${entry.speaker === 'interviewer' ? 'flex-row' : 'flex-row-reverse'}`}>
                                                    <span className={`text-[10px] font-bold uppercase tracking-wider ${entry.speaker === 'interviewer' ? 'text-blue-600 dark:text-blue-400' : 'text-emerald-600 dark:text-emerald-400'}`}>
                                                        {entry.speaker === 'interviewer' ? (persona?.name || 'Interviewer') : 'You'}
                                                    </span>
                                                    <span className="text-[9px] text-gray-400 dark:text-gray-600">
                                                        {new Date(entry.timestamp_ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                                    </span>
                                                </div>

                                                <div className={`py-3 px-5 rounded-xl text-sm leading-relaxed ${entry.speaker === 'interviewer'
                                                    ? 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-100 rounded-tl-none border border-gray-200 dark:border-gray-700/50'
                                                    : 'bg-emerald-50 dark:bg-emerald-900/10 text-emerald-800 dark:text-emerald-50 rounded-tr-none border border-emerald-200 dark:border-emerald-500/10 text-right'
                                                    }`}>
                                                    {entry.text}
                                                </div>
                                            </div>
                                        </div>
                                    );
                                })
                            ) : (
                                <div className="h-full flex flex-col items-center justify-center text-gray-400 dark:text-gray-700 space-y-3">
                                    <div className="w-10 h-10 rounded-full border border-gray-300 dark:border-gray-800 border-t-blue-500 animate-spin" />
                                    <p className="text-[10px] font-bold uppercase tracking-widest opacity-50">Connecting...</p>
                                </div>
                            )}
                            <div ref={transcriptEndRef} />
                        </div>

                        {session.isTranscribing && (
                            <div className="bg-emerald-50 dark:bg-emerald-500/5 px-6 py-2 border-t border-gray-200 dark:border-gray-800/50 flex items-center gap-3">
                                <div className="flex gap-1">
                                    <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                                    <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                                    <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce"></span>
                                </div>
                                <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-500/80 uppercase tracking-widest">Listening...</span>
                            </div>
                        )}
                    </div>

                    {/* Candidate Questions (Right - 3 cols) */}
                    <div className="col-span-3 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-5 flex flex-col">
                        <h3 className="text-sm font-bold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-4 text-center">Candidate Questions</h3>

                        {/* Info Box */}
                        <div className={`p-4 rounded-xl mb-4 ${session.phase === 'candidate_questions'
                            ? 'bg-blue-50 dark:bg-blue-900/10 border border-blue-200 dark:border-blue-500/20'
                            : 'bg-gray-100 dark:bg-gray-800/50 border border-gray-200 dark:border-gray-700'}`}>
                            <p className={`text-xs font-medium text-center ${session.phase === 'candidate_questions'
                                ? 'text-blue-600 dark:text-blue-400'
                                : 'text-gray-500 dark:text-gray-500'}`}>
                                Ask questions about the role, team, or company.
                            </p>
                        </div>

                        {/* Hint Text */}
                        <div className="text-xs text-gray-500 dark:text-gray-500 text-center mb-4">
                            {session.phase === 'candidate_questions'
                                ? 'Speak clearly when the interviewer is listening.'
                                : 'Available after the main interview questions.'}
                        </div>

                        {/* Buttons - Always visible, grayed out when not in phase */}
                        <div className="space-y-3 mt-auto">
                            <Button
                                variant="primary"
                                className={`w-full font-bold py-4 rounded-xl transition-all ${session.phase === 'candidate_questions' && session.isActive
                                    ? 'bg-blue-600 hover:bg-blue-500 text-white'
                                    : 'bg-gray-300 dark:bg-gray-700 text-gray-500 dark:text-gray-500 cursor-not-allowed'}`}
                                onClick={() => session.nextQuestion()}
                                disabled={session.phase !== 'candidate_questions' || !session.isActive}
                            >
                                SUBMIT QUESTION
                            </Button>
                            <Button
                                variant="secondary"
                                className={`w-full font-bold py-3 rounded-xl transition-all ${session.phase === 'candidate_questions'
                                    ? 'bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 border-gray-300 dark:border-gray-700 text-gray-700 dark:text-gray-300'
                                    : 'bg-gray-100 dark:bg-gray-800/50 border-gray-300 dark:border-gray-700 text-gray-400 dark:text-gray-600 cursor-not-allowed'}`}
                                onClick={() => session.finishCandidateQuestions()}
                                disabled={session.phase !== 'candidate_questions'}
                            >
                                FINISHED ASKING
                            </Button>
                        </div>
                    </div>
                </div>
            </main>
        </div>
    );
}

// Helper Components
function StatusPill({ label, active, color }: { label: string; active: boolean; color: 'blue' | 'green' | 'yellow' }) {
    const styles = {
        blue: active ? 'bg-blue-100 dark:bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-300 dark:border-blue-500/30' : 'bg-transparent text-gray-400 dark:text-gray-600 border-gray-200 dark:border-gray-800',
        green: active ? 'bg-emerald-100 dark:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-300 dark:border-emerald-500/30' : 'bg-transparent text-gray-400 dark:text-gray-600 border-gray-200 dark:border-gray-800',
        yellow: active ? 'bg-yellow-100 dark:bg-yellow-500/10 text-yellow-600 dark:text-yellow-500 border-yellow-300 dark:border-yellow-500/30' : 'bg-transparent text-gray-400 dark:text-gray-600 border-gray-200 dark:border-gray-800',
    };

    return (
        <div className={`py-2 px-3 rounded-xl border text-[11px] font-semibold transition-all duration-300 flex items-center gap-2 ${styles[color]}`}>
            <div className={`w-1.5 h-1.5 rounded-full ${active ? (color === 'blue' ? 'bg-blue-500 dark:bg-blue-400' : color === 'green' ? 'bg-emerald-500 dark:bg-emerald-400' : 'bg-yellow-500') : 'bg-gray-300 dark:bg-gray-800'} ${active && 'animate-pulse'}`} />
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
                : 'bg-gray-100 dark:bg-gray-800/50 border-gray-300 dark:border-gray-700 text-gray-600 dark:text-gray-400 hover:text-gray-800 dark:hover:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-800'
                } disabled:opacity-30`}
        >
            {label}
        </button>
    );
}

// Format target role from snake_case to Title Case
function formatTargetRole(role?: string | null): string {
    if (!role) return '';

    // Handle common acronyms that should stay uppercase
    const acronyms = ['ux', 'ui', 'qa', 'hr', 'it', 'ceo', 'cto', 'cfo', 'vp', 'pm', 'ml', 'ai', 'api', 'sre', 'devops'];

    return role
        .split('_')
        .map(word => {
            const lower = word.toLowerCase();
            if (acronyms.includes(lower)) {
                return lower.toUpperCase();
            }
            return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
        })
        .join(' ');
}

// Map phases to display groups for separators
function getPhaseGroup(phase?: string): string | null {
    if (!phase) return null;

    switch (phase) {
        case 'greeting':
        case 'greeting_response':
            return 'Greeting';
        case 'interviewer_intro':
        case 'intro':
        case 'intro_response':
        case 'introduction':
            return 'Introduction';
        case 'qa':
        case 'question':
        case 'answer':
        case 'response':
        case 'follow_up':
        case 'clarification':
            return 'Questions & Answers';
        case 'candidate_questions':
        case 'candidate_questions_transition':
        case 'candidate_question':
        case 'candidate_question_response':
        case 'transition':
            return 'Your Questions';
        case 'closing':
        case 'closing_acknowledgment':
            return 'Closing';
        default:
            return null;
    }
}
