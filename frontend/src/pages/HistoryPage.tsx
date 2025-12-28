import { useEffect, useState, useCallback, lazy, Suspense } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { sessions, reports, personas, jobs } from '@/services/api';
import {
  SessionHistoryList,
  SessionFilter,
  DeleteSessionDialog,
  ClearAllSessionsDialog,
} from '@/components/history';
import { Button, Card } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import { useInfiniteScroll, InfiniteScrollSentinel } from '@/hooks/useInfiniteScroll';

// Lazy load heavy components (T159)
const ProgressChart = lazy(() =>
  import('@/components/history/ProgressChart').then((m) => ({ default: m.ProgressChart }))
);
const ProgressChartSkeleton = lazy(() =>
  import('@/components/history/ProgressChart').then((m) => ({ default: m.ProgressChartSkeleton }))
);

interface Session {
  id: string;
  persona_id: string;
  job_description_id?: string;
  duration_minutes: number;
  actual_duration_seconds?: number;
  phase: string;
  status: string;
  started_at: string;
  ended_at?: string;
}

interface SessionWithMeta extends Session {
  personaName?: string;
  jobTitle?: string;
  score?: number;
}

interface ProgressData {
  total_sessions: number;
  completed_sessions: number;
  average_score?: number;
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
  best_score?: number;
  worst_score?: number;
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
  [id: string]: string;
}

interface JobLookup {
  [id: string]: { title?: string; company?: string };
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
  const [activeTab, setActiveTab] = useState<'sessions' | 'progress'>('sessions');

  // Load lookup data (personas and jobs) once
  const loadLookupData = useCallback(async () => {
    if (!profileId) return;

    try {
      const [personaList, jobList] = await Promise.all([
        personas.list(profileId),
        jobs.list(profileId),
      ]);

      const personaMap: PersonaLookup = {};
      personaList.forEach((p) => {
        personaMap[p.id] = p.name;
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
      const enrichedSessions: SessionWithMeta[] = data.items.map((session: Session) => {
        const job = session.job_description_id ? jLookup[session.job_description_id] : undefined;
        const jobTitle = job ? (job.company ? `${job.title} @ ${job.company}` : job.title) : undefined;

        return {
          ...session,
          personaName: pLookup[session.persona_id],
          jobTitle,
          score: undefined, // Score comes from report, loaded separately if needed
        };
      });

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
        const [personaList, jobList] = await Promise.all([
          personas.list(profileId),
          jobs.list(profileId),
        ]);

        const personaMap: PersonaLookup = {};
        personaList.forEach((p) => {
          personaMap[p.id] = p.name;
        });
        setPersonaLookup(personaMap);

        const jobMap: JobLookup = {};
        jobList.forEach((j) => {
          jobMap[j.id] = { title: j.title, company: j.company };
        });
        setJobLookup(jobMap);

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
    enabled: activeTab === 'sessions',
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
      title="Your Interview Journey"
      subtitle="Track your progress and review past sessions"
      maxWidth="6xl"
      backTo={`/profiles/${profileId}/session/config`}
      backLabel="Back to Setup"
      footerActions={
        <Button onClick={() => navigate(`/profiles/${profileId}/session/config`)}>
          New Session
        </Button>
      }
    >
        {/* Tabs */}
        <div className="flex gap-4 mb-6 border-b border-gray-200 dark:border-gray-700">
          <button
            onClick={() => setActiveTab('sessions')}
            className={`pb-3 px-1 font-medium transition-colors ${
              activeTab === 'sessions'
                ? 'text-primary-600 border-b-2 border-primary-600'
                : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'
            }`}
          >
            Sessions
          </button>
          <button
            onClick={() => setActiveTab('progress')}
            className={`pb-3 px-1 font-medium transition-colors ${
              activeTab === 'progress'
                ? 'text-primary-600 border-b-2 border-primary-600'
                : 'text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300'
            }`}
          >
            Progress
          </button>
        </div>

        {/* Content */}
        {activeTab === 'sessions' ? (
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
            <SessionHistoryList
              sessions={sessionList}
              isLoading={isLoadingSessions && page === 1}
              hasMore={hasMore}
              onLoadMore={handleLoadMore}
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
        ) : (
          <Suspense fallback={<ProgressChartSkeletonFallback />}>
            {isLoadingProgress ? (
              <ProgressChartSkeletonFallback />
            ) : progressData ? (
              <ProgressChart data={progressData} />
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
                  Complete a few interview sessions to see your progress analytics.
                </p>
              </Card>
            )}
          </Suspense>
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
