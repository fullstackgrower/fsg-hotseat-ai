import React, { useEffect, useState, useMemo } from 'react';
import { useParams } from 'react-router-dom';
import { jobs, resume, resumeVersions as resumeVersionsApi, applications as applicationsApi } from '@/services/api';
import type { ResumeVersion } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { PageContainer } from '@/components/layout';
import { Button, Card, Modal, ConfirmModal, Input, Tabs } from '@/components/ui';
import { ResumeUpload } from '@/components/setup';
import {
  ResumeCritiquePanel,
  ATSOptimizationPanel,
  TailorForJobPanel,
  KeywordAnalysisPanel,
  ResumeVersionsList,
} from '@/components/resume';
import type { JobDescription, JobApplication as ApiJobApplication, ApplicationActivity as ApiApplicationActivity, ApplicationStatus as ApiApplicationStatus } from '../../shared/types/api';

interface WorkExperience {
  title: string;
  company?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  description?: string | null;
  technologies?: string[];
  achievements?: string[];
}

interface Education {
  degree: string;
  institution?: string | null;
  field_of_study?: string | null;
  graduation_date?: string | null;
  gpa?: string | null;
}

interface ResumeData {
  id?: string;
  // Contact info
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
  github?: string | null;
  // Skills
  extracted_skills: string[];
  enhanced_skills?: Array<{
    name: string;
    category: string;
    proficiency: string;
    years_experience?: number | null;
    context?: string | null;
  }>;
  soft_skills?: string[];
  certifications?: string[];
  languages?: string[];
  // Achievements
  key_achievements?: Array<{
    text: string;
    action_verb: string;
    impact_metrics?: string | null;
    category?: string | null;
  }>;
  // Experience & Education
  work_experience?: WorkExperience[];
  education?: Education[];
  projects?: Array<{
    name: string;
    description?: string | null;
    technologies?: string[];
    url?: string | null;
  }>;
  // Metadata
  detected_industry?: string | null;
  experience_level?: 'entry' | 'mid' | 'senior' | 'executive' | null;
  raw_text?: string | null;
  version?: string;
  created_at?: string;
}

// Use API types for applications
type ApplicationStatus = ApiApplicationStatus;
type ApplicationActivity = ApiApplicationActivity;
type JobApplication = ApiJobApplication;

// Salary formatting utility - converts dollar amounts to k format (no rounding)
function formatSalary(value: string | null | undefined): string {
  if (!value) return '-';

  // If already in k format (e.g., "150k", "$150k-$180k"), return as-is with $ prefix
  if (/\d+k/i.test(value)) {
    return value.startsWith('$') ? value : `$${value}`;
  }

  // Convert full dollar amounts to k format without rounding
  // Matches patterns like: $150,000, $150000, 150,000-180,000, etc.
  const converted = value.replace(/\$?(\d{1,3}),?(\d{3})(?:,\d{3})*/g, (match, first, rest) => {
    const num = parseInt(first + rest.replace(/,/g, ''), 10);
    if (num >= 1000) {
      // Use Math.floor to truncate, not round (e.g., $175,500 -> $175k not $176k)
      return `$${Math.floor(num / 1000)}k`;
    }
    return match;
  });

  // Clean up any double $ signs and ensure $ prefix
  return converted.replace(/\$\$/g, '$').replace(/^\$?/, '$');
}

// Tab definitions
const TABS = [
  { id: 'applications', label: 'Applications' },
  { id: 'resumes', label: 'Resumes' },
  { id: 'optimizations', label: 'Optimizations' },
];

// Sub-tab definitions
const RESUME_SUB_TABS = [
  { id: 'default', label: 'Default Resume' },
  { id: 'versions', label: 'Versions' },
];

const OPTIMIZATION_SUB_TABS = [
  { id: 'critique', label: 'Get Critique' },
  { id: 'ats', label: 'ATS Optimization' },
  { id: 'tailor', label: 'Tailor for Job' },
  { id: 'keywords', label: 'Keyword Analysis' },
];

export default function JobsPage() {
  const { profileId } = useParams<{ profileId: string }>();
  const { currentProfile, updateProfile } = useProfileStore();

  // Tab state
  const [activeTab, setActiveTab] = useState('applications');
  const [resumeSubTab, setResumeSubTab] = useState('default');
  const [optimizationSubTab, setOptimizationSubTab] = useState('critique');

  // Job descriptions state (for linking to applications)
  const [jobList, setJobList] = useState<JobDescription[]>([]);

  // Resume state
  const [resumeData, setResumeData] = useState<ResumeData | null>(null);
  const [resumeVersions, setResumeVersions] = useState<ResumeData[]>([]);
  const [apiVersions, setApiVersions] = useState<ResumeVersion[]>([]);
  const [isUploadingResume, setIsUploadingResume] = useState(false);

  // Applications state (local for now, will be persisted later)
  const [applications, setApplications] = useState<JobApplication[]>([]);
  const [showAddApplicationModal, setShowAddApplicationModal] = useState(false);
  const [applicationSearchQuery, setApplicationSearchQuery] = useState('');
  const [applicationStatusFilter, setApplicationStatusFilter] = useState<ApplicationStatus | ''>('');


  // Load jobs and resume on mount
  useEffect(() => {
    if (profileId) {
      loadJobs();
      loadResumeFromProfile();
      loadApplications();
      loadVersions();
    }
  }, [profileId]);

  async function loadVersions() {
    if (!profileId) return;
    try {
      const versions = await resumeVersionsApi.list(profileId);
      setApiVersions(versions);
      // Also reload resume data in case default changed
      await loadResumeFromProfile();
    } catch (err) {
      console.error('Failed to load resume versions:', err);
    }
  }

  async function loadResumeFromProfile() {
    if (!profileId) return;
    try {
      const data = await resume.get(profileId);
      if (data) {
        setResumeData({
          ...data,
          extracted_skills: data.extracted_skills || [],
        });
      } else if (currentProfile?.resume_skills && currentProfile.resume_skills.length > 0) {
        // Fallback to legacy data
        setResumeData({ extracted_skills: currentProfile.resume_skills });
      }
    } catch (err) {
      console.error('Failed to load resume:', err);
      // Fallback to legacy data
      if (currentProfile?.resume_skills && currentProfile.resume_skills.length > 0) {
        setResumeData({ extracted_skills: currentProfile.resume_skills });
      }
    }
  }

  async function loadJobs() {
    try {
      const data = await jobs.list(profileId!);
      setJobList(data);
    } catch (err) {
      console.error('Failed to load jobs:', err);
    }
  }

  async function loadApplications() {
    if (!profileId) return;
    try {
      const data = await applicationsApi.list(profileId);
      setApplications(data);
    } catch (e) {
      console.error('Failed to load applications:', e);
    }
  }

  // Helper to refresh applications list from API
  async function refreshApplications() {
    await loadApplications();
  }

  // Filtered applications
  const filteredApplications = useMemo(() => {
    return applications.filter(app => {
      const matchesSearch = !applicationSearchQuery ||
        app.company.toLowerCase().includes(applicationSearchQuery.toLowerCase()) ||
        app.role.toLowerCase().includes(applicationSearchQuery.toLowerCase());
      const matchesStatus = !applicationStatusFilter || app.status === applicationStatusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [applications, applicationSearchQuery, applicationStatusFilter]);

  async function handleResumeUpload(file: File) {
    if (!profileId) return { extracted_skills: [] };
    try {
      setIsUploadingResume(true);
      // Use resumeVersionsApi to save file to disk and create version record
      const version = await resumeVersionsApi.upload(profileId, file, file.name, true);
      const parsed = version.parsed_data;
      const data: ResumeData = {
        id: version.id,
        name: parsed?.name,
        email: parsed?.email,
        extracted_skills: version.extracted_skills || parsed?.extracted_skills || [],
        enhanced_skills: parsed?.enhanced_skills,
        key_achievements: parsed?.key_achievements,
        detected_industry: parsed?.detected_industry,
        experience_level: parsed?.experience_level,
        version: version.name,
        created_at: version.created_at,
      };
      setResumeData(data);
      // Refresh version list
      await loadVersions();

      // Update profile in store to persist resume skills
      if (currentProfile) {
        updateProfile(profileId, { resume_skills: data.extracted_skills });
      }

      return {
        ...parsed,
        extracted_skills: data.extracted_skills,
      };
    } finally {
      setIsUploadingResume(false);
    }
  }

  async function handleResumeTextSubmit(text: string) {
    if (!profileId) return { extracted_skills: [] };
    try {
      setIsUploadingResume(true);
      // Use resumeVersionsApi to save file to disk and create version record
      const version = await resumeVersionsApi.create(profileId, {
        name: 'Pasted Resume',
        text,
        source: 'pasted',
        set_as_default: true,
      });
      const parsed = version.parsed_data;
      const data: ResumeData = {
        id: version.id,
        name: parsed?.name,
        email: parsed?.email,
        extracted_skills: version.extracted_skills || parsed?.extracted_skills || [],
        enhanced_skills: parsed?.enhanced_skills,
        key_achievements: parsed?.key_achievements,
        detected_industry: parsed?.detected_industry,
        experience_level: parsed?.experience_level,
        version: version.name,
        created_at: version.created_at,
      };
      setResumeData(data);
      // Refresh version list
      await loadVersions();

      // Update profile in store to persist resume skills
      if (currentProfile) {
        updateProfile(profileId, { resume_skills: data.extracted_skills });
      }

      return {
        ...parsed,
        extracted_skills: data.extracted_skills,
      };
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

  return (
    <PageContainer
      title="Jobs & Career"
      subtitle="Manage your job search, applications, and resumes"
    >
      <div className="space-y-6">
        {/* Tabs */}
        <Tabs
          tabs={TABS}
          activeTab={activeTab}
          onTabChange={setActiveTab}
        />

        {/* Tab Content */}
        {activeTab === 'applications' && (
          <ApplicationsTab
            profileId={profileId || ''}
            applications={applications}
            filteredApplications={filteredApplications}
            jobList={jobList}
            searchQuery={applicationSearchQuery}
            setSearchQuery={setApplicationSearchQuery}
            statusFilter={applicationStatusFilter}
            setStatusFilter={setApplicationStatusFilter}
            onAddClick={() => setShowAddApplicationModal(true)}
            onRefreshApplications={refreshApplications}
            onCreateJob={async (title, company, rawText) => {
              const newJob = await jobs.create(profileId!, {
                raw_text: rawText,
                title,
                company,
              });
              setJobList((prev) => [newJob, ...prev]);
              return newJob;
            }}
          />
        )}

        {activeTab === 'resumes' && (
          <ResumesTab
            resumeData={resumeData}
            resumeVersions={resumeVersions}
            apiVersions={apiVersions}
            isUploadingResume={isUploadingResume}
            onUpload={handleResumeUpload}
            onTextSubmit={handleResumeTextSubmit}
            onClear={handleClearResume}
            onSelectVersion={(data) => setResumeData(data)}
            profileId={profileId || ''}
            subTab={resumeSubTab}
            onSubTabChange={setResumeSubTab}
            onRefreshVersions={loadVersions}
          />
        )}

        {activeTab === 'optimizations' && (
          <OptimizationsTab
            profileId={profileId || ''}
            savedJobs={jobList}
            detectedIndustry={resumeData?.detected_industry || undefined}
            hasResume={!!(resumeData && resumeData.extracted_skills.length > 0)}
            subTab={optimizationSubTab}
            onSubTabChange={setOptimizationSubTab}
            onVersionSaved={loadVersions}
          />
        )}
      </div>

      {/* Add Application Modal */}
      <AddApplicationModal
        isOpen={showAddApplicationModal}
        onClose={() => setShowAddApplicationModal(false)}
        profileId={profileId || ''}
        onSave={async () => {
          await refreshApplications();
          setShowAddApplicationModal(false);
        }}
        onCreateJob={async (title, company, rawText) => {
          const newJob = await jobs.create(profileId!, {
            raw_text: rawText,
            title,
            company,
          });
          setJobList((prev) => [newJob, ...prev]);
          return newJob;
        }}
      />
    </PageContainer>
  );
}

// ============================================================================
// Job Descriptions Tab
// ============================================================================

interface JobDescriptionsTabProps {
  jobList: JobDescription[];
  filteredJobs: JobDescription[];
  selectedJob: JobDescription | null;
  selectedJobId: string | null;
  setSelectedJobId: (id: string | null) => void;
  isLoadingJobs: boolean;
  error: string | null;
  loadJobs: () => void;
  jobSearchQuery: string;
  setJobSearchQuery: (q: string) => void;
  companyFilter: string;
  setCompanyFilter: (c: string) => void;
  roleFilter: string;
  setRoleFilter: (r: string) => void;
  uniqueCompanies: string[];
  uniqueRoles: string[];
  onAddClick: () => void;
  onDeleteClick: (job: JobDescription) => void;
}

function _JobDescriptionsTab({
  jobList,
  filteredJobs,
  selectedJob,
  selectedJobId,
  setSelectedJobId,
  isLoadingJobs,
  error,
  loadJobs,
  jobSearchQuery,
  setJobSearchQuery,
  companyFilter,
  setCompanyFilter,
  roleFilter,
  setRoleFilter,
  uniqueCompanies,
  uniqueRoles,
  onAddClick,
  onDeleteClick,
}: JobDescriptionsTabProps) {
  return (
    <div className="space-y-4">
      {/* Top Row: Selector + Add Button */}
      <div className="flex gap-4 items-end">
        <div className="flex-1 max-w-[60%]">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Select Job Description
          </label>
          <select
            value={selectedJobId || ''}
            onChange={(e) => setSelectedJobId(e.target.value || null)}
            className="w-full px-4 py-2.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            <option value="">Select a job description...</option>
            {jobList.map((job) => (
              <option key={job.id} value={job.id}>
                {job.title} @ {job.company}
              </option>
            ))}
          </select>
        </div>
        <Button onClick={onAddClick}>
          Add Job Description
        </Button>
      </div>

      {/* Filter Row */}
      <Card padding="md" className="bg-gray-50 dark:bg-gray-800/50">
        <div className="flex flex-wrap gap-4">
          <div className="flex-1 min-w-[200px]">
            <Input
              placeholder="Search job descriptions..."
              value={jobSearchQuery}
              onChange={(e) => setJobSearchQuery(e.target.value)}
              className="w-full"
            />
          </div>
          <div className="w-48">
            <select
              value={companyFilter}
              onChange={(e) => setCompanyFilter(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm"
            >
              <option value="">All Companies</option>
              {uniqueCompanies.map((company) => (
                <option key={company} value={company}>{company}</option>
              ))}
            </select>
          </div>
          <div className="w-48">
            <select
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm"
            >
              <option value="">All Roles</option>
              {uniqueRoles.map((role) => (
                <option key={role} value={role}>{role}</option>
              ))}
            </select>
          </div>
          {(jobSearchQuery || companyFilter || roleFilter) && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                setJobSearchQuery('');
                setCompanyFilter('');
                setRoleFilter('');
              }}
            >
              Clear Filters
            </Button>
          )}
        </div>
      </Card>

      {/* Error State */}
      {error && (
        <Card padding="md" className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
          <p className="text-red-700 dark:text-red-300">{error}</p>
          <Button variant="secondary" size="sm" onClick={loadJobs} className="mt-2">
            Retry
          </Button>
        </Card>
      )}

      {/* Selected Job Details */}
      {selectedJob && (
        <JobDetailCard job={selectedJob} onDelete={() => onDeleteClick(selectedJob)} />
      )}

      {/* Job List */}
      {isLoadingJobs ? (
        <JobListSkeleton />
      ) : filteredJobs.length === 0 ? (
        jobList.length === 0 ? (
          <EmptyJobsState onAddClick={onAddClick} />
        ) : (
          <Card padding="md" className="text-center py-8">
            <p className="text-gray-500 dark:text-gray-400">
              No job descriptions match your filters.
            </p>
          </Card>
        )
      ) : !selectedJob && (
        <div className="grid gap-4 md:grid-cols-2">
          {filteredJobs.map((job) => (
            <JobCard
              key={job.id}
              job={job}
              onSelect={() => setSelectedJobId(job.id)}
              onDelete={() => onDeleteClick(job)}
              isSelected={selectedJobId === job.id}
            />
          ))}
        </div>
      )}
    </div>
  );
}

// ============================================================================
// Applications Tab
// ============================================================================

interface ApplicationsTabProps {
  profileId: string;
  applications: JobApplication[];
  filteredApplications: JobApplication[];
  jobList: JobDescription[];
  searchQuery: string;
  setSearchQuery: (q: string) => void;
  statusFilter: ApplicationStatus | '';
  setStatusFilter: (s: ApplicationStatus | '') => void;
  onAddClick: () => void;
  onRefreshApplications: () => Promise<void>;
  onCreateJob: (title: string, company: string, rawText: string) => Promise<JobDescription>;
}

const STATUS_CONFIG: Record<ApplicationStatus, { label: string; color: string }> = {
  saved: { label: 'Saved', color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300' },
  applied: { label: 'Applied', color: 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300' },
  screening: { label: 'Screening', color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300' },
  interview: { label: 'Interview', color: 'bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300' },
  offer: { label: 'Offer', color: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
  rejected: { label: 'Rejected', color: 'bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300' },
  withdrawn: { label: 'Withdrawn', color: 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400' },
  ghosted: { label: 'Ghosted', color: 'bg-orange-100 text-orange-800 dark:bg-orange-900/50 dark:text-orange-300' },
};

function ApplicationsTab({
  profileId,
  applications,
  filteredApplications,
  jobList,
  searchQuery,
  setSearchQuery,
  statusFilter,
  setStatusFilter,
  onAddClick,
  onRefreshApplications,
  onCreateJob,
}: ApplicationsTabProps) {
  const [showActivityModal, setShowActivityModal] = useState<string | null>(null);
  const [editingApp, setEditingApp] = useState<JobApplication | null>(null);
  const [appToDelete, setAppToDelete] = useState<JobApplication | null>(null);
  const [expandedJdId, setExpandedJdId] = useState<string | null>(null);

  async function handleAddActivity(appId: string, activity: ApplicationActivity) {
    const app = applications.find(a => a.id === appId);
    if (!app) return;
    try {
      await applicationsApi.update(profileId, appId, {
        activities: [...app.activities, activity],
      });
      await onRefreshApplications();
    } catch (e) {
      console.error('Failed to add activity:', e);
    }
  }

  async function handleUpdateActivity(appId: string, activity: ApplicationActivity) {
    const app = applications.find(a => a.id === appId);
    if (!app) return;
    try {
      await applicationsApi.update(profileId, appId, {
        activities: app.activities.map(a => a.id === activity.id ? activity : a),
      });
      await onRefreshApplications();
    } catch (e) {
      console.error('Failed to update activity:', e);
    }
  }

  async function handleDeleteActivity(appId: string, activityId: string) {
    const app = applications.find(a => a.id === appId);
    if (!app) return;
    try {
      await applicationsApi.update(profileId, appId, {
        activities: app.activities.filter(a => a.id !== activityId),
      });
      await onRefreshApplications();
    } catch (e) {
      console.error('Failed to delete activity:', e);
    }
  }

  async function handleDeleteApplication() {
    if (!appToDelete) return;
    try {
      await applicationsApi.delete(profileId, appToDelete.id);
      await onRefreshApplications();
    } catch (e) {
      console.error('Failed to delete application:', e);
    }
    setAppToDelete(null);
  }

  async function handleUpdateApplication(updatedApp: JobApplication) {
    try {
      await applicationsApi.update(profileId, updatedApp.id, {
        company: updatedApp.company,
        role: updatedApp.role,
        job_description_id: updatedApp.job_description_id,
        company_url: updatedApp.company_url,
        status: updatedApp.status,
        applied_date: updatedApp.applied_date,
        source: updatedApp.source,
        location: updatedApp.location,
        salary_range: updatedApp.salary_range,
        salary_expectations: updatedApp.salary_expectations,
        job_posting_url: updatedApp.job_posting_url,
        contact_name: updatedApp.contact_name,
        contact_email: updatedApp.contact_email,
        notes: updatedApp.notes,
        activities: updatedApp.activities,
      });
      await onRefreshApplications();
    } catch (e) {
      console.error('Failed to update application:', e);
    }
    setEditingApp(null);
  }

  // Stats by status
  const stats = {
    total: applications.length,
    // Active = ongoing applications (not in a final/closed state)
    active: applications.filter(a => !['offer', 'rejected', 'withdrawn', 'ghosted'].includes(a.status)).length,
    saved: applications.filter(a => a.status === 'saved').length,
    applied: applications.filter(a => a.status === 'applied').length,
    screening: applications.filter(a => a.status === 'screening').length,
    interview: applications.filter(a => a.status === 'interview').length,
    offer: applications.filter(a => a.status === 'offer').length,
    rejected: applications.filter(a => a.status === 'rejected').length,
    withdrawn: applications.filter(a => a.status === 'withdrawn').length,
    ghosted: applications.filter(a => a.status === 'ghosted').length,
  };

  return (
    <div className="space-y-4">
      {/* Stats Row */}
      <div className="grid grid-cols-4 md:grid-cols-10 gap-3">
        <Card padding="sm" className="text-center col-span-2 bg-gray-50 dark:bg-gray-800/70 border-gray-200 dark:border-gray-600">
          <p className="text-xl font-bold">
            <span className="text-gray-900 dark:text-white">{stats.total}</span>
            <span className="text-gray-400 dark:text-gray-500 mx-1">/</span>
            <span className="text-cyan-600 dark:text-cyan-400">{stats.active}</span>
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400 whitespace-nowrap">Total / Active</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-gray-600 dark:text-gray-400">{stats.saved}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Saved</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-blue-600 dark:text-blue-400">{stats.applied}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Applied</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-yellow-600 dark:text-yellow-400">{stats.screening}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Screening</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-purple-600 dark:text-purple-400">{stats.interview}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Interview</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-green-600 dark:text-green-400">{stats.offer}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Offers</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-red-600 dark:text-red-400">{stats.rejected}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Rejected</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-gray-500 dark:text-gray-500">{stats.withdrawn}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Withdrawn</p>
        </Card>
        <Card padding="sm" className="text-center">
          <p className="text-xl font-bold text-orange-600 dark:text-orange-400">{stats.ghosted}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400">Ghosted</p>
        </Card>
      </div>

      {/* Search Section */}
      <Card padding="md" className="bg-gray-50 dark:bg-gray-800/50">
        <div className="flex flex-wrap gap-4 items-center">
          <div className="w-1/2 max-w-xs">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Search
            </label>
            <input
              type="text"
              placeholder="Company or role..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full h-10 px-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm"
            />
          </div>
          <div className="w-40">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Status
            </label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as ApplicationStatus | '')}
              className="w-full h-10 px-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm"
            >
              <option value="">All Statuses</option>
              {Object.entries(STATUS_CONFIG).map(([key, { label }]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </div>
          <div className="flex-1" />
          <Button onClick={onAddClick} className="h-10">
            Add Job Application
          </Button>
        </div>
      </Card>

      {/* Applications Table */}
      {filteredApplications.length === 0 ? (
        <Card padding="lg" className="text-center">
          <div className="py-8">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
              <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
              {applications.length === 0 ? 'No applications yet' : 'No matching applications'}
            </h3>
            <p className="text-gray-600 dark:text-gray-400 mb-6">
              {applications.length === 0
                ? 'Start tracking your job applications to stay organized.'
                : 'Try adjusting your filters.'}
            </p>
            {applications.length === 0 && (
              <Button onClick={onAddClick} size="lg">
                Add Job Application
              </Button>
            )}
          </div>
        </Card>
      ) : (
        <Card padding="none" className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 dark:bg-gray-800">
                {/* Header group row */}
                <tr className="border-b border-gray-200 dark:border-gray-700">
                  <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Role</th>
                  <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Status</th>
                  <th className="px-4 py-2 text-left text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top" rowSpan={2}>Location</th>
                  <th className="px-4 py-2 text-center text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider border-b border-gray-200 dark:border-gray-700" colSpan={2}>Salary</th>
                  <th className="px-4 py-2 text-center text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider border-b border-gray-200 dark:border-gray-700" colSpan={2}>Job Description</th>
                  <th className="px-4 py-2 text-center text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wider align-top w-24" rowSpan={2}>Actions</th>
                </tr>
                {/* Sub-header row */}
                <tr className="border-b border-gray-200 dark:border-gray-700">
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Offered</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Expected</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Company</th>
                  <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 dark:text-gray-400 tracking-wider">Local</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
                {filteredApplications.map((app) => {
                  const linkedJob = app.job_description_id ? jobList.find(j => j.id === app.job_description_id) : null;
                  return (
                  <React.Fragment key={app.id}>
                  <tr className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
                    {/* Role */}
                    <td className="px-4 py-3">
                      <span className="font-medium text-gray-900 dark:text-white text-sm">{app.role}</span>
                    </td>
                    {/* Status (read-only) */}
                    <td className="px-4 py-3">
                      <span className={`px-2 py-1 text-xs font-medium rounded-full ${STATUS_CONFIG[app.status].color}`}>
                        {STATUS_CONFIG[app.status].label}
                      </span>
                    </td>
                    {/* Location */}
                    <td className="px-4 py-3">
                      <span className="text-sm text-gray-600 dark:text-gray-400">{app.location || '-'}</span>
                    </td>
                    {/* Offered (salary_range) */}
                    <td className="px-4 py-3">
                      <span className="text-sm text-gray-600 dark:text-gray-400">{formatSalary(app.salary_range)}</span>
                    </td>
                    {/* Expected (salary_expectations) */}
                    <td className="px-4 py-3">
                      <span className="text-sm text-gray-600 dark:text-gray-400">{formatSalary(app.salary_expectations)}</span>
                    </td>
                    {/* Company */}
                    <td className="px-4 py-3">
                      {app.company_url ? (
                        <a
                          href={app.company_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-sm text-primary-600 dark:text-primary-400 hover:underline"
                        >
                          {app.company}
                        </a>
                      ) : (
                        <span className="text-sm text-gray-700 dark:text-gray-300">{app.company}</span>
                      )}
                    </td>
                    {/* Local JD Link (expandable) */}
                    <td className="px-4 py-3 text-center">
                      {linkedJob ? (
                        <button
                          onClick={() => setExpandedJdId(expandedJdId === app.id ? null : app.id)}
                          className="text-primary-600 dark:text-primary-400 hover:underline inline-flex items-center gap-1"
                          title={linkedJob.title || 'Click to expand Job Description'}
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                          <svg className={`w-3 h-3 transition-transform ${expandedJdId === app.id ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                          </svg>
                        </button>
                      ) : (
                        <span className="text-gray-400">-</span>
                      )}
                    </td>
                    {/* Actions */}
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-center gap-1">
                        <button
                          onClick={() => setShowActivityModal(app.id)}
                          className="relative p-1.5 text-gray-500 hover:text-primary-600 dark:hover:text-primary-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
                          title="Activities"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                          </svg>
                          {app.activities.length > 0 && (
                            <span className="absolute -top-1 -right-1 text-[10px] bg-primary-500 text-white w-4 h-4 rounded-full flex items-center justify-center">
                              {app.activities.length}
                            </span>
                          )}
                        </button>
                        <button
                          onClick={() => setEditingApp(app)}
                          className="p-1.5 text-gray-500 hover:text-primary-600 dark:hover:text-primary-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
                          title="Edit"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                          </svg>
                        </button>
                        <button
                          onClick={() => setAppToDelete(app)}
                          className="p-1.5 text-gray-500 hover:text-red-600 dark:hover:text-red-400 hover:bg-gray-100 dark:hover:bg-gray-700 rounded"
                          title="Delete"
                        >
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                          </svg>
                        </button>
                      </div>
                    </td>
                  </tr>
                  {/* Expanded JD Row */}
                  {expandedJdId === app.id && linkedJob && (
                    <tr className="bg-gray-50 dark:bg-gray-800/50">
                      <td colSpan={8} className="px-4 py-4">
                        <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
                          <div className="flex items-start justify-between mb-3">
                            <div>
                              <h4 className="font-semibold text-gray-900 dark:text-white">
                                {linkedJob.title || 'Untitled Position'}
                              </h4>
                              <p className="text-sm text-gray-500 dark:text-gray-400">
                                {linkedJob.company || 'Unknown Company'}
                              </p>
                            </div>
                            {linkedJob.skill_match && (
                              <span className={`px-2 py-1 text-xs font-medium rounded ${
                                linkedJob.skill_match.matched_percentage >= 70
                                  ? 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300'
                                  : linkedJob.skill_match.matched_percentage >= 40
                                  ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300'
                                  : 'bg-red-100 text-red-800 dark:bg-red-900/50 dark:text-red-300'
                              }`}>
                                {linkedJob.skill_match.matched_percentage}% Match
                              </span>
                            )}
                          </div>
                          {linkedJob.raw_text && (
                            <div className="mt-3">
                              <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
                                Job Description
                              </p>
                              <div className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap bg-gray-50 dark:bg-gray-900/50 rounded p-3">
                                {linkedJob.raw_text}
                              </div>
                            </div>
                          )}
                          {linkedJob.key_skills && linkedJob.key_skills.length > 0 && (
                            <div className="mt-3">
                              <p className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider mb-2">
                                Key Skills
                              </p>
                              <div className="flex flex-wrap gap-1">
                                {linkedJob.key_skills.slice(0, 10).map((skill, i) => (
                                  <span
                                    key={i}
                                    className="px-2 py-0.5 text-xs bg-primary-100 text-primary-800 dark:bg-primary-900/50 dark:text-primary-300 rounded"
                                  >
                                    {skill}
                                  </span>
                                ))}
                                {linkedJob.key_skills.length > 10 && (
                                  <span className="px-2 py-0.5 text-xs text-gray-500 dark:text-gray-400">
                                    +{linkedJob.key_skills.length - 10} more
                                  </span>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      </td>
                    </tr>
                  )}
                  </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Activity Modal */}
      {showActivityModal && (
        <ActivityModal
          isOpen={true}
          application={applications.find(a => a.id === showActivityModal)!}
          onClose={() => setShowActivityModal(null)}
          onAddActivity={(activity) => {
            handleAddActivity(showActivityModal, activity);
          }}
          onUpdateActivity={(activity) => {
            handleUpdateActivity(showActivityModal, activity);
          }}
          onDeleteActivity={(activityId) => {
            handleDeleteActivity(showActivityModal, activityId);
          }}
        />
      )}

      {/* Edit Application Modal */}
      {editingApp && (
        <EditApplicationModal
          isOpen={true}
          application={editingApp}
          jobList={jobList}
          onClose={() => setEditingApp(null)}
          onSave={handleUpdateApplication}
          onCreateJob={onCreateJob}
        />
      )}

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={!!appToDelete}
        onClose={() => setAppToDelete(null)}
        onConfirm={handleDeleteApplication}
        title="Delete Application"
        message={`Are you sure you want to delete the application for "${appToDelete?.role || ''}" at "${appToDelete?.company || ''}"? This action cannot be undone.`}
        confirmText="Delete"
        variant="danger"
      />
    </div>
  );
}

// ============================================================================
// Resumes Tab
// ============================================================================

interface ResumesTabProps {
  resumeData: ResumeData | null;
  resumeVersions: ResumeData[];
  apiVersions: ResumeVersion[];
  isUploadingResume: boolean;
  onUpload: (file: File) => Promise<{ extracted_skills: string[] }>;
  onTextSubmit: (text: string) => Promise<{ extracted_skills: string[] }>;
  onClear: () => void;
  onSelectVersion: (data: ResumeData) => void;
  profileId: string;
  subTab: string;
  onSubTabChange: (tab: string) => void;
  onRefreshVersions: () => void;
}

interface OptimizationsTabProps {
  profileId: string;
  savedJobs: JobDescription[];
  detectedIndustry?: string;
  hasResume: boolean;
  subTab: string;
  onSubTabChange: (tab: string) => void;
  onVersionSaved: () => void;
}

function ResumesTab({
  resumeData,
  resumeVersions,
  apiVersions,
  isUploadingResume,
  onUpload,
  onTextSubmit,
  onClear,
  onSelectVersion,
  profileId,
  subTab,
  onSubTabChange,
  onRefreshVersions,
}: ResumesTabProps) {
  const [viewingVersion, setViewingVersion] = useState<ResumeVersion | null>(null);

  return (
    <div className="space-y-6">
      {/* Sub-tabs */}
      <Tabs
        tabs={RESUME_SUB_TABS}
        activeTab={subTab}
        onTabChange={onSubTabChange}
        variant="pills"
      />

      {/* Default Resume Sub-tab */}
      {subTab === 'default' && (
        <>
          <Card padding="lg">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                Default Resume
              </h3>
              {resumeVersions.length > 0 && (
                <select
                  value={resumeData?.version || ''}
                  onChange={(e) => {
                    const version = resumeVersions.find(v => v.version === e.target.value);
                    if (version) onSelectVersion(version);
                  }}
                  className="px-3 py-1.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm"
                >
                  {resumeVersions.map((v) => (
                    <option key={v.version} value={v.version}>
                      {v.version} - {v.created_at ? new Date(v.created_at).toLocaleDateString() : 'Unknown date'}
                    </option>
                  ))}
                </select>
              )}
            </div>
            <ResumeUpload
              onUpload={onUpload}
              onTextSubmit={onTextSubmit}
              isLoading={isUploadingResume}
              uploadedData={resumeData as any}
              onClear={onClear}
            />
          </Card>

      {/* Parsed Resume Details */}
      {resumeData && resumeData.extracted_skills.length > 0 && (
        <div className="space-y-6">
          {/* Contact Information */}
          {(resumeData.name || resumeData.email || resumeData.phone || resumeData.location) && (
            <Card padding="lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Contact Information
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {resumeData.name && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">Name</span>
                    <p className="font-medium text-gray-900 dark:text-white">{resumeData.name}</p>
                  </div>
                )}
                {resumeData.email && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">Email</span>
                    <p className="font-medium text-gray-900 dark:text-white">{resumeData.email}</p>
                  </div>
                )}
                {resumeData.phone && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">Phone</span>
                    <p className="font-medium text-gray-900 dark:text-white">{resumeData.phone}</p>
                  </div>
                )}
                {resumeData.location && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">Location</span>
                    <p className="font-medium text-gray-900 dark:text-white">{resumeData.location}</p>
                  </div>
                )}
                {resumeData.linkedin && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">LinkedIn</span>
                    <a
                      href={resumeData.linkedin.startsWith('http') ? resumeData.linkedin : `https://www.linkedin.com/in/${resumeData.linkedin}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="block font-medium text-blue-600 dark:text-blue-400 hover:underline break-all"
                    >
                      {resumeData.linkedin.startsWith('http')
                        ? resumeData.linkedin
                        : `https://www.linkedin.com/in/${resumeData.linkedin}`}
                    </a>
                  </div>
                )}
                {resumeData.github && (
                  <div>
                    <span className="text-sm text-gray-500 dark:text-gray-400">GitHub</span>
                    <a href={resumeData.github} target="_blank" rel="noopener noreferrer" className="font-medium text-blue-600 dark:text-blue-400 hover:underline">
                      {resumeData.github.replace(/https?:\/\/(www\.)?github\.com\//, '')}
                    </a>
                  </div>
                )}
              </div>
              {/* Metadata badges */}
              <div className="flex flex-wrap gap-2 mt-4">
                {resumeData.detected_industry && (
                  <span className="px-3 py-1 text-sm bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300 rounded-full">
                    {resumeData.detected_industry.charAt(0).toUpperCase() + resumeData.detected_industry.slice(1)}
                  </span>
                )}
                {resumeData.experience_level && (
                  <span className="px-3 py-1 text-sm bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300 rounded-full">
                    {resumeData.experience_level.charAt(0).toUpperCase() + resumeData.experience_level.slice(1)} Level
                  </span>
                )}
              </div>
            </Card>
          )}

          {/* Work Experience */}
          {resumeData.work_experience && resumeData.work_experience.length > 0 && (
            <Card padding="lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Work Experience ({resumeData.work_experience.length})
              </h3>
              <div className="space-y-6">
                {resumeData.work_experience.map((exp, index) => (
                  <div key={index} className={index > 0 ? 'pt-4 border-t border-gray-200 dark:border-gray-700' : ''}>
                    <div className="flex items-start justify-between">
                      <div>
                        <h4 className="font-semibold text-gray-900 dark:text-white">{exp.title}</h4>
                        {exp.company && (
                          <p className="text-gray-600 dark:text-gray-400">{exp.company}</p>
                        )}
                      </div>
                      {(exp.start_date || exp.end_date) && (
                        <span className="text-sm text-gray-500 dark:text-gray-400 whitespace-nowrap">
                          {exp.start_date || '?'} - {exp.end_date || 'Present'}
                        </span>
                      )}
                    </div>
                    {exp.achievements && exp.achievements.length > 0 && (
                      <ul className="list-disc list-inside mt-2 space-y-1">
                        {exp.achievements.map((achievement, aIndex) => (
                          <li key={aIndex} className="text-sm text-gray-600 dark:text-gray-400">
                            {achievement}
                          </li>
                        ))}
                      </ul>
                    )}
                    {exp.description && !exp.achievements?.length && (
                      <p className="text-sm text-gray-600 dark:text-gray-400 mt-2">{exp.description}</p>
                    )}
                    {exp.technologies && exp.technologies.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {exp.technologies.map((tech, tIndex) => (
                          <span key={tIndex} className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400 rounded">
                            {tech}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Education */}
          {resumeData.education && resumeData.education.length > 0 && (
            <Card padding="lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Education ({resumeData.education.length})
              </h3>
              <div className="space-y-4">
                {resumeData.education.map((edu, index) => (
                  <div key={index} className={index > 0 ? 'pt-4 border-t border-gray-200 dark:border-gray-700' : ''}>
                    <div className="flex items-start justify-between">
                      <div>
                        <h4 className="font-semibold text-gray-900 dark:text-white">{edu.degree}</h4>
                        {edu.institution && (
                          <p className="text-gray-600 dark:text-gray-400">{edu.institution}</p>
                        )}
                      </div>
                      {edu.graduation_date && (
                        <span className="text-sm text-gray-500 dark:text-gray-400">{edu.graduation_date}</span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-2 mt-2">
                      {edu.field_of_study && (
                        <span className="text-sm text-gray-600 dark:text-gray-400">{edu.field_of_study}</span>
                      )}
                      {edu.gpa && (
                        <span className="text-sm text-gray-600 dark:text-gray-400">GPA: {edu.gpa}</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Skills & Certifications */}
          <Card padding="lg">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
              Skills & Qualifications
            </h3>

            {/* Technical Skills by Category */}
            {resumeData.enhanced_skills && resumeData.enhanced_skills.length > 0 && (
              <div className="mb-6">
                <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Technical Skills ({resumeData.enhanced_skills.length})
                </h4>
                <div className="flex flex-wrap gap-2">
                  {resumeData.enhanced_skills.map((skill, index) => (
                    <span
                      key={index}
                      className={`px-2 py-1 text-sm rounded-full ${
                        skill.proficiency === 'expert'
                          ? 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300'
                          : skill.proficiency === 'advanced'
                          ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300'
                          : skill.proficiency === 'intermediate'
                          ? 'bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300'
                          : 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300'
                      }`}
                      title={`${skill.category} • ${skill.proficiency}${skill.years_experience ? ` • ${skill.years_experience} years` : ''}`}
                    >
                      {skill.name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Soft Skills */}
            {resumeData.soft_skills && resumeData.soft_skills.length > 0 && (
              <div className="mb-6">
                <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Soft Skills ({resumeData.soft_skills.length})
                </h4>
                <div className="flex flex-wrap gap-2">
                  {resumeData.soft_skills.map((skill, index) => (
                    <span key={index} className="px-2 py-1 text-sm bg-indigo-100 text-indigo-800 dark:bg-indigo-900/50 dark:text-indigo-300 rounded-full">
                      {skill}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Certifications */}
            {resumeData.certifications && resumeData.certifications.length > 0 && (
              <div className="mb-6">
                <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Certifications ({resumeData.certifications.length})
                </h4>
                <div className="flex flex-wrap gap-2">
                  {resumeData.certifications.map((cert, index) => (
                    <span key={index} className="px-2 py-1 text-sm bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-300 rounded-full">
                      {cert}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Languages */}
            {resumeData.languages && resumeData.languages.length > 0 && (
              <div>
                <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Languages ({resumeData.languages.length})
                </h4>
                <div className="flex flex-wrap gap-2">
                  {resumeData.languages.map((lang, index) => (
                    <span key={index} className="px-2 py-1 text-sm bg-teal-100 text-teal-800 dark:bg-teal-900/50 dark:text-teal-300 rounded-full">
                      {lang}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </Card>

          {/* Key Achievements */}
          {resumeData.key_achievements && resumeData.key_achievements.length > 0 && (
            <Card padding="lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Key Achievements ({resumeData.key_achievements.length})
              </h3>
              <div className="space-y-3">
                {resumeData.key_achievements.map((achievement, index) => (
                  <div key={index} className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                    <div className="flex-shrink-0 w-8 h-8 bg-green-100 dark:bg-green-900/50 rounded-full flex items-center justify-center">
                      <svg className="w-4 h-4 text-green-600 dark:text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    </div>
                    <div className="flex-1">
                      <p className="text-gray-800 dark:text-gray-200">{achievement.text}</p>
                      <div className="flex flex-wrap gap-2 mt-2">
                        <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 dark:bg-blue-900/50 dark:text-blue-400 rounded">
                          {achievement.action_verb}
                        </span>
                        {achievement.impact_metrics && (
                          <span className="text-xs px-2 py-0.5 bg-green-100 text-green-700 dark:bg-green-900/50 dark:text-green-400 rounded">
                            {achievement.impact_metrics}
                          </span>
                        )}
                        {achievement.category && (
                          <span className="text-xs px-2 py-0.5 bg-gray-200 text-gray-700 dark:bg-gray-700 dark:text-gray-400 rounded">
                            {achievement.category}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Projects */}
          {resumeData.projects && resumeData.projects.length > 0 && (
            <Card padding="lg">
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Projects ({resumeData.projects.length})
              </h3>
              <div className="space-y-4">
                {resumeData.projects.map((project, index) => (
                  <div key={index} className={index > 0 ? 'pt-4 border-t border-gray-200 dark:border-gray-700' : ''}>
                    <div className="flex items-start justify-between">
                      <h4 className="font-semibold text-gray-900 dark:text-white">{project.name}</h4>
                      {project.url && (
                        <a href={project.url} target="_blank" rel="noopener noreferrer" className="text-sm text-blue-600 dark:text-blue-400 hover:underline">
                          View
                        </a>
                      )}
                    </div>
                    {project.description && (
                      <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{project.description}</p>
                    )}
                    {project.technologies && project.technologies.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {project.technologies.map((tech, tIndex) => (
                          <span key={tIndex} className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400 rounded">
                            {tech}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
        </>
      )}

      {/* Versions Sub-tab */}
      {subTab === 'versions' && (
        <Card padding="lg">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Resume Versions
          </h3>
          <ResumeVersionsList
            profileId={profileId}
            versions={apiVersions}
            onRefresh={onRefreshVersions}
            onViewVersion={(version) => setViewingVersion(version)}
          />
        </Card>
      )}

      {/* Version View Modal */}
      <Modal
        isOpen={!!viewingVersion}
        onClose={() => setViewingVersion(null)}
        title={viewingVersion?.name || 'Resume Version'}
        size="xl"
      >
        {viewingVersion && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2 mb-4">
              <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${
                viewingVersion.source === 'uploaded' ? 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300' :
                viewingVersion.source === 'pasted' ? 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400' :
                viewingVersion.source === 'ats_optimized' ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' :
                'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400'
              }`}>
                {viewingVersion.source.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}
              </span>
              {viewingVersion.is_default && (
                <span className="px-2 py-0.5 text-xs font-medium bg-primary-100 text-primary-700 dark:bg-primary-900/50 dark:text-primary-400 rounded-full">
                  Default
                </span>
              )}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400">
              Created: {new Date(viewingVersion.created_at).toLocaleString()}
            </div>
            {viewingVersion.extracted_skills && viewingVersion.extracted_skills.length > 0 && (
              <div>
                <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Skills</h4>
                <div className="flex flex-wrap gap-1">
                  {viewingVersion.extracted_skills.map((skill, i) => (
                    <span key={i} className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400 rounded">
                      {skill}
                    </span>
                  ))}
                </div>
              </div>
            )}
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Content</h4>
              <div className="max-h-96 overflow-y-auto bg-gray-50 dark:bg-gray-800 rounded-lg p-4">
                <pre className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap font-mono">
                  {viewingVersion.raw_text}
                </pre>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

// ============================================================================
// Optimizations Tab
// ============================================================================

function OptimizationsTab({
  profileId,
  savedJobs,
  detectedIndustry,
  hasResume,
  subTab,
  onSubTabChange,
  onVersionSaved,
}: OptimizationsTabProps) {
  if (!hasResume) {
    return (
      <Card padding="lg">
        <div className="text-center py-12">
          <div className="w-16 h-16 mx-auto mb-4 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">Upload a Resume First</h3>
          <p className="text-gray-500 dark:text-gray-400">
            To use resume optimization tools, please upload or paste your resume in the Resumes tab first.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Sub-tabs */}
      <Tabs
        tabs={OPTIMIZATION_SUB_TABS}
        activeTab={subTab}
        onTabChange={onSubTabChange}
        variant="pills"
      />

      {/* Sub-tab Content */}
      <Card padding="lg">
        {subTab === 'critique' && (
          <ResumeCritiquePanel profileId={profileId} />
        )}

        {subTab === 'ats' && (
          <ATSOptimizationPanel
            profileId={profileId}
            onVersionSaved={onVersionSaved}
          />
        )}

        {subTab === 'tailor' && (
          <TailorForJobPanel
            profileId={profileId}
            savedJobs={savedJobs}
          />
        )}

        {subTab === 'keywords' && (
          <KeywordAnalysisPanel
            profileId={profileId}
            savedJobs={savedJobs}
            detectedIndustry={detectedIndustry}
          />
        )}
      </Card>
    </div>
  );
}

// ============================================================================
// Helper Components
// ============================================================================

function JobDetailCard({ job, onDelete }: { job: JobDescription; onDelete: () => void }) {
  return (
    <Card padding="lg">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-xl font-semibold text-gray-900 dark:text-white">
            {job.title || 'Untitled Position'}
          </h3>
          <p className="text-gray-500 dark:text-gray-400">
            {job.company || 'Unknown Company'}
            {job.seniority_level && ` • ${job.seniority_level} level`}
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={onDelete}
          className="text-red-600 hover:text-red-700 hover:bg-red-50 dark:hover:bg-red-900/20"
        >
          Delete
        </Button>
      </div>

      {/* Key Skills */}
      {job.key_skills && job.key_skills.length > 0 && (
        <div className="mb-4">
          <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Key Skills</h4>
          <div className="flex flex-wrap gap-2">
            {job.key_skills.map((skill) => (
              <span
                key={skill}
                className="px-3 py-1 text-sm bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-200 rounded-full"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Requirements */}
      {job.extracted_requirements && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
          {job.extracted_requirements.required && job.extracted_requirements.required.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Required</h4>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {job.extracted_requirements.required.slice(0, 5).map((req, i) => (
                  <li key={i}>{typeof req === 'string' ? req : req.text}</li>
                ))}
              </ul>
            </div>
          )}
          {job.extracted_requirements.preferred && job.extracted_requirements.preferred.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Preferred</h4>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {job.extracted_requirements.preferred.slice(0, 5).map((pref, i) => (
                  <li key={i}>{typeof pref === 'string' ? pref : pref.text}</li>
                ))}
              </ul>
            </div>
          )}
          {job.extracted_requirements.nice_to_have && job.extracted_requirements.nice_to_have.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Nice to Have</h4>
              <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                {job.extracted_requirements.nice_to_have.slice(0, 5).map((item, i) => (
                  <li key={i}>{typeof item === 'string' ? item : item.text}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Original Description */}
      {job.raw_text && (
        <details className="group">
          <summary className="cursor-pointer text-sm font-medium text-gray-700 dark:text-gray-300 hover:text-primary-600 dark:hover:text-primary-400">
            View Original Description
          </summary>
          <div className="mt-2 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg max-h-64 overflow-y-auto">
            <p className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap">
              {job.raw_text}
            </p>
          </div>
        </details>
      )}

      <p className="mt-4 text-xs text-gray-400 dark:text-gray-500">
        Added {new Date(job.created_at).toLocaleDateString()}
      </p>
    </Card>
  );
}

function JobCard({
  job,
  onSelect,
  onDelete,
  isSelected,
}: {
  job: JobDescription;
  onSelect: () => void;
  onDelete: () => void;
  isSelected: boolean;
}) {
  return (
    <Card
      padding="md"
      className={`cursor-pointer hover:shadow-md transition-shadow ${
        isSelected ? 'ring-2 ring-primary-500' : ''
      }`}
      onClick={onSelect}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-gray-900 dark:text-white truncate">
            {job.title || 'Untitled Position'}
          </h3>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {job.company || 'Unknown Company'}
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={(e) => {
            e.stopPropagation();
            onDelete();
          }}
          className="text-red-600 hover:text-red-700"
        >
          Delete
        </Button>
      </div>

      {job.key_skills && job.key_skills.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1">
          {job.key_skills.slice(0, 4).map((skill) => (
            <span
              key={skill}
              className="px-2 py-0.5 text-xs bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-200 rounded-full"
            >
              {skill}
            </span>
          ))}
          {job.key_skills.length > 4 && (
            <span className="text-xs text-gray-500">+{job.key_skills.length - 4}</span>
          )}
        </div>
      )}

      <p className="mt-3 text-xs text-gray-400">
        {new Date(job.created_at).toLocaleDateString()}
      </p>
    </Card>
  );
}

function _ApplicationCard({
  application,
  isExpanded,
  onToggle,
  onStatusChange,
  onAddActivity,
  onDelete,
}: {
  application: JobApplication;
  isExpanded: boolean;
  onToggle: () => void;
  onStatusChange: (status: ApplicationStatus) => void;
  onAddActivity: () => void;
  onDelete: () => void;
}) {
  const statusConfig = STATUS_CONFIG[application.status];

  return (
    <Card padding="md">
      <div className="flex items-center justify-between">
        <div className="flex-1 cursor-pointer" onClick={onToggle}>
          <h3 className="font-semibold text-gray-900 dark:text-white">
            {application.role}
          </h3>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {application.company}
            {application.location && ` • ${application.location}`}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={application.status}
            onChange={(e) => onStatusChange(e.target.value as ApplicationStatus)}
            onClick={(e) => e.stopPropagation()}
            className={`px-3 py-1 text-sm font-medium rounded-full border-0 ${statusConfig.color}`}
          >
            {Object.entries(STATUS_CONFIG).map(([key, { label }]) => (
              <option key={key} value={key}>{label}</option>
            ))}
          </select>
          <button onClick={onToggle} className="text-gray-400 hover:text-gray-600">
            <svg
              className={`w-5 h-5 transition-transform ${isExpanded ? 'rotate-180' : ''}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </button>
        </div>
      </div>

      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200 dark:border-gray-700 space-y-4">
          {/* Details Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            {application.applied_date && (
              <div>
                <p className="text-gray-500 dark:text-gray-400">Applied</p>
                <p className="font-medium text-gray-900 dark:text-white">
                  {new Date(application.applied_date).toLocaleDateString()}
                </p>
              </div>
            )}
            {application.source && (
              <div>
                <p className="text-gray-500 dark:text-gray-400">Source</p>
                <p className="font-medium text-gray-900 dark:text-white">{application.source}</p>
              </div>
            )}
            {application.salary_range && (
              <div>
                <p className="text-gray-500 dark:text-gray-400">Salary Range</p>
                <p className="font-medium text-gray-900 dark:text-white">{application.salary_range}</p>
              </div>
            )}
            {application.contact_name && (
              <div>
                <p className="text-gray-500 dark:text-gray-400">Contact</p>
                <p className="font-medium text-gray-900 dark:text-white">{application.contact_name}</p>
              </div>
            )}
          </div>

          {/* Notes */}
          {application.notes && (
            <div>
              <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">Notes</p>
              <p className="text-sm text-gray-700 dark:text-gray-300">{application.notes}</p>
            </div>
          )}

          {/* Activity Timeline */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-700 dark:text-gray-300">Activity</p>
              <Button variant="secondary" size="sm" onClick={onAddActivity}>
                Add Activity
              </Button>
            </div>
            {application.activities.length > 0 ? (
              <div className="space-y-2">
                {application.activities.slice().reverse().map((activity) => (
                  <div key={activity.id} className="flex gap-3 text-sm">
                    <span className="text-gray-400 dark:text-gray-500 whitespace-nowrap">
                      {new Date(activity.date).toLocaleDateString()}
                    </span>
                    <span className="px-2 py-0.5 bg-gray-100 dark:bg-gray-700 rounded text-xs capitalize">
                      {activity.type.replace('_', ' ')}
                    </span>
                    <span className="text-gray-700 dark:text-gray-300">{activity.description}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-400">No activity recorded yet</p>
            )}
          </div>

          {/* Actions */}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" size="sm" onClick={onDelete} className="text-red-600">
              Delete
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}

function AddApplicationModal({
  isOpen,
  onClose,
  profileId,
  onSave,
  onCreateJob,
}: {
  isOpen: boolean;
  onClose: () => void;
  profileId: string;
  onSave: () => Promise<void>;
  onCreateJob: (title: string, company: string, rawText: string) => Promise<JobDescription>;
}) {
  const [company, setCompany] = useState('');
  const [companyUrl, setCompanyUrl] = useState('');
  const [role, setRole] = useState('');
  const [status, setStatus] = useState<ApplicationStatus>('saved');
  const [source, setSource] = useState('');
  const [location, setLocation] = useState('');
  const [salaryRange, setSalaryRange] = useState('');
  const [salaryExpectations, setSalaryExpectations] = useState('');
  const [jobPostingUrl, setJobPostingUrl] = useState('');
  const [contactName, setContactName] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [notes, setNotes] = useState('');

  // Job Description state
  const [jdMode, setJdMode] = useState<'none' | 'new'>('none');
  const [newJdText, setNewJdText] = useState('');
  const [isCreatingJd, setIsCreatingJd] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [jdError, setJdError] = useState<string | null>(null);

  async function handleSubmit() {
    if (!company.trim() || !role.trim() || !profileId) return;

    setIsSubmitting(true);
    let jobDescriptionId: string | undefined = undefined;

    // If creating new JD, do that first
    if (jdMode === 'new' && newJdText.trim().length >= 50) {
      try {
        setIsCreatingJd(true);
        setJdError(null);
        const newJob = await onCreateJob(role.trim(), company.trim(), newJdText.trim());
        jobDescriptionId = newJob.id;
      } catch (err) {
        setJdError(err instanceof Error ? err.message : 'Failed to create job description');
        setIsCreatingJd(false);
        setIsSubmitting(false);
        return;
      } finally {
        setIsCreatingJd(false);
      }
    }

    try {
      await applicationsApi.create(profileId, {
        company: company.trim(),
        role: role.trim(),
        job_description_id: jobDescriptionId,
        company_url: companyUrl.trim() || undefined,
        status,
        source: source.trim() || undefined,
        location: location.trim() || undefined,
        salary_range: salaryRange.trim() || undefined,
        salary_expectations: salaryExpectations.trim() || undefined,
        job_posting_url: jobPostingUrl.trim() || undefined,
        contact_name: contactName.trim() || undefined,
        contact_email: contactEmail.trim() || undefined,
        notes: notes.trim() || undefined,
        activities: [],
      });
      await onSave();
      resetForm();
    } catch (err) {
      console.error('Failed to create application:', err);
      setJdError(err instanceof Error ? err.message : 'Failed to create application');
    } finally {
      setIsSubmitting(false);
    }
  }

  function resetForm() {
    setCompany('');
    setCompanyUrl('');
    setRole('');
    setStatus('saved');
    setSource('');
    setLocation('');
    setSalaryRange('');
    setSalaryExpectations('');
    setJobPostingUrl('');
    setContactName('');
    setContactEmail('');
    setNotes('');
    setJdMode('none');
    setNewJdText('');
    setJdError(null);
  }

  const canSubmit = company.trim() && role.trim() && !isCreatingJd && !isSubmitting &&
    (jdMode !== 'new' || newJdText.trim().length >= 50);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Add Job Application"
      size="2xl"
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={isSubmitting}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={!canSubmit} isLoading={isSubmitting || isCreatingJd}>
            {isSubmitting ? 'Adding...' : isCreatingJd ? 'Creating...' : 'Add Application'}
          </Button>
        </>
      }
    >
      <div className="max-h-[70vh] overflow-y-auto space-y-4 pr-2">
        {/* Row 1: Company, Company URL, Role */}
        <div className="grid grid-cols-3 gap-4">
          <Input
            label="Company *"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="e.g., Google"
          />
          <Input
            label="Company URL"
            value={companyUrl}
            onChange={(e) => setCompanyUrl(e.target.value)}
            placeholder="https://company.com"
          />
          <Input
            label="Role *"
            value={role}
            onChange={(e) => setRole(e.target.value)}
            placeholder="e.g., Senior Engineer"
          />
        </div>

        {/* Row 2: Status, Location, Source */}
        <div className="grid grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Status
            </label>
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value as ApplicationStatus)}
              className="w-full px-4 py-2.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
            >
              {Object.entries(STATUS_CONFIG).map(([key, { label }]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </div>
          <Input
            label="Location"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g., San Francisco, CA"
          />
          <Input
            label="Source"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="e.g., LinkedIn, Referral"
          />
        </div>

        {/* Row 3: Salary Range, Expectations, Job Posting URL */}
        <div className="grid grid-cols-3 gap-4">
          <Input
            label="Salary Offered"
            value={salaryRange}
            onChange={(e) => setSalaryRange(e.target.value)}
            placeholder="e.g., $150k-$180k"
          />
          <Input
            label="Your Expectations"
            value={salaryExpectations}
            onChange={(e) => setSalaryExpectations(e.target.value)}
            placeholder="e.g., $170k+"
          />
          <Input
            label="Job Posting URL"
            value={jobPostingUrl}
            onChange={(e) => setJobPostingUrl(e.target.value)}
            placeholder="https://careers.company.com/job/123"
          />
        </div>

        {/* Row 4: Contact Name, Contact Email */}
        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Contact Name"
            value={contactName}
            onChange={(e) => setContactName(e.target.value)}
            placeholder="e.g., Jane Smith"
          />
          <Input
            label="Contact Email"
            value={contactEmail}
            onChange={(e) => setContactEmail(e.target.value)}
            placeholder="e.g., jane@company.com"
          />
        </div>

        {/* Job Description Section */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Job Description (used for tailored interview prep)
          </label>
          <div className="flex gap-2 mb-3">
            <button
              type="button"
              onClick={() => setJdMode('none')}
              className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                jdMode === 'none'
                  ? 'bg-primary-100 border-primary-500 text-primary-700 dark:bg-primary-900/50 dark:border-primary-500 dark:text-primary-300'
                  : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              Skip
            </button>
            <button
              type="button"
              onClick={() => setJdMode('new')}
              className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                jdMode === 'new'
                  ? 'bg-primary-100 border-primary-500 text-primary-700 dark:bg-primary-900/50 dark:border-primary-500 dark:text-primary-300'
                  : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              Paste New
            </button>
          </div>

          {jdMode === 'new' && (
            <div>
              <textarea
                value={newJdText}
                onChange={(e) => setNewJdText(e.target.value)}
                placeholder="Paste the job description here (min 50 characters)..."
                rows={5}
                className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white resize-none ${
                  jdError ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'
                }`}
              />
              <div className="flex justify-between items-center mt-1">
                <span className={`text-xs ${newJdText.length >= 50 ? 'text-green-600 dark:text-green-400' : 'text-gray-500 dark:text-gray-400'}`}>
                  {newJdText.length}/50 characters min
                </span>
                {jdError && (
                  <span className="text-xs text-red-600 dark:text-red-400">{jdError}</span>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Notes - full width */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Notes
          </label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Any additional notes..."
            rows={2}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white resize-none"
          />
        </div>
      </div>
    </Modal>
  );
}

const ACTIVITY_TYPE_CONFIG: Record<ApplicationActivity['type'], { label: string; icon: string; color: string }> = {
  applied: { label: 'Applied', icon: '📤', color: 'bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300' },
  email: { label: 'Email', icon: '📧', color: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300' },
  call: { label: 'Call', icon: '📞', color: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
  interview: { label: 'Interview', icon: '👥', color: 'bg-purple-100 text-purple-800 dark:bg-purple-900/50 dark:text-purple-300' },
  follow_up: { label: 'Follow Up', icon: '🔄', color: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/50 dark:text-yellow-300' },
  offer: { label: 'Offer', icon: '🎉', color: 'bg-green-100 text-green-800 dark:bg-green-900/50 dark:text-green-300' },
  note: { label: 'Note', icon: '📝', color: 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400' },
};

function ActivityModal({
  isOpen,
  application,
  onClose,
  onAddActivity,
  onUpdateActivity,
  onDeleteActivity,
}: {
  isOpen: boolean;
  application: JobApplication;
  onClose: () => void;
  onAddActivity: (activity: ApplicationActivity) => void;
  onUpdateActivity: (activity: ApplicationActivity) => void;
  onDeleteActivity: (activityId: string) => void;
}) {
  const [showAddForm, setShowAddForm] = useState(false);
  const [editingActivity, setEditingActivity] = useState<ApplicationActivity | null>(null);
  const [type, setType] = useState<ApplicationActivity['type']>('note');
  const [description, setDescription] = useState('');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);

  function resetForm() {
    setType('note');
    setDescription('');
    setDate(new Date().toISOString().split('T')[0]);
    setShowAddForm(false);
    setEditingActivity(null);
  }

  function handleSubmit() {
    if (!description.trim()) return;

    if (editingActivity) {
      onUpdateActivity({
        ...editingActivity,
        type,
        description: description.trim(),
        date: new Date(date).toISOString(),
      });
    } else {
      onAddActivity({
        id: crypto.randomUUID(),
        type,
        description: description.trim(),
        date: new Date(date).toISOString(),
      });
    }

    resetForm();
  }

  function handleEdit(activity: ApplicationActivity) {
    setEditingActivity(activity);
    setType(activity.type);
    setDescription(activity.description);
    setDate(new Date(activity.date).toISOString().split('T')[0]);
    setShowAddForm(false);
  }

  function handleDelete(activityId: string) {
    if (confirm('Are you sure you want to delete this activity?')) {
      onDeleteActivity(activityId);
    }
  }

  const sortedActivities = [...application.activities].sort(
    (a, b) => new Date(b.date).getTime() - new Date(a.date).getTime()
  );

  const isEditing = showAddForm || editingActivity;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={`Activities - ${application.role} at ${application.company}`}
      size="lg"
      footer={
        isEditing ? (
          <>
            <Button variant="secondary" onClick={resetForm}>Cancel</Button>
            <Button onClick={handleSubmit} disabled={!description.trim()}>
              {editingActivity ? 'Save Changes' : 'Add Activity'}
            </Button>
          </>
        ) : (
          <Button variant="secondary" onClick={onClose}>Close</Button>
        )
      }
    >
      <div className="space-y-4">
        {/* Add/Edit Activity Form */}
        {isEditing ? (
          <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg space-y-4">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300">
                {editingActivity ? 'Edit Activity' : 'New Activity'}
              </h4>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Type
                </label>
                <select
                  value={type}
                  onChange={(e) => setType(e.target.value as ApplicationActivity['type'])}
                  className="w-full px-4 py-2.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
                >
                  <option value="applied">Applied</option>
                  <option value="email">Email</option>
                  <option value="call">Call</option>
                  <option value="interview">Interview</option>
                  <option value="follow_up">Follow Up</option>
                  <option value="offer">Offer</option>
                  <option value="note">Note</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Date
                </label>
                <input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="w-full px-4 py-2.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Description
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="What happened?"
                rows={3}
                className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white resize-none"
              />
            </div>
          </div>
        ) : (
          <Button onClick={() => setShowAddForm(true)} className="w-full">
            <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Add Activity
          </Button>
        )}

        {/* Activity List */}
        {sortedActivities.length === 0 ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <svg className="w-12 h-12 mx-auto mb-3 text-gray-300 dark:text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            <p>No activities recorded yet</p>
            <p className="text-sm">Add your first activity to start tracking</p>
          </div>
        ) : (
          <div className="space-y-3 max-h-80 overflow-y-auto">
            {sortedActivities.map((activity) => {
              const config = ACTIVITY_TYPE_CONFIG[activity.type];
              const isCurrentEdit = editingActivity?.id === activity.id;
              return (
                <div
                  key={activity.id}
                  className={`flex items-start gap-3 p-3 rounded-lg ${
                    isCurrentEdit
                      ? 'bg-primary-50 dark:bg-primary-900/20 ring-2 ring-primary-500'
                      : 'bg-gray-50 dark:bg-gray-800'
                  }`}
                >
                  <span className="text-lg">{config.icon}</span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`px-2 py-0.5 text-xs font-medium rounded ${config.color}`}>
                        {config.label}
                      </span>
                      <span className="text-xs text-gray-500 dark:text-gray-400">
                        {new Date(activity.date).toLocaleDateString()}
                      </span>
                    </div>
                    <p className="text-sm text-gray-700 dark:text-gray-300">{activity.description}</p>
                  </div>
                  {!isEditing && (
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => handleEdit(activity)}
                        className="p-1 text-gray-400 hover:text-primary-600 dark:hover:text-primary-400 rounded"
                        title="Edit"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                        </svg>
                      </button>
                      <button
                        onClick={() => handleDelete(activity.id)}
                        className="p-1 text-gray-400 hover:text-red-600 dark:hover:text-red-400 rounded"
                        title="Delete"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </Modal>
  );
}

function EditApplicationModal({
  isOpen,
  application,
  jobList,
  onClose,
  onSave,
  onCreateJob,
}: {
  isOpen: boolean;
  application: JobApplication;
  jobList: JobDescription[];
  onClose: () => void;
  onSave: (app: JobApplication) => void;
  onCreateJob: (title: string, company: string, rawText: string) => Promise<JobDescription>;
}) {
  const [company, setCompany] = useState(application.company);
  const [companyUrl, setCompanyUrl] = useState(application.company_url || '');
  const [role, setRole] = useState(application.role);
  const [status, setStatus] = useState<ApplicationStatus>(application.status);
  const [source, setSource] = useState(application.source || '');
  const [location, setLocation] = useState(application.location || '');
  const [salaryRange, setSalaryRange] = useState(application.salary_range || '');
  const [salaryExpectations, setSalaryExpectations] = useState(application.salary_expectations || '');
  const [jobPostingUrl, setJobPostingUrl] = useState(application.job_posting_url || '');
  const [contactName, setContactName] = useState(application.contact_name || '');
  const [contactEmail, setContactEmail] = useState(application.contact_email || '');
  const [notes, setNotes] = useState(application.notes || '');

  // Job Description state - 'keep' means keep existing JD (if any)
  const [jdMode, setJdMode] = useState<'keep' | 'none' | 'new'>(
    application.job_description_id ? 'keep' : 'none'
  );
  const [newJdText, setNewJdText] = useState('');
  const [isCreatingJd, setIsCreatingJd] = useState(false);
  const [jdError, setJdError] = useState<string | null>(null);

  // Get linked job info for display
  const linkedJob = application.job_description_id
    ? jobList.find(j => j.id === application.job_description_id)
    : null;

  // Reset form when application changes
  useEffect(() => {
    setCompany(application.company);
    setCompanyUrl(application.company_url || '');
    setRole(application.role);
    setStatus(application.status);
    setSource(application.source || '');
    setLocation(application.location || '');
    setSalaryRange(application.salary_range || '');
    setSalaryExpectations(application.salary_expectations || '');
    setJobPostingUrl(application.job_posting_url || '');
    setContactName(application.contact_name || '');
    setContactEmail(application.contact_email || '');
    setNotes(application.notes || '');
    setJdMode(application.job_description_id ? 'keep' : 'none');
    setNewJdText('');
    setJdError(null);
  }, [application]);

  async function handleSubmit() {
    if (!company.trim() || !role.trim()) return;

    let jobDescriptionId: string | undefined = undefined;

    // If creating new JD, do that first
    if (jdMode === 'new' && newJdText.trim().length >= 50) {
      try {
        setIsCreatingJd(true);
        setJdError(null);
        const newJob = await onCreateJob(role.trim(), company.trim(), newJdText.trim());
        jobDescriptionId = newJob.id;
      } catch (err) {
        setJdError(err instanceof Error ? err.message : 'Failed to create job description');
        setIsCreatingJd(false);
        return;
      } finally {
        setIsCreatingJd(false);
      }
    } else if (jdMode === 'keep' && application.job_description_id) {
      jobDescriptionId = application.job_description_id;
    }
    // jdMode === 'none' means no JD (jobDescriptionId stays undefined)

    onSave({
      ...application,
      company: company.trim(),
      company_url: companyUrl.trim() || undefined,
      role: role.trim(),
      status,
      source: source.trim() || undefined,
      location: location.trim() || undefined,
      salary_range: salaryRange.trim() || undefined,
      salary_expectations: salaryExpectations.trim() || undefined,
      job_posting_url: jobPostingUrl.trim() || undefined,
      job_description_id: jobDescriptionId,
      contact_name: contactName.trim() || undefined,
      contact_email: contactEmail.trim() || undefined,
      notes: notes.trim() || undefined,
    });
  }

  const canSubmit = company.trim() && role.trim() && !isCreatingJd &&
    (jdMode !== 'new' || newJdText.trim().length >= 50);

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Edit Application"
      size="2xl"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSubmit} disabled={!canSubmit} isLoading={isCreatingJd}>
            {isCreatingJd ? 'Creating...' : 'Save Changes'}
          </Button>
        </>
      }
    >
      <div className="space-y-4 max-h-[70vh] overflow-y-auto pr-2">
        <div className="grid grid-cols-3 gap-4">
          <Input
            label="Company *"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="e.g., Google"
          />
          <Input
            label="Company URL"
            value={companyUrl}
            onChange={(e) => setCompanyUrl(e.target.value)}
            placeholder="https://company.com"
          />
          <Input
            label="Role *"
            value={role}
            onChange={(e) => setRole(e.target.value)}
            placeholder="e.g., Senior Engineer"
          />
        </div>

        <div className="grid grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Status
            </label>
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value as ApplicationStatus)}
              className="w-full px-4 py-2.5 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white"
            >
              {Object.entries(STATUS_CONFIG).map(([key, { label }]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </div>
          <Input
            label="Location"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g., San Francisco, CA"
          />
          <Input
            label="Source"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            placeholder="e.g., LinkedIn, Referral"
          />
        </div>

        <div className="grid grid-cols-3 gap-4">
          <Input
            label="Salary Offered"
            value={salaryRange}
            onChange={(e) => setSalaryRange(e.target.value)}
            placeholder="e.g., $150k-$180k"
          />
          <Input
            label="Your Expectations"
            value={salaryExpectations}
            onChange={(e) => setSalaryExpectations(e.target.value)}
            placeholder="e.g., $170k+"
          />
          <Input
            label="Job Posting URL"
            value={jobPostingUrl}
            onChange={(e) => setJobPostingUrl(e.target.value)}
            placeholder="https://careers.company.com/job/123"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Input
            label="Contact Name"
            value={contactName}
            onChange={(e) => setContactName(e.target.value)}
            placeholder="e.g., Jane Smith"
          />
          <Input
            label="Contact Email"
            value={contactEmail}
            onChange={(e) => setContactEmail(e.target.value)}
            placeholder="e.g., jane@company.com"
          />
        </div>

        {/* Job Description Section */}
        <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Job Description (for tailored interview prep)
          </label>

          {/* Show current JD info if exists */}
          {linkedJob && jdMode === 'keep' && (
            <div className="mb-3 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Currently linked to: <span className="font-medium text-gray-900 dark:text-white">{linkedJob.title || 'Untitled'}</span>
                {linkedJob.company && <span> @ {linkedJob.company}</span>}
              </p>
            </div>
          )}

          <div className="flex gap-2 mb-3">
            {application.job_description_id && (
              <button
                type="button"
                onClick={() => { setJdMode('keep'); setNewJdText(''); }}
                className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                  jdMode === 'keep'
                    ? 'bg-primary-100 border-primary-500 text-primary-700 dark:bg-primary-900/50 dark:border-primary-500 dark:text-primary-300'
                    : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
                }`}
              >
                Keep Current
              </button>
            )}
            <button
              type="button"
              onClick={() => { setJdMode('none'); setNewJdText(''); }}
              className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                jdMode === 'none'
                  ? 'bg-primary-100 border-primary-500 text-primary-700 dark:bg-primary-900/50 dark:border-primary-500 dark:text-primary-300'
                  : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              {application.job_description_id ? 'Remove' : 'None'}
            </button>
            <button
              type="button"
              onClick={() => setJdMode('new')}
              className={`px-3 py-1.5 text-sm rounded-lg border transition-colors ${
                jdMode === 'new'
                  ? 'bg-primary-100 border-primary-500 text-primary-700 dark:bg-primary-900/50 dark:border-primary-500 dark:text-primary-300'
                  : 'bg-white dark:bg-gray-800 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700'
              }`}
            >
              {application.job_description_id ? 'Replace' : 'Paste New'}
            </button>
          </div>

          {jdMode === 'new' && (
            <div>
              <textarea
                value={newJdText}
                onChange={(e) => setNewJdText(e.target.value)}
                placeholder="Paste the job description here (min 50 characters)..."
                rows={5}
                className={`w-full px-4 py-3 border rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white resize-none ${
                  jdError ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'
                }`}
              />
              <div className="flex justify-between items-center mt-1">
                <span className={`text-xs ${newJdText.length >= 50 ? 'text-green-600 dark:text-green-400' : 'text-gray-500 dark:text-gray-400'}`}>
                  {newJdText.length}/50 characters min
                </span>
                {jdError && (
                  <span className="text-xs text-red-600 dark:text-red-400">{jdError}</span>
                )}
              </div>
            </div>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Notes
          </label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Any additional notes..."
            rows={3}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white resize-none"
          />
        </div>
      </div>
    </Modal>
  );
}

function EmptyJobsState({ onAddClick }: { onAddClick: () => void }) {
  return (
    <Card padding="lg" className="text-center">
      <div className="py-8">
        <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
          <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
        </div>
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
          No job descriptions yet
        </h3>
        <p className="text-gray-600 dark:text-gray-400 mb-6">
          Add job descriptions to get tailored interview questions.
        </p>
        <Button onClick={onAddClick} size="lg">
          Add Your First Job Description
        </Button>
      </div>
    </Card>
  );
}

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
          </div>
        </Card>
      ))}
    </div>
  );
}
