import { useEffect, useState, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { sessions, targetRoles } from '@/services/api';
import { useProfileStore, useSessionStore } from '@/services/store';
import { InterviewModeSelector } from '@/components/session/InterviewModeSelector';
import { DurationSelector } from '@/components/session/DurationSelector';
import { DeviceSelector } from '@/components/session/DeviceSelector';
import { JobSelector } from '@/components/setup';
import { Button, Card } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import type { InterviewerPersona, JobDescription, GroupedTargetRoles, InterviewMode } from '../../shared/types/api';

type GapQuestionTone = 'growth' | 'situational' | 'skip';
type QuestionDistribution = 'balanced' | 'match_heavy' | 'resume_heavy';

export default function SessionConfigPage() {
  const navigate = useNavigate();
  const { profileId } = useParams<{ profileId: string }>();
  const { currentProfile } = useProfileStore();
  const { setCurrentSession } = useSessionStore();

  // Interview mode state
  const [interviewMode, setInterviewMode] = useState<InterviewMode>('quick_start');
  const [selectedPersona, setSelectedPersona] = useState<InterviewerPersona | null>(null);
  const [personaList, setPersonaList] = useState<InterviewerPersona[]>([]);

  // Session config state
  const [duration, setDuration] = useState(30);
  const [videoEnabled, setVideoEnabled] = useState(true);
  const [showDevices, setShowDevices] = useState(false);
  const [audioInputId, setAudioInputId] = useState<string>();
  const [videoInputId, setVideoInputId] = useState<string>();

  // Job description state
  const [selectedJob, setSelectedJob] = useState<JobDescription | null>(null);

  // Question generation config
  const [gapQuestionTone, setGapQuestionTone] = useState<GapQuestionTone>('growth');
  const [questionDistribution, setQuestionDistribution] = useState<QuestionDistribution>('balanced');
  const [showQuestionConfig, setShowQuestionConfig] = useState(false);

  // Target role state
  const [groupedRoles, setGroupedRoles] = useState<GroupedTargetRoles | null>(null);
  const [selectedTargetRole, setSelectedTargetRole] = useState<string | null>(null);
  const [showTargetRoles, setShowTargetRoles] = useState(false);
  const [targetRolesLoading, setTargetRolesLoading] = useState(false);

  // Loading state
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load target roles on mount
  useEffect(() => {
    loadTargetRoles();
  }, []);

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

  return (
    <PageContainer
      title="Configure Your Interview"
      subtitle={currentProfile ? `Welcome, ${currentProfile.name}! Set up your practice session.` : undefined}
      backTo="/"
      backLabel="Back to Profiles"
      maxWidth="3xl"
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
            {/* Job Description Selection */}
            <JobSelector
              profileId={profileId!}
              selectedJobId={selectedJob?.id || null}
              onSelect={handleJobSelect}
            />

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

            {/* Duration Selection */}
            <DurationSelector
              value={duration}
              onChange={setDuration}
            />

            {/* Target Role Selection (when no JD selected and not random mode) */}
            {!selectedJob && interviewMode !== 'random' && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowTargetRoles(!showTargetRoles)}
                  className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg"
                >
                  <div className="flex items-center gap-3">
                    <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                    <div>
                      <span className="font-medium text-gray-900 dark:text-white">
                        Target Role
                      </span>
                      {selectedTargetRole && groupedRoles && (
                        <span className="ml-2 text-sm text-primary-600 dark:text-primary-400">
                          {Object.values(groupedRoles.roles_by_category)
                            .flat()
                            .find(r => r.id === selectedTargetRole)?.name || selectedTargetRole}
                        </span>
                      )}
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {selectedTargetRole
                          ? 'Questions will be tailored for this role'
                          : 'Select a role to generate relevant questions'}
                      </p>
                    </div>
                  </div>
                  <svg
                    className={`w-5 h-5 text-gray-400 transform transition-transform ${showTargetRoles ? 'rotate-180' : ''}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>

                {showTargetRoles && (
                  <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
                    {targetRolesLoading ? (
                      <div className="flex items-center justify-center py-4">
                        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-500"></div>
                      </div>
                    ) : groupedRoles ? (
                      <div className="space-y-4 max-h-80 overflow-y-auto">
                        {/* Clear selection option */}
                        <button
                          type="button"
                          onClick={() => setSelectedTargetRole(null)}
                          className={`w-full text-left p-3 rounded-lg border transition-colors ${
                            !selectedTargetRole
                              ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                              : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                          }`}
                        >
                          <span className="font-medium text-gray-900 dark:text-white">General Practice</span>
                          <p className="text-sm text-gray-500 dark:text-gray-400">
                            No specific role - use standard interview questions
                          </p>
                        </button>

                        {/* Grouped roles */}
                        {groupedRoles.categories.map((category) => {
                          const roles = groupedRoles.roles_by_category[category];
                          if (!roles || roles.length === 0) return null;

                          return (
                            <div key={category}>
                              <h4 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
                                {category}
                              </h4>
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                                {roles.map((role) => (
                                  <button
                                    key={role.id}
                                    type="button"
                                    onClick={() => setSelectedTargetRole(role.id)}
                                    className={`text-left p-3 rounded-lg border transition-colors ${
                                      selectedTargetRole === role.id
                                        ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                                        : 'border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                                    }`}
                                  >
                                    <span className="font-medium text-gray-900 dark:text-white text-sm">
                                      {role.name}
                                    </span>
                                    <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-1">
                                      {role.description}
                                    </p>
                                  </button>
                                ))}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500 dark:text-gray-400 text-center py-4">
                        Failed to load target roles
                      </p>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Info about JD overriding target role - hidden in random mode */}
            {selectedJob && interviewMode !== 'random' && (
              <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                <p className="text-sm text-blue-700 dark:text-blue-300 flex items-center gap-2">
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                  </svg>
                  Questions will be generated based on the job description "{selectedJob.title || 'Selected job'}"
                </p>
              </div>
            )}

            {/* Question Generation Settings (expandable) - hidden in random mode */}
            {interviewMode !== 'random' && (
            <div>
              <button
                type="button"
                onClick={() => setShowQuestionConfig(!showQuestionConfig)}
                className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg"
              >
                <div className="flex items-center gap-3">
                  <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-900 dark:text-white">
                        Question Style
                      </span>
                      <span className="text-sm text-primary-600 dark:text-primary-400">
                        {gapQuestionTone === 'growth' ? 'Growth-oriented' : gapQuestionTone === 'situational' ? 'Situational' : 'Strengths only'}
                        {' / '}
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        gapQuestionTone === 'growth'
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        gapQuestionTone === 'situational'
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        gapQuestionTone === 'skip'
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        questionDistribution === 'balanced'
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        questionDistribution === 'match_heavy'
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
                      <label className={`flex items-start gap-3 p-3 rounded-lg cursor-pointer border transition-colors ${
                        questionDistribution === 'resume_heavy'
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

            {/* Audio & Video Settings (expandable) */}
            <div>
              <button
                type="button"
                onClick={() => setShowDevices(!showDevices)}
                className="flex items-center justify-between w-full p-4 bg-gray-50 dark:bg-gray-700 rounded-lg"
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
                      <span className="text-sm text-primary-600 dark:text-primary-400">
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
                    videoInputId={videoInputId}
                    onAudioInputChange={setAudioInputId}
                    onVideoInputChange={setVideoInputId}
                    showVideo={videoEnabled}
                    showAudioOutput={false}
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
    </PageContainer>
  );
}
