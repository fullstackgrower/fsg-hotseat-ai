import { useEffect, useState, useCallback, lazy, Suspense } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { MessageSquareText, TrendingUp, Plus, Briefcase } from 'lucide-react';
import { sessions, reports, personas, jobs } from '@/services/api';
import {
  SessionFeedbackTable,
  SessionFilter,
  DeleteSessionDialog,
  ClearAllSessionsDialog,
  BehavioralSummary,
  JobSearchAnalytics,
} from '@/components/history';
import { Button, Card, Tabs } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import { useInfiniteScroll, InfiniteScrollSentinel } from '@/hooks/useInfiniteScroll';

// Lazy load heavy components (T159)
const ProgressChart = lazy(() =>
  import('@/components/history/ProgressChart').then((m) => ({ default: m.ProgressChart }))
);
const _ProgressChartSkeleton = lazy(() =>
  import('@/components/history/ProgressChart').then((m) => ({ default: m.ProgressChartSkeleton }))
);

interface Session {
  id: string;
  persona_id: string;
  job_description_id?: string | null;
  duration_minutes: number;
  actual_duration_seconds?: number;
  phase: string;
  status: string;
  started_at: string;
  ended_at?: string;
  target_role?: string | null;
  interview_mode?: string | null;
}

interface SessionWithMeta extends Session {
  personaName?: string;
  personaRole?: string;
  personaCompany?: string | null;
  jobTitle?: string | null;
  jobCompany?: string | null;
  score?: number;
  report_status?: 'none' | 'generating' | 'ready' | null;
}

// Use the same type that ProgressChart and BehavioralSummary expect
interface ProgressData {
  total_sessions: number;
  completed_sessions: number;
  average_score?: number | null;
  score_trend: { date: string; score: number; sessions_count?: number }[];
  category_averages: Record<string, number>;
  category_progress: {
    category: string;
    current_score: number;
    previous_score: number;
    change: number;
    trend: 'up' | 'down' | 'stable';
  }[];
  improvement_areas: string[];
  strengths: string[];
  streak_days: number;
  best_score?: number | null;
  worst_score?: number | null;
}

// Fallback skeleton for lazy-loaded ProgressChart
function ProgressChartSkeletonFallback() {
  return (
    <div className="space-y-6 animate-pulse">
      <Card className="p-6">
        <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-32 mb-4" />
        <div className="h-64 bg-gray-200 dark:bg-gray-700 rounded" />
      </Card>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="p-6">
          <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-24 mb-4" />
          <div className="space-y-2">
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-full" />
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4" />
          </div>
        </Card>
        <Card className="p-6">
          <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-24 mb-4" />
          <div className="space-y-2">
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-full" />
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4" />
          </div>
        </Card>
      </div>
    </div>
  );
}

// Lookup data types
interface PersonaLookup {
  [id: string]: { name: string; role: string; company?: string | null };
}

interface JobLookup {
  [id: string]: { title?: string | null; company?: string | null };
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const { profileId } = useParams<{ profileId: string }>();

  // Session list state
  const [sessionList, setSessionList] = useState<SessionWithMeta[]>([]);
  const [isLoadingSessions, setIsLoadingSessions] = useState(true);
  const [hasMore, setHasMore] = useState(false);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);

  // Lookup data for enriching sessions
  const [personaLookup, setPersonaLookup] = useState<PersonaLookup>({});
  const [jobLookup, setJobLookup] = useState<JobLookup>({});

  // Progress data state
  const [progressData, setProgressData] = useState<ProgressData | null>(null);
  const [isLoadingProgress, setIsLoadingProgress] = useState(true);

  // Delete dialog state
  const [sessionToDelete, setSessionToDelete] = useState<SessionWithMeta | null>(null);
  const [showClearAllDialog, setShowClearAllDialog] = useState(false);

  // Tab state
  const [activeTab, setActiveTab] = useState<'feedback' | 'interviews' | 'jobsearch'>('feedback');

  // Job descriptions for Job Search tab
  const [jobList, setJobList] = useState<{ id: string; title?: string | null; company?: string | null; created_at: string }[]>([]);

  // Load lookup data (personas and jobs) once
  const _loadLookupData = useCallback(async () => {
    if (!profileId) return;

    try {
      const [personaList, jobList] = await Promise.all([
        personas.list(profileId),
        jobs.list(profileId),
      ]);

      const personaMap: PersonaLookup = {};
      personaList.forEach((p) => {
        personaMap[p.id] = { name: p.name, role: p.role, company: p.company };
      });
      setPersonaLookup(personaMap);

      const jobMap: JobLookup = {};
      jobList.forEach((j) => {
        jobMap[j.id] = { title: j.title, company: j.company };
      });
      setJobLookup(jobMap);
    } catch (err) {
      console.error('Failed to load lookup data:', err);
    }
  }, [profileId]);

  const loadSessions = useCallback(async (pageNum: number = 1, filter?: string, personaMap?: PersonaLookup, jobMap?: JobLookup) => {
    if (!profileId) return;

    try {
      setIsLoadingSessions(true);
      const data = await sessions.list(profileId, {
        page: pageNum,
        limit: 10,
        status: filter,
      });

      // Use passed lookup maps or current state
      const pLookup = personaMap || personaLookup;
      const jLookup = jobMap || jobLookup;

      // Enrich sessions with metadata from lookup data
      const enrichedSessions = data.items.map((session) => {
        const job = session.job_description_id ? jLookup[session.job_description_id] : undefined;
        const persona = pLookup[session.persona_id];

        return {
          id: session.id,
          persona_id: session.persona_id,
          job_description_id: session.job_description_id,
          duration_minutes: session.duration_minutes,
          actual_duration_seconds: session.actual_duration_seconds,
          phase: session.phase,
          status: session.status,
          started_at: session.started_at,
          ended_at: session.ended_at,
          target_role: session.target_role,
          interview_mode: session.interview_mode,
          personaName: persona?.name,
          personaRole: persona?.role,
          personaCompany: persona?.company,
          jobTitle: job?.title,
          jobCompany: job?.company,
          score: session.score, // Score from performance report (included in API response)
          report_status: session.report_status, // Report generation status
        };
      }) as SessionWithMeta[];

      if (pageNum === 1) {
        setSessionList(enrichedSessions);
      } else {
        setSessionList((prev) => [...prev, ...enrichedSessions]);
      }

      setHasMore(data.items.length === 10);
      setPage(pageNum);
    } catch (err) {
      console.error('Failed to load sessions:', err);
    } finally {
      setIsLoadingSessions(false);
    }
  }, [profileId, personaLookup, jobLookup]);

  const loadProgress = useCallback(async () => {
    if (!profileId) return;

    try {
      setIsLoadingProgress(true);
      const data = await reports.getProgress(profileId, 30);
      setProgressData(data);
    } catch (err) {
      console.error('Failed to load progress:', err);
    } finally {
      setIsLoadingProgress(false);
    }
  }, [profileId]);

  // Initial load: fetch lookup data first, then sessions
  useEffect(() => {
    async function initialLoad() {
      if (!profileId) return;

      // Load lookup data first
      try {
        const [personaList, jobListData] = await Promise.all([
          personas.list(profileId),
          jobs.list(profileId),
        ]);

        const personaMap: PersonaLookup = {};
        personaList.forEach((p) => {
          personaMap[p.id] = { name: p.name, role: p.role, company: p.company };
        });
        setPersonaLookup(personaMap);

        const jobMap: JobLookup = {};
        jobListData.forEach((j) => {
          jobMap[j.id] = { title: j.title, company: j.company };
        });
        setJobLookup(jobMap);

        // Set job list for Job Search analytics
        setJobList(jobListData.map(j => ({
          id: j.id,
          title: j.title,
          company: j.company,
          created_at: j.created_at || new Date().toISOString(),
        })));

        // Now load sessions with the lookup data
        await loadSessions(1, statusFilter, personaMap, jobMap);
      } catch (err) {
        console.error('Failed to load initial data:', err);
      }
    }

    initialLoad();
    loadProgress();
  }, [profileId]);

  // Reload sessions when filter changes
  useEffect(() => {
    if (Object.keys(personaLookup).length > 0 || Object.keys(jobLookup).length > 0) {
      loadSessions(1, statusFilter);
    }
  }, [statusFilter]);

  // Auto-refresh when reports are generating (poll every 3 seconds)
  useEffect(() => {
    const hasGenerating = sessionList.some(s => s.report_status === 'generating');
    if (!hasGenerating) return;

    const interval = setInterval(() => {
      // Silently reload first page to check for status updates
      loadSessions(1, statusFilter);
    }, 3000);

    return () => clearInterval(interval);
  }, [sessionList, statusFilter, loadSessions]);

  const handleStatusChange = (status: string | undefined) => {
    setStatusFilter(status);
    setPage(1);
  };

  const handleLoadMore = useCallback(() => {
    if (!isLoadingSessions && hasMore) {
      loadSessions(page + 1, statusFilter);
    }
  }, [isLoadingSessions, hasMore, loadSessions, page, statusFilter]);

  // Infinite scroll setup (T159)
  const { sentinelRef } = useInfiniteScroll({
    hasMore,
    isLoading: isLoadingSessions,
    onLoadMore: handleLoadMore,
    enabled: activeTab === 'feedback',
  });

  const handleSessionClick = (session: SessionWithMeta) => {
    if (session.status === 'completed') {
      navigate(`/profiles/${profileId}/session/${session.id}/report`);
    } else if (session.status === 'active' || session.status === 'paused') {
      navigate(`/profiles/${profileId}/session/${session.id}`);
    }
  };

  const handleDeleteSession = async () => {
    if (!sessionToDelete || !profileId) return;

    await sessions.delete(profileId, sessionToDelete.id);
    setSessionList((prev) => prev.filter((s) => s.id !== sessionToDelete.id));
    setSessionToDelete(null);

    // Reload progress data after deletion
    loadProgress();
  };

  const handleClearAllSessions = async () => {
    if (!profileId) return;

    await sessions.deleteAll(profileId);
    setSessionList([]);
    setShowClearAllDialog(false);

    // Reload progress data after clearing
    loadProgress();
  };

  return (
    <PageContainer
      title="Performance & Analytics"
      subtitle="Review feedback, track interview progress, and monitor your job search"
      backTo={`/profiles/${profileId}/session/config`}
      backLabel="Back to Setup"
      footerActions={
        <Button onClick={() => navigate(`/profiles/${profileId}/session/config`)} leftIcon={<Plus className="w-4 h-4" />}>
          New Session
        </Button>
      }
    >
        {/* Tabs */}
        <Tabs
          tabs={[
            { id: 'feedback', label: 'Session Feedback', icon: MessageSquareText },
            { id: 'interviews', label: 'Interviews', icon: TrendingUp },
            { id: 'jobsearch', label: 'Job Search', icon: Briefcase },
          ]}
          activeTab={activeTab}
          onTabChange={(id) => setActiveTab(id as 'feedback' | 'interviews' | 'jobsearch')}
          className="mb-6"
        />

        {/* Content */}
        {activeTab === 'feedback' && (
          <div>
            <div className="flex items-center justify-between mb-4">
              <SessionFilter
                statusFilter={statusFilter}
                onStatusChange={handleStatusChange}
              />
              {sessionList.length > 0 && (
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => setShowClearAllDialog(true)}
                  className="text-red-600 hover:text-red-700 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-900/20"
                >
                  Clear All
                </Button>
              )}
            </div>
            <SessionFeedbackTable
              sessions={sessionList}
              isLoading={isLoadingSessions && page === 1}
              onSessionClick={handleSessionClick}
              onSessionDelete={setSessionToDelete}
            />
            {/* Infinite scroll sentinel (T159) */}
            <InfiniteScrollSentinel
              sentinelRef={sentinelRef}
              isLoading={isLoadingSessions && page > 1}
              hasMore={hasMore}
              endComponent={
                sessionList.length > 0 ? (
                  <p className="text-center text-sm text-gray-500 dark:text-gray-400 py-4">
                    You've seen all your sessions
                  </p>
                ) : null
              }
            />
          </div>
        )}

        {activeTab === 'interviews' && (
          <Suspense fallback={<ProgressChartSkeletonFallback />}>
            {isLoadingProgress ? (
              <ProgressChartSkeletonFallback />
            ) : progressData ? (
              <div className="space-y-8">
                {/* Interview Performance Analytics */}
                <ProgressChart data={progressData as any} />

                {/* Behavioral Areas Summary */}
                <div className="mt-8">
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                    Behavioral Analysis
                  </h3>
                  <BehavioralSummary data={{
                    category_progress: progressData.category_progress,
                    improvement_areas: progressData.improvement_areas,
                    strengths: progressData.strengths,
                  }} />
                </div>
              </div>
            ) : (
              <Card className="p-8 text-center">
                <svg
                  className="mx-auto h-12 w-12 text-gray-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1}
                    d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                  />
                </svg>
                <p className="mt-4 text-gray-500 dark:text-gray-400">
                  Complete a few interview sessions to see your interview analytics.
                </p>
              </Card>
            )}
          </Suspense>
        )}

        {activeTab === 'jobsearch' && (
          <JobSearchAnalytics
            jobs={jobList}
            sessions={sessionList.map(s => ({
              id: s.id,
              job_description_id: s.job_description_id,
              status: s.status,
              started_at: s.started_at,
              score: s.score,
            }))}
          />
        )}

      {/* Delete confirmation dialog */}
      {sessionToDelete && (
        <DeleteSessionDialog
          session={sessionToDelete}
          isOpen={true}
          onClose={() => setSessionToDelete(null)}
          onConfirm={handleDeleteSession}
        />
      )}

      {/* Clear all sessions confirmation dialog */}
      <ClearAllSessionsDialog
        sessionCount={sessionList.length}
        isOpen={showClearAllDialog}
        onClose={() => setShowClearAllDialog(false)}
        onConfirm={handleClearAllSessions}
      />
    </PageContainer>
  );
}
