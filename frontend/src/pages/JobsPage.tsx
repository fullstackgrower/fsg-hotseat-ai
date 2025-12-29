import { useEffect, useState, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { jobs, resume, profiles } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { PageContainer } from '@/components/layout';
import { Button, Card, Modal, ConfirmModal, Input } from '@/components/ui';
import { ResumeUpload } from '@/components/setup';
import type { JobDescription, EnhancedSkill, Achievement } from '../../shared/types/api';

interface ResumeData {
  name?: string;
  email?: string;
  extracted_skills: string[];
  enhanced_skills?: EnhancedSkill[];
  key_achievements?: Achievement[];
  detected_industry?: string | null;
  experience_level?: 'entry' | 'mid' | 'senior' | 'executive' | null;
}

export default function JobsPage() {
  const { profileId } = useParams<{ profileId: string }>();
  const { currentProfile, updateProfile } = useProfileStore();

  // Job descriptions state
  const [jobList, setJobList] = useState<JobDescription[]>([]);
  const [isLoadingJobs, setIsLoadingJobs] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Resume state
  const [resumeData, setResumeData] = useState<ResumeData | null>(null);
  const [isUploadingResume, setIsUploadingResume] = useState(false);

  // Add Job Modal state
  const [showAddJobModal, setShowAddJobModal] = useState(false);
  const [jobTitle, setJobTitle] = useState('');
  const [jobCompany, setJobCompany] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [isAnalyzingJD, setIsAnalyzingJD] = useState(false);
  const [addJobError, setAddJobError] = useState<string | null>(null);

  // Delete modal state
  const [jobToDelete, setJobToDelete] = useState<JobDescription | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Load jobs and resume on mount
  useEffect(() => {
    if (profileId) {
      loadJobs();
      loadResumeFromProfile();
    }
  }, [profileId]);

  function loadResumeFromProfile() {
    if (currentProfile?.resume_skills && currentProfile.resume_skills.length > 0) {
      setResumeData({ extracted_skills: currentProfile.resume_skills });
    }
  }

  async function loadJobs() {
    try {
      setIsLoadingJobs(true);
      setError(null);
      const data = await jobs.list(profileId!);
      setJobList(data);
    } catch (err) {
      setError('Failed to load job descriptions');
      console.error('Failed to load jobs:', err);
    } finally {
      setIsLoadingJobs(false);
    }
  }

  function resetAddJobModal() {
    setJobTitle('');
    setJobCompany('');
    setJobDescription('');
    setAddJobError(null);
  }

  function handleCloseAddJobModal() {
    setShowAddJobModal(false);
    resetAddJobModal();
  }

  async function handleAnalyzeJob() {
    if (!profileId) return;

    if (!jobTitle.trim()) {
      setAddJobError('Job title is required');
      return;
    }
    if (!jobCompany.trim()) {
      setAddJobError('Company name is required');
      return;
    }
    if (jobDescription.trim().length < 50) {
      setAddJobError('Please enter a more detailed job description (at least 50 characters)');
      return;
    }

    try {
      setIsAnalyzingJD(true);
      setAddJobError(null);
      const newJob = await jobs.create(profileId, {
        raw_text: jobDescription.trim(),
        title: jobTitle.trim(),
        company: jobCompany.trim(),
      });
      setJobList((prev) => [newJob, ...prev]);
      handleCloseAddJobModal();
    } catch (err) {
      console.error('Failed to create job:', err);
      setAddJobError(err instanceof Error ? err.message : 'Failed to analyze job description');
    } finally {
      setIsAnalyzingJD(false);
    }
  }

  async function handleDeleteJob() {
    if (!profileId || !jobToDelete) return;
    try {
      setIsDeleting(true);
      await jobs.delete(profileId, jobToDelete.id);
      setJobList((prev) => prev.filter((j) => j.id !== jobToDelete.id));
      setJobToDelete(null);
    } catch (err) {
      console.error('Failed to delete job:', err);
    } finally {
      setIsDeleting(false);
    }
  }

  async function handleResumeUpload(file: File) {
    if (!profileId) return { extracted_skills: [] };
    try {
      setIsUploadingResume(true);
      const result = await resume.upload(profileId, file);
      const data: ResumeData = {
        name: result.name,
        email: result.email,
        extracted_skills: result.extracted_skills,
        enhanced_skills: result.enhanced_skills,
        key_achievements: result.key_achievements,
        detected_industry: result.detected_industry,
        experience_level: result.experience_level,
      };
      setResumeData(data);

      // Update profile in store to persist resume skills
      if (currentProfile) {
        updateProfile(profileId, { resume_skills: result.extracted_skills });
      }

      return result;
    } finally {
      setIsUploadingResume(false);
    }
  }

  async function handleResumeTextSubmit(text: string) {
    if (!profileId) return { extracted_skills: [] };
    try {
      setIsUploadingResume(true);
      const result = await resume.parseText(profileId, text);
      const data: ResumeData = {
        name: result.name,
        email: result.email,
        extracted_skills: result.extracted_skills,
        enhanced_skills: result.enhanced_skills,
        key_achievements: result.key_achievements,
        detected_industry: result.detected_industry,
        experience_level: result.experience_level,
      };
      setResumeData(data);

      // Update profile in store to persist resume skills
      if (currentProfile) {
        updateProfile(profileId, { resume_skills: result.extracted_skills });
      }

      return result;
    } finally {
      setIsUploadingResume(false);
    }
  }

  function handleClearResume() {
    setResumeData(null);
    // Also clear from profile store
    if (currentProfile && profileId) {
      updateProfile(profileId, { resume_skills: [] });
    }
  }

  const handlePasteJD = useCallback(async () => {
    try {
      const clipboardText = await navigator.clipboard.readText();
      setJobDescription(clipboardText);
      setAddJobError(null);
    } catch (err) {
      setAddJobError('Unable to paste from clipboard');
    }
  }, []);

  return (
    <PageContainer
      title="Jobs & Resume"
      subtitle="Manage your resume and job descriptions for interview practice"
      maxWidth="4xl"
    >
      <div className="space-y-8">
        {/* Resume Section - Sticky at top */}
        <Card padding="lg">
          <ResumeUpload
            onUpload={handleResumeUpload}
            onTextSubmit={handleResumeTextSubmit}
            isLoading={isUploadingResume}
            uploadedData={resumeData}
            onClear={handleClearResume}
          />
        </Card>

        {/* Job Descriptions Section */}
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              Saved Job Descriptions ({jobList.length})
            </h2>
            <Button onClick={() => setShowAddJobModal(true)}>
              Add Job Description
            </Button>
          </div>

          {error && (
            <Card padding="md" className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 mb-4">
              <p className="text-red-700 dark:text-red-300">{error}</p>
              <Button variant="secondary" size="sm" onClick={loadJobs} className="mt-2">
                Retry
              </Button>
            </Card>
          )}

          {isLoadingJobs ? (
            <JobListSkeleton />
          ) : jobList.length === 0 ? (
            <EmptyJobsState onAddClick={() => setShowAddJobModal(true)} />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {jobList.map((job) => (
                <JobCard
                  key={job.id}
                  job={job}
                  onDelete={() => setJobToDelete(job)}
                />
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Add Job Modal */}
      <Modal
        isOpen={showAddJobModal}
        onClose={handleCloseAddJobModal}
        title="Add Job Description"
        size="lg"
        closeOnOverlayClick={false}
        showCloseButton={false}
        footer={
          <>
            <Button
              variant="secondary"
              onClick={handleCloseAddJobModal}
              disabled={isAnalyzingJD}
            >
              Cancel
            </Button>
            <Button
              onClick={handleAnalyzeJob}
              disabled={isAnalyzingJD || !jobTitle.trim() || !jobCompany.trim() || jobDescription.trim().length < 10}
              isLoading={isAnalyzingJD}
            >
              {isAnalyzingJD ? 'Analyzing...' : 'Analyze Job Description'}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Input
            label="Job Title"
            placeholder="e.g., Senior Software Engineer"
            value={jobTitle}
            onChange={(e) => {
              setJobTitle(e.target.value);
              setAddJobError(null);
            }}
            disabled={isAnalyzingJD}
          />

          <Input
            label="Company"
            placeholder="e.g., Google, Meta, Startup Inc."
            value={jobCompany}
            onChange={(e) => {
              setJobCompany(e.target.value);
              setAddJobError(null);
            }}
            disabled={isAnalyzingJD}
          />

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                Job Description
              </label>
              <Button
                variant="secondary"
                size="sm"
                onClick={handlePasteJD}
                disabled={isAnalyzingJD}
              >
                Paste from clipboard
              </Button>
            </div>
            <textarea
              value={jobDescription}
              onChange={(e) => {
                setJobDescription(e.target.value);
                setAddJobError(null);
              }}
              placeholder="Paste the full job description here..."
              rows={8}
              className={`
                w-full px-4 py-3 border rounded-lg resize-none
                bg-white dark:bg-gray-800
                text-gray-900 dark:text-white
                placeholder-gray-400 dark:placeholder-gray-500
                focus:outline-none focus:ring-2 focus:ring-primary-500
                ${addJobError ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'}
              `}
              disabled={isAnalyzingJD}
            />
            <div className="mt-1 text-xs text-gray-400 text-right">
              {jobDescription.length} characters
            </div>
          </div>

          {addJobError && (
            <p className="text-sm text-red-600 dark:text-red-400">{addJobError}</p>
          )}
        </div>
      </Modal>

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={!!jobToDelete}
        onClose={() => setJobToDelete(null)}
        onConfirm={handleDeleteJob}
        title="Delete Job Description"
        message={`Are you sure you want to delete "${jobToDelete?.title || 'this job'}"? This action cannot be undone.`}
        confirmText="Delete"
        variant="danger"
        isLoading={isDeleting}
      />
    </PageContainer>
  );
}

// Job Card Component
function JobCard({ job, onDelete }: { job: JobDescription; onDelete: () => void }) {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <Card padding="md" className="hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-gray-900 dark:text-white truncate">
            {job.title || 'Untitled Position'}
          </h3>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {job.company || 'Unknown Company'}
            {job.seniority_level && ` • ${job.seniority_level} level`}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setIsExpanded(!isExpanded)}
          >
            {isExpanded ? 'Hide' : 'View'}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={onDelete}
            className="text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-900/20"
          >
            Delete
          </Button>
        </div>
      </div>

      {/* Key Skills */}
      {job.key_skills && job.key_skills.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1">
          {job.key_skills.slice(0, 5).map((skill) => (
            <span
              key={skill}
              className="px-2 py-0.5 text-xs bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-200 rounded-full"
            >
              {skill}
            </span>
          ))}
          {job.key_skills.length > 5 && (
            <span className="text-xs text-gray-500 dark:text-gray-400">
              +{job.key_skills.length - 5} more
            </span>
          )}
        </div>
      )}

      {/* Expanded Content */}
      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 space-y-4">
          {/* Extracted Requirements */}
          {job.extracted_requirements && (
            <div className="space-y-3">
              {job.extracted_requirements.required && job.extracted_requirements.required.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Required Skills
                  </h4>
                  <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-0.5">
                    {job.extracted_requirements.required.map((req, i) => (
                      <li key={i}>{typeof req === 'string' ? req : req.text}</li>
                    ))}
                  </ul>
                </div>
              )}
              {job.extracted_requirements.preferred && job.extracted_requirements.preferred.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Preferred Skills
                  </h4>
                  <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-0.5">
                    {job.extracted_requirements.preferred.map((pref, i) => (
                      <li key={i}>{typeof pref === 'string' ? pref : pref.text}</li>
                    ))}
                  </ul>
                </div>
              )}
              {job.extracted_requirements.nice_to_have && job.extracted_requirements.nice_to_have.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                    Nice to Have
                  </h4>
                  <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-0.5">
                    {job.extracted_requirements.nice_to_have.map((item, i) => (
                      <li key={i}>{typeof item === 'string' ? item : item.text}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* Original Job Description */}
          {job.raw_text && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Original Job Description
              </h4>
              <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg max-h-64 overflow-y-auto">
                <p className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap">
                  {job.raw_text}
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Created date */}
      <p className="mt-3 text-xs text-gray-400 dark:text-gray-500">
        Added {new Date(job.created_at).toLocaleDateString()}
      </p>
    </Card>
  );
}

// Empty State Component
function EmptyJobsState({ onAddClick }: { onAddClick: () => void }) {
  return (
    <Card padding="lg" className="text-center">
      <div className="py-8">
        <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
          <svg
            className="w-8 h-8 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
            />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
          No job descriptions yet
        </h3>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          Add job descriptions to get tailored interview questions based on specific roles.
        </p>
        <Button onClick={onAddClick} size="lg">
          Add Your First Job Description
        </Button>
      </div>
    </Card>
  );
}

// Loading Skeleton
function JobListSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {[1, 2, 3, 4].map((i) => (
        <Card key={i} padding="md" className="animate-pulse">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-3/4 mb-2" />
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/2" />
            </div>
            <div className="h-8 w-16 bg-gray-200 dark:bg-gray-700 rounded" />
          </div>
          <div className="mt-3 flex gap-1">
            <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded-full w-16" />
            <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded-full w-20" />
            <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded-full w-14" />
          </div>
          <div className="mt-3 h-3 bg-gray-200 dark:bg-gray-700 rounded w-24" />
        </Card>
      ))}
    </div>
  );
}
