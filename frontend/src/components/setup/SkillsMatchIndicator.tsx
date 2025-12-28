import { useMemo } from 'react';
import { Card } from '@/components/ui';

interface SkillsMatchData {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: string[];
  additional_skills: string[];
  recommendation: string;
}

interface SkillsMatchIndicatorProps {
  matchData: SkillsMatchData;
  compact?: boolean;
}

export function SkillsMatchIndicator({
  matchData,
  compact = false,
}: SkillsMatchIndicatorProps) {
  const { match_percentage, matched_skills, missing_skills, additional_skills, recommendation } = matchData;

  const matchLevel = useMemo(() => {
    if (match_percentage >= 80) return 'excellent';
    if (match_percentage >= 60) return 'good';
    if (match_percentage >= 40) return 'moderate';
    return 'low';
  }, [match_percentage]);

  const matchColors = {
    excellent: {
      bg: 'bg-green-100 dark:bg-green-900/30',
      text: 'text-green-800 dark:text-green-200',
      ring: 'ring-green-500',
      progress: 'bg-green-500',
    },
    good: {
      bg: 'bg-blue-100 dark:bg-blue-900/30',
      text: 'text-blue-800 dark:text-blue-200',
      ring: 'ring-blue-500',
      progress: 'bg-blue-500',
    },
    moderate: {
      bg: 'bg-yellow-100 dark:bg-yellow-900/30',
      text: 'text-yellow-800 dark:text-yellow-200',
      ring: 'ring-yellow-500',
      progress: 'bg-yellow-500',
    },
    low: {
      bg: 'bg-red-100 dark:bg-red-900/30',
      text: 'text-red-800 dark:text-red-200',
      ring: 'ring-red-500',
      progress: 'bg-red-500',
    },
  };

  const colors = matchColors[matchLevel];

  if (compact) {
    return (
      <div className={`flex items-center gap-3 p-3 rounded-lg ${colors.bg}`}>
        <div className="relative w-12 h-12 flex-shrink-0">
          <svg className="w-12 h-12 transform -rotate-90">
            <circle
              cx="24"
              cy="24"
              r="20"
              stroke="currentColor"
              strokeWidth="4"
              fill="none"
              className="text-gray-200 dark:text-gray-700"
            />
            <circle
              cx="24"
              cy="24"
              r="20"
              stroke="currentColor"
              strokeWidth="4"
              fill="none"
              strokeDasharray={`${(match_percentage / 100) * 125.6} 125.6`}
              className={colors.text}
            />
          </svg>
          <span className={`absolute inset-0 flex items-center justify-center text-xs font-bold ${colors.text}`}>
            {Math.round(match_percentage)}%
          </span>
        </div>
        <div>
          <p className={`font-medium ${colors.text} capitalize`}>
            {matchLevel} Match
          </p>
          <p className="text-sm text-gray-600 dark:text-gray-400">
            {matched_skills.length} of {matched_skills.length + missing_skills.length} skills
          </p>
        </div>
      </div>
    );
  }

  return (
    <Card className="p-4">
      <div className="space-y-4">
        {/* Header with percentage */}
        <div className="flex items-center justify-between">
          <h3 className="font-medium text-gray-900 dark:text-white">
            Skills Match Analysis
          </h3>
          <div className={`px-3 py-1 rounded-full ${colors.bg} ${colors.text} font-medium`}>
            {Math.round(match_percentage)}% Match
          </div>
        </div>

        {/* Progress bar */}
        <div className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
          <div
            className={`h-full ${colors.progress} transition-all duration-500`}
            style={{ width: `${match_percentage}%` }}
          />
        </div>

        {/* Recommendation */}
        <p className="text-sm text-gray-600 dark:text-gray-400 italic">
          {recommendation}
        </p>

        {/* Skills breakdown */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Matched Skills */}
          <SkillsList
            title="Matched"
            skills={matched_skills}
            variant="success"
            icon={
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
            }
          />

          {/* Missing Skills */}
          <SkillsList
            title="Missing"
            skills={missing_skills}
            variant="warning"
            icon={
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            }
          />

          {/* Additional Skills */}
          <SkillsList
            title="Bonus"
            skills={additional_skills}
            variant="info"
            icon={
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v2H7a1 1 0 100 2h2v2a1 1 0 102 0v-2h2a1 1 0 100-2h-2V7z" clipRule="evenodd" />
              </svg>
            }
          />
        </div>
      </div>
    </Card>
  );
}

interface SkillsListProps {
  title: string;
  skills: string[];
  variant: 'success' | 'warning' | 'info';
  icon: React.ReactNode;
}

function SkillsList({ title, skills, variant, icon }: SkillsListProps) {
  const variantStyles = {
    success: {
      header: 'text-green-700 dark:text-green-400',
      badge: 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300',
    },
    warning: {
      header: 'text-yellow-700 dark:text-yellow-400',
      badge: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900 dark:text-yellow-300',
    },
    info: {
      header: 'text-blue-700 dark:text-blue-400',
      badge: 'bg-blue-100 text-blue-700 dark:bg-blue-900 dark:text-blue-300',
    },
  };

  const styles = variantStyles[variant];

  return (
    <div>
      <div className={`flex items-center gap-1 mb-2 ${styles.header}`}>
        {icon}
        <span className="text-sm font-medium">
          {title} ({skills.length})
        </span>
      </div>
      <div className="flex flex-wrap gap-1">
        {skills.length === 0 ? (
          <span className="text-sm text-gray-400 italic">None</span>
        ) : (
          skills.slice(0, 5).map((skill) => (
            <span
              key={skill}
              className={`inline-flex items-center px-2 py-0.5 rounded text-xs ${styles.badge}`}
            >
              {skill}
            </span>
          ))
        )}
        {skills.length > 5 && (
          <span className="text-xs text-gray-500">+{skills.length - 5} more</span>
        )}
      </div>
    </div>
  );
}

// Skeleton loader
export function SkillsMatchIndicatorSkeleton() {
  return (
    <Card className="p-4">
      <div className="space-y-4 animate-pulse">
        <div className="flex items-center justify-between">
          <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-32" />
          <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded-full w-24" />
        </div>
        <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4" />
        <div className="grid grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="space-y-2">
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-20" />
              <div className="flex flex-wrap gap-1">
                <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-12" />
                <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-16" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
