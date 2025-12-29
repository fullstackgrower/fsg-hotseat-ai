import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { jobs } from '@/services/api';
import { Button } from '@/components/ui';
import type { JobDescription } from '../../../shared/types/api';

interface JobSelectorProps {
  profileId: string;
  selectedJobId: string | null;
  onSelect: (job: JobDescription | null) => void;
  disabled?: boolean;
}

export function JobSelector({
  profileId,
  selectedJobId,
  onSelect,
  disabled = false,
}: JobSelectorProps) {
  const navigate = useNavigate();
  const [jobList, setJobList] = useState<JobDescription[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadJobs();
  }, [profileId]);

  async function loadJobs() {
    try {
      setIsLoading(true);
      setError(null);
      const data = await jobs.list(profileId);
      setJobList(data);
    } catch (err) {
      setError('Failed to load jobs');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  function formatJobLabel(job: JobDescription): string {
    const title = job.title || 'Untitled Position';
    const company = job.company || 'Unknown Company';
    let label = `${title} @ ${company}`;

    // Add match percentage if available
    if (job.skill_match?.has_resume) {
      const pct = Math.round(job.skill_match.matched_percentage);
      label += ` (${pct}% match)`;
    }

    return label;
  }

  const options = [
    { value: '', label: 'No specific job (general interview)' },
    ...jobList.map((job) => ({
      value: job.id,
      label: formatJobLabel(job),
      matchPct: job.skill_match?.matched_percentage,
    })),
  ];

  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const jobId = e.target.value;
    if (jobId === '') {
      onSelect(null);
    } else {
      const selectedJob = jobList.find((j) => j.id === jobId);
      onSelect(selectedJob || null);
    }
  };

  if (isLoading) {
    return <JobSelectorSkeleton />;
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-gray-900 dark:text-white">
        Job Description
      </h3>
      <div className="flex items-center gap-3">
        <div className="flex-1">
          <select
            value={selectedJobId || ''}
            onChange={handleChange}
            disabled={disabled}
            className={`
              w-full px-3 py-1.5 text-sm
              border rounded-lg
              bg-white dark:bg-gray-700
              text-gray-900 dark:text-white
              border-gray-300 dark:border-gray-600
              focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent
              disabled:bg-gray-100 dark:disabled:bg-gray-800 disabled:cursor-not-allowed
            `}
          >
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {error && (
            <p className="mt-1 text-sm text-red-500">{error}</p>
          )}
          {!error && jobList.length === 0 && (
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              No saved jobs yet. Add jobs from the Jobs tab.
            </p>
          )}
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => navigate(`/profiles/${profileId}/jobs`)}
        >
          Manage Jobs
        </Button>
      </div>
    </div>
  );
}

export function JobSelectorSkeleton() {
  return (
    <div className="animate-pulse space-y-2">
      <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-28" />
      <div className="h-12 bg-gray-200 dark:bg-gray-700 rounded" />
    </div>
  );
}
