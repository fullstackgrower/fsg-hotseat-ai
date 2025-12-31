import { useState } from 'react';
import { Card } from '@/components/ui';

export interface FeedbackItem {
  category: string;
  score: number;
  feedback: string;
  suggestion: string;
  timestamp?: string;
  phase?: string;
  related_entry_ids?: string[];
}

export interface FeedbackListProps {
  items: FeedbackItem[];
  showScore?: boolean;
  collapsible?: boolean;
}

export function FeedbackList({
  items,
  showScore = true,
  collapsible = false,
}: FeedbackListProps) {
  if (items.length === 0) {
    return (
      <Card padding="md" className="text-center">
        <p className="text-gray-500 dark:text-gray-400">
          No feedback available yet.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      {items.map((item, index) => (
        <FeedbackCard
          key={index}
          item={item}
          showScore={showScore}
          collapsible={collapsible}
        />
      ))}
    </div>
  );
}

interface FeedbackCardProps {
  item: FeedbackItem;
  showScore?: boolean;
  collapsible?: boolean;
}

function FeedbackCard({ item, showScore, collapsible }: FeedbackCardProps) {
  const [isExpanded, setIsExpanded] = useState(!collapsible);

  const categoryColors: Record<string, string> = {
    clarity: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
    technical: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
    confidence: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    relevance: 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400',
    general: 'bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300',
  };

  const categoryColor =
    categoryColors[item.category.toLowerCase()] || categoryColors.general;

  return (
    <Card padding="md" className="transition-all duration-200">
      <div
        className={`flex items-start justify-between ${collapsible ? 'cursor-pointer' : ''}`}
        onClick={collapsible ? () => setIsExpanded(!isExpanded) : undefined}
      >
        <div className="flex items-center gap-3">
          <span className={`px-2 py-1 text-xs font-medium rounded-full ${categoryColor}`}>
            {item.category}
          </span>
          {showScore && (
            <ScoreBadge score={item.score} />
          )}
        </div>
        {collapsible && (
          <button className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300">
            <svg
              className={`w-5 h-5 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </button>
        )}
      </div>

      {isExpanded && (
        <div className="mt-4 space-y-3">
          <p className="text-gray-800 dark:text-gray-200">{item.feedback}</p>
          {item.suggestion && (
            <div className="flex items-start gap-2 p-3 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
              <span className="text-primary-500 flex-shrink-0">💡</span>
              <p className="text-sm text-primary-700 dark:text-primary-300">
                {item.suggestion}
              </p>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

interface ScoreBadgeProps {
  score: number;
}

function ScoreBadge({ score }: ScoreBadgeProps) {
  const getColor = (s: number) => {
    if (s >= 85) return 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400';
    if (s >= 70) return 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400';
    if (s >= 55) return 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400';
    return 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400';
  };

  return (
    <span className={`px-2 py-0.5 text-xs font-bold rounded ${getColor(score)}`}>
      {score}%
    </span>
  );
}

export interface RecommendationsListProps {
  recommendations: string[];
  title?: string;
}

export function RecommendationsList({
  recommendations,
  title = 'Recommendations',
}: RecommendationsListProps) {
  if (recommendations.length === 0) {
    return null;
  }

  return (
    <Card padding="md">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        {title}
      </h3>
      <ul className="space-y-3">
        {recommendations.map((rec, index) => (
          <li key={index} className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 flex items-center justify-center rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 text-sm font-medium">
              {index + 1}
            </span>
            <span className="text-gray-700 dark:text-gray-300">{rec}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export interface StrengthsWeaknessesProps {
  strengths: string[];
  weaknesses: string[];
}

export function StrengthsWeaknesses({
  strengths,
  weaknesses,
}: StrengthsWeaknessesProps) {
  return (
    <div className="grid md:grid-cols-2 gap-6">
      {/* Strengths */}
      <Card padding="md" className="border-l-4 border-green-500">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="text-green-500">✓</span>
          Strengths
        </h3>
        {strengths.length === 0 ? (
          <p className="text-gray-500 dark:text-gray-400 text-sm">
            Complete more interviews to identify your strengths.
          </p>
        ) : (
          <ul className="space-y-2">
            {strengths.map((strength, index) => (
              <li
                key={index}
                className="flex items-start gap-2 text-gray-700 dark:text-gray-300"
              >
                <CheckIcon className="w-4 h-4 text-green-500 flex-shrink-0 mt-1" />
                <span className="text-sm">{strength}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {/* Areas for Improvement */}
      <Card padding="md" className="border-l-4 border-yellow-500">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <span className="text-yellow-500">⚡</span>
          Areas for Improvement
        </h3>
        {weaknesses.length === 0 ? (
          <p className="text-gray-500 dark:text-gray-400 text-sm">
            Great job! Keep practicing to maintain your skills.
          </p>
        ) : (
          <ul className="space-y-2">
            {weaknesses.map((weakness, index) => (
              <li
                key={index}
                className="flex items-start gap-2 text-gray-700 dark:text-gray-300"
              >
                <ArrowIcon className="w-4 h-4 text-yellow-500 flex-shrink-0 mt-1" />
                <span className="text-sm">{weakness}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

function CheckIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 20 20">
      <path
        fillRule="evenodd"
        d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
        clipRule="evenodd"
      />
    </svg>
  );
}

function ArrowIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 20 20">
      <path
        fillRule="evenodd"
        d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z"
        clipRule="evenodd"
      />
    </svg>
  );
}
