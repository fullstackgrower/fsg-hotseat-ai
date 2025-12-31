import { useState } from 'react';
import { Button } from '../../ui/Button';
import { resume } from '../../../services/api';

interface JobDescription {
  id: string;
  title?: string | null;
  company?: string | null;
}

interface KeywordAnalysisPanelProps {
  profileId: string;
  savedJobs: JobDescription[];
  detectedIndustry?: string;
}

interface KeywordSuggestion {
  keyword: string;
  importance: 'critical' | 'important' | 'nice_to_have';
  where_to_add: string;
  example_usage: string;
}

interface KeywordResult {
  overall_score: number;
  detected_industry: string;
  industry_coverage: number;
  job_coverage?: number;
  keyword_density: Record<string, number>;
  found_keywords: Record<string, string[]>;
  missing_critical: string[];
  missing_important: string[];
  overused_keywords: string[];
  suggestions: KeywordSuggestion[];
}

const INDUSTRIES = [
  'technology',
  'finance',
  'healthcare',
  'marketing',
  'sales',
  'consulting',
  'manufacturing',
  'education',
  'nonprofit',
];

function CoverageBar({ label, score, color }: { label: string; score: number; color: string }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-sm">
        <span className="text-gray-600 dark:text-gray-400">{label}</span>
        <span className="font-medium text-gray-900 dark:text-white">{score.toFixed(0)}%</span>
      </div>
      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
        <div
          className={`h-full ${color} transition-all duration-500`}
          style={{ width: `${Math.min(score, 100)}%` }}
        />
      </div>
    </div>
  );
}

function KeywordCloud({ keywords, density }: { keywords: Record<string, string[]>; density: Record<string, number> }) {
  const allKeywords = Object.entries(keywords).flatMap(([category, kws]) =>
    kws.map(kw => ({ keyword: kw, category, count: density[kw.toLowerCase()] || 1 }))
  );

  const maxCount = Math.max(...allKeywords.map(k => k.count), 1);

  const categoryColors: Record<string, string> = {
    technical: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
    soft_skills: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    industry_terms: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
    action_verbs: 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400',
    certifications: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
    methodologies: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400',
    critical: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    important: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400',
  };

  const getSize = (count: number) => {
    const ratio = count / maxCount;
    if (ratio > 0.7) return 'text-base font-semibold';
    if (ratio > 0.4) return 'text-sm font-medium';
    return 'text-xs';
  };

  return (
    <div className="flex flex-wrap gap-2 justify-center">
      {allKeywords.slice(0, 30).map((k, i) => (
        <span
          key={i}
          className={`px-2 py-1 rounded-full ${categoryColors[k.category] || 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300'} ${getSize(k.count)}`}
          title={`${k.keyword}: ${k.count} occurrence${k.count !== 1 ? 's' : ''}`}
        >
          {k.keyword}
          {k.count > 1 && <span className="ml-1 opacity-60">x{k.count}</span>}
        </span>
      ))}
    </div>
  );
}

export function KeywordAnalysisPanel({
  profileId,
  savedJobs,
  detectedIndustry,
}: KeywordAnalysisPanelProps) {
  const [targetIndustry, setTargetIndustry] = useState(detectedIndustry || 'technology');
  const [selectedJobId, setSelectedJobId] = useState<string>('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<KeywordResult | null>(null);

  const handleAnalyze = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await resume.keywordAnalysis(profileId, {
        target_industry: targetIndustry || undefined,
        job_description_id: selectedJobId || undefined,
      });
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to analyze keywords');
    } finally {
      setIsLoading(false);
    }
  };

  if (!result) {
    return (
      <div className="space-y-4">
        <div className="text-center py-4">
          <div className="w-16 h-16 mx-auto mb-4 bg-orange-100 dark:bg-orange-900/30 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-orange-600 dark:text-orange-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Keyword Analysis</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            Analyze keyword coverage and density in your resume for your target industry.
          </p>
        </div>

        {/* Industry Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Target Industry
          </label>
          <select
            value={targetIndustry}
            onChange={(e) => setTargetIndustry(e.target.value)}
            className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
          >
            {INDUSTRIES.map((ind) => (
              <option key={ind} value={ind}>
                {ind.charAt(0).toUpperCase() + ind.slice(1)}
                {ind === detectedIndustry ? ' (Detected)' : ''}
              </option>
            ))}
          </select>
        </div>

        {/* Optional Job Selection */}
        {savedJobs.length > 0 && (
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Compare Against Job (Optional)
            </label>
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
            >
              <option value="">Industry keywords only</option>
              {savedJobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title || 'Untitled'} {job.company ? `at ${job.company}` : ''}
                </option>
              ))}
            </select>
          </div>
        )}

        {error && (
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3">
            <p className="text-red-700 dark:text-red-400 text-sm">{error}</p>
          </div>
        )}

        <Button
          onClick={handleAnalyze}
          disabled={isLoading}
          variant="primary"
          className="w-full"
        >
          {isLoading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="animate-spin h-4 w-4 border-2 border-current border-t-transparent rounded-full" />
              Analyzing...
            </span>
          ) : (
            'Analyze Keywords'
          )}
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Overall Score */}
      <div className="text-center">
        <div className="inline-flex items-center justify-center w-24 h-24 rounded-full bg-gradient-to-br from-primary-100 to-primary-200 dark:from-primary-900/50 dark:to-primary-800/50">
          <span className="text-3xl font-bold text-primary-600 dark:text-primary-400">
            {result.overall_score}
          </span>
        </div>
        <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
          Overall Keyword Score
        </p>
      </div>

      {/* Coverage Bars */}
      <div className="space-y-3">
        <CoverageBar
          label={`${result.detected_industry.charAt(0).toUpperCase() + result.detected_industry.slice(1)} Keywords`}
          score={result.industry_coverage}
          color="bg-blue-500"
        />
        {result.job_coverage !== null && result.job_coverage !== undefined && (
          <CoverageBar
            label="Job-Specific Keywords"
            score={result.job_coverage}
            color="bg-purple-500"
          />
        )}
      </div>

      {/* Keyword Cloud */}
      {Object.keys(result.found_keywords).length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3 text-center">
            Keywords Found in Your Resume
          </h3>
          <KeywordCloud keywords={result.found_keywords} density={result.keyword_density} />
        </div>
      )}

      {/* Missing Keywords */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Critical Missing */}
        {result.missing_critical.length > 0 && (
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
            <h4 className="font-medium text-red-800 dark:text-red-300 mb-2">
              Missing Critical Keywords
            </h4>
            <div className="flex flex-wrap gap-1">
              {result.missing_critical.map((kw, i) => (
                <span
                  key={i}
                  className="px-2 py-1 text-xs bg-red-100 text-red-700 dark:bg-red-900/50 dark:text-red-400 rounded-full"
                >
                  {kw}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Important Missing */}
        {result.missing_important.length > 0 && (
          <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
            <h4 className="font-medium text-amber-800 dark:text-amber-300 mb-2">
              Missing Important Keywords
            </h4>
            <div className="flex flex-wrap gap-1">
              {result.missing_important.slice(0, 10).map((kw, i) => (
                <span
                  key={i}
                  className="px-2 py-1 text-xs bg-amber-100 text-amber-700 dark:bg-amber-900/50 dark:text-amber-400 rounded-full"
                >
                  {kw}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Overused Keywords */}
      {result.overused_keywords.length > 0 && (
        <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
          <h4 className="font-medium text-gray-700 dark:text-gray-300 mb-2">
            Potentially Overused
          </h4>
          <p className="text-xs text-gray-500 dark:text-gray-400 mb-2">
            These keywords appear frequently - consider varying your language
          </p>
          <div className="flex flex-wrap gap-1">
            {result.overused_keywords.map((kw, i) => (
              <span
                key={i}
                className="px-2 py-1 text-xs bg-gray-200 text-gray-600 dark:bg-gray-700 dark:text-gray-400 rounded-full"
              >
                {kw}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Suggestions */}
      {result.suggestions.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
            Suggestions
          </h3>
          <div className="space-y-3">
            {result.suggestions.map((sugg, i) => (
              <div
                key={i}
                className="bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg p-4"
              >
                <div className="flex items-center gap-2 mb-2">
                  <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${
                    sugg.importance === 'critical'
                      ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                      : sugg.importance === 'important'
                      ? 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400'
                      : 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400'
                  }`}>
                    {sugg.importance}
                  </span>
                  <span className="font-medium text-gray-900 dark:text-white">
                    Add "{sugg.keyword}"
                  </span>
                  <span className="text-xs text-gray-500 dark:text-gray-400">
                    to {sugg.where_to_add}
                  </span>
                </div>
                {sugg.example_usage && (
                  <p className="text-sm text-gray-600 dark:text-gray-400 italic">
                    "{sugg.example_usage}"
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Analyze Again Button */}
      <div className="flex justify-center pt-4">
        <Button
          variant="secondary"
          onClick={() => setResult(null)}
        >
          Analyze Again
        </Button>
      </div>
    </div>
  );
}
