import { useEffect, useState, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { sessions, targetRoles, llmModels } from '@/services/api';
import { useProfileStore, useSessionStore } from '@/services/store';
import { InterviewModeSelector } from '@/components/session/InterviewModeSelector';
import { DurationSelector } from '@/components/session/DurationSelector';
import { DeviceSelector } from '@/components/session/DeviceSelector';
import { JobSelector } from '@/components/setup';
import { Button, Card, Modal } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import type {
  InterviewerPersona,
  JobDescription,
  GroupedTargetRoles,
  InterviewMode,
  GradingScale,
} from '../../shared/types/api';

type GapQuestionTone = 'growth' | 'situational' | 'skip';
type QuestionDistribution = 'balanced' | 'match_heavy' | 'resume_heavy';

// Question type weights configuration
interface QuestionTypeWeights {
  behavioral: number;
  technical: number;
  situational: number;
  experience: number;
  cultural_fit: number;
  problem_solving: number;
}

const DEFAULT_QUESTION_WEIGHTS: QuestionTypeWeights = {
  behavioral: 25,
  technical: 25,
  situational: 20,
  experience: 20,
  cultural_fit: 10,
  problem_solving: 0,
};

// Industry-specific default weights (must match backend ROLE_CATEGORIES)
const INDUSTRY_WEIGHTS: Record<string, QuestionTypeWeights> = {
  // Engineering: Technical depth + problem solving are key
  'Engineering': { behavioral: 15, technical: 35, situational: 10, experience: 15, cultural_fit: 0, problem_solving: 25 },
  // Product: Balanced with emphasis on problem solving and behavioral
  'Product': { behavioral: 25, technical: 10, situational: 20, experience: 20, cultural_fit: 5, problem_solving: 20 },
  // Design: Portfolio/experience heavy, plus behavioral for collaboration
  'Design': { behavioral: 20, technical: 15, situational: 15, experience: 35, cultural_fit: 10, problem_solving: 5 },
  // Data & Analytics: Technical + problem solving for analytical roles
  'Data & Analytics': { behavioral: 15, technical: 35, situational: 10, experience: 15, cultural_fit: 0, problem_solving: 25 },
  // Operations: Situational and behavioral for coordination roles
  'Operations': { behavioral: 25, technical: 10, situational: 25, experience: 20, cultural_fit: 5, problem_solving: 15 },
  // Leadership: Behavioral and situational for people management
  'Leadership': { behavioral: 30, technical: 5, situational: 25, experience: 25, cultural_fit: 10, problem_solving: 5 },
  // Sales & Marketing: Behavioral and experience for results-driven roles
  'Sales & Marketing': { behavioral: 30, technical: 10, situational: 25, experience: 25, cultural_fit: 10, problem_solving: 0 },
  // Finance: Technical and problem solving for analytical accuracy
  'Finance': { behavioral: 15, technical: 30, situational: 20, experience: 15, cultural_fit: 0, problem_solving: 20 },
  // Healthcare: Situational and behavioral for patient care
  'Healthcare': { behavioral: 25, technical: 20, situational: 30, experience: 15, cultural_fit: 10, problem_solving: 0 },
  // Retail: Customer service and situational scenarios
  'Retail': { behavioral: 30, technical: 10, situational: 30, experience: 15, cultural_fit: 15, problem_solving: 0 },
  // Hospitality: Guest service and conflict resolution
  'Hospitality': { behavioral: 30, technical: 5, situational: 35, experience: 15, cultural_fit: 15, problem_solving: 0 },
  // Legal: Technical legal knowledge and situational reasoning
  'Legal': { behavioral: 15, technical: 25, situational: 25, experience: 20, cultural_fit: 5, problem_solving: 10 },
  // Human Resources: People skills and behavioral assessment
  'Human Resources': { behavioral: 35, technical: 10, situational: 25, experience: 15, cultural_fit: 15, problem_solving: 0 },
};

export default function SessionConfigPage() {
  const navigate = useNavigate();
  const { profileId } = useParams<{ profileId: string }>();
  const { currentProfile } = useProfileStore();
  const { setCurrentSession } = useSessionStore();

  // Interview mode state
  const [interviewMode, setInterviewMode] = useState<InterviewMode>('quick_start');
  const [selectedPersona, setSelectedPersona] = useState<InterviewerPersona | null>(null);
  const [_personaList, setPersonaList] = useState<InterviewerPersona[]>([]);

  // Session config state
  const [duration, setDuration] = useState(30);
  const [videoEnabled, setVideoEnabled] = useState(true);
  const [showDevices, setShowDevices] = useState(false);
  const [audioInputId, setAudioInputId] = useState<string>();
  const [audioOutputId, setAudioOutputId] = useState<string>();
  const [videoInputId, setVideoInputId] = useState<string>();
  const [gradingScale, setGradingScale] = useState<GradingScale>('normal');
  const [showGradingConfig, setShowGradingConfig] = useState(false);

  // Job description state
  const [selectedJob, setSelectedJob] = useState<JobDescription | null>(null);

  // Question generation config
  const [gapQuestionTone, setGapQuestionTone] = useState<GapQuestionTone>('growth');
  const [questionDistribution, setQuestionDistribution] = useState<QuestionDistribution>('balanced');
  const [showQuestionConfig, setShowQuestionConfig] = useState(false);

  // Question type weights
  const [questionWeights, setQuestionWeights] = useState<QuestionTypeWeights>(DEFAULT_QUESTION_WEIGHTS);
  const [showWeightsConfig, setShowWeightsConfig] = useState(false);
  const [weightsModified, setWeightsModified] = useState(false);

  // Target role state
  const [groupedRoles, setGroupedRoles] = useState<GroupedTargetRoles | null>(null);
  const [selectedTargetRole, setSelectedTargetRole] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [targetRolesLoading, setTargetRolesLoading] = useState(false);

  // Resume toggle
  const [includeResume, setIncludeResume] = useState(true);

  // Loading state
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // LLM availability check
  const [showLLMModal, setShowLLMModal] = useState(false);
  const [isDownloadingLLM, setIsDownloadingLLM] = useState(false);
  const [llmDownloadProgress, setLLMDownloadProgress] = useState<string>('');

  // Initialize from profile preferences
  useEffect(() => {
    if (currentProfile?.preferences?.default_grading_scale) {
      setGradingScale(currentProfile.preferences.default_grading_scale);
    }
  }, [currentProfile]);

  // Load target roles on mount
  useEffect(() => {
    loadTargetRoles();
  }, []);

  // Update question weights when category changes (only if user hasn't manually modified)
  useEffect(() => {
    if (!weightsModified && selectedCategory) {
      const industryWeights = INDUSTRY_WEIGHTS[selectedCategory];
      if (industryWeights) {
        setQuestionWeights(industryWeights);
      }
    }
  }, [selectedCategory, weightsModified]);

  async function loadTargetRoles() {
    try {
      setTargetRolesLoading(true);
      const data = await targetRoles.listGrouped();
      setGroupedRoles(data);
    } catch (err) {
      console.error('Failed to load target roles:', err);
    } finally {
      setTargetRolesLoading(false);
    }
  }


  const handleJobSelect = useCallback((job: JobDescription | null) => {
    setSelectedJob(job);
  }, []);

  async function handleStartSession() {
    if (!selectedPersona) {
      setError('Please select an interviewer');
      return;
    }

    try {
      setIsStarting(true);
      setError(null);

      // Check if an LLM is available
      const models = await llmModels.list();
      const availableModel = models.find(m => m.available);
      if (!availableModel) {
        setIsStarting(false);
        setShowLLMModal(true);
        return;
      }

      // For random mode, generate random settings
      let finalGapTone = gapQuestionTone;
      let finalDistribution = questionDistribution;
      let finalTargetRole = selectedTargetRole;

      if (interviewMode === 'random') {
        // Random gap question tone
        const gapTones: Array<'growth' | 'situational' | 'skip'> = ['growth', 'situational', 'skip'];
        finalGapTone = gapTones[Math.floor(Math.random() * gapTones.length)];

        // Random question distribution
        const distributions: Array<'balanced' | 'match_heavy' | 'resume_heavy'> = ['balanced', 'match_heavy', 'resume_heavy'];
        finalDistribution = distributions[Math.floor(Math.random() * distributions.length)];

        // Random target role (if we have grouped roles loaded)
        if (groupedRoles) {
          const allRoles = Object.values(groupedRoles.roles_by_category).flat();
          if (allRoles.length > 0) {
            const randomRole = allRoles[Math.floor(Math.random() * allRoles.length)];
            finalTargetRole = randomRole.id;
          }
        }
      }

      const session = await sessions.create(profileId!, {
        persona_id: selectedPersona.id,
        duration_minutes: duration,
        video_enabled: videoEnabled,
        job_description_id: selectedJob?.id,
        interview_mode: interviewMode,
        gap_question_tone: finalGapTone,
        question_distribution: finalDistribution,
        target_role: finalTargetRole || undefined,
        grading_scale: gradingScale,
        include_resume: includeResume,
        question_type_weights: weightsModified ? questionWeights : undefined,
      });

      setCurrentSession(session);
      navigate(`/profiles/${profileId}/session/${session.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start session');
    } finally {
      setIsStarting(false);
    }
  }

  // Generate button text based on mode and selected job
  const getStartButtonText = () => {
    if (interviewMode === 'random') {
      return 'Start Mystery Interview';
    }
    if (!selectedJob) return 'Interview Preparation';
    const title = selectedJob.title || 'Selected Job';
    const company = selectedJob.company ? ` @ ${selectedJob.company}` : '';
    return `Prepare Interview: ${title}${company}`;
  };

  // Handle LLM download
  const handleDownloadLLM = async (modelId: string) => {
    try {
      setIsDownloadingLLM(true);
      setLLMDownloadProgress('Starting download...');

      // Start the pull
      await llmModels.pull(modelId);

      // Poll for completion
      const startTime = Date.now();
      for (let i = 0; i < 600; i++) { // 10 minute timeout
        await new Promise(r => setTimeout(r, 2000));

        const models = await llmModels.list();
        const model = models.find(m => m.id === modelId);

        if (model?.available) {
          setLLMDownloadProgress('Download complete!');
          setShowLLMModal(false);
          setIsDownloadingLLM(false);
          // Now try to start the session again
          handleStartSession();
          return;
        }

        const elapsed = Math.floor((Date.now() - startTime) / 1000);
        const mins = Math.floor(elapsed / 60);
        const secs = elapsed % 60;
        setLLMDownloadProgress(`Downloading... (${mins}m ${secs}s elapsed)`);
      }

      throw new Error('Download timed out');
    } catch (err) {
      setLLMDownloadProgress(`Error: ${err instanceof Error ? err.message : 'Download failed'}`);
      setIsDownloadingLLM(false);
    }
  };

  return (
    <PageContainer
      title="Configure Your Interview"
      subtitle={currentProfile ? `Welcome, ${currentProfile.name}! Set up your practice session.` : undefined}
      backTo="/"
      backLabel="Back to Profiles"
      footerActions={
        <>
          <Button
            variant="secondary"
            onClick={() => navigate(`/profiles/${profileId}/history`)}
          >
            View History
          </Button>
          <Button
            onClick={handleStartSession}
            disabled={isStarting || !selectedPersona}
            isLoading={isStarting}
          >
            {getStartButtonText()}
          </Button>
        </>
      }
    >
      <div className="space-y-6">
        {/* Interview Settings */}
        <Card padding="lg">
          <div className="space-y-8">
            {/* Interview Mode Selection */}
            <InterviewModeSelector
              profileId={profileId!}
              selectedMode={interviewMode}
              onModeChange={setInterviewMode}
              selectedPersona={selectedPersona}
              onPersonaSelect={setSelectedPersona}
              onPersonaCreated={(persona) => {
                setPersonaList((prev) => [...prev, persona]);
              }}
            />

            <hr className="border-gray-200 dark:border-gray-700" />

            {/* Target Section - Two Column Layout (hidden in random mode) */}
            {interviewMode !== 'random' && (
              <div>
                <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4">
                  Interview Target
                </h3>
                <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">
                  Choose a typical role OR select a job description for tailored questions
                </p>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Left Column: Typical Role */}
                  <div className="space-y-4">
                    <div className="flex items-center gap-2 mb-3">
                      <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                      </svg>
                      <span className="font-medium text-gray-900 dark:text-white">Typical Role</span>
                    </div>

                    {/* Category Selection Dropdown */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Industry / Category
                      </label>
                      {targetRolesLoading ? (
                        <div className="flex items-center justify-center py-4">
                          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-500"></div>
                        </div>
                      ) : groupedRoles ? (
                        <select
                          value={selectedCategory || ''}
                          onChange={(e) => {
                            const value = e.target.value || null;
                            setSelectedCategory(value);
                            setSelectedTargetRole(null);
                            if (value) {
                              setSelectedJob(null);
                            }
                          }}
                          className={`w-full px-4 py-2.5 rounded-lg transition-all ${
                            selectedCategory
                              ? 'border-2 border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-900 dark:text-primary-100'
                              : 'border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white'
                          } focus:ring-2 focus:ring-primary-500 focus:border-primary-500`}
                        >
                          <option value="">General Practice</option>
                          {groupedRoles.categories.map((category) => (
                            <option key={category} value={category}>
                              {category}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <p className="text-sm text-gray-500">Failed to load categories</p>
                      )}
                    </div>

                    {/* Role Selection Dropdown */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                        Role
                      </label>
                      <select
                        value={selectedTargetRole || ''}
                        onChange={(e) => {
                          const value = e.target.value || null;
                          setSelectedTargetRole(value);
                          if (value) {
                            setSelectedJob(null);
                          }
                        }}
                        disabled={!selectedCategory}
                        className={`w-full px-4 py-2.5 rounded-lg transition-all ${
                          selectedTargetRole
                            ? 'border-2 border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-900 dark:text-primary-100'
                            : 'border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white'
                        } focus:ring-2 focus:ring-primary-500 focus:border-primary-500 disabled:opacity-50 disabled:cursor-not-allowed`}
                      >
                        <option value="">
                          {selectedCategory ? 'Select a role...' : 'Select a category first'}
                        </option>
                        {selectedCategory && groupedRoles?.roles_by_category[selectedCategory]?.map((role) => (
                          <option key={role.id} value={role.id}>
                            {role.name}
                          </option>
                        ))}
                      </select>
                      {selectedTargetRole && groupedRoles && (
                        <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
                          {Object.values(groupedRoles.roles_by_category)
                            .flat()
                            .find(r => r.id === selectedTargetRole)?.description}
                        </p>
                      )}
                    </div>
                  </div>

                  {/* Divider for mobile */}
                  <div className="lg:hidden flex items-center gap-4">
                    <hr className="flex-1 border-gray-200 dark:border-gray-700" />
                    <span className="text-sm text-gray-400 dark:text-gray-500">OR</span>
                    <hr className="flex-1 border-gray-200 dark:border-gray-700" />
                  </div>

                  {/* Right Column: Job Description */}
                  <div className="space-y-4 lg:border-l lg:border-gray-200 lg:dark:border-gray-700 lg:pl-6">
                    <div className="flex items-center gap-2 mb-3">
                      <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                      <span className="font-medium text-gray-900 dark:text-white">Job Description</span>
                    </div>

                    {/* Job Selector */}
                    <JobSelector
                      profileId={profileId!}
                      selectedJobId={selectedJob?.id || null}
                      onSelect={(job) => {
                        handleJobSelect(job);
                        // Clear role selection when selecting a job
                        if (job) {
                          setSelectedCategory(null);
                          setSelectedTargetRole(null);
                        }
                      }}
                    />

                    {/* Resume Toggle */}
                    <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                      <div>
                        <h4 className="font-medium text-gray-900 dark:text-white text-sm">
                          Include Resume
                        </h4>
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                          Tailor questions based on your experience
                        </p>
                      </div>
                      <button
                        type="button"
                        role="switch"
                        aria-checked={includeResume}
                        onClick={() => setIncludeResume(!includeResume)}
                        className={`
                          relative w-10 h-5 rounded-full transition-colors flex-shrink-0
                          ${includeResume ? 'bg-primary-500' : 'bg-gray-300 dark:bg-gray-600'}
                        `}
                      >
                        <span
                          className={`
                            absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow
                            transform transition-transform
                            ${includeResume ? 'translate-x-5' : 'translate-x-0'}
                          `}
                        />
                      </button>
                    </div>

                    {/* Selection Summary */}
                    {selectedJob && (
                      <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                        <p className="text-sm text-blue-700 dark:text-blue-300 flex items-center gap-2">
                          <svg className="w-4 h-4 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                          </svg>
                          Questions will be tailored for "{selectedJob.title}"
                        </p>
                      </div>
                    )}
                  </div>
                </div>

                {/* Selection indicator for typical role */}
                {selectedTargetRole && groupedRoles && !selectedJob && (
                  <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
                    <p className="text-sm text-green-700 dark:text-green-300 flex items-center gap-2">
                      <svg className="w-4 h-4 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      Practicing for: {Object.values(groupedRoles.roles_by_category)
                        .flat()
                        .find(r => r.id === selectedTargetRole)?.name || selectedTargetRole}
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Random mode info */}
            {interviewMode === 'random' && (
              <div className="p-4 bg-purple-50 dark:bg-purple-900/20 rounded-lg">
                <p className="text-sm text-purple-700 dark:text-purple-300 flex items-center gap-2">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Mystery mode: Role and questions will be randomly selected for you!
                </p>
              </div>
            )}

            <hr className="border-gray-200 dark:border-gray-700" />

            {/* Duration Selection */}
            <DurationSelector
              value={duration}
              onChange={setDuration}
            />

            {/* Question Generation Settings (expandable) - hidden in random mode */}
            {interviewMode !== 'random' && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowQuestionConfig(!showQuestionConfig)}
                  className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg border-2 border-transparent hover:border-gray-300 dark:hover:border-gray-600 transition-all"
                >
                  <div className="flex items-center gap-3">
                    <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-medium text-gray-900 dark:text-white">
                          Question Style
                        </span>
                        <span className="text-sm font-medium px-2 py-0.5 rounded bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300">
                          {gapQuestionTone === 'growth' ? 'Growth-oriented' : gapQuestionTone === 'situational' ? 'Situational' : 'Strengths only'}
                        </span>
                        <span className="text-sm font-medium px-2 py-0.5 rounded bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300">
                          {questionDistribution === 'balanced' ? 'Balanced' : questionDistribution === 'match_heavy' ? 'Verify Skills' : 'Explore Experience'}
                        </span>
                      </div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        Customize how interview questions are generated
                      </p>
                    </div>
                  </div>
                  <svg
                    className={`w-5 h-5 text-gray-400 transform transition-transform flex-shrink-0 ${showQuestionConfig ? 'rotate-180' : ''}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {showQuestionConfig && (
                  <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg space-y-6">
                    {/* Gap Assessment Approach */}
                    <div>
                      <h4 className="font-medium text-gray-900 dark:text-white mb-2">
                        Gap Assessment Approach
                      </h4>
                      <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
                        How should questions address skills you may be missing?
                      </p>
                      <div className="space-y-2">
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${gapQuestionTone === 'growth'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="gapTone"
                            value="growth"
                            checked={gapQuestionTone === 'growth'}
                            onChange={() => setGapQuestionTone('growth')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Growth-oriented</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              "How would you approach learning [skill]?"
                            </p>
                          </div>
                        </label>
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${gapQuestionTone === 'situational'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="gapTone"
                            value="situational"
                            checked={gapQuestionTone === 'situational'}
                            onChange={() => setGapQuestionTone('situational')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Situational</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              "If you needed to use [skill] tomorrow, what would you do?"
                            </p>
                          </div>
                        </label>
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${gapQuestionTone === 'skip'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="gapTone"
                            value="skip"
                            checked={gapQuestionTone === 'skip'}
                            onChange={() => setGapQuestionTone('skip')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Focus on strengths only</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              Only ask about skills you already have
                            </p>
                          </div>
                        </label>
                      </div>
                    </div>

                    {/* Question Distribution */}
                    <div>
                      <h4 className="font-medium text-gray-900 dark:text-white mb-2">
                        Question Distribution
                      </h4>
                      <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
                        What types of questions should be emphasized?
                      </p>
                      <div className="space-y-2">
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${questionDistribution === 'balanced'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="distribution"
                            value="balanced"
                            checked={questionDistribution === 'balanced'}
                            onChange={() => setQuestionDistribution('balanced')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Balanced (Recommended)</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              Mix of skill verification, gap assessment, and resume deep-dives
                            </p>
                          </div>
                        </label>
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${questionDistribution === 'match_heavy'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="distribution"
                            value="match_heavy"
                            checked={questionDistribution === 'match_heavy'}
                            onChange={() => setQuestionDistribution('match_heavy')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Verify My Skills</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              Focus on confirming depth in your existing skills
                            </p>
                          </div>
                        </label>
                        <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${questionDistribution === 'resume_heavy'
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}>
                          <input
                            type="radio"
                            name="distribution"
                            value="resume_heavy"
                            checked={questionDistribution === 'resume_heavy'}
                            onChange={() => setQuestionDistribution('resume_heavy')}
                            className="mt-1"
                          />
                          <div>
                            <span className="font-medium text-gray-900 dark:text-white">Explore My Experience</span>
                            <p className="text-sm text-gray-500 dark:text-gray-400">
                              Focus on your past projects and achievements
                            </p>
                          </div>
                        </label>
                      </div>
                    </div>

                    {/* Info note */}
                    <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                      <p className="text-sm text-blue-700 dark:text-blue-300">
                        These settings work best when you have both a resume and job description uploaded.
                        Questions will be tailored based on the match between your skills and job requirements.
                      </p>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Grading Scale Settings (expandable) */}
            <div>
              <button
                type="button"
                onClick={() => setShowGradingConfig(!showGradingConfig)}
                className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg border-2 border-transparent hover:border-gray-300 dark:hover:border-gray-600 transition-all"
              >
                <div className="flex items-center gap-3">
                  <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-900 dark:text-white">
                        Grading Strictness
                      </span>
                      <span className={`text-sm font-medium px-2.5 py-0.5 rounded capitalize ${
                        gradingScale === 'relaxed' ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300' :
                        gradingScale === 'critical' ? 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300' :
                        'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300'
                      }`}>
                        {gradingScale}
                      </span>
                    </div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      Configure how strictly your responses will be evaluated
                    </p>
                  </div>
                </div>
                <svg
                  className={`w-5 h-5 text-gray-400 transform transition-transform flex-shrink-0 ${showGradingConfig ? 'rotate-180' : ''}`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {showGradingConfig && (
                <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                    {(['relaxed', 'normal', 'critical'] as const).map((scale) => (
                      <button
                        key={scale}
                        type="button"
                        onClick={() => setGradingScale(scale)}
                        className={`px-4 py-3 rounded-xl border-2 text-left transition-all relative ${gradingScale === scale
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/30 text-primary-900 dark:text-primary-100 shadow-md ring-2 ring-primary-500/20'
                          : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 text-gray-700 dark:text-gray-300 hover:shadow-sm'
                          }`}
                      >
                        {gradingScale === scale && (
                          <div className="absolute top-2 right-2">
                            <svg className="w-5 h-5 text-primary-500" fill="currentColor" viewBox="0 0 20 20">
                              <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                            </svg>
                          </div>
                        )}
                        <div className="font-bold capitalize mb-1">{scale}</div>
                        <div className="text-xs opacity-70 leading-relaxed">
                          {scale === 'relaxed' && 'Supportive and encouraging feedback.'}
                          {scale === 'normal' && 'Standard professional evaluation.'}
                          {scale === 'critical' && 'Elite-level strictness and pressure.'}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Question Type Weights (expandable) - hidden in random mode */}
            {interviewMode !== 'random' && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowWeightsConfig(!showWeightsConfig)}
                  className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg border-2 border-transparent hover:border-gray-300 dark:hover:border-gray-600 transition-all"
                >
                  <div className="flex items-center gap-3">
                    <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                    </svg>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-medium text-gray-900 dark:text-white">
                          Question Type Weights
                        </span>
                        {selectedCategory && INDUSTRY_WEIGHTS[selectedCategory] && (
                          <span className="text-sm font-medium px-2 py-0.5 rounded bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300">
                            {selectedCategory}
                          </span>
                        )}
                        {weightsModified && (
                          <span className="text-sm font-medium px-2 py-0.5 rounded bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300">
                            Modified
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        Customize the mix of question types in your interview
                      </p>
                    </div>
                  </div>
                  <svg
                    className={`w-5 h-5 text-gray-400 transform transition-transform flex-shrink-0 ${showWeightsConfig ? 'rotate-180' : ''}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {showWeightsConfig && (
                  <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg space-y-4">
                    {/* Industry indicator */}
                    {selectedCategory && (
                      <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-900/30 border border-blue-200 dark:border-blue-800 rounded-lg">
                        <svg className="w-5 h-5 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
                        </svg>
                        <span className="text-sm font-medium text-blue-700 dark:text-blue-300">
                          Showing defaults for: <span className="font-bold">{selectedCategory}</span>
                        </span>
                        {weightsModified && (
                          <span className="ml-auto text-xs text-blue-600 dark:text-blue-400 bg-blue-100 dark:bg-blue-900/50 px-2 py-0.5 rounded">
                            Modified
                          </span>
                        )}
                      </div>
                    )}

                    {/* Weight sliders */}
                    {[
                      { key: 'behavioral', label: 'Behavioral', description: 'Past experiences and behaviors' },
                      { key: 'technical', label: 'Technical', description: 'Domain knowledge and skills' },
                      { key: 'situational', label: 'Situational', description: 'Hypothetical scenarios' },
                      { key: 'experience', label: 'Experience', description: 'Work history deep-dives' },
                      { key: 'cultural_fit', label: 'Cultural Fit', description: 'Values and team dynamics' },
                      { key: 'problem_solving', label: 'Problem Solving', description: 'Analytical thinking' },
                    ].map(({ key, label, description }) => {
                      const currentValue = questionWeights[key as keyof QuestionTypeWeights];
                      const defaultValue = selectedCategory && INDUSTRY_WEIGHTS[selectedCategory]
                        ? INDUSTRY_WEIGHTS[selectedCategory][key as keyof QuestionTypeWeights]
                        : DEFAULT_QUESTION_WEIGHTS[key as keyof QuestionTypeWeights];
                      const defaultPosition = (defaultValue / 50) * 100; // percentage position on slider

                      return (
                        <div key={key} className="space-y-2">
                          <div className="flex items-center justify-between">
                            <div>
                              <span className="font-medium text-gray-900 dark:text-white text-sm">{label}</span>
                              <p className="text-xs text-gray-500 dark:text-gray-400">{description}</p>
                            </div>
                            <div className="flex items-center gap-2">
                              {weightsModified && currentValue !== defaultValue && (
                                <span className="text-xs text-gray-400 dark:text-gray-500">
                                  default: {defaultValue}%
                                </span>
                              )}
                              <span className="text-sm font-medium text-primary-600 dark:text-primary-400 w-12 text-right">
                                {currentValue}%
                              </span>
                            </div>
                          </div>
                          <div className="relative">
                            {/* Default position marker */}
                            <div
                              className="absolute top-1/2 -translate-y-1/2 w-0.5 h-4 bg-blue-400 dark:bg-blue-500 rounded-full z-10 pointer-events-none"
                              style={{ left: `calc(${defaultPosition}% - 1px)` }}
                              title={`${selectedCategory || 'Default'}: ${defaultValue}%`}
                            />
                            {/* Default position label (small triangle) */}
                            <div
                              className="absolute -top-1 text-blue-400 dark:text-blue-500 text-xs pointer-events-none"
                              style={{ left: `calc(${defaultPosition}% - 4px)` }}
                            >
                              ▼
                            </div>
                            <input
                              type="range"
                              min="0"
                              max="50"
                              step="5"
                              value={currentValue}
                              onChange={(e) => {
                                const value = parseInt(e.target.value);
                                setQuestionWeights(prev => ({ ...prev, [key]: value }));
                                setWeightsModified(true);
                              }}
                              className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                            />
                          </div>
                        </div>
                      );
                    })}

                    {/* Total indicator */}
                    <div className="pt-2 border-t border-gray-200 dark:border-gray-700">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Total Weight</span>
                        <span className={`text-sm font-bold ${
                          Object.values(questionWeights).reduce((a, b) => a + b, 0) === 100
                            ? 'text-green-600 dark:text-green-400'
                            : 'text-amber-600 dark:text-amber-400'
                        }`}>
                          {Object.values(questionWeights).reduce((a, b) => a + b, 0)}%
                        </span>
                      </div>
                      {Object.values(questionWeights).reduce((a, b) => a + b, 0) !== 100 && (
                        <p className="text-xs text-amber-600 dark:text-amber-400 mt-1">
                          Weights will be normalized to 100% during question generation
                        </p>
                      )}
                    </div>

                    {/* Reset button */}
                    {weightsModified && (
                      <button
                        type="button"
                        onClick={() => {
                          const defaultWeights = selectedCategory && INDUSTRY_WEIGHTS[selectedCategory]
                            ? INDUSTRY_WEIGHTS[selectedCategory]
                            : DEFAULT_QUESTION_WEIGHTS;
                          setQuestionWeights(defaultWeights);
                          setWeightsModified(false);
                        }}
                        className="text-sm text-primary-600 dark:text-primary-400 hover:underline"
                      >
                        Reset to {selectedCategory ? `${selectedCategory} defaults` : 'default weights'}
                      </button>
                    )}

                    {/* Info note */}
                    <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                      <p className="text-sm text-blue-700 dark:text-blue-300">
                        Weights determine the proportion of each question type in your interview.
                        {selectedCategory && !weightsModified && ` Using optimized weights for ${selectedCategory} roles.`}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Divider */}
            <hr className="border-gray-200 dark:border-gray-700" />

            {/* Audio & Video Settings (expandable) */}
            <div>
              <button
                type="button"
                onClick={() => setShowDevices(!showDevices)}
                className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg border-2 border-transparent hover:border-gray-300 dark:hover:border-gray-600 transition-all"
              >
                <div className="flex items-center gap-3">
                  <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  </svg>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-900 dark:text-white">
                        Audio & Video Settings
                      </span>
                      <span className={`text-sm font-medium px-2.5 py-0.5 rounded ${
                        videoEnabled
                          ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
                          : 'bg-gray-200 dark:bg-gray-600 text-gray-600 dark:text-gray-300'
                      }`}>
                        Video {videoEnabled ? 'On' : 'Off'}
                      </span>
                    </div>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      Configure devices and video analysis
                    </p>
                  </div>
                </div>
                <svg
                  className={`w-5 h-5 text-gray-400 transform transition-transform flex-shrink-0 ${showDevices ? 'rotate-180' : ''}`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {showDevices && (
                <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg space-y-4">
                  {/* Video Analysis Toggle */}
                  <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                    <div>
                      <h4 className="font-medium text-gray-900 dark:text-white">
                        Enable Video Analysis
                      </h4>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        Get feedback on eye contact and body language
                      </p>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={videoEnabled}
                      onClick={() => setVideoEnabled(!videoEnabled)}
                      className={`
                        relative w-12 h-6 rounded-full transition-colors flex-shrink-0
                        ${videoEnabled ? 'bg-primary-500' : 'bg-gray-300 dark:bg-gray-600'}
                      `}
                    >
                      <span
                        className={`
                          absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white shadow
                          transform transition-transform
                          ${videoEnabled ? 'translate-x-6' : 'translate-x-0'}
                        `}
                      />
                    </button>
                  </div>

                  {/* Device Selector */}
                  <DeviceSelector
                    audioInputId={audioInputId}
                    audioOutputId={audioOutputId}
                    videoInputId={videoInputId}
                    onAudioInputChange={setAudioInputId}
                    onAudioOutputChange={setAudioOutputId}
                    onVideoInputChange={setVideoInputId}
                    showVideo={videoEnabled}
                    showAudioOutput={true}
                  />
                </div>
              )}
            </div>

            {/* Error Message */}
            {error && (
              <div className="p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg">
                <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* LLM Download Modal */}
      <Modal
        isOpen={showLLMModal}
        onClose={() => !isDownloadingLLM && setShowLLMModal(false)}
        title="AI Model Required"
      >
        <div className="space-y-4">
          <p className="text-gray-600 dark:text-gray-400">
            To start an interview, you need to download an AI language model. This is a one-time download that enables local AI processing.
          </p>

          {isDownloadingLLM ? (
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
              <div className="flex items-center gap-3">
                <svg className="w-5 h-5 animate-spin text-blue-500" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                <span className="text-blue-700 dark:text-blue-300">{llmDownloadProgress}</span>
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Choose a model:</p>

              {/* Recommended option */}
              <button
                onClick={() => handleDownloadLLM('gemma2:9b')}
                className="w-full p-4 text-left border-2 border-primary-500 bg-primary-50 dark:bg-primary-900/20 rounded-lg hover:bg-primary-100 dark:hover:bg-primary-900/30 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-medium text-primary-900 dark:text-primary-100">Gemma 2 9B</span>
                    <span className="ml-2 text-xs px-2 py-0.5 bg-primary-200 dark:bg-primary-800 text-primary-800 dark:text-primary-200 rounded">Recommended</span>
                  </div>
                  <span className="text-sm text-primary-600 dark:text-primary-400">~5 GB</span>
                </div>
                <p className="text-sm text-primary-700 dark:text-primary-300 mt-1">Best quality responses, requires 16GB+ RAM</p>
              </button>

              {/* Lightweight option */}
              <button
                onClick={() => handleDownloadLLM('gemma3:4b')}
                className="w-full p-4 text-left border border-gray-300 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-medium text-gray-900 dark:text-white">Gemma 3 4B</span>
                    <span className="ml-2 text-xs px-2 py-0.5 bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 rounded">Lightweight</span>
                  </div>
                  <span className="text-sm text-gray-500 dark:text-gray-400">~3 GB</span>
                </div>
                <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">Faster responses, works with 8GB RAM</p>
              </button>

              <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                You can download additional models later from Settings → AI Models.
              </p>
            </div>
          )}

          {!isDownloadingLLM && (
            <div className="flex justify-end pt-2">
              <Button variant="secondary" onClick={() => setShowLLMModal(false)}>
                Cancel
              </Button>
            </div>
          )}
        </div>
      </Modal>
    </PageContainer>
  );
}
