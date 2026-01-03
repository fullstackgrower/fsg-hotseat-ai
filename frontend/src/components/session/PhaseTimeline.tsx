import React from 'react';
import type { SessionPhase } from '@/hooks/useSession';

interface Phase {
  id: SessionPhase;
  label: string;
  shortLabel: string;
}

const PHASES: Phase[] = [
  { id: 'greeting', label: 'Greeting', shortLabel: 'Greet' },
  { id: 'introduction', label: 'Introduction', shortLabel: 'Intro' },
  { id: 'qa', label: 'Q&A', shortLabel: 'Q&A' },
  { id: 'candidate_questions', label: 'Your Questions', shortLabel: 'Ask' },
  { id: 'closing', label: 'Closing', shortLabel: 'Close' },
];

interface PhaseTimelineProps {
  currentPhase: SessionPhase;
  isTransitioning?: boolean;
  className?: string;
}

export function PhaseTimeline({ currentPhase, isTransitioning, className = '' }: PhaseTimelineProps) {
  const getCurrentPhaseIndex = () => {
    const phaseOrder: SessionPhase[] = ['idle', 'starting', 'greeting', 'introduction', 'qa', 'candidate_questions', 'closing', 'ended', 'error'];
    return phaseOrder.indexOf(currentPhase);
  };

  const getPhaseStatus = (phase: Phase): 'completed' | 'current' | 'upcoming' => {
    const currentIndex = getCurrentPhaseIndex();
    const phaseIndex = PHASES.findIndex(p => p.id === phase.id) + 2; // +2 because PHASES doesn't include 'idle' and 'starting'

    if (currentPhase === phase.id) return 'current';
    if (currentIndex > phaseIndex) return 'completed';
    return 'upcoming';
  };

  return (
    <div className={`flex items-center justify-center gap-1 sm:gap-2 ${className}`}>
      {PHASES.map((phase, index) => {
        const status = getPhaseStatus(phase);
        const isLast = index === PHASES.length - 1;

        return (
          <React.Fragment key={phase.id}>
            <div className="flex flex-col items-center">
              {/* Phase dot/circle */}
              <div
                className={`
                  relative w-8 h-8 sm:w-10 sm:h-10 rounded-full flex items-center justify-center transition-all duration-300
                  ${status === 'completed' ? 'bg-green-500 text-white' : ''}
                  ${status === 'current' ? 'bg-blue-500 text-white' : ''}
                  ${status === 'current' && isTransitioning ? 'animate-pulse' : ''}
                  ${status === 'upcoming' ? 'bg-gray-200 dark:bg-gray-700 text-gray-500 dark:text-gray-400 border-2 border-gray-300 dark:border-gray-600' : ''}
                `}
              >
                {status === 'completed' ? (
                  <svg className="w-4 h-4 sm:w-5 sm:h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                ) : status === 'current' ? (
                  <div className={`w-2 h-2 sm:w-3 sm:h-3 rounded-full bg-white ${isTransitioning ? 'animate-ping' : ''}`} />
                ) : (
                  <span className="text-xs font-medium">{index + 1}</span>
                )}
              </div>

              {/* Phase label */}
              <span
                className={`
                  mt-1 text-xs font-medium transition-colors
                  ${status === 'completed' ? 'text-green-500 dark:text-green-400' : ''}
                  ${status === 'current' ? 'text-blue-500 dark:text-blue-400' : ''}
                  ${status === 'upcoming' ? 'text-gray-400 dark:text-gray-500' : ''}
                `}
              >
                <span className="hidden sm:inline">{phase.label}</span>
                <span className="sm:hidden">{phase.shortLabel}</span>
              </span>
            </div>

            {/* Connector line */}
            {!isLast && (
              <div
                className={`
                  flex-1 h-0.5 sm:h-1 min-w-4 sm:min-w-8 max-w-12 sm:max-w-20 transition-colors duration-300
                  ${status === 'completed' ? 'bg-green-500' : 'bg-gray-300 dark:bg-gray-700'}
                `}
              />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
}

// Compact version for smaller spaces
export function PhaseTimelineCompact({ currentPhase, isTransitioning }: Omit<PhaseTimelineProps, 'className'>) {
  return (
    <div className="flex items-center gap-1">
      {PHASES.map((phase, index) => {
        const isActive = currentPhase === phase.id;
        const currentIndex = PHASES.findIndex(p => p.id === currentPhase);
        const isCompleted = currentIndex > index;

        return (
          <div
            key={phase.id}
            className={`
              w-2 h-2 rounded-full transition-all duration-300
              ${isCompleted ? 'bg-green-500' : ''}
              ${isActive ? 'bg-blue-500 scale-125' : ''}
              ${isActive && isTransitioning ? 'animate-pulse' : ''}
              ${!isCompleted && !isActive ? 'bg-gray-300 dark:bg-gray-600' : ''}
            `}
            title={phase.label}
          />
        );
      })}
    </div>
  );
}
