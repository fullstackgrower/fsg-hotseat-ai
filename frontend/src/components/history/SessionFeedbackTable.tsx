import { useState, useMemo } from 'react';
import { ChevronDown, ChevronUp, Trash2, ExternalLink } from 'lucide-react';
import { Card } from '@/components/ui';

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

interface SessionFeedbackTableProps {
  sessions: SessionWithMeta[];
  isLoading?: boolean;
  onSessionClick?: (session: SessionWithMeta) => void;
  onSessionDelete?: (session: SessionWithMeta) => void;
  emptyMessage?: string;
}

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

function formatTime(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
  });
}

function formatDuration(session: Session): string {
  if (session.actual_duration_seconds) {
    const minutes = Math.floor(session.actual_duration_seconds / 60);
    const seconds = session.actual_duration_seconds % 60;
    return minutes > 0 ? `${minutes}m ${seconds}s` : `${seconds}s`;
  }
  return `${session.duration_minutes}m`;
}

const STATUS_CONFIG: Record<string, { label: string; color: string }> = {
  completed: { label: 'Completed', color: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
  active: { label: 'Active', color: 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300' },
  paused: { label: 'Paused', color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300' },
  abandoned: { label: 'Abandoned', color: 'bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300' },
  created: { label: 'Created', color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300' },
};

const MODE_CONFIG: Record<string, { label: string; color: string }> = {
  quick_start: { label: 'Quick Start', color: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/50 dark:text-cyan-300' },
  targeted: { label: 'Targeted', color: 'bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300' },
  random: { label: 'Random', color: 'bg-orange-100 text-orange-800 dark:bg-orange-900/50 dark:text-orange-300' },
};

function getScoreColor(score: number) {
  if (score >= 80) return 'text-green-600 dark:text-green-400';
  if (score >= 65) return 'text-blue-600 dark:text-blue-400';
  if (score >= 50) return 'text-yellow-600 dark:text-yellow-400';
  return 'text-red-600 dark:text-red-400';
}

function getScoreBg(score: number) {
  if (score >= 80) return 'bg-green-500';
  if (score >= 65) return 'bg-blue-500';
  if (score >= 50) return 'bg-yellow-500';
  return 'bg-red-500';
}

function formatTargetRole(role?: string | null): string {
  if (!role) return '-';
  return role.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
}

export function SessionFeedbackTable({
  sessions,
  isLoading = false,
  onSessionClick,
  onSessionDelete,
  emptyMessage = 'No interview sessions yet. Start practicing to see your feedback here!',
}: SessionFeedbackTableProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  // Sessions are already sorted by most recent from API, but ensure it
  const sortedSessions = useMemo(() => {
    return [...sessions].sort((a, b) =>
      new Date(b.started_at).getTime() - new Date(a.started_at).getTime()
    );
  }, [sessions]);

  // Calculate stats
  const stats = useMemo(() => {
    const completed = sessions.filter(s => s.status === 'completed');
    const scores = completed.map(s => s.score).filter((s): s is number => s !== undefined);
    return {
      total: sessions.length,
      completed: completed.length,
      active: sessions.filter(s => s.status === 'active').length,
      paused: sessions.filter(s => s.status === 'paused').length,
      abandoned: sessions.filter(s => s.status === 'abandoned').length,
      avgScore: scores.length > 0 ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : 0,
      highScore: scores.length > 0 ? Math.max(...scores) : 0,
    };
  }, [sessions]);

  const toggleExpand = (sessionId: string) => {
    setExpandedId(prev => prev === sessionId ? null : sessionId);
  };

  if (isLoading && sessions.length === 0) {
    return <TableSkeleton />;
  }

  if (sessions.length === 0) {
    return (
      <Card padding="lg" className="text-center">
        <div className="py-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
            <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          </div>
          <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">No Sessions Yet</h3>
          <p className="text-gray-600 dark:text-gray-400">{emptyMessage}</p>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      {/* Stats Row */}
      <div className="grid grid-cols-3 md:grid-cols-7 gap-3">
        <Card padding="sm" className="text-center col-span-1 bg-gray-50 dark:bg-gray-800/70 border-gray-200 dark:border-gray-600">
          <p className="text-xl font-bold">
            <span className="text-gray-900 dark:text-white">{stats.total}</span>
            <span className="text-gray-400 dark:text-gray-500 mx-1">/</span>
            <span className="text-green-600 dark:text-green-400">{stats.completed}</span>
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400 whitespace-nowrap">Total / Done</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-blue-600 dark:text-blue-400">{stats.active}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Active</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-yellow-600 dark:text-yellow-400">{stats.paused}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Paused</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-red-600 dark:text-red-400">{stats.abandoned}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Abandoned</p>
        </Card>
        <Card padding="sm" className="text-center col-span-1 md:col-span-2 bg-primary-50 dark:bg-primary-900/30 border-primary-200 dark:border-primary-800">
          <p className="text-xl font-bold text-primary-600 dark:text-primary-400">{stats.avgScore}%</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Avg Score</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-green-600 dark:text-green-400">{stats.highScore}%</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Best</p>
        </Card>
      </div>

      {/* Sessions Table */}
      <Card padding="none" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50 dark:bg-gray-800">
              {/* Header group row */}
              <tr className="border-b border-gray-200 dark:border-gray-700">
                <th className="w-8 px-3 py-2 align-top" rowSpan={2}></th>
                <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Date</th>
                <th className="px-4 py-2 text-center text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider border-b border-gray-200 dark:border-gray-700 align-top" colSpan={2}>Interview Target</th>
                <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Duration</th>
                <th className="px-4 py-2 text-center text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider border-b border-gray-200 dark:border-gray-700 align-top" colSpan={2}>Interviewer</th>
                <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Mode</th>
                <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Score</th>
                <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Status</th>
                <th className="w-10 px-3 py-2 align-top" rowSpan={2}></th>
              </tr>
              {/* Sub-header row */}
              <tr className="border-b border-gray-200 dark:border-gray-700">
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Role / JD</th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Company</th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Name</th>
                <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Department</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {sortedSessions.map((session) => {
                const isExpanded = expandedId === session.id;
                return (
                  <SessionRow
                    key={session.id}
                    session={session}
                    isExpanded={isExpanded}
                    onToggle={() => toggleExpand(session.id)}
                    onView={onSessionClick ? () => onSessionClick(session) : undefined}
                    onDelete={onSessionDelete ? () => onSessionDelete(session) : undefined}
                  />
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

interface SessionRowProps {
  session: SessionWithMeta;
  isExpanded: boolean;
  onToggle: () => void;
  onView?: () => void;
  onDelete?: () => void;
}

function SessionRow({ session, isExpanded, onToggle, onView, onDelete }: SessionRowProps) {
  const statusConfig = STATUS_CONFIG[session.status] || STATUS_CONFIG.created;
  const modeConfig = MODE_CONFIG[session.interview_mode || 'quick_start'] || MODE_CONFIG.quick_start;

  // Determine interview target display
  const targetRole = session.jobTitle || formatTargetRole(session.target_role);
  const targetCompany = session.jobCompany || '-';

  // Interviewer info
  const interviewerName = session.personaName || '-';
  const interviewerDept = session.personaRole || '-';

  return (
    <>
      {/* Main Row */}
      <tr
        className="hover:bg-gray-50 dark:hover:bg-gray-800/50 cursor-pointer transition-colors"
        onClick={onToggle}
      >
        {/* Expand toggle */}
        <td className="px-3 py-3">
          <button className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300">
            {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </td>

        {/* Date */}
        <td className="px-4 py-3">
          <div className="text-sm font-medium text-gray-900 dark:text-white">{formatDate(session.started_at)}</div>
          <div className="text-xs text-gray-500 dark:text-gray-400">{formatTime(session.started_at)}</div>
        </td>

        {/* Target Role / JD */}
        <td className="px-4 py-3">
          <span className="text-sm text-gray-900 dark:text-white">{targetRole}</span>
        </td>

        {/* Target Company */}
        <td className="px-4 py-3">
          <span className="text-sm text-gray-600 dark:text-gray-400">{targetCompany}</span>
        </td>

        {/* Duration */}
        <td className="px-4 py-3">
          <span className="text-sm text-gray-600 dark:text-gray-400">{formatDuration(session)}</span>
        </td>

        {/* Interviewer Name */}
        <td className="px-4 py-3">
          <span className="text-sm text-gray-900 dark:text-white">{interviewerName}</span>
        </td>

        {/* Interviewer Department/Role */}
        <td className="px-4 py-3">
          <span className="text-sm text-gray-600 dark:text-gray-400">{interviewerDept}</span>
        </td>

        {/* Interview Mode */}
        <td className="px-4 py-3">
          <span className={`px-2 py-1 text-xs font-medium rounded-full ${modeConfig.color}`}>
            {modeConfig.label}
          </span>
        </td>

        {/* Score */}
        <td className="px-4 py-3">
          {session.score !== undefined ? (
            <div className="flex items-center gap-2">
              <div className="w-12 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full ${getScoreBg(session.score)}`}
                  style={{ width: `${session.score}%` }}
                />
              </div>
              <span className={`text-sm font-semibold ${getScoreColor(session.score)}`}>
                {session.score}%
              </span>
            </div>
          ) : (
            <span className="text-sm text-gray-400">-</span>
          )}
        </td>

        {/* Status */}
        <td className="px-4 py-3">
          <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusConfig.color}`}>
            {statusConfig.label}
          </span>
        </td>

        {/* Delete */}
        <td className="px-3 py-3">
          {onDelete && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete();
              }}
              className="p-1 text-gray-400 hover:text-red-500 transition-colors"
              aria-label="Delete session"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </td>
      </tr>

      {/* Expanded Details Row */}
      {isExpanded && (
        <tr className="bg-gray-50 dark:bg-gray-800/30">
          <td colSpan={11} className="px-6 py-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Session Info */}
              <div>
                <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">Session Details</h4>
                <dl className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <dt className="text-gray-500 dark:text-gray-400">Phase:</dt>
                    <dd className="text-gray-900 dark:text-white capitalize">{session.phase}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-gray-500 dark:text-gray-400">Planned:</dt>
                    <dd className="text-gray-900 dark:text-white">{session.duration_minutes} min</dd>
                  </div>
                  {session.ended_at && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500 dark:text-gray-400">Ended:</dt>
                      <dd className="text-gray-900 dark:text-white">{formatTime(session.ended_at)}</dd>
                    </div>
                  )}
                  {session.personaCompany && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500 dark:text-gray-400">Interviewer Co:</dt>
                      <dd className="text-gray-900 dark:text-white">{session.personaCompany}</dd>
                    </div>
                  )}
                </dl>
              </div>

              {/* Performance Summary */}
              <div>
                <h4 className="text-sm font-medium text-gray-900 dark:text-white mb-2">Performance</h4>
                {session.score !== undefined ? (
                  <div className="space-y-2">
                    <div className="flex items-center gap-3">
                      <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${getScoreBg(session.score)}`}
                          style={{ width: `${session.score}%` }}
                        />
                      </div>
                      <span className={`text-lg font-bold ${getScoreColor(session.score)}`}>
                        {session.score}%
                      </span>
                    </div>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {session.score >= 80 ? 'Excellent performance!' :
                       session.score >= 65 ? 'Good job, keep improving!' :
                       session.score >= 50 ? 'Fair, practice more.' :
                       'Needs improvement.'}
                    </p>
                  </div>
                ) : (
                  <p className="text-sm text-gray-500 dark:text-gray-400 italic">
                    {session.status === 'completed' ? 'Score pending...' : 'Complete session to see score'}
                  </p>
                )}
              </div>

              {/* Actions */}
              <div className="flex flex-col items-end justify-center">
                {onView && session.status === 'completed' && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onView();
                    }}
                    disabled={session.report_status === 'generating'}
                    className={`inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
                      session.report_status === 'generating'
                        ? 'text-gray-500 dark:text-gray-400 bg-gray-100 dark:bg-gray-800 cursor-wait'
                        : 'text-primary-600 dark:text-primary-400 bg-primary-50 dark:bg-primary-900/20 hover:bg-primary-100 dark:hover:bg-primary-900/30'
                    }`}
                  >
                    {session.report_status === 'generating' ? (
                      <>
                        <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                        Generating Report...
                      </>
                    ) : (
                      <>
                        <ExternalLink className="w-4 h-4" />
                        View Full Report
                      </>
                    )}
                  </button>
                )}
                {onView && (session.status === 'active' || session.status === 'paused') && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onView();
                    }}
                    className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/30 transition-colors"
                  >
                    <ExternalLink className="w-4 h-4" />
                    Resume Session
                  </button>
                )}
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function TableSkeleton() {
  return (
    <div className="space-y-4">
      {/* Stats skeleton */}
      <div className="grid grid-cols-3 md:grid-cols-7 gap-3">
        {[1, 2, 3, 4, 5, 6, 7].map((i) => (
          <Card key={i} padding="sm" className="text-center animate-pulse">
            <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-12 mx-auto mb-1" />
            <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-16 mx-auto" />
          </Card>
        ))}
      </div>

      <Card padding="none" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50 dark:bg-gray-800">
              <tr>
                {['', 'Date', 'Role', 'Company', 'Duration', 'Interviewer', 'Dept', 'Mode', 'Score', 'Status', ''].map((h, i) => (
                  <th key={i} className="px-4 py-3">
                    {h && <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-16" />}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {[1, 2, 3, 4, 5].map((i) => (
                <tr key={i} className="animate-pulse">
                  <td className="px-3 py-4"><div className="w-4 h-4 bg-gray-200 dark:bg-gray-700 rounded" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-20" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-24" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-20" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-16" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-20" /></td>
                  <td className="px-4 py-4"><div className="h-5 bg-gray-200 dark:bg-gray-700 rounded-full w-16" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-14" /></td>
                  <td className="px-4 py-4"><div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-12" /></td>
                  <td className="px-4 py-4"><div className="h-5 bg-gray-200 dark:bg-gray-700 rounded-full w-16" /></td>
                  <td className="px-3 py-4"><div className="w-4 h-4 bg-gray-200 dark:bg-gray-700 rounded" /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
