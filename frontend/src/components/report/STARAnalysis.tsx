import { useState } from 'react';
import { Card } from '@/components/ui';
import type { STARAnalysis as STARAnalysisType, STARQuestionAnalysis } from '../../../shared/types/api';

export interface STARAnalysisProps {
  analysis: STARAnalysisType;
}

export function STARAnalysis({ analysis }: STARAnalysisProps) {
  const [expandedQuestion, setExpandedQuestion] = useState<number | null>(null);

  return (
    <Card>
      <div className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              STAR Method Analysis
            </h3>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Situation - Task - Action - Result
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-sm text-gray-500 dark:text-gray-400">
              {analysis.behavioral_questions_count} behavioral questions
            </span>
            <div className={`px-3 py-1 rounded-full text-sm font-medium ${getScoreClass(analysis.overall_star_score)}`}>
              {analysis.overall_star_score}% STAR Score
            </div>
          </div>
        </div>

        {/* Overall STAR visualization */}
        <div className="mb-6 p-4 bg-gray-50 dark:bg-gray-800/50 rounded-lg">
          <div className="grid grid-cols-4 gap-4">
            {(['situation', 'task', 'action', 'result'] as const).map((component) => {
              const scores = analysis.questions.map(
                (q: STARQuestionAnalysis) => q[component]?.score ?? 0
              );
              const avgScore =
                scores.length > 0
                  ? Math.round(scores.reduce((a: number, b: number) => a + b, 0) / scores.length)
                  : 0;
              const presentCount = analysis.questions.filter(
                (q: STARQuestionAnalysis) => q[component]?.present
              ).length;

              return (
                <div key={component} className="text-center">
                  <div
                    className={`inline-flex items-center justify-center w-12 h-12 rounded-full mb-2 ${
                      avgScore >= 70
                        ? 'bg-green-100 dark:bg-green-900/30'
                        : avgScore >= 50
                        ? 'bg-yellow-100 dark:bg-yellow-900/30'
                        : 'bg-gray-100 dark:bg-gray-700'
                    }`}
                  >
                    <span
                      className={`text-lg font-bold ${
                        avgScore >= 70
                          ? 'text-green-600 dark:text-green-400'
                          : avgScore >= 50
                          ? 'text-yellow-600 dark:text-yellow-400'
                          : 'text-gray-400'
                      }`}
                    >
                      {component[0].toUpperCase()}
                    </span>
                  </div>
                  <p className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                    {component}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {presentCount}/{analysis.questions.length} included
                  </p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Per-question breakdown */}
        <div className="space-y-3">
          {analysis.questions.map((question: STARQuestionAnalysis, index: number) => (
            <QuestionSTARCard
              key={index}
              question={question}
              isExpanded={expandedQuestion === index}
              onToggle={() =>
                setExpandedQuestion(expandedQuestion === index ? null : index)
              }
            />
          ))}
        </div>

        {/* Recommendations */}
        {analysis.recommendations && analysis.recommendations.length > 0 && (
          <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <h4 className="text-sm font-medium text-blue-800 dark:text-blue-300 mb-2">
              STAR Method Tips
            </h4>
            <ul className="space-y-1">
              {analysis.recommendations.map((rec: string, i: number) => (
                <li
                  key={i}
                  className="text-sm text-blue-700 dark:text-blue-400 flex items-start gap-2"
                >
                  <span className="text-blue-400">•</span>
                  {rec}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
}

interface QuestionSTARCardProps {
  question: STARQuestionAnalysis;
  isExpanded: boolean;
  onToggle: () => void;
}

function QuestionSTARCard({
  question,
  isExpanded,
  onToggle,
}: QuestionSTARCardProps) {
  const starComponents = ['situation', 'task', 'action', 'result'] as const;
  const _presentCount = starComponents.filter(
    (c) => question[c]?.present
  ).length;

  return (
    <div className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
      {/* Header - always visible */}
      <button
        onClick={onToggle}
        className="w-full p-3 flex items-center justify-between bg-white dark:bg-gray-800 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-100 dark:bg-gray-700 text-sm font-medium text-gray-600 dark:text-gray-400 flex items-center justify-center">
            {question.question_number}
          </span>
          <span className="text-sm text-gray-900 dark:text-white text-left line-clamp-1">
            {question.question}
          </span>
          {question.is_behavioral && (
            <span className="flex-shrink-0 px-2 py-0.5 text-xs font-medium bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400 rounded">
              Behavioral
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {/* STAR mini indicators */}
          <div className="flex gap-1">
            {starComponents.map((c) => (
              <div
                key={c}
                className={`w-5 h-5 rounded text-xs font-bold flex items-center justify-center ${
                  question[c]?.present
                    ? 'bg-green-100 text-green-600 dark:bg-green-900/30 dark:text-green-400'
                    : 'bg-gray-100 text-gray-400 dark:bg-gray-700'
                }`}
              >
                {c[0].toUpperCase()}
              </div>
            ))}
          </div>
          <span className={`text-sm font-medium ${getScoreTextClass(question.overall_star_score)}`}>
            {question.overall_star_score}%
          </span>
          <ChevronIcon
            className={`w-4 h-4 text-gray-400 transition-transform ${
              isExpanded ? 'rotate-180' : ''
            }`}
          />
        </div>
      </button>

      {/* Expanded content */}
      {isExpanded && (
        <div className="p-4 bg-gray-50 dark:bg-gray-800/50 border-t border-gray-200 dark:border-gray-700">
          <div className="grid grid-cols-2 gap-4">
            {starComponents.map((component) => {
              const data = question[component];
              if (!data) return null;

              return (
                <div
                  key={component}
                  className={`p-3 rounded-lg ${
                    data.present
                      ? 'bg-white dark:bg-gray-800 border border-green-200 dark:border-green-800'
                      : 'bg-gray-100 dark:bg-gray-700/50 border border-gray-200 dark:border-gray-600'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                      {component}
                    </span>
                    <span
                      className={`text-sm font-medium ${getScoreTextClass(
                        data.score
                      )}`}
                    >
                      {data.score}%
                    </span>
                  </div>
                  {data.excerpt && (
                    <p className="text-xs text-gray-600 dark:text-gray-400 italic mb-2 line-clamp-2">
                      "{data.excerpt}"
                    </p>
                  )}
                  <p className="text-xs text-gray-500 dark:text-gray-500">
                    {data.feedback}
                  </p>
                </div>
              );
            })}
          </div>

          {question.improvement_suggestion && (
            <div className="mt-4 p-3 bg-amber-50 dark:bg-amber-900/20 rounded-lg">
              <p className="text-sm text-amber-800 dark:text-amber-400">
                <span className="font-medium">Tip:</span>{' '}
                {question.improvement_suggestion}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function getScoreClass(score: number): string {
  if (score >= 80) return 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400';
  if (score >= 60) return 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400';
  if (score >= 40) return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400';
  return 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400';
}

function getScoreTextClass(score: number): string {
  if (score >= 80) return 'text-green-600 dark:text-green-400';
  if (score >= 60) return 'text-blue-600 dark:text-blue-400';
  if (score >= 40) return 'text-yellow-600 dark:text-yellow-400';
  return 'text-red-600 dark:text-red-400';
}

function ChevronIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
    </svg>
  );
}
