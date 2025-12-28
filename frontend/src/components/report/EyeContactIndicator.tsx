import { useMemo } from 'react';
import { Card } from '@/components/ui';

interface EyeContactIndicatorProps {
  percentage: number;
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
}

export function EyeContactIndicator({
  percentage,
  size = 'md',
  showLabel = true,
}: EyeContactIndicatorProps) {
  const rating = useMemo(() => {
    if (percentage >= 80) return { label: 'Excellent', color: 'text-green-600 dark:text-green-400' };
    if (percentage >= 60) return { label: 'Good', color: 'text-blue-600 dark:text-blue-400' };
    if (percentage >= 40) return { label: 'Fair', color: 'text-yellow-600 dark:text-yellow-400' };
    return { label: 'Needs Work', color: 'text-red-600 dark:text-red-400' };
  }, [percentage]);

  const sizeClasses = {
    sm: { container: 'w-16 h-16', icon: 'w-8 h-8', text: 'text-lg' },
    md: { container: 'w-24 h-24', icon: 'w-12 h-12', text: 'text-2xl' },
    lg: { container: 'w-32 h-32', icon: 'w-16 h-16', text: 'text-3xl' },
  };

  const classes = sizeClasses[size];

  return (
    <div className="flex flex-col items-center">
      <div className={`relative ${classes.container}`}>
        {/* Background circle */}
        <svg className="w-full h-full transform -rotate-90">
          <circle
            cx="50%"
            cy="50%"
            r="45%"
            fill="none"
            stroke="currentColor"
            strokeWidth="8%"
            className="text-gray-200 dark:text-gray-700"
          />
          <circle
            cx="50%"
            cy="50%"
            r="45%"
            fill="none"
            stroke="currentColor"
            strokeWidth="8%"
            strokeDasharray={`${percentage * 2.83} 283`}
            strokeLinecap="round"
            className={rating.color.replace('text-', 'text-').replace('dark:text-', 'dark:text-')}
            style={{
              transition: 'stroke-dasharray 0.5s ease-in-out',
            }}
          />
        </svg>

        {/* Center content */}
        <div className="absolute inset-0 flex items-center justify-center">
          <EyeIcon className={`${classes.icon} text-gray-600 dark:text-gray-400`} />
        </div>
      </div>

      {/* Label */}
      {showLabel && (
        <div className="mt-2 text-center">
          <p className={`font-bold ${classes.text} ${rating.color}`}>
            {percentage.toFixed(0)}%
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            Eye Contact
          </p>
          <p className={`text-xs font-medium ${rating.color}`}>
            {rating.label}
          </p>
        </div>
      )}
    </div>
  );
}

function EyeIcon({ className }: { className: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={1.5}
        d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
      />
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={1.5}
        d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
      />
    </svg>
  );
}

interface EyeContactCardProps {
  percentage: number;
  consistencyScore?: number;
  lookingAwayCount?: number;
}

export function EyeContactCard({
  percentage,
  consistencyScore,
  lookingAwayCount,
}: EyeContactCardProps) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-4">
        <EyeContactIndicator percentage={percentage} size="sm" showLabel={false} />
        <div className="flex-1">
          <div className="flex items-baseline justify-between">
            <h3 className="font-medium text-gray-900 dark:text-white">
              Eye Contact
            </h3>
            <span className="text-2xl font-bold text-gray-900 dark:text-white">
              {percentage.toFixed(0)}%
            </span>
          </div>

          <div className="mt-2 space-y-1">
            {consistencyScore !== undefined && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-500 dark:text-gray-400">Consistency</span>
                <span className="font-medium text-gray-700 dark:text-gray-300">
                  {consistencyScore.toFixed(0)}%
                </span>
              </div>
            )}
            {lookingAwayCount !== undefined && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-500 dark:text-gray-400">Looked Away</span>
                <span className="font-medium text-gray-700 dark:text-gray-300">
                  {lookingAwayCount} times
                </span>
              </div>
            )}
          </div>

          <div className="mt-2 w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                percentage >= 80
                  ? 'bg-green-500'
                  : percentage >= 60
                  ? 'bg-blue-500'
                  : percentage >= 40
                  ? 'bg-yellow-500'
                  : 'bg-red-500'
              }`}
              style={{ width: `${percentage}%` }}
            />
          </div>
        </div>
      </div>
    </Card>
  );
}

// Compact inline version
export function EyeContactBadge({ percentage }: { percentage: number }) {
  const getColor = (p: number) => {
    if (p >= 80) return 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300';
    if (p >= 60) return 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300';
    if (p >= 40) return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300';
    return 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300';
  };

  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${getColor(percentage)}`}>
      <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
        />
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
        />
      </svg>
      {percentage.toFixed(0)}%
    </span>
  );
}
