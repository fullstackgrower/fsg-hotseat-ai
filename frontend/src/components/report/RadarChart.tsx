import { Card } from '@/components/ui';
import type { IndustryBenchmarks } from '../../../shared/types/api';

export interface RadarChartProps {
  scores: {
    clarity: number;
    technical_accuracy: number;
    confidence: number;
    relevance: number;
    communication: number;
    problem_solving: number;
  };
  benchmarks?: IndustryBenchmarks | null;
  size?: number;
  showLabels?: boolean;
  showBenchmark?: boolean;
}

const DIMENSIONS = [
  { key: 'clarity', label: 'Clarity' },
  { key: 'technical_accuracy', label: 'Technical' },
  { key: 'confidence', label: 'Confidence' },
  { key: 'relevance', label: 'Relevance' },
  { key: 'communication', label: 'Communication' },
  { key: 'problem_solving', label: 'Problem Solving' },
] as const;

export function RadarChart({
  scores,
  benchmarks,
  size = 280,
  showLabels = true,
  showBenchmark = true,
}: RadarChartProps) {
  const center = size / 2;
  const radius = (size - 80) / 2; // Leave space for labels
  const angleStep = (2 * Math.PI) / DIMENSIONS.length;

  // Calculate point position on the radar
  const getPoint = (value: number, index: number) => {
    const angle = index * angleStep - Math.PI / 2; // Start from top
    const r = (value / 100) * radius;
    return {
      x: center + r * Math.cos(angle),
      y: center + r * Math.sin(angle),
    };
  };

  // Generate polygon points for scores
  const candidatePoints = DIMENSIONS.map((dim, i) => {
    const score = scores[dim.key as keyof typeof scores] ?? 0;
    return getPoint(score, i);
  });

  // Generate benchmark polygon points
  const benchmarkPoints = benchmarks
    ? DIMENSIONS.map((dim, i) => {
        const bench = benchmarks.benchmarks[dim.key as keyof typeof benchmarks.benchmarks];
        const avg = bench?.average ?? 70;
        return getPoint(avg, i);
      })
    : [];

  // Create SVG path from points
  const createPath = (points: Array<{ x: number; y: number }>) => {
    if (points.length === 0) return '';
    return (
      points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ') +
      ' Z'
    );
  };

  // Generate grid circles
  const gridLevels = [20, 40, 60, 80, 100];

  return (
    <Card>
      <div className="p-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Skills Radar
        </h3>
        <div className="flex justify-center">
          <svg width={size} height={size} className="overflow-visible">
            {/* Grid circles */}
            {gridLevels.map((level) => (
              <circle
                key={level}
                cx={center}
                cy={center}
                r={(level / 100) * radius}
                fill="none"
                stroke="currentColor"
                strokeWidth="1"
                className="text-gray-200 dark:text-gray-700"
                strokeDasharray={level === 100 ? '' : '2,4'}
              />
            ))}

            {/* Axis lines */}
            {DIMENSIONS.map((_, i) => {
              const angle = i * angleStep - Math.PI / 2;
              return (
                <line
                  key={i}
                  x1={center}
                  y1={center}
                  x2={center + radius * Math.cos(angle)}
                  y2={center + radius * Math.sin(angle)}
                  stroke="currentColor"
                  strokeWidth="1"
                  className="text-gray-200 dark:text-gray-700"
                />
              );
            })}

            {/* Benchmark polygon (dashed) */}
            {showBenchmark && benchmarkPoints.length > 0 && (
              <path
                d={createPath(benchmarkPoints)}
                fill="currentColor"
                fillOpacity="0.1"
                stroke="currentColor"
                strokeWidth="2"
                strokeDasharray="4,4"
                className="text-gray-400 dark:text-gray-500"
              />
            )}

            {/* Candidate polygon */}
            <path
              d={createPath(candidatePoints)}
              fill="currentColor"
              fillOpacity="0.3"
              stroke="currentColor"
              strokeWidth="2"
              className="text-primary-500"
            />

            {/* Score points */}
            {candidatePoints.map((point, i) => (
              <circle
                key={i}
                cx={point.x}
                cy={point.y}
                r="4"
                fill="currentColor"
                className="text-primary-500"
              />
            ))}

            {/* Labels */}
            {showLabels &&
              DIMENSIONS.map((dim, i) => {
                const angle = i * angleStep - Math.PI / 2;
                const labelRadius = radius + 25;
                const x = center + labelRadius * Math.cos(angle);
                const y = center + labelRadius * Math.sin(angle);
                const score = scores[dim.key as keyof typeof scores] ?? 0;

                return (
                  <g key={dim.key}>
                    <text
                      x={x}
                      y={y}
                      textAnchor="middle"
                      dominantBaseline="middle"
                      className="fill-gray-600 dark:fill-gray-400 text-xs font-medium"
                    >
                      {dim.label}
                    </text>
                    <text
                      x={x}
                      y={y + 12}
                      textAnchor="middle"
                      dominantBaseline="middle"
                      className="fill-gray-900 dark:fill-white text-xs font-bold"
                    >
                      {score}%
                    </text>
                  </g>
                );
              })}
          </svg>
        </div>

        {/* Legend */}
        {showBenchmark && benchmarks && (
          <div className="flex justify-center gap-6 mt-4 text-sm">
            <div className="flex items-center gap-2">
              <div className="w-4 h-0.5 bg-primary-500" />
              <span className="text-gray-600 dark:text-gray-400">Your Score</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-4 h-0.5 border-t-2 border-dashed border-gray-400" />
              <span className="text-gray-600 dark:text-gray-400">Industry Average</span>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
