import { useState } from 'react';
import { Button } from '../../ui/Button';
import { resume } from '../../../services/api';

interface ResumeCritiquePanelProps {
  profileId: string;
}

interface CritiqueResult {
  overall_score: number;
  formatting_score: number;
  content_quality_score: number;
  achievements_score: number;
  structure_score: number;
  top_strengths: string[];
  priority_improvements: string[];
  executive_summary: string;
  section_feedback: Record<string, {
    score: number;
    findings: string[];
    suggestions: string[];
  }>;
}

function ScoreGauge({ score, label, size = 'md' }: { score: number; label: string; size?: 'sm' | 'md' | 'lg' }) {
  const getColor = (s: number) => {
    if (s >= 80) return 'text-green-500';
    if (s >= 60) return 'text-yellow-500';
    if (s >= 40) return 'text-orange-500';
    return 'text-red-500';
  };

  const getBgColor = (s: number) => {
    if (s >= 80) return 'bg-green-100 dark:bg-green-900/30';
    if (s >= 60) return 'bg-yellow-100 dark:bg-yellow-900/30';
    if (s >= 40) return 'bg-orange-100 dark:bg-orange-900/30';
    return 'bg-red-100 dark:bg-red-900/30';
  };

  const sizeClasses = {
    sm: 'w-12 h-12 text-sm',
    md: 'w-16 h-16 text-lg',
    lg: 'w-24 h-24 text-2xl',
  };

  return (
    <div className="flex flex-col items-center gap-1">
      <div className={`${sizeClasses[size]} ${getBgColor(score)} rounded-full flex items-center justify-center`}>
        <span className={`font-bold ${getColor(score)}`}>{score}</span>
      </div>
      <span className="text-xs text-gray-500 dark:text-gray-400 text-center">{label}</span>
    </div>
  );
}

function CollapsibleSection({
  title,
  score,
  findings,
  suggestions
}: {
  title: string;
  score: number;
  findings: string[];
  suggestions: string[];
}) {
  const [isOpen, setIsOpen] = useState(false);

  const getScoreColor = (s: number) => {
    if (s >= 80) return 'text-green-600 dark:text-green-400';
    if (s >= 60) return 'text-yellow-600 dark:text-yellow-400';
    if (s >= 40) return 'text-orange-600 dark:text-orange-400';
    return 'text-red-600 dark:text-red-400';
  };

  return (
    <div className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-4 py-3 flex items-center justify-between bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
      >
        <span className="font-medium text-gray-900 dark:text-white capitalize">{title.replace('_', ' ')}</span>
        <div className="flex items-center gap-3">
          <span className={`font-bold ${getScoreColor(score)}`}>{score}%</span>
          <svg
            className={`w-5 h-5 text-gray-500 transition-transform ${isOpen ? 'rotate-180' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
          </svg>
        </div>
      </button>
      {isOpen && (
        <div className="p-4 space-y-4">
          {findings.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Findings</h4>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {findings.map((finding, i) => (
                  <li key={i}>{finding}</li>
                ))}
              </ul>
            </div>
          )}
          {suggestions.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Suggestions</h4>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {suggestions.map((suggestion, i) => (
                  <li key={i}>{suggestion}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function ResumeCritiquePanel({ profileId }: ResumeCritiquePanelProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CritiqueResult | null>(null);

  const handleAnalyze = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await resume.critique(profileId);
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to analyze resume');
    } finally {
      setIsLoading(false);
    }
  };

  if (!result) {
    return (
      <div className="space-y-4">
        <div className="text-center py-8">
          <div className="w-16 h-16 mx-auto mb-4 bg-blue-100 dark:bg-blue-900/30 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Resume Critique</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            Get comprehensive AI feedback on your resume including formatting, content quality, achievements, and structure analysis.
          </p>
          {error && (
            <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 mb-4">
              <p className="text-red-700 dark:text-red-400">{error}</p>
            </div>
          )}
          <Button onClick={handleAnalyze} disabled={isLoading} variant="primary">
            {isLoading ? (
              <span className="flex items-center gap-2">
                <span className="animate-spin h-4 w-4 border-2 border-current border-t-transparent rounded-full" />
                Analyzing...
              </span>
            ) : (
              'Run Analysis'
            )}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Overall Score */}
      <div className="text-center">
        <ScoreGauge score={result.overall_score} label="Overall Score" size="lg" />
      </div>

      {/* Executive Summary */}
      {result.executive_summary && (
        <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
          <p className="text-gray-700 dark:text-gray-300">{result.executive_summary}</p>
        </div>
      )}

      {/* Category Scores */}
      <div className="grid grid-cols-4 gap-4">
        <ScoreGauge score={result.formatting_score} label="Formatting" size="sm" />
        <ScoreGauge score={result.content_quality_score} label="Content" size="sm" />
        <ScoreGauge score={result.achievements_score} label="Achievements" size="sm" />
        <ScoreGauge score={result.structure_score} label="Structure" size="sm" />
      </div>

      {/* Strengths */}
      {result.top_strengths.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">Top Strengths</h3>
          <div className="space-y-2">
            {result.top_strengths.map((strength, i) => (
              <div key={i} className="flex items-start gap-2">
                <svg className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span className="text-gray-700 dark:text-gray-300">{strength}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Priority Improvements */}
      {result.priority_improvements.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">Priority Improvements</h3>
          <div className="space-y-2">
            {result.priority_improvements.map((improvement, i) => (
              <div key={i} className="flex items-start gap-2">
                <svg className="w-5 h-5 text-orange-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <span className="text-gray-700 dark:text-gray-300">{improvement}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Detailed Section Feedback */}
      {Object.keys(result.section_feedback).length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">Detailed Feedback</h3>
          <div className="space-y-2">
            {Object.entries(result.section_feedback).map(([section, feedback]) => (
              <CollapsibleSection
                key={section}
                title={section}
                score={feedback.score}
                findings={feedback.findings}
                suggestions={feedback.suggestions}
              />
            ))}
          </div>
        </div>
      )}

      {/* Re-analyze Button */}
      <div className="flex justify-center pt-4">
        <Button variant="secondary" onClick={() => setResult(null)}>
          Analyze Again
        </Button>
      </div>
    </div>
  );
}
