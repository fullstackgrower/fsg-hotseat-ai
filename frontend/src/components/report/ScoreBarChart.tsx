import { Card } from '@/components/ui';
import type { IndustryBenchmarks, BenchmarkMetric } from '../../../shared/types/api';

export interface ScoreBarChartProps {
  benchmarks: IndustryBenchmarks;
  showMetrics?: Array<keyof IndustryBenchmarks['benchmarks']>;
}

const METRIC_LABELS: Record<string, string> = {
  overall: 'Overall Score',
  clarity: 'Clarity',
  technical_accuracy: 'Domain Expertise',
  domain_expertise: 'Domain Expertise',
  confidence: 'Confidence',
  relevance: 'Relevance',
  communication: 'Communication',
  problem_solving: 'Problem Solving',
  leadership: 'Leadership',
};

export function ScoreBarChart({
  benchmarks,
  showMetrics = ['overall', 'clarity', 'technical_accuracy', 'confidence', 'communication', 'problem_solving'],
}: ScoreBarChartProps) {
  return (
    <Card>
      <div className="p-4">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            Benchmark Comparison
          </h3>
          <div className="text-sm text-gray-500 dark:text-gray-400">
            <span className="capitalize">{benchmarks.role_type.replace('_', ' ')}</span>
            {' · '}
            <span className="capitalize">{benchmarks.seniority}</span>
          </div>
        </div>

        <div className="space-y-4">
          {showMetrics.map((metric) => {
            const data = benchmarks.benchmarks[metric];
            if (!data) return null;
            return (
              <BenchmarkBar
                key={String(metric)}
                label={METRIC_LABELS[String(metric)] || String(metric)}
                data={data}
              />
            );
          })}
        </div>

        {/* Legend */}
        <div className="flex flex-wrap gap-4 mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
          <LegendItem color="bg-primary-500" label="Your Score" />
          <LegendItem color="bg-gray-300 dark:bg-gray-600" dashed label="Industry Average (50th percentile)" />
          <LegendItem color="bg-green-300 dark:bg-green-600" dashed label="Top Quartile (75th percentile)" />
        </div>
      </div>
    </Card>
  );
}

interface BenchmarkBarProps {
  label: string;
  data: BenchmarkMetric;
}

function BenchmarkBar({ label, data }: BenchmarkBarProps) {
  const { candidate, average, top_quartile } = data;

  // Determine color based on performance
  const getBarColor = () => {
    if (candidate >= top_quartile) return 'bg-green-500';
    if (candidate >= average) return 'bg-blue-500';
    if (candidate >= average - 10) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  // Determine performance badge
  const getBadge = () => {
    if (candidate >= top_quartile) {
      return { text: 'Top Performer', className: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400' };
    }
    if (candidate >= average) {
      return { text: 'Above Avg', className: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400' };
    }
    if (candidate >= average - 10) {
      return { text: 'Near Avg', className: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400' };
    }
    return { text: 'Below Avg', className: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400' };
  };

  const badge = getBadge();

  return (
    <div>
      <div className="flex items-center justify-between mb-1">
        <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
          {label}
        </span>
        <div className="flex items-center gap-2">
          <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${badge.className}`}>
            {badge.text}
          </span>
          <span className="text-sm font-bold text-gray-900 dark:text-white">
            {candidate}%
          </span>
        </div>
      </div>

      {/* Bar container */}
      <div className="relative h-6 bg-gray-100 dark:bg-gray-800 rounded-lg overflow-visible">
        {/* Candidate score bar */}
        <div
          className={`absolute left-0 top-0 h-full rounded-lg transition-all duration-500 ${getBarColor()}`}
          style={{ width: `${Math.min(candidate, 100)}%` }}
        />

        {/* Average marker */}
        <div
          className="absolute top-0 h-full w-0.5 bg-gray-400 dark:bg-gray-500"
          style={{ left: `${average}%` }}
          title={`Average: ${average}%`}
        >
          <div className="absolute -top-5 left-1/2 -translate-x-1/2 text-[10px] text-gray-500 dark:text-gray-400 whitespace-nowrap">
            {average}
          </div>
        </div>

        {/* Top quartile marker */}
        <div
          className="absolute top-0 h-full w-0.5 bg-green-400 dark:bg-green-500"
          style={{ left: `${top_quartile}%` }}
          title={`Top Quartile: ${top_quartile}%`}
        >
          <div className="absolute -bottom-5 left-1/2 -translate-x-1/2 text-[10px] text-green-600 dark:text-green-400 whitespace-nowrap">
            {top_quartile}
          </div>
        </div>
      </div>
    </div>
  );
}

interface LegendItemProps {
  color: string;
  label: string;
  dashed?: boolean;
}

function LegendItem({ color, label, dashed }: LegendItemProps) {
  return (
    <div className="flex items-center gap-2">
      <div className={`w-4 h-2 rounded ${color} ${dashed ? 'opacity-50' : ''}`} />
      <span className="text-xs text-gray-600 dark:text-gray-400">{label}</span>
    </div>
  );
}
