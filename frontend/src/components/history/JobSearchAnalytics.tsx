import { useState, useMemo } from 'react';
import { Card } from '@/components/ui';
import {
  Briefcase,
  TrendingUp,
  Target,
  Calendar,
  CheckCircle,
  Clock,
  AlertCircle,
  BarChart3,
} from 'lucide-react';

type TimeRange = 'week' | 'month' | 'year';

interface JobDescription {
  id: string;
  title?: string | null;
  company?: string | null;
  created_at: string;
  status?: string;
}

interface SessionWithMeta {
  id: string;
  job_description_id?: string | null;
  status: string;
  started_at: string;
  score?: number;
}

interface JobSearchAnalyticsProps {
  jobs: JobDescription[];
  sessions: SessionWithMeta[];
}

function getDateRangeStart(range: TimeRange): Date {
  const now = new Date();
  switch (range) {
    case 'week':
      return new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
    case 'month':
      return new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
    case 'year':
      return new Date(now.getTime() - 365 * 24 * 60 * 60 * 1000);
  }
}

function getWeekNumber(date: Date): number {
  const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  d.setUTCDate(d.getUTCDate() + 4 - (d.getUTCDay() || 7));
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  return Math.ceil((((d.getTime() - yearStart.getTime()) / 86400000) + 1) / 7);
}

export function JobSearchAnalytics({ jobs, sessions }: JobSearchAnalyticsProps) {
  const [timeRange, setTimeRange] = useState<TimeRange>('month');

  const rangeStart = useMemo(() => getDateRangeStart(timeRange), [timeRange]);

  // Filter data by time range
  const filteredJobs = useMemo(() => {
    return jobs.filter((job) => new Date(job.created_at) >= rangeStart);
  }, [jobs, rangeStart]);

  const filteredSessions = useMemo(() => {
    return sessions.filter((session) => new Date(session.started_at) >= rangeStart);
  }, [sessions, rangeStart]);

  // Calculate stats
  const stats = useMemo(() => {
    const jobsWithSessions = new Set(
      filteredSessions
        .filter((s) => s.job_description_id)
        .map((s) => s.job_description_id)
    );

    const completedSessions = filteredSessions.filter((s) => s.status === 'completed');
    const avgScore = completedSessions.length > 0
      ? Math.round(
          completedSessions.reduce((sum, s) => sum + (s.score || 0), 0) / completedSessions.length
        )
      : 0;

    return {
      totalJobs: filteredJobs.length,
      practicedJobs: jobsWithSessions.size,
      totalSessions: filteredSessions.length,
      completedSessions: completedSessions.length,
      avgScore,
      practiceRate: filteredJobs.length > 0
        ? Math.round((jobsWithSessions.size / filteredJobs.length) * 100)
        : 0,
    };
  }, [filteredJobs, filteredSessions]);

  // Activity by day/week/month
  const activityData = useMemo(() => {
    const data: { label: string; jobs: number; sessions: number }[] = [];

    if (timeRange === 'week') {
      // Daily activity for the past 7 days
      for (let i = 6; i >= 0; i--) {
        const date = new Date();
        date.setDate(date.getDate() - i);
        const dateStr = date.toISOString().split('T')[0];
        const label = date.toLocaleDateString('en-US', { weekday: 'short' });

        const dayJobs = filteredJobs.filter((j) => j.created_at.startsWith(dateStr));
        const daySessions = filteredSessions.filter((s) => s.started_at.startsWith(dateStr));

        data.push({ label, jobs: dayJobs.length, sessions: daySessions.length });
      }
    } else if (timeRange === 'month') {
      // Weekly activity for the past 4 weeks
      for (let i = 3; i >= 0; i--) {
        const weekStart = new Date();
        weekStart.setDate(weekStart.getDate() - (i * 7 + weekStart.getDay()));
        const weekEnd = new Date(weekStart);
        weekEnd.setDate(weekEnd.getDate() + 6);

        const weekJobs = filteredJobs.filter((j) => {
          const date = new Date(j.created_at);
          return date >= weekStart && date <= weekEnd;
        });
        const weekSessions = filteredSessions.filter((s) => {
          const date = new Date(s.started_at);
          return date >= weekStart && date <= weekEnd;
        });

        data.push({
          label: `Week ${getWeekNumber(weekStart)}`,
          jobs: weekJobs.length,
          sessions: weekSessions.length,
        });
      }
    } else {
      // Monthly activity for the past 12 months
      for (let i = 11; i >= 0; i--) {
        const date = new Date();
        date.setMonth(date.getMonth() - i);
        const monthStr = date.toISOString().slice(0, 7);
        const label = date.toLocaleDateString('en-US', { month: 'short' });

        const monthJobs = filteredJobs.filter((j) => j.created_at.startsWith(monthStr));
        const monthSessions = filteredSessions.filter((s) => s.started_at.startsWith(monthStr));

        data.push({ label, jobs: monthJobs.length, sessions: monthSessions.length });
      }
    }

    return data;
  }, [filteredJobs, filteredSessions, timeRange]);

  // Find max value for chart scaling
  const maxValue = useMemo(() => {
    return Math.max(
      ...activityData.map((d) => Math.max(d.jobs, d.sessions)),
      1
    );
  }, [activityData]);

  // Top practiced companies/roles
  const topPracticed = useMemo(() => {
    const jobCounts: Record<string, { job: JobDescription; count: number; avgScore: number }> = {};

    filteredSessions
      .filter((s) => s.job_description_id && s.status === 'completed')
      .forEach((session) => {
        const job = jobs.find((j) => j.id === session.job_description_id);
        if (job) {
          if (!jobCounts[job.id]) {
            jobCounts[job.id] = { job, count: 0, avgScore: 0 };
          }
          jobCounts[job.id].count++;
          if (session.score) {
            const prevTotal = jobCounts[job.id].avgScore * (jobCounts[job.id].count - 1);
            jobCounts[job.id].avgScore = (prevTotal + session.score) / jobCounts[job.id].count;
          }
        }
      });

    return Object.values(jobCounts)
      .sort((a, b) => b.count - a.count)
      .slice(0, 5);
  }, [filteredSessions, jobs]);

  if (jobs.length === 0 && sessions.length === 0) {
    return (
      <Card className="p-8 text-center">
        <Briefcase className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
          No Job Search Activity Yet
        </h3>
        <p className="text-gray-500 dark:text-gray-400">
          Add job descriptions and practice interviews to see your job search analytics here.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Time Range Selector */}
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
          <BarChart3 className="w-5 h-5 text-primary-500" />
          Job Search Analytics
        </h3>
        <div className="flex gap-1 bg-gray-100 dark:bg-gray-800 rounded-lg p-1">
          {(['week', 'month', 'year'] as TimeRange[]).map((range) => (
            <button
              key={range}
              onClick={() => setTimeRange(range)}
              className={`px-3 py-1.5 text-sm font-medium rounded-md transition-colors ${
                timeRange === range
                  ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
              }`}
            >
              {range === 'week' ? 'Weekly' : range === 'month' ? 'Monthly' : 'Yearly'}
            </button>
          ))}
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Jobs Added"
          value={stats.totalJobs}
          icon={<Briefcase className="w-5 h-5" />}
          trend={stats.totalJobs > 0 ? 'up' : undefined}
        />
        <StatCard
          label="Practice Sessions"
          value={stats.totalSessions}
          icon={<Target className="w-5 h-5" />}
          trend={stats.totalSessions > 0 ? 'up' : undefined}
        />
        <StatCard
          label="Practice Rate"
          value={`${stats.practiceRate}%`}
          icon={<CheckCircle className="w-5 h-5" />}
          subtitle={`${stats.practicedJobs} of ${stats.totalJobs} jobs`}
          highlight={stats.practiceRate >= 50}
        />
        <StatCard
          label="Avg Score"
          value={stats.avgScore > 0 ? `${stats.avgScore}%` : 'N/A'}
          icon={<TrendingUp className="w-5 h-5" />}
          highlight={stats.avgScore >= 75}
        />
      </div>

      {/* Activity Chart */}
      <Card className="p-6">
        <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Calendar className="w-4 h-4 text-gray-500" />
          Activity Overview
        </h4>
        <div className="h-48 flex items-end justify-between gap-2">
          {activityData.map((d, idx) => (
            <div key={idx} className="flex-1 flex flex-col items-center gap-1">
              <div className="w-full flex items-end justify-center gap-1 h-36">
                {/* Jobs bar */}
                <div
                  className="w-1/3 bg-blue-500 rounded-t transition-all"
                  style={{ height: `${(d.jobs / maxValue) * 100}%`, minHeight: d.jobs > 0 ? 4 : 0 }}
                  title={`${d.jobs} jobs`}
                />
                {/* Sessions bar */}
                <div
                  className="w-1/3 bg-green-500 rounded-t transition-all"
                  style={{ height: `${(d.sessions / maxValue) * 100}%`, minHeight: d.sessions > 0 ? 4 : 0 }}
                  title={`${d.sessions} sessions`}
                />
              </div>
              <span className="text-xs text-gray-500 dark:text-gray-400">{d.label}</span>
            </div>
          ))}
        </div>
        <div className="flex items-center justify-center gap-6 mt-4 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-blue-500 rounded" />
            <span className="text-gray-600 dark:text-gray-400">Jobs Added</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-green-500 rounded" />
            <span className="text-gray-600 dark:text-gray-400">Practice Sessions</span>
          </div>
        </div>
      </Card>

      {/* Top Practiced Roles */}
      {topPracticed.length > 0 && (
        <Card className="p-6">
          <h4 className="font-medium text-gray-900 dark:text-white mb-4 flex items-center gap-2">
            <Target className="w-4 h-4 text-gray-500" />
            Most Practiced Roles
          </h4>
          <div className="space-y-3">
            {topPracticed.map(({ job, count, avgScore }) => (
              <div
                key={job.id}
                className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"
              >
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">
                    {job.title || 'Untitled Role'}
                  </p>
                  {job.company && (
                    <p className="text-sm text-gray-500 dark:text-gray-400">{job.company}</p>
                  )}
                </div>
                <div className="flex items-center gap-4 text-sm">
                  <div className="text-right">
                    <p className="text-gray-600 dark:text-gray-400">{count} sessions</p>
                  </div>
                  {avgScore > 0 && (
                    <div className={`font-semibold ${
                      avgScore >= 75 ? 'text-green-600 dark:text-green-400' :
                      avgScore >= 50 ? 'text-yellow-600 dark:text-yellow-400' :
                      'text-red-600 dark:text-red-400'
                    }`}>
                      {Math.round(avgScore)}%
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Insights */}
      <Card className="p-6 bg-gradient-to-br from-primary-50 to-blue-50 dark:from-primary-900/20 dark:to-blue-900/20 border-primary-200 dark:border-primary-900/50">
        <h4 className="font-medium text-primary-900 dark:text-primary-100 mb-3 flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          Job Search Insights
        </h4>
        <ul className="space-y-2 text-sm text-primary-700 dark:text-primary-300">
          {stats.practiceRate < 50 && stats.totalJobs > 0 && (
            <li className="flex items-start gap-2">
              <Clock className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>
                You've only practiced for {stats.practiceRate}% of your saved jobs. Try to practice
                for each role before applying!
              </span>
            </li>
          )}
          {stats.avgScore > 0 && stats.avgScore < 70 && (
            <li className="flex items-start gap-2">
              <TrendingUp className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>
                Your average score is {stats.avgScore}%. Focus on improving your weakest areas
                to boost your interview performance.
              </span>
            </li>
          )}
          {stats.completedSessions < 3 && (
            <li className="flex items-start gap-2">
              <Target className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>
                Complete at least 3-5 practice sessions per role to feel confident in real interviews.
              </span>
            </li>
          )}
          {stats.avgScore >= 75 && (
            <li className="flex items-start gap-2">
              <CheckCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>
                Great job! Your average score of {stats.avgScore}% shows strong interview skills.
                Keep practicing to maintain your edge.
              </span>
            </li>
          )}
        </ul>
      </Card>
    </div>
  );
}

interface StatCardProps {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  subtitle?: string;
  highlight?: boolean;
  trend?: 'up' | 'down';
}

function StatCard({ label, value, icon, subtitle, highlight, trend }: StatCardProps) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-3">
        <div className={`p-2 rounded-lg ${
          highlight
            ? 'bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400'
            : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400'
        }`}>
          {icon}
        </div>
        <div className="flex-1">
          <p className="text-xs text-gray-500 dark:text-gray-400 uppercase">{label}</p>
          <div className="flex items-center gap-2">
            <p className="text-lg font-semibold text-gray-900 dark:text-white">{value}</p>
            {trend && (
              <span className={`text-xs ${trend === 'up' ? 'text-green-500' : 'text-red-500'}`}>
                {trend === 'up' ? (
                  <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z" clipRule="evenodd" />
                  </svg>
                ) : (
                  <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M14.707 10.293a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 12.586V5a1 1 0 012 0v7.586l2.293-2.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                )}
              </span>
            )}
          </div>
          {subtitle && (
            <p className="text-xs text-gray-500 dark:text-gray-400">{subtitle}</p>
          )}
        </div>
      </div>
    </Card>
  );
}
