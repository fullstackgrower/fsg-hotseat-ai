import { useState, useCallback, useRef, useMemo } from 'react';
import { Button, Card, Spinner } from '@/components/ui';
import type { EnhancedSkill, Achievement, SkillCategory, ProficiencyLevel } from '@shared/types/api';

interface ResumeData {
  name?: string;
  email?: string;
  extracted_skills: string[];
  enhanced_skills?: EnhancedSkill[];
  key_achievements?: Achievement[];
  detected_industry?: string | null;
  experience_level?: 'entry' | 'mid' | 'senior' | 'executive' | null;
}

interface ResumeUploadProps {
  onUpload: (file: File) => Promise<ResumeData>;
  onTextSubmit?: (text: string) => Promise<ResumeData>;
  isLoading?: boolean;
  uploadedData?: ResumeData | null;
  onClear?: () => void;
}

// Category display names and colors
const CATEGORY_CONFIG: Record<SkillCategory, { label: string; color: string }> = {
  programming: { label: 'Programming', color: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200' },
  data_science: { label: 'Data Science', color: 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200' },
  cloud_devops: { label: 'Cloud & DevOps', color: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200' },
  databases: { label: 'Databases', color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' },
  web_development: { label: 'Web Dev', color: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900 dark:text-cyan-200' },
  mobile: { label: 'Mobile', color: 'bg-pink-100 text-pink-800 dark:bg-pink-900 dark:text-pink-200' },
  security: { label: 'Security', color: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' },
  ai_ml: { label: 'AI/ML', color: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200' },
  sales: { label: 'Sales', color: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200' },
  marketing: { label: 'Marketing', color: 'bg-rose-100 text-rose-800 dark:bg-rose-900 dark:text-rose-200' },
  finance: { label: 'Finance', color: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200' },
  accounting: { label: 'Accounting', color: 'bg-lime-100 text-lime-800 dark:bg-lime-900 dark:text-lime-200' },
  project_management: { label: 'Project Mgmt', color: 'bg-teal-100 text-teal-800 dark:bg-teal-900 dark:text-teal-200' },
  business_analysis: { label: 'Business Analysis', color: 'bg-sky-100 text-sky-800 dark:bg-sky-900 dark:text-sky-200' },
  biology: { label: 'Biology', color: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' },
  chemistry: { label: 'Chemistry', color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200' },
  physics: { label: 'Physics', color: 'bg-violet-100 text-violet-800 dark:bg-violet-900 dark:text-violet-200' },
  research: { label: 'Research', color: 'bg-fuchsia-100 text-fuchsia-800 dark:bg-fuchsia-900 dark:text-fuchsia-200' },
  laboratory: { label: 'Laboratory', color: 'bg-stone-100 text-stone-800 dark:bg-stone-900 dark:text-stone-200' },
  clinical: { label: 'Clinical', color: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' },
  medical: { label: 'Medical', color: 'bg-rose-100 text-rose-800 dark:bg-rose-900 dark:text-rose-200' },
  pharmaceutical: { label: 'Pharma', color: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200' },
  design: { label: 'Design', color: 'bg-pink-100 text-pink-800 dark:bg-pink-900 dark:text-pink-200' },
  writing: { label: 'Writing', color: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200' },
  media: { label: 'Media', color: 'bg-violet-100 text-violet-800 dark:bg-violet-900 dark:text-violet-200' },
  communication: { label: 'Communication', color: 'bg-sky-100 text-sky-800 dark:bg-sky-900 dark:text-sky-200' },
  leadership: { label: 'Leadership', color: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900 dark:text-indigo-200' },
  analytical: { label: 'Analytical', color: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900 dark:text-cyan-200' },
  interpersonal: { label: 'Interpersonal', color: 'bg-teal-100 text-teal-800 dark:bg-teal-900 dark:text-teal-200' },
  tools: { label: 'Tools', color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200' },
  methodologies: { label: 'Methodologies', color: 'bg-slate-100 text-slate-800 dark:bg-slate-700 dark:text-slate-200' },
  certifications: { label: 'Certifications', color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200' },
  languages: { label: 'Languages', color: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200' },
  other: { label: 'Other', color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-200' },
};

const PROFICIENCY_ICONS: Record<ProficiencyLevel, string> = {
  beginner: '○',
  intermediate: '◐',
  advanced: '◕',
  expert: '●',
};

const PROFICIENCY_LABELS: Record<ProficiencyLevel, string> = {
  beginner: 'Beginner',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
  expert: 'Expert',
};

export function ResumeUpload({
  onUpload,
  onTextSubmit,
  isLoading = false,
  uploadedData,
  onClear,
}: ResumeUploadProps) {
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'upload' | 'paste'>('upload');
  const [pasteText, setPasteText] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback(
    async (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);

      const file = e.dataTransfer.files?.[0];
      if (file) {
        await processFile(file);
      }
    },
    [onUpload]
  );

  const processFile = async (file: File) => {
    // Validate file type
    const allowedTypes = ['text/plain', 'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
    if (!allowedTypes.includes(file.type) && !file.name.endsWith('.txt')) {
      setError('Please upload a text file (.txt), PDF, or Word document');
      return;
    }

    // Validate file size (max 5MB)
    if (file.size > 5 * 1024 * 1024) {
      setError('File size must be less than 5MB');
      return;
    }

    setError(null);
    try {
      await onUpload(file);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process resume');
    }
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await processFile(file);
    }
  };

  const handleTextSubmit = async () => {
    if (!onTextSubmit || pasteText.trim().length < 100) {
      setError('Please enter more resume content (at least 100 characters)');
      return;
    }

    setError(null);
    try {
      await onTextSubmit(pasteText.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to parse resume');
    }
  };

  const handleClear = () => {
    setPasteText('');
    setError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
    onClear?.();
  };

  // Group enhanced skills by category
  const skillsByCategory = useMemo(() => {
    if (!uploadedData?.enhanced_skills) return {};
    return uploadedData.enhanced_skills.reduce((acc, skill) => {
      const category = skill.category || 'other';
      if (!acc[category]) acc[category] = [];
      acc[category].push(skill);
      return acc;
    }, {} as Record<string, EnhancedSkill[]>);
  }, [uploadedData?.enhanced_skills]);

  const [showAllSkills, setShowAllSkills] = useState(false);
  const [showAchievements, setShowAchievements] = useState(false);

  // Show uploaded state
  if (uploadedData) {
    const hasEnhancedData = uploadedData.enhanced_skills && uploadedData.enhanced_skills.length > 0;
    const totalSkills = uploadedData.enhanced_skills?.length || uploadedData.extracted_skills.length;
    const categoryCount = Object.keys(skillsByCategory).length;

    return (
      <Card className="p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <h3 className="font-medium text-gray-900 dark:text-white">
              Resume Analyzed
            </h3>
            {uploadedData.experience_level && (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800 dark:bg-primary-900 dark:text-primary-200">
                {uploadedData.experience_level.charAt(0).toUpperCase() + uploadedData.experience_level.slice(1)} Level
              </span>
            )}
            {uploadedData.detected_industry && (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300">
                {uploadedData.detected_industry.charAt(0).toUpperCase() + uploadedData.detected_industry.slice(1)}
              </span>
            )}
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleClear}
          >
            Remove
          </Button>
        </div>

        <div className="space-y-3">
          {/* Contact info row */}
          <div className="flex flex-wrap gap-4 text-sm text-gray-600 dark:text-gray-300">
            {uploadedData.name && (
              <span><span className="font-medium">Name:</span> {uploadedData.name}</span>
            )}
            {uploadedData.email && (
              <span><span className="font-medium">Email:</span> {uploadedData.email}</span>
            )}
          </div>

          {/* Enhanced skills by category */}
          {hasEnhancedData ? (
            <div>
              <div className="flex items-center justify-between mb-2">
                <p className="text-sm font-medium text-gray-700 dark:text-gray-300">
                  Skills Detected: <span className="text-primary-600 dark:text-primary-400">{totalSkills}</span> across <span className="text-primary-600 dark:text-primary-400">{categoryCount}</span> categories
                </p>
                <button
                  onClick={() => setShowAllSkills(!showAllSkills)}
                  className="text-xs text-primary-600 dark:text-primary-400 hover:underline"
                >
                  {showAllSkills ? 'Show less' : 'Show all'}
                </button>
              </div>

              <div className="space-y-2">
                {Object.entries(skillsByCategory)
                  .slice(0, showAllSkills ? undefined : 3)
                  .map(([category, skills]) => {
                    const config = CATEGORY_CONFIG[category as SkillCategory] || CATEGORY_CONFIG.other;
                    return (
                      <div key={category} className="flex flex-wrap items-center gap-1">
                        <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${config.color}`}>
                          {config.label}
                        </span>
                        {skills.slice(0, showAllSkills ? undefined : 4).map((skill) => (
                          <span
                            key={skill.name}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs bg-gray-50 text-gray-700 dark:bg-gray-800 dark:text-gray-300 border border-gray-200 dark:border-gray-600"
                            title={`${skill.name} - ${PROFICIENCY_LABELS[skill.proficiency]}${skill.years_experience ? ` (${skill.years_experience}+ yrs)` : ''}`}
                          >
                            <span className="opacity-60">{PROFICIENCY_ICONS[skill.proficiency]}</span>
                            {skill.name}
                          </span>
                        ))}
                        {!showAllSkills && skills.length > 4 && (
                          <span className="text-xs text-gray-500">+{skills.length - 4}</span>
                        )}
                      </div>
                    );
                  })}
                {!showAllSkills && Object.keys(skillsByCategory).length > 3 && (
                  <p className="text-xs text-gray-500">
                    +{Object.keys(skillsByCategory).length - 3} more categories
                  </p>
                )}
              </div>

              {/* Proficiency legend */}
              <div className="mt-2 flex items-center gap-3 text-xs text-gray-500">
                <span>Proficiency:</span>
                {Object.entries(PROFICIENCY_ICONS).map(([level, icon]) => (
                  <span key={level} className="flex items-center gap-0.5">
                    <span>{icon}</span>
                    <span className="capitalize">{level}</span>
                  </span>
                ))}
              </div>
            </div>
          ) : (
            /* Fallback to legacy skills display */
            uploadedData.extracted_skills.length > 0 && (
              <div>
                <p className="text-sm font-medium text-gray-600 dark:text-gray-300 mb-1">
                  Extracted Skills:
                </p>
                <div className="flex flex-wrap gap-1">
                  {uploadedData.extracted_skills.slice(0, 8).map((skill) => (
                    <span
                      key={skill}
                      className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300"
                    >
                      {skill}
                    </span>
                  ))}
                  {uploadedData.extracted_skills.length > 8 && (
                    <span className="text-xs text-gray-500">
                      +{uploadedData.extracted_skills.length - 8} more
                    </span>
                  )}
                </div>
              </div>
            )
          )}

          {/* Key achievements */}
          {uploadedData.key_achievements && uploadedData.key_achievements.length > 0 && (
            <div>
              <button
                onClick={() => setShowAchievements(!showAchievements)}
                className="flex items-center gap-1 text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-600 dark:hover:text-primary-400"
              >
                <span>Key Achievements ({uploadedData.key_achievements.length})</span>
                <svg className={`w-4 h-4 transition-transform ${showAchievements ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>
              {showAchievements && (
                <ul className="mt-2 space-y-1">
                  {uploadedData.key_achievements.slice(0, 5).map((achievement, idx) => (
                    <li key={idx} className="text-xs text-gray-600 dark:text-gray-400 pl-3 border-l-2 border-primary-200 dark:border-primary-700">
                      <span className="font-medium text-primary-600 dark:text-primary-400 capitalize">{achievement.action_verb}</span>
                      {achievement.impact_metrics && (
                        <span className="ml-1 text-green-600 dark:text-green-400">({achievement.impact_metrics})</span>
                      )}
                      <span className="block mt-0.5 line-clamp-2">{achievement.text}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div className="mt-3 flex items-center text-sm text-green-600 dark:text-green-400">
          <svg className="w-4 h-4 mr-1" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          Resume analyzed successfully
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">
          Resume (Optional)
        </h3>
        <div className="flex items-center rounded-lg border border-gray-300 dark:border-gray-600 overflow-hidden">
          <button
            type="button"
            onClick={() => setMode('upload')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors ${
              mode === 'upload'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'
            }`}
          >
            Upload File
          </button>
          <button
            type="button"
            onClick={() => setMode('paste')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors border-l border-gray-300 dark:border-gray-600 ${
              mode === 'paste'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'
            }`}
          >
            Paste Text
          </button>
        </div>
      </div>

      <p className="text-sm text-gray-500 dark:text-gray-400">
        Upload your resume to get personalized questions based on your experience.
      </p>

      {mode === 'upload' ? (
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`
            relative border-2 border-dashed rounded-lg p-6 text-center transition-colors
            ${dragActive
              ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
              : 'border-gray-300 dark:border-gray-600 hover:border-gray-400'
            }
            ${isLoading ? 'opacity-50 pointer-events-none' : ''}
          `}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".txt,.pdf,.doc,.docx"
            onChange={handleFileSelect}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            disabled={isLoading}
          />

          {isLoading ? (
            <div className="flex flex-col items-center">
              <Spinner size="md" />
              <p className="mt-2 text-sm text-gray-500">Processing resume...</p>
            </div>
          ) : (
            <>
              <svg
                className="mx-auto h-12 w-12 text-gray-400"
                stroke="currentColor"
                fill="none"
                viewBox="0 0 48 48"
              >
                <path
                  d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
                <span className="font-medium text-primary-600 dark:text-primary-400">
                  Click to upload
                </span>{' '}
                or drag and drop
              </p>
              <p className="mt-1 text-xs text-gray-500">
                TXT, PDF, DOC up to 5MB
              </p>
            </>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <textarea
            value={pasteText}
            onChange={(e) => {
              setPasteText(e.target.value);
              setError(null);
            }}
            placeholder="Paste your resume text here..."
            rows={6}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg resize-none bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500"
            disabled={isLoading}
          />
          <div className="flex justify-end">
            <Button
              onClick={handleTextSubmit}
              disabled={pasteText.trim().length < 50 || isLoading}
              isLoading={isLoading}
              size="sm"
            >
              Parse Resume
            </Button>
          </div>
        </div>
      )}

      {error && (
        <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
      )}
    </div>
  );
}
