import { useState, useEffect } from 'react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { resume } from '../../services/api';

interface JobDescription {
  id: string;
  title?: string | null;
  company?: string | null;
  raw_text: string;
}

interface TailorForJobModalProps {
  isOpen: boolean;
  onClose: () => void;
  profileId: string;
  savedJobs: JobDescription[];
}

interface TailoredBullet {
  experience_title: string;
  company: string;
  original_bullet: string;
  tailored_bullet: string;
  keywords_added: string[];
}

interface ContentSuggestion {
  section: string;
  original_text?: string;
  suggested_text: string;
  reasoning: string;
}

interface TailorResult {
  overall_match_score: number;
  matched_skills: string[];
  skill_gaps: string[];
  transferable_skills: string[];
  content_suggestions: ContentSuggestion[];
  tailored_bullets: TailoredBullet[];
  priority_additions: string[];
  tailored_summary: string;
}

function MatchScoreBar({ score }: { score: number }) {
  const getColor = (s: number) => {
    if (s >= 80) return 'bg-green-500';
    if (s >= 60) return 'bg-yellow-500';
    if (s >= 40) return 'bg-orange-500';
    return 'bg-red-500';
  };

  return (
    <div className="space-y-2">
      <div className="flex justify-between text-sm">
        <span className="text-gray-600 dark:text-gray-400">Match Score</span>
        <span className="font-semibold text-gray-900 dark:text-white">{score}%</span>
      </div>
      <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
        <div
          className={`h-full ${getColor(score)} transition-all duration-500`}
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  );
}

function SkillTag({ skill, type }: { skill: string; type: 'matched' | 'gap' | 'transferable' }) {
  const styles = {
    matched: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    gap: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    transferable: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
  };

  return (
    <span className={`px-2 py-1 text-xs font-medium rounded-full ${styles[type]}`}>
      {skill}
    </span>
  );
}

export function TailorForJobModal({ isOpen, onClose, profileId, savedJobs }: TailorForJobModalProps) {
  const [activeTab, setActiveTab] = useState<'saved' | 'paste'>('saved');
  const [selectedJobId, setSelectedJobId] = useState<string>('');
  const [pastedJD, setPastedJD] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TailorResult | null>(null);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  useEffect(() => {
    if (isOpen) {
      // Reset state when modal opens
      setResult(null);
      setError(null);
      if (savedJobs.length > 0) {
        setActiveTab('saved');
      } else {
        setActiveTab('paste');
      }
    }
  }, [isOpen, savedJobs.length]);

  const handleAnalyze = async () => {
    if (activeTab === 'saved' && !selectedJobId) {
      setError('Please select a job to tailor your resume for.');
      return;
    }
    if (activeTab === 'paste' && pastedJD.length < 100) {
      setError('Please paste a job description (at least 100 characters).');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const data = await resume.tailor(profileId, {
        job_description_id: activeTab === 'saved' ? selectedJobId : undefined,
        job_description_text: activeTab === 'paste' ? pastedJD : undefined,
      });
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to tailor resume');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopyBullet = async (text: string, index: number) => {
    await navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const handleCopySummary = async () => {
    if (result?.tailored_summary) {
      await navigator.clipboard.writeText(result.tailored_summary);
      setCopiedIndex(-1);
      setTimeout(() => setCopiedIndex(null), 2000);
    }
  };

  const handleClose = () => {
    setResult(null);
    setError(null);
    setSelectedJobId('');
    setPastedJD('');
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Tailor Resume for Job" size="3xl">
      <div className="max-h-[70vh] overflow-y-auto">
        {!result ? (
          <div className="space-y-4">
            {/* Tab Selector */}
            <div className="flex border-b border-gray-200 dark:border-gray-700">
              <button
                onClick={() => setActiveTab('saved')}
                disabled={savedJobs.length === 0}
                className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'saved'
                    ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                    : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
                } ${savedJobs.length === 0 ? 'opacity-50 cursor-not-allowed' : ''}`}
              >
                Select Saved Job {savedJobs.length > 0 && `(${savedJobs.length})`}
              </button>
              <button
                onClick={() => setActiveTab('paste')}
                className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'paste'
                    ? 'border-primary-500 text-primary-600 dark:text-primary-400'
                    : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
                }`}
              >
                Paste Job Description
              </button>
            </div>

            {/* Tab Content */}
            {activeTab === 'saved' ? (
              <div className="space-y-3">
                <select
                  value={selectedJobId}
                  onChange={(e) => setSelectedJobId(e.target.value)}
                  className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
                >
                  <option value="">Select a job...</option>
                  {savedJobs.map((job) => (
                    <option key={job.id} value={job.id}>
                      {job.title || 'Untitled'} {job.company ? `at ${job.company}` : ''}
                    </option>
                  ))}
                </select>
                {selectedJobId && (
                  <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4 max-h-40 overflow-y-auto">
                    <p className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap">
                      {savedJobs.find(j => j.id === selectedJobId)?.raw_text?.slice(0, 500)}...
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <textarea
                value={pastedJD}
                onChange={(e) => setPastedJD(e.target.value)}
                placeholder="Paste the job description here..."
                className="w-full h-48 px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 resize-none"
              />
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
                'Analyze & Get Suggestions'
              )}
            </Button>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Match Score */}
            <MatchScoreBar score={result.overall_match_score} />

            {/* Skills Overview */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Matched Skills */}
              <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4">
                <h4 className="font-medium text-green-800 dark:text-green-300 mb-2">
                  Matched Skills ({result.matched_skills.length})
                </h4>
                <div className="flex flex-wrap gap-1">
                  {result.matched_skills.slice(0, 8).map((skill, i) => (
                    <SkillTag key={i} skill={skill} type="matched" />
                  ))}
                  {result.matched_skills.length > 8 && (
                    <span className="text-xs text-green-600 dark:text-green-400">
                      +{result.matched_skills.length - 8} more
                    </span>
                  )}
                </div>
              </div>

              {/* Skill Gaps */}
              <div className="bg-red-50 dark:bg-red-900/20 rounded-lg p-4">
                <h4 className="font-medium text-red-800 dark:text-red-300 mb-2">
                  Skill Gaps ({result.skill_gaps.length})
                </h4>
                <div className="flex flex-wrap gap-1">
                  {result.skill_gaps.slice(0, 8).map((skill, i) => (
                    <SkillTag key={i} skill={skill} type="gap" />
                  ))}
                  {result.skill_gaps.length > 8 && (
                    <span className="text-xs text-red-600 dark:text-red-400">
                      +{result.skill_gaps.length - 8} more
                    </span>
                  )}
                </div>
              </div>

              {/* Transferable Skills */}
              <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4">
                <h4 className="font-medium text-blue-800 dark:text-blue-300 mb-2">
                  Transferable ({result.transferable_skills.length})
                </h4>
                <div className="flex flex-wrap gap-1">
                  {result.transferable_skills.slice(0, 8).map((skill, i) => (
                    <SkillTag key={i} skill={skill} type="transferable" />
                  ))}
                </div>
              </div>
            </div>

            {/* Tailored Summary */}
            {result.tailored_summary && (
              <div className="bg-purple-50 dark:bg-purple-900/20 border border-purple-200 dark:border-purple-800 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="font-medium text-purple-800 dark:text-purple-300">Tailored Summary</h4>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={handleCopySummary}
                  >
                    {copiedIndex === -1 ? 'Copied!' : 'Copy'}
                  </Button>
                </div>
                <p className="text-sm text-purple-700 dark:text-purple-400">{result.tailored_summary}</p>
              </div>
            )}

            {/* Tailored Bullets */}
            {result.tailored_bullets.length > 0 && (
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
                  Tailored Bullet Points
                </h3>
                <div className="space-y-4">
                  {result.tailored_bullets.map((bullet, i) => (
                    <div key={i} className="bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                          {bullet.experience_title} {bullet.company && `at ${bullet.company}`}
                        </span>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => handleCopyBullet(bullet.tailored_bullet, i)}
                        >
                          {copiedIndex === i ? 'Copied!' : 'Copy'}
                        </Button>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <span className="text-xs text-gray-500 dark:text-gray-400 uppercase">Original</span>
                          <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{bullet.original_bullet}</p>
                        </div>
                        <div>
                          <span className="text-xs text-green-600 dark:text-green-400 uppercase">Tailored</span>
                          <p className="text-sm text-gray-900 dark:text-white mt-1">{bullet.tailored_bullet}</p>
                          {bullet.keywords_added.length > 0 && (
                            <div className="flex flex-wrap gap-1 mt-2">
                              {bullet.keywords_added.map((kw, j) => (
                                <span key={j} className="px-1.5 py-0.5 text-xs bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400 rounded">
                                  +{kw}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Priority Additions */}
            {result.priority_additions.length > 0 && (
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">Consider Adding</h3>
                <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                  {result.priority_additions.map((addition, i) => (
                    <li key={i}>{addition}</li>
                  ))}
                </ul>
              </div>
            )}

            {/* Back Button */}
            <div className="flex justify-center pt-4">
              <Button
                variant="secondary"
                onClick={() => setResult(null)}
              >
                Analyze Another Job
              </Button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
