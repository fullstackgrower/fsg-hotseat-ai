import { useState } from 'react';
import { SessionCard, SessionCardSkeleton } from './SessionCard';
import { Button } from '@/components/ui';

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

interface SessionHistoryListProps {
  sessions: SessionWithMeta[];
  isLoading?: boolean;
  hasMore?: boolean;
  onLoadMore?: () => void;
  onSessionClick?: (session: SessionWithMeta) => void;
  onSessionDelete?: (session: SessionWithMeta) => void;
  emptyMessage?: string;
}

export function SessionHistoryList({
  sessions,
  isLoading = false,
  hasMore = false,
  onLoadMore,
  onSessionClick,
  onSessionDelete,
  emptyMessage = 'No interview sessions yet. Start practicing to see your history here!',
}: SessionHistoryListProps) {
  if (isLoading && sessions.length === 0) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <SessionCardSkeleton key={i} />
        ))}
      </div>
    );
  }

  if (sessions.length === 0) {
    return (
      <div className="text-center py-12">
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
            d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"
          />
        </svg>
        <p className="mt-4 text-gray-500 dark:text-gray-400">{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sessions.map((session) => (
          <SessionCard
            key={session.id}
            session={session}
            personaName={session.personaName}
            jobTitle={session.jobTitle}
            score={session.score}
            onClick={onSessionClick ? () => onSessionClick(session) : undefined}
            onDelete={onSessionDelete ? () => onSessionDelete(session) : undefined}
          />
        ))}
      </div>

      {isLoading && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[1, 2].map((i) => (
            <SessionCardSkeleton key={i} />
          ))}
        </div>
      )}

      {hasMore && !isLoading && onLoadMore && (
        <div className="text-center mt-6">
          <Button variant="secondary" onClick={onLoadMore}>
            Load More
          </Button>
        </div>
      )}
    </div>
  );
}

// Filter component for the list
interface SessionFilterProps {
  statusFilter?: string;
  onStatusChange: (status: string | undefined) => void;
  dateRange?: { from?: Date; to?: Date };
  onDateRangeChange?: (range: { from?: Date; to?: Date }) => void;
}

export function SessionFilter({
  statusFilter,
  onStatusChange,
}: SessionFilterProps) {
  const statuses = [
    { value: undefined, label: 'All Sessions' },
    { value: 'completed', label: 'Completed' },
    { value: 'active', label: 'Active' },
    { value: 'paused', label: 'Paused' },
    { value: 'abandoned', label: 'Abandoned' },
  ];

  return (
    <div className="flex items-center gap-2 mb-4">
      <span className="text-sm text-gray-500 dark:text-gray-400">Filter:</span>
      <div className="flex gap-1">
        {statuses.map((status) => (
          <button
            key={status.label}
            onClick={() => onStatusChange(status.value)}
            className={`
              px-3 py-1 text-sm rounded-full transition-colors
              ${statusFilter === status.value
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'
              }
            `}
          >
            {status.label}
          </button>
        ))}
      </div>
    </div>
  );
}
