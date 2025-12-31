import { useState } from 'react';
import { Button } from '../../ui/Button';
import { resume, resumeVersions } from '../../../services/api';

interface ATSOptimizationPanelProps {
  profileId: string;
  onVersionSaved?: () => void;
}

interface ATSIssue {
  category: string;
  severity: 'high' | 'medium' | 'low';
  description: string;
  suggestion: string;
  line_reference?: string;
}

interface ATSResult {
  ats_score: number;
  issues: ATSIssue[];
  format_warnings: string[];
  keyword_coverage: number;
  positive_findings: string[];
  optimized_text?: string;
  saved_version_id?: string;
}

function ScoreGauge({ score }: { score: number }) {
  const getColor = (s: number) => {
    if (s >= 80) return 'text-green-500';
    if (s >= 60) return 'text-yellow-500';
    if (s >= 40) return 'text-orange-500';
    return 'text-red-500';
  };

  const getBgColor = (s: number) => {
    if (s >= 80) return 'stroke-green-500';
    if (s >= 60) return 'stroke-yellow-500';
    if (s >= 40) return 'stroke-orange-500';
    return 'stroke-red-500';
  };

  const circumference = 2 * Math.PI * 45;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="relative w-32 h-32">
      <svg className="transform -rotate-90 w-32 h-32">
        <circle
          cx="64"
          cy="64"
          r="45"
          fill="none"
          strokeWidth="10"
          className="stroke-gray-200 dark:stroke-gray-700"
        />
        <circle
          cx="64"
          cy="64"
          r="45"
          fill="none"
          strokeWidth="10"
          strokeLinecap="round"
          className={getBgColor(score)}
          style={{
            strokeDasharray: circumference,
            strokeDashoffset,
            transition: 'stroke-dashoffset 0.5s ease-in-out',
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`text-3xl font-bold ${getColor(score)}`}>{score}</span>
        <span className="text-xs text-gray-500 dark:text-gray-400">ATS Score</span>
      </div>
    </div>
  );
}

function SeverityBadge({ severity }: { severity: 'high' | 'medium' | 'low' }) {
  const styles = {
    high: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    medium: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
    low: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
  };

  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${styles[severity]}`}>
      {severity}
    </span>
  );
}

export function ATSOptimizationPanel({ profileId, onVersionSaved }: ATSOptimizationPanelProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [isOptimizing, setIsOptimizing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ATSResult | null>(null);
  const [showOptimized, setShowOptimized] = useState(false);
  const [copied, setCopied] = useState(false);
  const [savedVersionId, setSavedVersionId] = useState<string | null>(null);

  const handleAnalyze = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await resume.atsAnalyze(profileId, { generate_optimized: false });
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to analyze resume');
    } finally {
      setIsLoading(false);
    }
  };

  const handleGenerateOptimized = async () => {
    setIsOptimizing(true);
    setError(null);

    try {
      const data = await resume.atsAnalyze(profileId, { generate_optimized: true });
      setResult(data);
      if (data.optimized_text) {
        setShowOptimized(true);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to generate optimized resume');
    } finally {
      setIsOptimizing(false);
    }
  };

  const handleSaveAsVersion = async () => {
    if (!result?.optimized_text) return;

    setIsSaving(true);
    setError(null);

    try {
      const version = await resumeVersions.create(profileId, {
        name: `ATS Optimized - ${new Date().toLocaleDateString()}`,
        text: result.optimized_text,
        source: 'ats_optimized',
        set_as_default: false,
      });
      setSavedVersionId(version.id);
      onVersionSaved?.();
    } catch (err: any) {
      setError(err.message || 'Failed to save as version');
    } finally {
      setIsSaving(false);
    }
  };

  const handleCopy = async () => {
    if (result?.optimized_text) {
      await navigator.clipboard.writeText(result.optimized_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const groupedIssues = result?.issues.reduce((acc, issue) => {
    const key = issue.severity;
    if (!acc[key]) acc[key] = [];
    acc[key].push(issue);
    return acc;
  }, {} as Record<string, ATSIssue[]>) || {};

  if (!result) {
    return (
      <div className="space-y-4">
        <div className="text-center py-8">
          <div className="w-16 h-16 mx-auto mb-4 bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">ATS Optimization</h3>
          <p className="text-gray-500 dark:text-gray-400 mb-6">
            Check your resume's compatibility with Applicant Tracking Systems and get an ATS-optimized version.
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
              'Check ATS Compatibility'
            )}
          </Button>
        </div>
      </div>
    );
  }

  if (showOptimized && result.optimized_text) {
    return (
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Optimized Resume</h3>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setShowOptimized(false)}
            >
              View Issues
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleCopy}
            >
              {copied ? 'Copied!' : 'Copy to Clipboard'}
            </Button>
          </div>
        </div>
        <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 max-h-96 overflow-y-auto">
          <pre className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap font-mono">
            {result.optimized_text}
          </pre>
        </div>

        {/* Save as Version */}
        <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-medium text-blue-800 dark:text-blue-300">Save as New Version</h4>
              <p className="text-sm text-blue-600 dark:text-blue-400">
                Save this optimized resume as a new version in your library
              </p>
            </div>
            {savedVersionId ? (
              <span className="px-3 py-1 bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400 rounded-full text-sm font-medium">
                Saved!
              </span>
            ) : (
              <Button
                variant="primary"
                size="sm"
                onClick={handleSaveAsVersion}
                disabled={isSaving}
              >
                {isSaving ? 'Saving...' : 'Save as Version'}
              </Button>
            )}
          </div>
        </div>

        <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
          Review the optimized version and copy the parts that work for your resume.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Score Display */}
      <div className="flex items-center justify-center gap-8">
        <ScoreGauge score={result.ats_score} />
        <div className="text-left">
          <p className="text-gray-700 dark:text-gray-300">
            Keyword Coverage: <span className="font-semibold">{result.keyword_coverage}%</span>
          </p>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {result.issues.length} issue{result.issues.length !== 1 ? 's' : ''} found
          </p>
        </div>
      </div>

      {/* Positive Findings */}
      {result.positive_findings.length > 0 && (
        <div className="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4">
          <h3 className="font-medium text-green-800 dark:text-green-300 mb-2">What's working well</h3>
          <ul className="list-disc list-inside text-sm text-green-700 dark:text-green-400 space-y-1">
            {result.positive_findings.map((finding, i) => (
              <li key={i}>{finding}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Issues by Severity */}
      {(['high', 'medium', 'low'] as const).map((severity) => {
        const issues = groupedIssues[severity] || [];
        if (issues.length === 0) return null;

        return (
          <div key={severity}>
            <h3 className="flex items-center gap-2 font-medium text-gray-900 dark:text-white mb-3">
              <SeverityBadge severity={severity} />
              <span>{severity === 'high' ? 'Critical' : severity === 'medium' ? 'Important' : 'Minor'} Issues</span>
              <span className="text-gray-400">({issues.length})</span>
            </h3>
            <div className="space-y-3">
              {issues.map((issue, i) => (
                <div
                  key={i}
                  className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 border-l-4"
                  style={{
                    borderLeftColor: severity === 'high' ? '#ef4444' : severity === 'medium' ? '#eab308' : '#3b82f6',
                  }}
                >
                  <p className="text-gray-900 dark:text-white font-medium">{issue.description}</p>
                  <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    <span className="font-medium">Fix:</span> {issue.suggestion}
                  </p>
                  {issue.line_reference && (
                    <p className="text-xs text-gray-400 dark:text-gray-500 mt-2 font-mono">
                      "{issue.line_reference}"
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        );
      })}

      {/* Format Warnings */}
      {result.format_warnings.length > 0 && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4">
          <h3 className="font-medium text-yellow-800 dark:text-yellow-300 mb-2">Format Warnings</h3>
          <ul className="list-disc list-inside text-sm text-yellow-700 dark:text-yellow-400 space-y-1">
            {result.format_warnings.map((warning, i) => (
              <li key={i}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Generate Optimized Button */}
      <div className="flex justify-center gap-3 pt-4">
        <Button variant="secondary" onClick={() => setResult(null)}>
          Analyze Again
        </Button>
        <Button
          onClick={handleGenerateOptimized}
          disabled={isOptimizing}
          variant="primary"
        >
          {isOptimizing ? (
            <span className="flex items-center gap-2">
              <span className="animate-spin h-4 w-4 border-2 border-current border-t-transparent rounded-full" />
              Generating...
            </span>
          ) : (
            'Generate Optimized Version'
          )}
        </Button>
      </div>
    </div>
  );
}
