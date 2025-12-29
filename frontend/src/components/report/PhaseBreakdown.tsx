import { Card } from '@/components/ui';
import type { PhaseScores, PhaseScore } from '../../../shared/types/api';

export interface PhaseBreakdownProps {
  phaseScores: PhaseScores;
}

const PHASE_CONFIG: Array<{
  key: keyof PhaseScores;
  label: string;
  icon: string;
  description: string;
}> = [
  {
    key: 'introduction',
    label: 'Introduction',
    icon: 'wave',
    description: 'First impressions and self-introduction',
  },
  {
    key: 'qa',
    label: 'Q&A Session',
    icon: 'chat',
    description: 'Core interview questions and responses',
  },
  {
    key: 'candidate_questions',
    label: 'Your Questions',
    icon: 'question',
    description: 'Questions asked to the interviewer',
  },
  {
    key: 'closing',
    label: 'Closing',
    icon: 'handshake',
    description: 'Final remarks and wrap-up',
  },
];

export function PhaseBreakdown({ phaseScores }: PhaseBreakdownProps) {
  const phases = PHASE_CONFIG.filter((p) => phaseScores[p.key]);

  if (phases.length === 0) {
    return null;
  }

  return (
    <Card>
      <div className="p-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Phase-by-Phase Performance
        </h3>

        <div className="relative">
          {/* Timeline line */}
          <div className="absolute left-4 top-6 bottom-6 w-0.5 bg-gray-200 dark:bg-gray-700" />

          {/* Phases */}
          <div className="space-y-4">
            {phases.map((phase, index) => {
              const data = phaseScores[phase.key];
              if (!data) return null;

              return (
                <PhaseItem
                  key={String(phase.key)}
                  phase={{ ...phase, key: String(phase.key) }}
                  data={data}
                  isLast={index === phases.length - 1}
                />
              );
            })}
          </div>
        </div>
      </div>
    </Card>
  );
}

interface PhaseItemProps {
  phase: {
    key: string;
    label: string;
    icon: string;
    description: string;
  };
  data: PhaseScore;
  isLast: boolean;
}

function PhaseItem({ phase, data, isLast }: PhaseItemProps) {
  const scoreColor = getScoreColor(data.score);

  return (
    <div className="relative flex gap-4">
      {/* Timeline dot */}
      <div
        className={`relative z-10 flex items-center justify-center w-8 h-8 rounded-full ${scoreColor.bg} ${scoreColor.ring}`}
      >
        <PhaseIcon icon={phase.icon} className={`w-4 h-4 ${scoreColor.icon}`} />
      </div>

      {/* Content */}
      <div className={`flex-1 ${!isLast ? 'pb-4' : ''}`}>
        <div className="flex items-start justify-between">
          <div>
            <h4 className="font-medium text-gray-900 dark:text-white">
              {phase.label}
            </h4>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              {phase.description}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className={`text-2xl font-bold ${scoreColor.text}`}>
              {data.score}
            </span>
            <span className="text-sm text-gray-400">/ 100</span>
          </div>
        </div>

        {/* Q&A count */}
        {data.qa_count > 0 && (
          <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
            {data.qa_count} question{data.qa_count !== 1 ? 's' : ''} answered
          </p>
        )}

        {/* Feedback items */}
        {data.feedback && data.feedback.length > 0 && (
          <div className="mt-2 space-y-1">
            {data.feedback.slice(0, 2).map((fb: string, i: number) => (
              <p
                key={i}
                className="text-sm text-gray-600 dark:text-gray-400 pl-3 border-l-2 border-gray-200 dark:border-gray-700"
              >
                {fb}
              </p>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function getScoreColor(score: number) {
  if (score >= 85) {
    return {
      text: 'text-green-600 dark:text-green-400',
      bg: 'bg-green-100 dark:bg-green-900/30',
      ring: 'ring-2 ring-green-500/30',
      icon: 'text-green-600 dark:text-green-400',
    };
  }
  if (score >= 70) {
    return {
      text: 'text-blue-600 dark:text-blue-400',
      bg: 'bg-blue-100 dark:bg-blue-900/30',
      ring: 'ring-2 ring-blue-500/30',
      icon: 'text-blue-600 dark:text-blue-400',
    };
  }
  if (score >= 55) {
    return {
      text: 'text-yellow-600 dark:text-yellow-400',
      bg: 'bg-yellow-100 dark:bg-yellow-900/30',
      ring: 'ring-2 ring-yellow-500/30',
      icon: 'text-yellow-600 dark:text-yellow-400',
    };
  }
  return {
    text: 'text-red-600 dark:text-red-400',
    bg: 'bg-red-100 dark:bg-red-900/30',
    ring: 'ring-2 ring-red-500/30',
    icon: 'text-red-600 dark:text-red-400',
  };
}

interface PhaseIconProps {
  icon: string;
  className?: string;
}

function PhaseIcon({ icon, className }: PhaseIconProps) {
  switch (icon) {
    case 'wave':
      return (
        <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 11.5V14m0-2.5v-6a1.5 1.5 0 113 0m-3 6a1.5 1.5 0 00-3 0v2a7.5 7.5 0 0015 0v-5a1.5 1.5 0 00-3 0m-6-3V11m0-5.5v-1a1.5 1.5 0 013 0v1m0 0V11m0-5.5a1.5 1.5 0 013 0v3m0 0V11" />
        </svg>
      );
    case 'chat':
      return (
        <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
        </svg>
      );
    case 'question':
      return (
        <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      );
    case 'handshake':
      return (
        <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      );
    default:
      return null;
  }
}
