import { useEffect, useState, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { reports, sessions, personas, jobs, ApiError, type TranscriptEntry } from '@/services/api';
import { ExportPDFButton, BodyLanguageFeedback } from '@/components/report';
import { Button, Card } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import type { PerformanceReport, InterviewSession, InterviewerPersona, JobDescription, QADetail } from '../../shared/types/api';

interface SessionDetails {
  session: InterviewSession | null;
  persona: InterviewerPersona | null;
  job: JobDescription | null;
}

export default function ReportPage() {
  const navigate = useNavigate();
  const { profileId, sessionId } = useParams<{ profileId: string; sessionId: string }>();
  const [report, setReport] = useState<PerformanceReport | null>(null);
  const [details, setDetails] = useState<SessionDetails>({ session: null, persona: null, job: null });
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const [expandedQA, setExpandedQA] = useState<Set<number>>(new Set());
  const [transcriptEntries, setTranscriptEntries] = useState<TranscriptEntry[]>([]);
  const pollIntervalRef = useRef<number | null>(null);

  // Toggle Q&A card expansion
  const toggleQA = (questionNumber: number) => {
    setExpandedQA(prev => {
      const next = new Set(prev);
      if (next.has(questionNumber)) {
        next.delete(questionNumber);
      } else {
        next.add(questionNumber);
      }
      return next;
    });
  };

  useEffect(() => {
    loadData();

    // Cleanup polling on unmount
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, [profileId, sessionId]);

  async function loadData() {
    try {
      setIsLoading(true);
      setError(null);

      // First load session details to show context while report generates
      const sessionData = await sessions.get(profileId!, sessionId!);

      // Load persona and job details
      let personaData: InterviewerPersona | null = null;
      let jobData: JobDescription | null = null;

      if (sessionData.persona_id) {
        try {
          personaData = await personas.get(profileId!, sessionData.persona_id);
        } catch (e) {
          console.error('Failed to load persona:', e);
        }
      }

      if (sessionData.job_description_id) {
        try {
          jobData = await jobs.get(profileId!, sessionData.job_description_id);
        } catch (e) {
          console.error('Failed to load job:', e);
        }
      }

      setDetails({ session: sessionData, persona: personaData, job: jobData });

      // Load transcript entries
      try {
        const transcriptData = await sessions.getTranscript(profileId!, sessionId!);
        setTranscriptEntries(transcriptData.entries);
      } catch (e) {
        console.error('Failed to load transcript:', e);
      }

      // Now try to load the report
      try {
        const reportData = await reports.get(profileId!, sessionId!);
        setReport(reportData);
        setIsGenerating(false);

        // Clear any polling interval
        if (pollIntervalRef.current) {
          clearInterval(pollIntervalRef.current);
          pollIntervalRef.current = null;
        }
      } catch (reportErr) {
        // Check if report is currently being generated (202 status)
        const isGeneratingStatus = reportErr instanceof ApiError && reportErr.code === 'REPORT_GENERATING';

        // Report not ready - start polling
        console.log(isGeneratingStatus ? 'Report generation in progress...' : 'Report not ready, starting polling...');
        setIsGenerating(true);

        // Only increment retry count if not a "generating" status
        if (!isGeneratingStatus) {
          setRetryCount((prev) => prev + 1);
        }

        // Poll every 2 seconds, max 30 retries (60 seconds)
        if (retryCount < 30 && !pollIntervalRef.current) {
          pollIntervalRef.current = window.setInterval(() => {
            loadReportOnly();
          }, 2000);
        } else if (retryCount >= 30) {
          setError('Report generation is taking longer than expected. Please try again later.');
          setIsGenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }
        }
      }
    } catch (err) {
      setError('Failed to load session data.');
      console.error('Session loading error:', err);
    } finally {
      setIsLoading(false);
    }
  }

  async function loadReportOnly() {
    try {
      const reportData = await reports.get(profileId!, sessionId!);
      setReport(reportData);
      setIsGenerating(false);
      setIsRegenerating(false);
      setError(null);

      // Clear polling interval
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    } catch (err) {
      // Check if this is a "generating" status (202) - just wait, don't increment error count
      if (err instanceof ApiError && err.code === 'REPORT_GENERATING') {
        console.log('Report still generating, waiting...');
        // Don't increment retry count for generating status
        return;
      }

      // For other errors (404, etc), increment retry count
      setRetryCount((prev) => {
        const newCount = prev + 1;
        if (newCount >= 30) {
          setError('Report generation is taking longer than expected. Please try again later.');
          setIsGenerating(false);
          setIsRegenerating(false);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }
        }
        return newCount;
      });
    }
  }

  async function handleRegenerate() {
    try {
      setIsRegenerating(true);
      setError(null);
      setRetryCount(0);

      // Delete existing report and trigger regeneration
      await reports.regenerate(profileId!, sessionId!);

      // Clear current report to show generating state
      setReport(null);
      setIsGenerating(true);

      // Start polling for new report
      if (!pollIntervalRef.current) {
        pollIntervalRef.current = window.setInterval(() => {
          loadReportOnly();
        }, 2000);
      }
    } catch (err) {
      setError('Failed to regenerate report. Please try again.');
      setIsRegenerating(false);
      console.error('Regenerate error:', err);
    }
  }

  // Format date and time in local timezone
  const formatLocalDateTime = (dateStr: string) => {
    const date = new Date(dateStr);
    return {
      date: date.toLocaleDateString(undefined, {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      }),
      time: date.toLocaleTimeString(undefined, {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      }),
    };
  };

  // Format duration in minutes/seconds
  const formatDuration = (seconds: number | null | undefined) => {
    if (!seconds) return null;
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    if (mins === 0) return `${secs}s`;
    return secs > 0 ? `${mins}m ${secs}s` : `${mins}m`;
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 dark:text-green-400';
    if (score >= 65) return 'text-blue-600 dark:text-blue-400';
    if (score >= 50) return 'text-yellow-600 dark:text-yellow-400';
    return 'text-red-600 dark:text-red-400';
  };

  const getScoreBgColor = (score: number) => {
    if (score >= 80) return 'bg-green-500';
    if (score >= 65) return 'bg-blue-500';
    if (score >= 50) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-gray-50 dark:bg-gray-900">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500 mb-4"></div>
        <p className="text-gray-600 dark:text-gray-400">Loading session data...</p>
      </div>
    );
  }

  // Show generating state with session details
  if (isGenerating && !report) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 py-12 px-4">
        <div className="max-w-2xl mx-auto text-center">
          <Card className="p-8">
            {/* Session Summary */}
            {details.persona && (
              <div className="mb-6">
                <div className="w-16 h-16 mx-auto rounded-full bg-gray-200 dark:bg-gray-700 flex items-center justify-center text-3xl mb-3">
                  {details.persona.gender === 'male' ? '👨‍💼' : details.persona.gender === 'female' ? '👩‍💼' : '🧑‍💼'}
                </div>
                <p className="text-gray-600 dark:text-gray-400 text-sm">Interview with</p>
                <p className="font-semibold text-gray-900 dark:text-white">{details.persona.name}</p>
              </div>
            )}

            {/* Generating Animation */}
            <div className="mb-6">
              <div className="flex justify-center items-center gap-1 mb-4">
                <div className="w-3 h-3 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-3 h-3 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-3 h-3 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
              <h1 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
                Analyzing Your Interview
              </h1>
              <p className="text-gray-600 dark:text-gray-400">
                We're evaluating your responses and generating personalized feedback...
              </p>
            </div>

            {/* Progress Indicator */}
            <div className="text-sm text-gray-500 dark:text-gray-500">
              This usually takes 10-30 seconds
            </div>
          </Card>
        </div>
      </div>
    );
  }

  if (error && !report) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 py-12 px-4">
        <div className="max-w-2xl mx-auto text-center">
          <Card className="p-8">
            <svg
              className="mx-auto h-12 w-12 text-gray-400 mb-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">
              Report Generation Issue
            </h1>
            <p className="text-gray-600 dark:text-gray-400 mb-6">{error}</p>
            <Button onClick={() => { setRetryCount(0); setError(null); loadData(); }} size="lg">
              Retry
            </Button>
          </Card>
        </div>
      </div>
    );
  }

  const sessionDateTime = details.session?.started_at
    ? formatLocalDateTime(details.session.started_at)
    : null;

  return (
    <PageContainer
      title="Interview Report"
      subtitle={sessionDateTime ? `${sessionDateTime.date} at ${sessionDateTime.time}` : undefined}
      maxWidth="4xl"
      backTo={`/profiles/${profileId}/history`}
      backLabel="Back to History"
      actions={
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            onClick={handleRegenerate}
            disabled={isRegenerating || isGenerating}
            className="inline-flex items-center gap-2"
          >
            {isRegenerating ? (
              <>
                <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Regenerating...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Regenerate
              </>
            )}
          </Button>
          <ExportPDFButton
            profileId={profileId!}
            sessionId={sessionId!}
          />
        </div>
      }
      footerActions={
        <>
          <Button
            variant="secondary"
            onClick={() => navigate(`/profiles/${profileId}/history`)}
          >
            View History
          </Button>
          <Button onClick={() => navigate(`/profiles/${profileId}/session/config`)}>
            Start New Session
          </Button>
        </>
      }
    >
        {/* Session Details */}
        <Card className="p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Session Details
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {/* Interviewer */}
            {details.persona && (
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Interviewer</p>
                <p className="font-medium text-gray-900 dark:text-white">{details.persona.name}</p>
                <p className="text-sm text-gray-600 dark:text-gray-400">{details.persona.role}</p>
              </div>
            )}

            {/* Position */}
            {details.job?.title && (
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Position</p>
                <p className="font-medium text-gray-900 dark:text-white">{details.job.title}</p>
              </div>
            )}

            {/* Company */}
            {details.job?.company && (
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Company</p>
                <p className="font-medium text-gray-900 dark:text-white">{details.job.company}</p>
              </div>
            )}

            {/* Duration */}
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400">Duration</p>
              <p className="font-medium text-gray-900 dark:text-white">
                {formatDuration(details.session?.actual_duration_seconds) ||
                  `${details.session?.duration_minutes || 0}m (planned)`}
              </p>
            </div>

            {/* Date & Time - shown if no job details to fill the row */}
            {!details.job && (
              <>
                <div>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Date</p>
                  <p className="font-medium text-gray-900 dark:text-white">
                    {sessionDateTime?.date || 'N/A'}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Time</p>
                  <p className="font-medium text-gray-900 dark:text-white">
                    {sessionDateTime?.time || 'N/A'}
                  </p>
                </div>
              </>
            )}
          </div>

          {/* Key Skills from Job (if available) */}
          {details.job?.key_skills && details.job.key_skills.length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
              <p className="text-sm text-gray-500 dark:text-gray-400 mb-2">Focus Areas</p>
              <div className="flex flex-wrap gap-2">
                {details.job.key_skills.slice(0, 8).map((skill) => (
                  <span
                    key={skill}
                    className="px-2 py-1 text-xs bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-200 rounded-full"
                  >
                    {skill}
                  </span>
                ))}
                {details.job.key_skills.length > 8 && (
                  <span className="text-xs text-gray-500 dark:text-gray-400">
                    +{details.job.key_skills.length - 8} more
                  </span>
                )}
              </div>
            </div>
          )}
        </Card>

        {/* Overall Score */}
        <Card className="p-8 mb-6 text-center">
          <div className={`text-7xl font-bold ${getScoreColor(report?.overall_score || 0)}`}>
            {report?.overall_score}%
          </div>
          <p className="text-lg text-gray-600 dark:text-gray-400 mt-2">Overall Score</p>
          <div className="w-full max-w-md mx-auto mt-4 h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${getScoreBgColor(report?.overall_score || 0)}`}
              style={{ width: `${report?.overall_score || 0}%` }}
            />
          </div>
        </Card>

        {/* Subscores */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          {[
            { label: 'Clarity', score: report?.clarity_score, icon: '💬' },
            { label: 'Technical', score: report?.technical_accuracy_score, icon: '⚙️' },
            { label: 'Confidence', score: report?.confidence_score, icon: '💪' },
            { label: 'Relevance', score: report?.relevance_score, icon: '🎯' },
          ].map(({ label, score, icon }) => (
            <Card key={label} className="p-4 text-center">
              <span className="text-2xl mb-2 block">{icon}</span>
              <div className={`text-2xl font-bold ${getScoreColor(score || 0)}`}>
                {score}%
              </div>
              <p className="text-sm text-gray-500 dark:text-gray-400">{label}</p>
            </Card>
          ))}
        </div>

        {/* Q&A Review */}
        {report?.qa_details && report.qa_details.length > 0 && (
          <Card className="p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                Question & Answer Review
              </h2>
              <span className="text-sm text-gray-500 dark:text-gray-400">
                {report.qa_details.filter(q => !q.skipped).length} of {report.qa_details.length} answered
              </span>
            </div>
            <div className="space-y-3">
              {report.qa_details.map((qa) => (
                <div
                  key={qa.question_number}
                  className={`border rounded-lg overflow-hidden transition-all ${
                    qa.skipped
                      ? 'border-gray-300 dark:border-gray-600 bg-gray-50 dark:bg-gray-800/50'
                      : 'border-gray-200 dark:border-gray-700'
                  }`}
                >
                  {/* Question Header - Always Visible */}
                  <button
                    onClick={() => toggleQA(qa.question_number)}
                    className="w-full p-4 flex items-start gap-3 text-left hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
                  >
                    <span className={`flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center text-sm font-medium ${
                      qa.skipped
                        ? 'bg-gray-200 dark:bg-gray-700 text-gray-500 dark:text-gray-400'
                        : qa.scores && qa.scores.overall >= 70
                          ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400'
                          : qa.scores && qa.scores.overall >= 50
                            ? 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-400'
                            : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
                    }`}>
                      {qa.question_number}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900 dark:text-white line-clamp-2">
                        {qa.question}
                      </p>
                      {qa.skipped && (
                        <span className="inline-flex items-center mt-1 text-xs text-gray-500 dark:text-gray-400">
                          <svg className="w-3 h-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                          </svg>
                          No response captured
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {qa.scores && (
                        <span className={`text-sm font-bold ${getScoreColor(qa.scores.overall)}`}>
                          {qa.scores.overall}%
                        </span>
                      )}
                      <svg
                        className={`w-5 h-5 text-gray-400 transition-transform ${
                          expandedQA.has(qa.question_number) ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </div>
                  </button>

                  {/* Expanded Details */}
                  {expandedQA.has(qa.question_number) && !qa.skipped && (
                    <div className="px-4 pb-4 space-y-4 border-t border-gray-200 dark:border-gray-700">
                      {/* Answer */}
                      <div className="pt-4">
                        <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase mb-2">
                          Your Answer
                        </p>
                        <p className="text-gray-700 dark:text-gray-300 bg-gray-50 dark:bg-gray-800 p-3 rounded-lg text-sm">
                          {qa.answer || <span className="italic text-gray-400">No answer recorded</span>}
                        </p>
                      </div>

                      {/* Per-Question Scores */}
                      {qa.scores && (
                        <div>
                          <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase mb-2">
                            Scores
                          </p>
                          <div className="grid grid-cols-4 gap-2">
                            {[
                              { label: 'Clarity', score: qa.scores.clarity },
                              { label: 'Technical', score: qa.scores.technical_accuracy },
                              { label: 'Confidence', score: qa.scores.confidence },
                              { label: 'Relevance', score: qa.scores.relevance },
                            ].map(({ label, score }) => (
                              <div key={label} className="text-center p-2 bg-gray-50 dark:bg-gray-800 rounded">
                                <div className={`text-sm font-bold ${getScoreColor(score)}`}>
                                  {score}%
                                </div>
                                <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Feedback */}
                      {qa.feedback && (
                        <div>
                          <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase mb-2">
                            Feedback
                          </p>
                          <p className="text-sm text-gray-700 dark:text-gray-300">
                            {qa.feedback}
                          </p>
                        </div>
                      )}

                      {/* Suggestion */}
                      {qa.suggestion && (
                        <div className="flex items-start gap-2 p-3 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
                          <svg className="w-4 h-4 text-primary-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                          </svg>
                          <span className="text-sm text-primary-700 dark:text-primary-300">
                            {qa.suggestion}
                          </span>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Strengths and Areas for Improvement */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
          {/* Strengths */}
          {report?.strengths && report.strengths.length > 0 && (
            <Card className="p-6">
              <div className="flex items-center gap-2 mb-4">
                <svg className="w-5 h-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Strengths</h2>
              </div>
              <ul className="space-y-2">
                {report.strengths.map((strength, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <span className="text-green-500 mt-0.5">+</span>
                    {strength}
                  </li>
                ))}
              </ul>
            </Card>
          )}

          {/* Areas for Improvement */}
          {report?.areas_for_improvement && report.areas_for_improvement.length > 0 && (
            <Card className="p-6">
              <div className="flex items-center gap-2 mb-4">
                <svg className="w-5 h-5 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                </svg>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Areas to Improve</h2>
              </div>
              <ul className="space-y-2">
                {report.areas_for_improvement.map((area, idx) => (
                  <li key={idx} className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400">
                    <span className="text-yellow-500 mt-0.5">!</span>
                    {area}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>

        {/* Detailed Feedback */}
        {report?.feedback_items && report.feedback_items.length > 0 && (
          <Card className="p-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Detailed Feedback
            </h2>
            <div className="space-y-4">
              {report.feedback_items.map((item, idx) => (
                <div
                  key={idx}
                  className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-500 dark:text-gray-400 uppercase">
                      {item.category}
                    </span>
                    <span className={`text-sm font-bold ${getScoreColor(item.score)}`}>
                      {item.score}%
                    </span>
                  </div>
                  <p className="text-gray-800 dark:text-gray-200 mb-2">
                    {item.feedback}
                  </p>
                  {item.suggestion && (
                    <div className="flex items-start gap-2 mt-3 p-2 bg-primary-50 dark:bg-primary-900/20 rounded">
                      <svg className="w-4 h-4 text-primary-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                      </svg>
                      <span className="text-sm text-primary-700 dark:text-primary-300">
                        {item.suggestion}
                      </span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </Card>
        )}

        {/* Recommendations */}
        {report?.recommendations && report.recommendations.length > 0 && (
          <Card className="p-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Recommendations
            </h2>
            <ul className="space-y-3">
              {report.recommendations.map((rec, idx) => (
                <li key={idx} className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center text-sm font-medium">
                    {idx + 1}
                  </span>
                  <span className="text-gray-700 dark:text-gray-300">{rec}</span>
                </li>
              ))}
            </ul>
          </Card>
        )}

        {/* Body Language Analysis */}
        {report?.nonverbal_feedback && (
          <BodyLanguageFeedback feedback={report.nonverbal_feedback} />
        )}

        {/* Transcript Summary */}
        {report?.transcript_summary && (
          <Card className="p-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Session Summary
            </h2>
            <p className="text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
              {report.transcript_summary}
            </p>
          </Card>
        )}

        {/* Full Interview Transcript */}
        {transcriptEntries.length > 0 && (
          <Card className="p-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Interview Transcript
            </h2>
            <div className="space-y-4 max-h-96 overflow-y-auto">
              {transcriptEntries.map((entry, index) => (
                <div
                  key={entry.id || index}
                  className={`p-4 rounded-lg ${
                    entry.speaker === 'interviewer'
                      ? 'bg-blue-50 dark:bg-blue-900/20 border-l-4 border-blue-500'
                      : 'bg-green-50 dark:bg-green-900/20 border-l-4 border-green-500'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className={`text-sm font-medium ${
                      entry.speaker === 'interviewer'
                        ? 'text-blue-700 dark:text-blue-400'
                        : 'text-green-700 dark:text-green-400'
                    }`}>
                      {entry.speaker === 'interviewer' ? (details.persona?.name || 'Interviewer') : 'You'}
                    </span>
                    <span className="text-xs text-gray-500 dark:text-gray-400">
                      {new Date(entry.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                  <p className={`${
                    entry.speaker === 'interviewer'
                      ? 'text-gray-700 dark:text-gray-200 italic'
                      : 'text-gray-800 dark:text-gray-300'
                  }`}>
                    {entry.text}
                  </p>
                </div>
              ))}
            </div>
          </Card>
        )}
    </PageContainer>
  );
}
