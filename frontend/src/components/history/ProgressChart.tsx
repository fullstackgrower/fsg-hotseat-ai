import { useMemo } from 'react';
import { Card } from '@/components/ui';

interface TrendData {
  date: string;
  score: number;
  sessions_count?: number;
}

interface CategoryProgress {
  category: string;
  current_score: number;
  previous_score: number;
  change: number;
  trend: 'up' | 'down' | 'stable';
}

interface ProgressData {
  total_sessions: number;
  completed_sessions: number;
  average_score?: number;
  score_trend: TrendData[];
  category_averages: Record<string, number>;
  category_progress: CategoryProgress[];
  improvement_areas: string[];
  strengths: string[];
  streak_days: number;
  best_score?: number;
  worst_score?: number;
}

interface ProgressChartProps {
  data: ProgressData;
}

// Generate contextual improvement tips based on the area text
function getImprovementTip(area: string): string {
  const lowerArea = area.toLowerCase();

  if (lowerArea.includes('star') || lowerArea.includes('structure')) {
    return 'Use Situation-Task-Action-Result format for behavioral questions';
  }
  if (lowerArea.includes('specific') || lowerArea.includes('example') || lowerArea.includes('detail')) {
    return 'Include concrete numbers, metrics, and specific outcomes';
  }
  if (lowerArea.includes('confidence') || lowerArea.includes('hesitant') || lowerArea.includes('uncertain')) {
    return 'Practice your answers aloud and use assertive language';
  }
  if (lowerArea.includes('clarity') || lowerArea.includes('clear') || lowerArea.includes('concise')) {
    return 'Structure answers with a clear beginning, middle, and end';
  }
  if (lowerArea.includes('technical') || lowerArea.includes('depth') || lowerArea.includes('knowledge')) {
    return 'Review core concepts and prepare to explain your thought process';
  }
  if (lowerArea.includes('communication') || lowerArea.includes('articulate')) {
    return 'Slow down, pause between points, and check for understanding';
  }
  if (lowerArea.includes('relevance') || lowerArea.includes('focus') || lowerArea.includes('tangent')) {
    return 'Always tie your answer back to what was asked';
  }
  if (lowerArea.includes('listen') || lowerArea.includes('question')) {
    return 'Repeat key points and ask clarifying questions when needed';
  }
  if (lowerArea.includes('leadership') || lowerArea.includes('initiative')) {
    return 'Highlight times you took ownership or influenced outcomes';
  }
  if (lowerArea.includes('problem') || lowerArea.includes('solving') || lowerArea.includes('analytical')) {
    return 'Walk through your reasoning step-by-step when solving problems';
  }

  return 'Focus on this area in your next practice session';
}

export function ProgressChart({ data }: ProgressChartProps) {
  const {
    total_sessions,
    completed_sessions: _completed_sessions,
    average_score,
    score_trend,
    category_averages: _category_averages,
    category_progress,
    strengths,
    improvement_areas,
    streak_days,
    best_score,
  } = data;

  // Calculate chart dimensions
  const chartHeight = 120;
  const chartWidth = 100; // percentage

  const chartPoints = useMemo(() => {
    if (score_trend.length === 0) return '';

    const maxScore = 100;
    const minScore = 0;

    const points = score_trend.map((point, index) => {
      const x = (index / (score_trend.length - 1 || 1)) * chartWidth;
      const y = chartHeight - ((point.score - minScore) / (maxScore - minScore)) * chartHeight;
      return `${x},${y}`;
    });

    return points.join(' ');
  }, [score_trend]);

  return (
    <div className="space-y-6">
      {/* Stats Overview */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Total Sessions"
          value={total_sessions}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
          }
        />
        <StatCard
          label="Average Score"
          value={average_score ? `${average_score}%` : 'N/A'}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z" />
            </svg>
          }
          highlight={average_score ? average_score >= 75 : false}
        />
        <StatCard
          label="Best Score"
          value={best_score ? `${best_score}%` : 'N/A'}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          }
          highlight={best_score ? best_score >= 80 : false}
        />
        <StatCard
          label="Practice Streak"
          value={`${streak_days} day${streak_days !== 1 ? 's' : ''}`}
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z" />
            </svg>
          }
          highlight={streak_days >= 3}
        />
      </div>

      {/* Score Trend Chart */}
      {score_trend.length > 1 && (
        <Card className="p-4">
          <h3 className="font-medium text-gray-900 dark:text-white mb-4">Score Trend</h3>
          <div className="relative h-32">
            <svg
              viewBox={`0 0 ${chartWidth} ${chartHeight}`}
              className="w-full h-full"
              preserveAspectRatio="none"
            >
              {/* Grid lines */}
              {[25, 50, 75, 100].map((level) => (
                <line
                  key={level}
                  x1="0"
                  y1={chartHeight - (level / 100) * chartHeight}
                  x2={chartWidth}
                  y2={chartHeight - (level / 100) * chartHeight}
                  stroke="currentColor"
                  strokeOpacity="0.1"
                  strokeWidth="0.5"
                  className="text-gray-400"
                />
              ))}

              {/* Trend line */}
              <polyline
                points={chartPoints}
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="text-primary-500"
              />

              {/* Data points */}
              {score_trend.map((point, index) => {
                const x = (index / (score_trend.length - 1 || 1)) * chartWidth;
                const y = chartHeight - (point.score / 100) * chartHeight;
                return (
                  <circle
                    key={index}
                    cx={x}
                    cy={y}
                    r="3"
                    fill="currentColor"
                    className="text-primary-500"
                  />
                );
              })}
            </svg>

            {/* Y-axis labels */}
            <div className="absolute left-0 top-0 h-full flex flex-col justify-between text-xs text-gray-400">
              <span>100%</span>
              <span>50%</span>
              <span>0%</span>
            </div>
          </div>

          {/* X-axis labels */}
          <div className="flex justify-between mt-2 text-xs text-gray-400">
            {score_trend.length > 0 && (
              <>
                <span>{new Date(score_trend[0].date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</span>
                <span>{new Date(score_trend[score_trend.length - 1].date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</span>
              </>
            )}
          </div>
        </Card>
      )}

      {/* Category Progress */}
      {category_progress.length > 0 && (
        <Card className="p-4">
          <h3 className="font-medium text-gray-900 dark:text-white mb-4">Category Progress</h3>
          <div className="space-y-4">
            {category_progress.map((cat) => (
              <div key={cat.category} className="flex items-center gap-4">
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm text-gray-700 dark:text-gray-300">{cat.category}</span>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-gray-900 dark:text-white">
                        {cat.current_score}%
                      </span>
                      <TrendIndicator trend={cat.trend} change={cat.change} />
                    </div>
                  </div>
                  <div className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        cat.current_score >= 75 ? 'bg-green-500' :
                        cat.current_score >= 50 ? 'bg-blue-500' : 'bg-yellow-500'
                      }`}
                      style={{ width: `${cat.current_score}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Strengths */}
      {strengths.length > 0 && (
        <Card className="p-4">
          <div className="flex items-center gap-2 mb-3">
            <svg className="w-5 h-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
            </svg>
            <h3 className="font-medium text-gray-900 dark:text-white">Strengths</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
            {strengths.map((strength, index) => (
              <div key={index} className="flex items-start gap-2 p-2 bg-green-50 dark:bg-green-900/10 rounded-lg">
                <svg className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
                <span className="text-sm text-gray-700 dark:text-gray-300">{strength}</span>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Areas to Improve - Full Width with Actionable Tips */}
      {improvement_areas.length > 0 && (
        <Card className="p-5 border-l-4 border-yellow-400">
          <div className="flex items-center gap-2 mb-4">
            <svg className="w-5 h-5 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
            </svg>
            <h3 className="font-medium text-gray-900 dark:text-white">Areas to Improve</h3>
            <span className="ml-auto text-xs text-gray-500 dark:text-gray-400 bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded-full">
              {improvement_areas.length} {improvement_areas.length === 1 ? 'area' : 'areas'}
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {improvement_areas.map((area, index) => (
              <div key={index} className="p-3 bg-yellow-50 dark:bg-yellow-900/10 rounded-lg border border-yellow-100 dark:border-yellow-900/30">
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-yellow-100 dark:bg-yellow-900/30 text-yellow-600 dark:text-yellow-400 flex items-center justify-center text-xs font-medium">
                    {index + 1}
                  </span>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-gray-800 dark:text-gray-200">{area}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                      {getImprovementTip(area)}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 pt-3 border-t border-yellow-200 dark:border-yellow-900/30">
            <p className="text-xs text-gray-500 dark:text-gray-400 flex items-center gap-1">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              Practice regularly and focus on one area at a time for best results
            </p>
          </div>
        </Card>
      )}
    </div>
  );
}

interface StatCardProps {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  highlight?: boolean;
}

function StatCard({ label, value, icon, highlight }: StatCardProps) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${highlight ? 'bg-primary-100 dark:bg-primary-900 text-primary-600 dark:text-primary-400' : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400'}`}>
          {icon}
        </div>
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">{label}</p>
          <p className="text-lg font-semibold text-gray-900 dark:text-white">{value}</p>
        </div>
      </div>
    </Card>
  );
}

interface TrendIndicatorProps {
  trend: 'up' | 'down' | 'stable';
  change: number;
}

function TrendIndicator({ trend, change }: TrendIndicatorProps) {
  if (trend === 'stable') {
    return (
      <span className="text-xs text-gray-500">-</span>
    );
  }

  return (
    <span className={`flex items-center text-xs ${trend === 'up' ? 'text-green-600' : 'text-red-600'}`}>
      {trend === 'up' ? (
        <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z" clipRule="evenodd" />
        </svg>
      ) : (
        <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M14.707 10.293a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 12.586V5a1 1 0 012 0v7.586l2.293-2.293a1 1 0 011.414 0z" clipRule="evenodd" />
        </svg>
      )}
      {Math.abs(change).toFixed(0)}%
    </span>
  );
}

export function ProgressChartSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <Card key={i} className="p-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gray-200 dark:bg-gray-700 rounded-lg" />
              <div>
                <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-16 mb-1" />
                <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-12" />
              </div>
            </div>
          </Card>
        ))}
      </div>
      <Card className="p-4">
        <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-24 mb-4" />
        <div className="h-32 bg-gray-200 dark:bg-gray-700 rounded" />
      </Card>
    </div>
  );
}
