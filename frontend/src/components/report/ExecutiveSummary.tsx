import { Card } from '@/components/ui';
import type { PerformanceReport } from '../../../shared/types/api';

export interface ExecutiveSummaryProps {
  report: PerformanceReport;
}

export function ExecutiveSummary({ report }: ExecutiveSummaryProps) {
  const grade = getLetterGrade(report.overall_score);
  const gradeColor = getGradeColor(report.overall_score);
  const benchmarkComparison = getBenchmarkComparison(report);
  const topStrength = report.strengths?.[0] || 'Consistent performance';
  const topImprovement = report.areas_for_improvement?.[0] || 'Continue practicing';

  return (
    <Card className="overflow-hidden">
      <div className="relative">
        {/* Gradient background */}
        <div className={`absolute inset-0 ${gradeColor.gradient} opacity-10`} />

        <div className="relative p-6">
          <div className="flex flex-col md:flex-row gap-6">
            {/* Score circle */}
            <div className="flex-shrink-0 flex flex-col items-center justify-center">
              <div className={`relative w-24 h-24 rounded-full ${gradeColor.bg} flex items-center justify-center`}>
                <div className="text-center">
                  <span className={`text-3xl font-bold ${gradeColor.text}`}>
                    {grade}
                  </span>
                  <div className={`text-sm ${gradeColor.text} opacity-80`}>
                    {report.overall_score}%
                  </div>
                </div>
              </div>
              {benchmarkComparison && (
                <div className={`mt-2 px-3 py-1 rounded-full text-xs font-medium ${benchmarkComparison.className}`}>
                  {benchmarkComparison.label}
                </div>
              )}
            </div>

            {/* Summary content */}
            <div className="flex-1 min-w-0">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-3">
                Executive Summary
              </h2>

              {report.executive_summary ? (
                <p className="text-gray-600 dark:text-gray-300 mb-4">
                  {report.executive_summary}
                </p>
              ) : (
                <p className="text-gray-600 dark:text-gray-300 mb-4">
                  Interview performance scored {report.overall_score}% overall.
                  {report.overall_score >= 80 && ' Strong performance across key areas.'}
                  {report.overall_score >= 60 && report.overall_score < 80 && ' Solid foundation with room for improvement.'}
                  {report.overall_score < 60 && ' Focus on the recommended improvements to enhance future performance.'}
                </p>
              )}

              {/* Quick highlights */}
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="flex-1 p-3 rounded-lg bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800">
                  <div className="flex items-center gap-2 mb-1">
                    <CheckIcon className="w-4 h-4 text-green-600 dark:text-green-400" />
                    <span className="text-sm font-medium text-green-800 dark:text-green-300">
                      Key Strength
                    </span>
                  </div>
                  <p className="text-sm text-green-700 dark:text-green-400 line-clamp-2">
                    {topStrength}
                  </p>
                </div>

                <div className="flex-1 p-3 rounded-lg bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800">
                  <div className="flex items-center gap-2 mb-1">
                    <TargetIcon className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                    <span className="text-sm font-medium text-amber-800 dark:text-amber-300">
                      Focus Area
                    </span>
                  </div>
                  <p className="text-sm text-amber-700 dark:text-amber-400 line-clamp-2">
                    {topImprovement}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}

function getLetterGrade(score: number): string {
  if (score >= 90) return 'A';
  if (score >= 80) return 'B';
  if (score >= 70) return 'C';
  if (score >= 60) return 'D';
  return 'F';
}

function getGradeColor(score: number) {
  if (score >= 85) {
    return {
      text: 'text-green-600 dark:text-green-400',
      bg: 'bg-green-100 dark:bg-green-900/40',
      gradient: 'bg-gradient-to-br from-green-400 to-green-600',
    };
  }
  if (score >= 70) {
    return {
      text: 'text-blue-600 dark:text-blue-400',
      bg: 'bg-blue-100 dark:bg-blue-900/40',
      gradient: 'bg-gradient-to-br from-blue-400 to-blue-600',
    };
  }
  if (score >= 55) {
    return {
      text: 'text-yellow-600 dark:text-yellow-400',
      bg: 'bg-yellow-100 dark:bg-yellow-900/40',
      gradient: 'bg-gradient-to-br from-yellow-400 to-yellow-600',
    };
  }
  return {
    text: 'text-red-600 dark:text-red-400',
    bg: 'bg-red-100 dark:bg-red-900/40',
    gradient: 'bg-gradient-to-br from-red-400 to-red-600',
  };
}

function getBenchmarkComparison(report: PerformanceReport) {
  if (!report.industry_benchmarks) return null;

  const benchmarks = report.industry_benchmarks.benchmarks;
  const overallBench = benchmarks.overall;
  if (!overallBench) return null;

  const candidate = report.overall_score;
  const avg = overallBench.average;
  const topQ = overallBench.top_quartile;

  if (candidate >= topQ) {
    return {
      label: 'Top Performer',
      className: 'bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-400',
    };
  }
  if (candidate >= avg) {
    return {
      label: 'Above Average',
      className: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-400',
    };
  }
  if (candidate >= avg - 10) {
    return {
      label: 'Near Average',
      className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-400',
    };
  }
  return {
    label: 'Below Average',
    className: 'bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-400',
  };
}

function CheckIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
    </svg>
  );
}

function TargetIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
    </svg>
  );
}
