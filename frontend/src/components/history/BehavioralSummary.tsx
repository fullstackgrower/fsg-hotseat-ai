import { useMemo } from 'react';
import { Card } from '@/components/ui';
import { AlertTriangle, CheckCircle, TrendingUp, MessageSquare, Brain, Users, Target, ListChecks, Hash } from 'lucide-react';

interface CategoryProgress {
  category: string;
  current_score: number;
  previous_score: number;
  change: number;
  trend: 'up' | 'down' | 'stable';
}

// Accept a broader type to avoid conflicts with the ProgressData in parent components
interface BehavioralSummaryProps {
  data: {
    category_progress: CategoryProgress[];
    improvement_areas: string[];
    strengths: string[];
  };
}

// Map categories to behavioral insights - matches backend progress_analyzer categories
const behavioralCategories = [
  {
    key: 'Communication Skills',
    matchKeys: ['communication', 'clarity'],
    icon: MessageSquare,
    behaviors: [
      'Active listening and acknowledgment',
      'Clear and structured responses',
      'Appropriate pace and tone',
      'Concise explanations without rambling',
    ],
  },
  {
    key: 'Problem Solving',
    matchKeys: ['problem_solving', 'technical'],
    icon: Brain,
    behaviors: [
      'Breaking down complex problems',
      'Thinking aloud during analysis',
      'Considering multiple solutions',
      'Logical reasoning demonstration',
    ],
  },
  {
    key: 'Leadership & Initiative',
    matchKeys: ['leadership', 'initiative'],
    icon: Users,
    behaviors: [
      'Taking initiative in discussions',
      'Demonstrating ownership and accountability',
      'Providing examples of team influence',
      'Showing decision-making confidence',
    ],
  },
  {
    key: 'Confidence',
    matchKeys: ['confidence'],
    icon: Target,
    behaviors: [
      'Speaking with conviction',
      'Handling difficult questions gracefully',
      'Projecting self-assurance without arrogance',
      'Maintaining composure under pressure',
    ],
  },
  {
    key: 'STAR Method Usage',
    matchKeys: ['star', 'star_method'],
    icon: ListChecks,
    behaviors: [
      'Clear Situation description',
      'Specific Task ownership',
      'Detailed Action steps',
      'Quantified Results',
    ],
  },
  {
    key: 'Answer Specificity',
    matchKeys: ['specificity', 'examples', 'examples_usage'],
    icon: Hash,
    behaviors: [
      'Using concrete numbers and metrics',
      'Naming specific tools or technologies',
      'Describing exact roles and contributions',
      'Providing real-world examples',
    ],
  },
];

export function BehavioralSummary({ data }: BehavioralSummaryProps) {
  const { category_progress, improvement_areas, strengths: _strengths } = data;

  // Identify behavioral areas needing improvement based on scores
  const behavioralInsights = useMemo(() => {
    const insights: {
      category: string;
      score: number;
      trend: 'up' | 'down' | 'stable';
      change: number;
      icon: typeof MessageSquare;
      behaviors: string[];
      status: 'needs_work' | 'improving' | 'strong';
    }[] = [];

    behavioralCategories.forEach(({ key, matchKeys, icon, behaviors }) => {
      // Find matching category from backend data using matchKeys
      const progress = category_progress.find((p) => {
        const categoryLower = p.category.toLowerCase();
        return matchKeys.some((mk) => categoryLower.includes(mk.toLowerCase()));
      });

      if (progress) {
        let status: 'needs_work' | 'improving' | 'strong' = 'strong';
        if (progress.current_score < 60) {
          status = 'needs_work';
        } else if (progress.current_score < 75 || progress.trend === 'down') {
          status = 'improving';
        }

        insights.push({
          category: key,
          score: progress.current_score,
          trend: progress.trend,
          change: progress.change,
          icon,
          behaviors,
          status,
        });
      }
    });

    return insights;
  }, [category_progress]);

  // Prioritize areas needing work
  const prioritizedInsights = useMemo(() => {
    return [...behavioralInsights].sort((a, b) => {
      const statusOrder = { needs_work: 0, improving: 1, strong: 2 };
      return statusOrder[a.status] - statusOrder[b.status];
    });
  }, [behavioralInsights]);

  // Extract behavioral patterns from improvement areas
  const behavioralPatterns = useMemo(() => {
    const patterns: { area: string; suggestions: string[] }[] = [];

    improvement_areas.forEach((area) => {
      // Parse improvement areas for behavioral patterns
      if (area.toLowerCase().includes('star') || area.toLowerCase().includes('structure')) {
        patterns.push({
          area: 'STAR Method Usage',
          suggestions: [
            'Start with a clear Situation description',
            'Explain your specific Task or responsibility',
            'Detail the Actions you took step by step',
            'Quantify the Results whenever possible',
          ],
        });
      }
      if (area.toLowerCase().includes('specific') || area.toLowerCase().includes('example')) {
        patterns.push({
          area: 'Specificity in Examples',
          suggestions: [
            'Use concrete numbers and metrics',
            'Name specific tools or technologies used',
            'Describe exact roles and contributions',
            'Avoid vague statements like "helped improve"',
          ],
        });
      }
      if (area.toLowerCase().includes('confidence') || area.toLowerCase().includes('hesitant')) {
        patterns.push({
          area: 'Response Confidence',
          suggestions: [
            'Pause to think before answering complex questions',
            'Use "I believe" instead of "I think maybe"',
            'Own your accomplishments without downplaying',
            'Practice power poses before interviews',
          ],
        });
      }
      if (area.toLowerCase().includes('listen') || area.toLowerCase().includes('question')) {
        patterns.push({
          area: 'Active Listening',
          suggestions: [
            'Repeat or paraphrase key points from questions',
            'Ask clarifying questions when needed',
            'Address all parts of multi-part questions',
            'Take brief notes during complex questions',
          ],
        });
      }
    });

    return patterns;
  }, [improvement_areas]);

  if (behavioralInsights.length === 0 && behavioralPatterns.length === 0) {
    return (
      <Card className="p-6 text-center">
        <TrendingUp className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <p className="text-gray-500 dark:text-gray-400">
          Complete more interview sessions to see behavioral insights.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Behavioral Areas Overview */}
      {prioritizedInsights.length > 0 && (
        <Card className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <Brain className="w-5 h-5 text-primary-500" />
            Behavioral Competencies
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {prioritizedInsights.map((insight) => {
              const Icon = insight.icon;
              return (
                <div
                  key={insight.category}
                  className={`p-4 rounded-lg border ${
                    insight.status === 'needs_work'
                      ? 'border-red-200 dark:border-red-900/50 bg-red-50 dark:bg-red-900/10'
                      : insight.status === 'improving'
                      ? 'border-yellow-200 dark:border-yellow-900/50 bg-yellow-50 dark:bg-yellow-900/10'
                      : 'border-green-200 dark:border-green-900/50 bg-green-50 dark:bg-green-900/10'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Icon className={`w-5 h-5 ${
                        insight.status === 'needs_work'
                          ? 'text-red-500'
                          : insight.status === 'improving'
                          ? 'text-yellow-500'
                          : 'text-green-500'
                      }`} />
                      <span className="font-medium text-gray-900 dark:text-white">
                        {insight.category}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`text-lg font-bold ${
                        insight.status === 'needs_work'
                          ? 'text-red-600 dark:text-red-400'
                          : insight.status === 'improving'
                          ? 'text-yellow-600 dark:text-yellow-400'
                          : 'text-green-600 dark:text-green-400'
                      }`}>
                        {insight.score}%
                      </span>
                      {insight.trend !== 'stable' && (
                        <span className={`text-xs ${
                          insight.trend === 'up' ? 'text-green-500' : 'text-red-500'
                        }`}>
                          {insight.trend === 'up' ? '+' : ''}{insight.change}%
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Show behaviors to improve if needs work */}
                  {insight.status === 'needs_work' && (
                    <div className="mt-3 pt-3 border-t border-red-200 dark:border-red-900/50">
                      <p className="text-xs font-medium text-red-700 dark:text-red-400 mb-2">
                        Focus areas:
                      </p>
                      <ul className="space-y-1">
                        {insight.behaviors.slice(0, 2).map((behavior, idx) => (
                          <li key={idx} className="text-xs text-red-600 dark:text-red-300 flex items-start gap-1">
                            <AlertTriangle className="w-3 h-3 mt-0.5 flex-shrink-0" />
                            {behavior}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {insight.status === 'strong' && (
                    <div className="mt-2">
                      <p className="text-xs text-green-600 dark:text-green-400 flex items-center gap-1">
                        <CheckCircle className="w-3 h-3" />
                        Performing well in this area
                      </p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {/* Behavioral Patterns to Improve */}
      {behavioralPatterns.length > 0 && (
        <Card className="p-6">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-yellow-500" />
            Behavioral Areas to Improve
          </h3>
          <div className="space-y-4">
            {behavioralPatterns.map((pattern, idx) => (
              <div key={idx} className="border-l-4 border-yellow-400 pl-4 py-2">
                <h4 className="font-medium text-gray-900 dark:text-white mb-2">
                  {pattern.area}
                </h4>
                <ul className="space-y-1">
                  {pattern.suggestions.map((suggestion, sIdx) => (
                    <li key={sIdx} className="text-sm text-gray-600 dark:text-gray-400 flex items-start gap-2">
                      <span className="text-yellow-500 mt-0.5">-</span>
                      {suggestion}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Quick Tips Section */}
      <Card className="p-6 bg-primary-50 dark:bg-primary-900/20 border-primary-200 dark:border-primary-900/50">
        <h3 className="text-lg font-semibold text-primary-900 dark:text-primary-100 mb-3">
          Interview Behavior Tips
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <h4 className="font-medium text-primary-800 dark:text-primary-200 mb-2">Before Each Answer</h4>
            <ul className="space-y-1 text-primary-700 dark:text-primary-300">
              <li>- Take a breath to collect thoughts</li>
              <li>- Identify the core of what's being asked</li>
              <li>- Think of a relevant example</li>
            </ul>
          </div>
          <div>
            <h4 className="font-medium text-primary-800 dark:text-primary-200 mb-2">During Your Answer</h4>
            <ul className="space-y-1 text-primary-700 dark:text-primary-300">
              <li>- Maintain steady pace, don't rush</li>
              <li>- Use the STAR framework</li>
              <li>- End with impact/results</li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
}
