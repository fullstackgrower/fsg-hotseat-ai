import { useEffect, useState, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { personas, sessions, jobs } from '@/services/api';
import { useProfileStore, useSessionStore } from '@/services/store';
import { PersonaSelector } from '@/components/session/PersonaSelector';
import { DurationSelector } from '@/components/session/DurationSelector';
import { DeviceSelector } from '@/components/session/DeviceSelector';
import {
  JDAnalysisSummary,
  SkillsMatchIndicator,
  JobSelector,
} from '@/components/setup';
import { Button, Card } from '@/components/ui';
import { PageContainer } from '@/components/layout';
import type { InterviewerPersona, JobDescription } from '../../shared/types/api';

interface SkillsMatch {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: string[];
  additional_skills: string[];
  recommendation: string;
}

export default function SessionConfigPage() {
  const navigate = useNavigate();
  const { profileId } = useParams<{ profileId: string }>();
  const { currentProfile } = useProfileStore();
  const { setCurrentSession } = useSessionStore();

  // Persona state
  const [personaList, setPersonaList] = useState<InterviewerPersona[]>([]);
  const [selectedPersona, setSelectedPersona] = useState<InterviewerPersona | null>(null);

  // Session config state
  const [duration, setDuration] = useState(30);
  const [videoEnabled, setVideoEnabled] = useState(true);
  const [showDevices, setShowDevices] = useState(false);
  const [showJobDetails, setShowJobDetails] = useState(false);
  const [audioInputId, setAudioInputId] = useState<string>();
  const [videoInputId, setVideoInputId] = useState<string>();

  // Job description state
  const [selectedJob, setSelectedJob] = useState<JobDescription | null>(null);
  const [skillsMatch, setSkillsMatch] = useState<SkillsMatch | null>(null);

  // Loading state
  const [isLoading, setIsLoading] = useState(true);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profileId) {
      loadPersonas();
    }
  }, [profileId]);

  async function loadPersonas() {
    try {
      setIsLoading(true);
      const data = await personas.list(profileId!);
      setPersonaList(data);
      if (data.length > 0) {
        setSelectedPersona(data[0]);
      }
    } catch (err) {
      setError('Failed to load interviewers');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  const handleJobSelect = useCallback(async (job: JobDescription | null) => {
    setSelectedJob(job);
    setSkillsMatch(null);

    // If we have resume skills from profile and a job is selected, calculate match
    if (job && currentProfile?.resume_skills && currentProfile.resume_skills.length > 0) {
      await calculateSkillsMatch(job.id, currentProfile.resume_skills.join('\n'));
    }
  }, [currentProfile, profileId]);

  const calculateSkillsMatch = async (jobId: string, resumeText: string) => {
    if (!profileId) return;

    try {
      const match = await jobs.matchSkills(profileId, jobId, resumeText);
      setSkillsMatch(match);
    } catch (err) {
      console.error('Failed to calculate skills match:', err);
    }
  };

  async function handleStartSession() {
    if (!selectedPersona) {
      setError('Please select an interviewer');
      return;
    }

    try {
      setIsStarting(true);
      setError(null);

      const session = await sessions.create(profileId!, {
        persona_id: selectedPersona.id,
        duration_minutes: duration,
        video_enabled: videoEnabled,
        job_description_id: selectedJob?.id,
      });

      setCurrentSession(session);
      navigate(`/profiles/${profileId}/session/${session.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start session');
    } finally {
      setIsStarting(false);
    }
  }

  // Generate button text based on selected job
  const getStartButtonText = () => {
    if (!selectedJob) return 'Interview Preparation';
    const title = selectedJob.title || 'Selected Job';
    const company = selectedJob.company ? ` @ ${selectedJob.company}` : '';
    return `Prepare Interview: ${title}${company}`;
  };

  // Check if resume is uploaded
  const hasResume = currentProfile?.resume_skills && currentProfile.resume_skills.length > 0;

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
        {/* Job Description Section */}
        <Card padding="lg">
          <div className="space-y-4">
            <JobSelector
              profileId={profileId!}
              selectedJobId={selectedJob?.id || null}
              onSelect={handleJobSelect}
            />

            {/* Job Details (expandable) - Always visible */}
            <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
              <button
                type="button"
                onClick={() => selectedJob && setShowJobDetails(!showJobDetails)}
                disabled={!selectedJob}
                className={`flex items-center justify-between w-full p-3 bg-gray-50 dark:bg-gray-700 rounded-lg ${
                  selectedJob ? 'cursor-pointer' : 'cursor-default opacity-60'
                }`}
              >
                <div className="flex items-center gap-3">
                  <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span className="font-medium text-gray-900 dark:text-white">
                    Job Details & Skills Match
                  </span>
                  {selectedJob && skillsMatch && (
                    <span className={`text-sm font-medium px-2 py-0.5 rounded-full ${
                      skillsMatch.match_percentage >= 70
                        ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                        : skillsMatch.match_percentage >= 50
                          ? 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400'
                          : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                    }`}>
                      {skillsMatch.match_percentage}% match
                    </span>
                  )}
                  {!selectedJob && (
                    <span className="text-sm text-gray-400 dark:text-gray-500">
                      Select a job to see details
                    </span>
                  )}
                </div>
                {selectedJob && (
                  <svg
                    className={`w-5 h-5 text-gray-400 transform transition-transform ${showJobDetails ? 'rotate-180' : ''}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                )}
              </button>

              {selectedJob && showJobDetails && (
                <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg space-y-4">
                  <JDAnalysisSummary
                    analysis={selectedJob}
                    compact
                  />
                  {skillsMatch && (
                    <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                      <SkillsMatchIndicator matchData={skillsMatch} />
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Resume status indicator */}
            {selectedJob && (
              <div className={`p-3 rounded-lg ${hasResume ? 'bg-green-50 dark:bg-green-900/20' : 'bg-yellow-50 dark:bg-yellow-900/20'}`}>
                {hasResume ? (
                  <p className="text-sm text-green-700 dark:text-green-300 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                    </svg>
                    Resume loaded ({currentProfile?.resume_skills?.length} skills)
                  </p>
                ) : (
                  <p className="text-sm text-yellow-700 dark:text-yellow-300 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                    </svg>
                    No resume uploaded.{' '}
                    <button
                      onClick={() => navigate(`/profiles/${profileId}/jobs`)}
                      className="underline hover:no-underline"
                    >
                      Upload in Jobs tab
                    </button>
                  </p>
                )}
              </div>
            )}
          </div>
        </Card>

        {/* Interview Settings */}
        <Card padding="lg">
          <div className="space-y-8">
            {/* Persona Selection */}
            <PersonaSelector
              personas={personaList}
              selectedId={selectedPersona?.id}
              onSelect={setSelectedPersona}
              isLoading={isLoading}
            />

            {/* Duration Selection */}
            <DurationSelector
              value={duration}
              onChange={setDuration}
            />

            {/* Video Toggle */}
            <div>
              <label className="flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-700 rounded-lg cursor-pointer">
                <div>
                  <h3 className="font-medium text-gray-900 dark:text-white">
                    Enable Video Analysis
                  </h3>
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
                    relative w-12 h-6 rounded-full transition-colors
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
              </label>
            </div>

            {/* Device Settings (expandable) */}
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
                  <span className="font-medium text-gray-900 dark:text-white">
                    Audio & Video Settings
                  </span>
                </div>
                <svg
                  className={`w-5 h-5 text-gray-400 transform transition-transform ${showDevices ? 'rotate-180' : ''}`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {showDevices && (
                <div className="mt-4 p-4 border border-gray-200 dark:border-gray-700 rounded-lg">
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
