import { Card } from '@/components/ui';

export interface ScoreCardProps {
  label: string;
  score: number;
  maxScore?: number;
  description?: string;
  size?: 'sm' | 'md' | 'lg';
  showBar?: boolean;
}

export function ScoreCard({
  label,
  score,
  maxScore = 100,
  description,
  size = 'md',
  showBar = true,
}: ScoreCardProps) {
  const percentage = Math.round((score / maxScore) * 100);
  const color = getScoreColor(percentage);

  const sizeStyles = {
    sm: {
      card: 'p-3',
      score: 'text-xl',
      label: 'text-xs',
    },
    md: {
      card: 'p-4',
      score: 'text-2xl',
      label: 'text-sm',
    },
    lg: {
      card: 'p-6',
      score: 'text-4xl',
      label: 'text-base',
    },
  };

  const styles = sizeStyles[size];

  return (
    <Card padding="none" className={styles.card}>
      <div className="text-center">
        <div className={`font-bold ${styles.score} ${color.text}`}>
          {score}
          <span className="text-gray-400 text-lg">%</span>
        </div>
        <p className={`${styles.label} text-gray-500 dark:text-gray-400 mt-1`}>
          {label}
        </p>
        {showBar && (
          <div className="mt-3 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${color.bg}`}
              style={{ width: `${percentage}%` }}
            />
          </div>
        )}
        {description && (
          <p className="mt-2 text-xs text-gray-400 dark:text-gray-500">
            {description}
          </p>
        )}
      </div>
    </Card>
  );
}

function getScoreColor(percentage: number) {
  if (percentage >= 85) {
    return { text: 'text-green-500', bg: 'bg-green-500' };
  }
  if (percentage >= 70) {
    return { text: 'text-blue-500', bg: 'bg-blue-500' };
  }
  if (percentage >= 55) {
    return { text: 'text-yellow-500', bg: 'bg-yellow-500' };
  }
  return { text: 'text-red-500', bg: 'bg-red-500' };
}

export interface OverallScoreProps {
  score: number;
  subtitle?: string;
}

export function OverallScore({ score, subtitle }: OverallScoreProps) {
  const color = getScoreColor(score);

  return (
    <div className="text-center p-8 bg-gradient-to-br from-primary-50 to-primary-100 dark:from-primary-900/20 dark:to-primary-900/10 rounded-xl">
      <div className="relative inline-flex items-center justify-center">
        {/* Circular progress background */}
        <svg className="w-32 h-32 transform -rotate-90">
          <circle
            cx="64"
            cy="64"
            r="56"
            stroke="currentColor"
            strokeWidth="8"
            fill="none"
            className="text-gray-200 dark:text-gray-700"
          />
          <circle
            cx="64"
            cy="64"
            r="56"
            stroke="currentColor"
            strokeWidth="8"
            fill="none"
            strokeDasharray={`${score * 3.52} 352`}
            strokeLinecap="round"
            className={color.text}
          />
        </svg>
        {/* Score text */}
        <div className="absolute inset-0 flex items-center justify-center">
          <span className={`text-4xl font-bold ${color.text}`}>{score}</span>
        </div>
      </div>
      <p className="mt-4 text-lg font-medium text-gray-900 dark:text-white">
        Overall Score
      </p>
      {subtitle && (
        <p className="text-sm text-gray-500 dark:text-gray-400">{subtitle}</p>
      )}
    </div>
  );
}

export interface ScoreGridProps {
  scores: Array<{
    label: string;
    score: number;
    description?: string;
  }>;
}

export function ScoreGrid({ scores }: ScoreGridProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {scores.map((item) => (
        <ScoreCard
          key={item.label}
          label={item.label}
          score={item.score}
          description={item.description}
          size="md"
        />
      ))}
    </div>
  );
}

export interface ScoreComparisonProps {
  currentScore: number;
  previousScore?: number;
  label: string;
}

export function ScoreComparison({
  currentScore,
  previousScore,
  label,
}: ScoreComparisonProps) {
  const diff = previousScore !== undefined ? currentScore - previousScore : 0;
  const isImproved = diff > 0;
  const isDeclined = diff < 0;

  return (
    <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
      <div>
        <p className="text-sm font-medium text-gray-900 dark:text-white">
          {label}
        </p>
        {previousScore !== undefined && (
          <p className="text-xs text-gray-500 dark:text-gray-400">
            Previous: {previousScore}%
          </p>
        )}
      </div>
      <div className="flex items-center gap-2">
        <span className="text-xl font-bold text-gray-900 dark:text-white">
          {currentScore}%
        </span>
        {diff !== 0 && (
          <span
            className={`
              flex items-center text-xs font-medium
              ${isImproved ? 'text-green-500' : isDeclined ? 'text-red-500' : 'text-gray-500'}
            `}
          >
            {isImproved ? (
              <ArrowUpIcon className="w-3 h-3 mr-0.5" />
            ) : (
              <ArrowDownIcon className="w-3 h-3 mr-0.5" />
            )}
            {Math.abs(diff)}
          </span>
        )}
      </div>
    </div>
  );
}

function ArrowUpIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 20 20">
      <path
        fillRule="evenodd"
        d="M3.293 9.707a1 1 0 010-1.414l6-6a1 1 0 011.414 0l6 6a1 1 0 01-1.414 1.414L11 5.414V17a1 1 0 11-2 0V5.414L4.707 9.707a1 1 0 01-1.414 0z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function ArrowDownIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 20 20">
      <path
        fillRule="evenodd"
        d="M16.707 10.293a1 1 0 010 1.414l-6 6a1 1 0 01-1.414 0l-6-6a1 1 0 111.414-1.414L9 14.586V3a1 1 0 012 0v11.586l4.293-4.293a1 1 0 011.414 0z"
        clipRule="evenodd"
      />
    </svg>
  );
}
