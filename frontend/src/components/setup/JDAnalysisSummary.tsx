import { Button, Card } from '@/components/ui';

interface ExtractedRequirement {
  text: string;
  keywords: string[];
}

interface JDAnalysis {
  id: string;
  title?: string;
  company?: string;
  seniority_level?: string;
  key_skills: string[];
  question_themes: string[];
  extracted_requirements: {
    required: ExtractedRequirement[];
    preferred: ExtractedRequirement[];
    nice_to_have: ExtractedRequirement[];
  };
}

interface JDAnalysisSummaryProps {
  analysis: JDAnalysis;
  onEdit?: () => void;
  compact?: boolean;
}

export function JDAnalysisSummary({
  analysis,
  onEdit,
  compact = false,
}: JDAnalysisSummaryProps) {
  const { title, company, seniority_level, key_skills, question_themes, extracted_requirements } = analysis;

  return (
    <Card className={compact ? 'p-3' : 'p-4'}>
      <div className="space-y-4">
        {/* Header */}
        <div className="flex items-start justify-between">
          <div>
            {title && (
              <h3 className="font-semibold text-gray-900 dark:text-white">
                {title}
              </h3>
            )}
            <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400">
              {company && <span>{company}</span>}
              {company && seniority_level && <span>-</span>}
              {seniority_level && (
                <span className="capitalize">{seniority_level} Level</span>
              )}
            </div>
          </div>
          {onEdit && (
            <Button
              variant="secondary"
              size="sm"
              onClick={onEdit}
            >
              Edit
            </Button>
          )}
        </div>

        {/* Key Skills */}
        {key_skills.length > 0 && (
          <div>
            <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Key Technologies
            </h4>
            <div className="flex flex-wrap gap-2">
              {key_skills.slice(0, compact ? 6 : 10).map((skill) => (
                <span
                  key={skill}
                  className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200"
                >
                  {skill}
                </span>
              ))}
              {key_skills.length > (compact ? 6 : 10) && (
                <span className="text-xs text-gray-500 dark:text-gray-400">
                  +{key_skills.length - (compact ? 6 : 10)} more
                </span>
              )}
            </div>
          </div>
        )}

        {/* Interview Focus Areas */}
        {question_themes.length > 0 && !compact && (
          <div>
            <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Interview Focus Areas
            </h4>
            <div className="flex flex-wrap gap-2">
              {question_themes.map((theme) => (
                <span
                  key={theme}
                  className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 capitalize"
                >
                  {theme.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Requirements Summary */}
        {!compact && (
          <div className="grid grid-cols-3 gap-4 pt-2 border-t border-gray-200 dark:border-gray-700">
            <RequirementCount
              label="Required"
              count={extracted_requirements.required.length}
              color="red"
            />
            <RequirementCount
              label="Preferred"
              count={extracted_requirements.preferred.length}
              color="yellow"
            />
            <RequirementCount
              label="Nice to Have"
              count={extracted_requirements.nice_to_have.length}
              color="gray"
            />
          </div>
        )}
      </div>
    </Card>
  );
}

interface RequirementCountProps {
  label: string;
  count: number;
  color: 'red' | 'yellow' | 'gray';
}

function RequirementCount({ label, count, color }: RequirementCountProps) {
  const colorClasses = {
    red: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
    yellow: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
    gray: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200',
  };

  return (
    <div className="text-center">
      <div className={`inline-flex items-center justify-center w-8 h-8 rounded-full ${colorClasses[color]} font-medium mb-1`}>
        {count}
      </div>
      <p className="text-xs text-gray-500 dark:text-gray-400">{label}</p>
    </div>
  );
}

// Skeleton loader
export function JDAnalysisSummarySkeleton() {
  return (
    <Card className="p-4">
      <div className="space-y-4 animate-pulse">
        <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-1/2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/3" />
        <div className="flex flex-wrap gap-2">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-6 bg-gray-200 dark:bg-gray-700 rounded-full w-16" />
          ))}
        </div>
        <div className="grid grid-cols-3 gap-4 pt-2 border-t border-gray-200 dark:border-gray-700">
          {[1, 2, 3].map((i) => (
            <div key={i} className="flex flex-col items-center">
              <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded-full mb-1" />
              <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded w-12" />
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
