import { useMemo } from 'react';
import { Card } from '@/components/ui';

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

interface SessionCardProps {
  session: Session;
  personaName?: string;
  jobTitle?: string;
  score?: number;
  onClick?: () => void;
  onDelete?: () => void;
  compact?: boolean;
}

export function SessionCard({
  session,
  personaName,
  jobTitle,
  score,
  onClick,
  onDelete,
  compact = false,
}: SessionCardProps) {
  const formattedDate = useMemo(() => {
    const date = new Date(session.started_at);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  }, [session.started_at]);

  const formattedTime = useMemo(() => {
    const date = new Date(session.started_at);
    return date.toLocaleTimeString('en-US', {
      hour: 'numeric',
      minute: '2-digit',
    });
  }, [session.started_at]);

  const duration = useMemo(() => {
    if (session.actual_duration_seconds) {
      const minutes = Math.floor(session.actual_duration_seconds / 60);
      return `${minutes} min`;
    }
    return `${session.duration_minutes} min (planned)`;
  }, [session.actual_duration_seconds, session.duration_minutes]);

  const statusColor = useMemo(() => {
    switch (session.status) {
      case 'completed':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200';
      case 'active':
        return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200';
      case 'paused':
        return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200';
      case 'abandoned':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200';
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200';
    }
  }, [session.status]);

  const scoreLevel = useMemo(() => {
    if (!score) return null;
    if (score >= 80) return { level: 'excellent', color: 'text-green-600 dark:text-green-400' };
    if (score >= 65) return { level: 'good', color: 'text-blue-600 dark:text-blue-400' };
    if (score >= 50) return { level: 'fair', color: 'text-yellow-600 dark:text-yellow-400' };
    return { level: 'needs work', color: 'text-red-600 dark:text-red-400' };
  }, [score]);

  if (compact) {
    return (
      <div
        onClick={onClick}
        className={`
          flex items-center justify-between p-3 rounded-lg border border-gray-200 dark:border-gray-700
          ${onClick ? 'cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800' : ''}
        `}
      >
        <div className="flex items-center gap-3">
          <div className="flex-shrink-0">
            <div className={`w-2 h-2 rounded-full ${session.status === 'completed' ? 'bg-green-500' : 'bg-gray-400'}`} />
          </div>
          <div>
            <p className="text-sm font-medium text-gray-900 dark:text-white">
              {jobTitle || personaName || 'Practice Session'}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              {formattedDate} - {duration}
            </p>
          </div>
        </div>
        {score && (
          <div className={`text-lg font-bold ${scoreLevel?.color}`}>
            {score}%
          </div>
        )}
      </div>
    );
  }

  return (
    <Card
      className={`
        relative overflow-hidden
        ${onClick ? 'cursor-pointer hover:shadow-md transition-shadow' : ''}
      `}
      onClick={onClick}
    >
      <div className="p-4">
        {/* Header */}
        <div className="flex items-start justify-between mb-3">
          <div>
            <h3 className="font-medium text-gray-900 dark:text-white">
              {jobTitle || 'Practice Session'}
            </h3>
            {personaName && (
              <p className="text-sm text-gray-500 dark:text-gray-400">
                with {personaName}
              </p>
            )}
          </div>
          <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusColor}`}>
            {session.status}
          </span>
        </div>

        {/* Details */}
        <div className="grid grid-cols-3 gap-4 mb-4">
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">Date</p>
            <p className="text-sm font-medium text-gray-900 dark:text-white">{formattedDate}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">Time</p>
            <p className="text-sm font-medium text-gray-900 dark:text-white">{formattedTime}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">Duration</p>
            <p className="text-sm font-medium text-gray-900 dark:text-white">{duration}</p>
          </div>
        </div>

        {/* Score */}
        {score !== undefined && (
          <div className="flex items-center justify-between pt-3 border-t border-gray-200 dark:border-gray-700">
            <span className="text-sm text-gray-600 dark:text-gray-400">Overall Score</span>
            <div className="flex items-center gap-2">
              <div className="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full ${
                    score >= 80 ? 'bg-green-500' :
                    score >= 65 ? 'bg-blue-500' :
                    score >= 50 ? 'bg-yellow-500' : 'bg-red-500'
                  }`}
                  style={{ width: `${score}%` }}
                />
              </div>
              <span className={`text-lg font-bold ${scoreLevel?.color}`}>
                {score}%
              </span>
            </div>
          </div>
        )}

        {/* Delete button */}
        {onDelete && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="absolute top-2 right-2 p-1 text-gray-400 hover:text-red-500 transition-colors"
            aria-label="Delete session"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        )}
      </div>
    </Card>
  );
}

export function SessionCardSkeleton() {
  return (
    <Card>
      <div className="p-4 animate-pulse">
        <div className="flex items-start justify-between mb-3">
          <div>
            <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-32 mb-2" />
            <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-24" />
          </div>
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded-full w-16" />
        </div>
        <div className="grid grid-cols-3 gap-4 mb-4">
          {[1, 2, 3].map((i) => (
            <div key={i}>
              <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-12 mb-1" />
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-16" />
            </div>
          ))}
        </div>
        <div className="flex items-center justify-between pt-3 border-t border-gray-200 dark:border-gray-700">
          <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-20" />
          <div className="flex items-center gap-2">
            <div className="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full" />
            <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-10" />
          </div>
        </div>
      </div>
    </Card>
  );
}
