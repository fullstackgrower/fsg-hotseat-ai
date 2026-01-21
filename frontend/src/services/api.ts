/**
 * API client for HotSeatAI backend
 */

import { logger } from './logger';
import type {
  UserProfile,
  CreateProfileRequest,
  InterviewerPersona,
  CreatePersonaRequest,
  InterviewSession,
  CreateSessionRequest,
  SessionControlRequest,
  PerformanceReport,
  JobDescription,
  CreateJobDescriptionRequest,
  JobApplication,
  CreateJobApplicationRequest,
  UpdateJobApplicationRequest,
  SystemStatus,
  ModelStatus,
  StorageStatus,
  PaginatedResponse,
  SkillMatchAnalysis,
  TargetRole,
  GroupedTargetRoles,
  TemplatePersonasByCategory,
} from '../../shared/types/api';

// In Tauri (production), use absolute URL since there's no proxy
// In development with Vite, use relative URL to leverage the dev server proxy
const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;
export const API_BASE = isTauri ? 'http://127.0.0.1:8000/api/v1' : '/api/v1';

class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public detail?: unknown
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const method = options.method || 'GET';

  try {
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      const apiError = new ApiError(
        response.status,
        error.code || 'UNKNOWN_ERROR',
        error.error || response.statusText,
        error.detail
      );
      logger.logApiError(endpoint, apiError, method);
      throw apiError;
    }

    // Handle 204 No Content
    if (response.status === 204) {
      return null as T;
    }

    return response.json();
  } catch (error) {
    // Log network errors (not ApiErrors which are already logged above)
    if (!(error instanceof ApiError)) {
      logger.logApiError(endpoint, error, method);
    }
    throw error;
  }
}

// Profile API
export const profiles = {
  list: () => request<UserProfile[]>('/profiles'),

  get: (id: string) => request<UserProfile>(`/profiles/${id}`),

  create: (data: CreateProfileRequest) =>
    request<UserProfile>('/profiles', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (id: string, data: {
    name?: string;
    target_role?: string;
    experience_level?: 'junior' | 'mid' | 'senior' | 'lead';
    preferences?: Partial<import('../../shared/types/api').UserPreferences>;
  }) =>
    request<UserProfile>(`/profiles/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/profiles/${id}`, { method: 'DELETE' }),

  // Export profile as downloadable ZIP
  export: async (id: string, options?: { includeAudio?: boolean; includeSnapshots?: boolean }) => {
    const params = new URLSearchParams();
    if (options?.includeAudio !== undefined) params.set('include_audio', String(options.includeAudio));
    if (options?.includeSnapshots !== undefined) params.set('include_snapshots', String(options.includeSnapshots));
    const query = params.toString() ? `?${params.toString()}` : '';

    const response = await fetch(`${API_BASE}/profiles/${id}/export${query}`);
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Export failed' }));
      throw new Error(error.detail || 'Export failed');
    }

    // Get filename from Content-Disposition header or generate one
    const disposition = response.headers.get('Content-Disposition');
    const filenameMatch = disposition?.match(/filename="?([^"]+)"?/);
    const filename = filenameMatch?.[1] || `profile_export_${id}.zip`;

    // Download the file
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    return {
      success: true,
      filename,
      sessionsExported: parseInt(response.headers.get('X-Sessions-Exported') || '0'),
    };
  },

  // Import profile from ZIP file
  import: async (file: File, newName?: string) => {
    const formData = new FormData();
    formData.append('file', file);
    if (newName) {
      formData.append('new_name', newName);
    }

    const response = await fetch(`${API_BASE}/profiles/import`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Import failed' }));
      throw new Error(error.detail || 'Import failed');
    }

    return response.json() as Promise<{
      success: boolean;
      profile_id: string | null;
      profile_name: string | null;
      sessions_imported: number;
      errors: string[];
    }>;
  },
};

// Persona API
export const personas = {
  list: (profileId: string) =>
    request<InterviewerPersona[]>(`/profiles/${profileId}/personas`),

  get: (profileId: string, personaId: string) =>
    request<InterviewerPersona>(`/profiles/${profileId}/personas/${personaId}`),

  create: (profileId: string, data: CreatePersonaRequest) =>
    request<InterviewerPersona>(`/profiles/${profileId}/personas`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  delete: (profileId: string, personaId: string) =>
    request<void>(`/profiles/${profileId}/personas/${personaId}`, {
      method: 'DELETE',
    }),

  // Template personas for quick-start mode
  listTemplates: () =>
    request<TemplatePersonasByCategory>('/template-personas'),

  createFromTemplate: (profileId: string, templateName: string, category: string) =>
    request<InterviewerPersona>(
      `/profiles/${profileId}/personas/from-template?template_name=${encodeURIComponent(templateName)}&category=${encodeURIComponent(category)}`,
      { method: 'POST' }
    ),
};

// Session list options
interface SessionListOptions {
  page?: number;
  limit?: number;
  status?: string;
}

// Preparation status type
export interface PreparationStatus {
  session_id: string;
  status: 'pending' | 'preparing' | 'ready' | 'error';
  progress: number;
  current_step: string;
  total_questions: number;
  questions_prepared: number;
  greeting_ready: boolean;
  closing_ready: boolean;
  error?: string;
}

// Preparation progress event type
export interface PreparationProgressEvent {
  step: string;
  progress: number;
  message: string;
  questions_generated?: number;  // Text questions generated
  questions_prepared?: number;   // Questions with audio prepared
  total_questions?: number;
  error?: boolean;
}

// Prepared content type
export interface PreparedContent {
  greeting: string;
  greeting_audio: string;  // base64
  greeting_duration_ms: number;
  questions: string[];
  question_audio: Array<{ audio: string; duration_ms: number } | null>;
  closing: string;
  closing_audio: string;  // base64
  closing_duration_ms: number;
}

// Transcript entry type
export interface TranscriptEntry {
  id: string;
  timestamp: string;
  speaker: 'interviewer' | 'candidate';
  text: string;
  confidence?: number;
}

// Transcript response type
export interface TranscriptResponse {
  session_id: string;
  entries: TranscriptEntry[];
}

// Session API
export const sessions = {
  list: (profileId: string, options: SessionListOptions = {}) => {
    const { page = 1, limit = 20, status } = options;
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(limit),
    });
    if (status) {
      params.append('status', status);
    }
    return request<PaginatedResponse<InterviewSession>>(
      `/profiles/${profileId}/sessions?${params.toString()}`
    );
  },

  get: (profileId: string, sessionId: string) =>
    request<InterviewSession>(`/profiles/${profileId}/sessions/${sessionId}`),

  create: (profileId: string, data: CreateSessionRequest) =>
    request<InterviewSession>(`/profiles/${profileId}/sessions`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  control: (profileId: string, sessionId: string, data: SessionControlRequest) =>
    request<{ status: string; phase: string }>(
      `/profiles/${profileId}/sessions/${sessionId}/control`,
      {
        method: 'POST',
        body: JSON.stringify(data),
      }
    ),

  delete: (profileId: string, sessionId: string) =>
    request<void>(`/profiles/${profileId}/sessions/${sessionId}`, {
      method: 'DELETE',
    }),

  deleteAll: (profileId: string) =>
    request<{ deleted: number; profile_id: string }>(
      `/profiles/${profileId}/sessions?confirm=true`,
      {
        method: 'DELETE',
      }
    ),

  // Start preparing interview content (streams SSE progress)
  prepare: async (
    profileId: string,
    sessionId: string,
    onProgress: (event: PreparationProgressEvent) => void,
    onComplete: () => void,
    onError: (error: string) => void,
    companyName?: string,
    candidateTitle?: string,
    candidateName?: string
  ): Promise<void> => {
    // Get user's local time for time-aware greeting
    const now = new Date();
    const hour = now.getHours();
    const timeOfDay = hour < 12 ? 'morning' : hour < 17 ? 'afternoon' : 'evening';

    // Build query params
    const params = new URLSearchParams({ time_of_day: timeOfDay });
    if (companyName) {
      params.append('company_name', companyName);
    }
    if (candidateTitle) {
      params.append('candidate_title', candidateTitle);
    }
    if (candidateName) {
      params.append('candidate_name', candidateName);
    }
    const url = `${API_BASE}/profiles/${profileId}/sessions/${sessionId}/prepare?${params.toString()}`;

    try {
      const response = await fetch(url, { method: 'POST' });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('No response body');
      }

      const decoder = new TextDecoder();
      let buffer = '';

      // eslint-disable-next-line no-constant-condition
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // Process complete SSE messages
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6)) as PreparationProgressEvent;
              if (data.error) {
                onError(data.message);
                return;
              } else if (data.step === 'complete') {
                onComplete();
                return;
              } else {
                onProgress(data);
              }
            } catch (e) {
              console.error('Failed to parse preparation event:', e);
            }
          }
        }
      }
    } catch (error) {
      onError(error instanceof Error ? error.message : 'Connection lost during preparation');
    }
  },

  // Get preparation status
  getPreparationStatus: (profileId: string, sessionId: string) =>
    request<PreparationStatus>(
      `/profiles/${profileId}/sessions/${sessionId}/preparation-status`
    ),

  // Get prepared content
  getPreparedContent: (profileId: string, sessionId: string) =>
    request<PreparedContent>(
      `/profiles/${profileId}/sessions/${sessionId}/prepared-content`
    ),

  // Prepare mock session for quick testing (greeting + 1 question + closing)
  prepareMock: (profileId: string, sessionId: string) =>
    request<{ status: string; message: string; total_questions: number }>(
      `/profiles/${profileId}/sessions/${sessionId}/prepare-mock`,
      { method: 'POST' }
    ),

  // Get session transcript
  getTranscript: (profileId: string, sessionId: string) =>
    request<TranscriptResponse>(
      `/profiles/${profileId}/sessions/${sessionId}/transcript`
    ),

  // Get skill match analysis for a session (requires JD and resume)
  getSkillMatch: (profileId: string, sessionId: string) =>
    request<SkillMatchAnalysis>(
      `/profiles/${profileId}/sessions/${sessionId}/skill-match`
    ),
};

// Resume analysis response type
interface ResumeAnalysisResponse {
  name?: string;
  email?: string;
  summary?: string;
  technical_skills: string[];
  soft_skills: string[];
  work_experience_count: number;
  education_count: number;
  years_of_experience?: number;
}

// Skills match response type
interface SkillsMatchResponse {
  match_percentage: number;
  matched_skills: string[];
  missing_skills: string[];
  additional_skills: string[];
  recommendation: string;
}

// Resume upload response type (enhanced with categories and proficiency)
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

export interface ResumeUploadResponse {
  message: string;
  // Skills
  extracted_skills: string[];
  enhanced_skills?: Array<{
    name: string;
    category: string;
    proficiency: 'beginner' | 'intermediate' | 'advanced' | 'expert';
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
  // Contact info
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
  github?: string | null;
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
  // Raw text
  raw_text?: string | null;
}

// Resume Optimization Response Types
interface ResumeCritiqueResponse {
  overall_score: number;
  formatting_score: number;
  content_quality_score: number;
  achievements_score: number;
  structure_score: number;
  top_strengths: string[];
  priority_improvements: string[];
  executive_summary: string;
  section_feedback: Record<string, {
    score: number;
    findings: string[];
    suggestions: string[];
  }>;
}

interface ATSAnalysisResponse {
  ats_score: number;
  issues: Array<{
    category: string;
    severity: 'high' | 'medium' | 'low';
    description: string;
    suggestion: string;
    line_reference?: string;
  }>;
  format_warnings: string[];
  keyword_coverage: number;
  positive_findings: string[];
  optimized_text?: string;
  saved_version_id?: string;
}

// Resume Version types
export type ResumeSourceType = 'uploaded' | 'pasted' | 'ats_optimized' | 'tailored';

export interface ResumeVersion {
  id: string;
  profile_id: string;
  name: string;
  source: ResumeSourceType;
  is_default: boolean;
  job_description_id?: string | null;
  raw_text: string;
  file_path?: string | null;
  original_filename?: string | null;
  extracted_skills?: string[] | null;
  parsed_data?: ResumeUploadResponse | null;
  created_at: string;
  updated_at: string;
}

interface TailorResumeResponse {
  overall_match_score: number;
  matched_skills: string[];
  skill_gaps: string[];
  transferable_skills: string[];
  content_suggestions: Array<{
    section: string;
    original_text?: string;
    suggested_text: string;
    reasoning: string;
  }>;
  tailored_bullets: Array<{
    experience_title: string;
    company: string;
    original_bullet: string;
    tailored_bullet: string;
    keywords_added: string[];
  }>;
  priority_additions: string[];
  tailored_summary: string;
}

interface KeywordAnalysisResponse {
  overall_score: number;
  detected_industry: string;
  industry_coverage: number;
  job_coverage?: number;
  keyword_density: Record<string, number>;
  found_keywords: Record<string, string[]>;
  missing_critical: string[];
  missing_important: string[];
  overused_keywords: string[];
  suggestions: Array<{
    keyword: string;
    importance: 'critical' | 'important' | 'nice_to_have';
    where_to_add: string;
    example_usage: string;
  }>;
}

// Job Description API
export const jobs = {
  list: (profileId: string) =>
    request<JobDescription[]>(`/profiles/${profileId}/jobs`),

  get: (profileId: string, jobId: string) =>
    request<JobDescription>(`/profiles/${profileId}/jobs/${jobId}`),

  create: (profileId: string, data: CreateJobDescriptionRequest) =>
    request<JobDescription>(`/profiles/${profileId}/jobs`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  delete: (profileId: string, jobId: string) =>
    request<void>(`/profiles/${profileId}/jobs/${jobId}`, {
      method: 'DELETE',
    }),

  analyzeResume: (profileId: string, jobId: string, resumeText: string) =>
    request<ResumeAnalysisResponse>(
      `/profiles/${profileId}/jobs/${jobId}/analyze-resume?resume_text=${encodeURIComponent(resumeText)}`,
      { method: 'POST' }
    ),

  matchSkills: (profileId: string, jobId: string, resumeText: string) =>
    request<SkillsMatchResponse>(
      `/profiles/${profileId}/jobs/${jobId}/match-skills?resume_text=${encodeURIComponent(resumeText)}`,
      { method: 'POST' }
    ),
};

// Resume API
export const resume = {
  // Get cached resume data
  get: (profileId: string) =>
    request<ResumeUploadResponse | null>(`/profiles/${profileId}/resume`),

  // Upload resume file
  upload: async (profileId: string, file: File): Promise<ResumeUploadResponse> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE}/profiles/${profileId}/resume/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new ApiError(
        response.status,
        error.code || 'UPLOAD_ERROR',
        error.error || 'Failed to upload resume',
        error.detail
      );
    }

    return response.json();
  },

  // Parse resume text
  parseText: (profileId: string, text: string) =>
    request<ResumeUploadResponse>(`/profiles/${profileId}/resume/parse`, {
      method: 'POST',
      body: JSON.stringify({ text }),
    }),

  // Delete/clear resume
  delete: (profileId: string) =>
    request<{ message: string }>(`/profiles/${profileId}/resume`, {
      method: 'DELETE',
    }),

  // Resume Optimization APIs
  critique: (profileId: string) =>
    request<ResumeCritiqueResponse>(`/profiles/${profileId}/resume/critique`, {
      method: 'POST',
    }),

  atsAnalyze: (profileId: string, options?: { generate_optimized?: boolean; target_industry?: string; save_as_version?: boolean }) =>
    request<ATSAnalysisResponse>(`/profiles/${profileId}/resume/ats-analyze`, {
      method: 'POST',
      body: JSON.stringify(options || {}),
    }),

  tailor: (profileId: string, options: { job_description_text?: string; job_description_id?: string }) =>
    request<TailorResumeResponse>(`/profiles/${profileId}/resume/tailor`, {
      method: 'POST',
      body: JSON.stringify(options),
    }),

  keywordAnalysis: (profileId: string, options?: { target_industry?: string; job_description_id?: string; job_description_text?: string }) =>
    request<KeywordAnalysisResponse>(`/profiles/${profileId}/resume/keyword-analysis`, {
      method: 'POST',
      body: JSON.stringify(options || {}),
    }),
};

// Resume Versions API
export const resumeVersions = {
  // List all versions for a profile
  list: (profileId: string) =>
    request<ResumeVersion[]>(`/profiles/${profileId}/resume-versions`),

  // Get a specific version
  get: (profileId: string, versionId: string) =>
    request<ResumeVersion>(`/profiles/${profileId}/resume-versions/${versionId}`),

  // Create a new version from text
  create: (profileId: string, data: {
    name: string;
    text: string;
    source?: ResumeSourceType;
    set_as_default?: boolean;
    job_description_id?: string;
  }) =>
    request<ResumeVersion>(`/profiles/${profileId}/resume-versions`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Upload a new version from file
  upload: async (profileId: string, file: File, name?: string, setAsDefault?: boolean): Promise<ResumeVersion> => {
    const formData = new FormData();
    formData.append('file', file);
    if (name) formData.append('name', name);
    if (setAsDefault) formData.append('set_as_default', 'true');

    const response = await fetch(`${API_BASE}/profiles/${profileId}/resume-versions/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new ApiError(
        response.status,
        error.code || 'UPLOAD_ERROR',
        error.error || 'Failed to upload resume version',
        error.detail
      );
    }

    return response.json();
  },

  // Update a version (name, is_default)
  update: (profileId: string, versionId: string, data: { name?: string; is_default?: boolean }) =>
    request<ResumeVersion>(`/profiles/${profileId}/resume-versions/${versionId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Delete a version
  delete: (profileId: string, versionId: string) =>
    request<void>(`/profiles/${profileId}/resume-versions/${versionId}`, {
      method: 'DELETE',
    }),

  // Set a version as default
  setDefault: (profileId: string, versionId: string) =>
    request<ResumeVersion>(`/profiles/${profileId}/resume-versions/${versionId}/set-default`, {
      method: 'POST',
    }),

  // Download a version as PDF
  downloadPdf: async (profileId: string, versionId: string, filename?: string): Promise<void> => {
    const response = await fetch(
      `${API_BASE}/profiles/${profileId}/resume-versions/${versionId}/download-pdf`
    );

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new ApiError(
        response.status,
        error.code || 'DOWNLOAD_ERROR',
        error.detail || 'Failed to download PDF',
      );
    }

    // Get the blob and trigger download
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename || 'resume.pdf';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  },
};

// Progress data response type
interface ProgressResponse {
  total_sessions: number;
  completed_sessions: number;
  average_score: number | null;
  score_trend: { date: string; score: number; sessions_count?: number }[];
  category_averages: Record<string, number>;
  category_progress: {
    category: string;
    current_score: number;
    previous_score: number;
    change: number;
    trend: 'up' | 'down' | 'stable';
  }[];
  improvement_areas: string[];
  strengths: string[];
  streak_days: number;
  best_score: number | null;
  worst_score: number | null;
}

// Report generation status response (when report is being generated)
export interface ReportGeneratingResponse {
  status: 'generating';
  message: string;
  session_id: string;
}

// Report API
export const reports = {
  get: async (profileId: string, sessionId: string): Promise<PerformanceReport> => {
    const url = `${API_BASE}/profiles/${profileId}/sessions/${sessionId}/report`;
    const response = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
    });

    // Handle 202 Accepted - report generation in progress
    if (response.status === 202) {
      const data = await response.json() as ReportGeneratingResponse;
      // Throw a special error that can be identified by the caller
      const error = new ApiError(
        202,
        'REPORT_GENERATING',
        data.message,
        data
      );
      throw error;
    }

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new ApiError(
        response.status,
        error.code || 'UNKNOWN_ERROR',
        error.error || response.statusText,
        error.detail
      );
    }

    return response.json();
  },

  generate: (profileId: string, sessionId: string) =>
    request<{ status: string; session_id: string }>(
      `/profiles/${profileId}/sessions/${sessionId}/report`,
      { method: 'POST' }
    ),

  delete: (profileId: string, sessionId: string) =>
    request<{ status: string; session_id: string }>(
      `/profiles/${profileId}/sessions/${sessionId}/report`,
      { method: 'DELETE' }
    ),

  regenerate: async (profileId: string, sessionId: string) => {
    // Delete existing report first, then trigger regeneration
    await request<{ status: string; session_id: string }>(
      `/profiles/${profileId}/sessions/${sessionId}/report`,
      { method: 'DELETE' }
    );
    // Return status - caller should start polling for new report
    return { status: 'regenerating', session_id: sessionId };
  },

  downloadPdf: (profileId: string, sessionId: string) =>
    `${API_BASE}/profiles/${profileId}/sessions/${sessionId}/report/pdf`,

  /**
   * Get lightweight report status without triggering generation.
   * Returns: { status: 'none' | 'generating' | 'ready', report_id?, overall_score? }
   */
  getStatus: (profileId: string, sessionId: string) =>
    request<{ session_id: string; status: 'none' | 'generating' | 'ready'; report_id?: string; overall_score?: number }>(
      `/profiles/${profileId}/sessions/${sessionId}/report/status`
    ),

  getProgress: (profileId: string, days = 30) =>
    request<ProgressResponse>(`/profiles/${profileId}/progress?days=${days}`),

  getProgressComparison: (profileId: string, days = 30) =>
    request<{
      current_period: ProgressResponse;
      previous_period: ProgressResponse;
      overall_change: number;
    }>(`/profiles/${profileId}/progress/comparison?days=${days}`),
};

// Download progress types
interface ModelDownloadProgress {
  model: string;
  status: 'pending' | 'downloading' | 'verifying' | 'completed' | 'error';
  progress_percentage: number;
  downloaded_bytes: number;
  total_bytes: number;
  speed_bps: number;
  eta_seconds: number;
  error?: string;
}

interface AllDownloadProgress {
  is_downloading: boolean;
  models: ModelDownloadProgress[];
}

// Transcription test response type
interface TranscriptionTestResponse {
  success: boolean;
  text: string;
  duration_ms: number;
  confidence: number;
  error?: string;
}

// System API
export const system = {
  status: () => request<SystemStatus>('/system/status'),

  health: () => request<{ status: string }>('/system/health'),

  models: () => request<ModelStatus[]>('/system/models'),

  testTranscription: (audioData: string, sampleRate: number = 16000) =>
    request<TranscriptionTestResponse>('/system/test-transcription', {
      method: 'POST',
      body: JSON.stringify({ audio_data: audioData, sample_rate: sampleRate }),
    }),

  downloadModels: (models?: string[]) =>
    request<{ status: string; models: string[]; total_size_bytes: number }>(
      '/system/models',
      {
        method: 'POST',
        body: models ? JSON.stringify({ models }) : undefined,
      }
    ),

  downloadProgress: () => request<AllDownloadProgress>('/system/models/progress'),

  cancelDownload: (modelType?: string) =>
    request<{ cancelled: boolean; model_type: string; message: string }>(
      '/system/models/cancel',
      {
        method: 'POST',
        body: JSON.stringify({ model_type: modelType }),
      }
    ),

  getActiveDownloads: () =>
    request<{ active: string[]; count: number }>('/system/models/active'),

  storage: () => request<StorageStatus>('/system/storage'),

  updateStorage: (path: string) =>
    request<{ success: boolean; path?: string; error?: string }>(
      '/system/storage',
      {
        method: 'PATCH',
        body: JSON.stringify({ path }),
      }
    ),
};

// LLM Model types
export interface LLMModelInfo {
  id: string;
  name: string;
  available: boolean;
  selected: boolean;
  size_gb: number;
}

// LLM pull progress event
export interface LLMPullProgress {
  status: string;
  completed?: number;
  total?: number;
  percentage?: number;
  speed_mbps?: number;
  eta_seconds?: number;
  digest?: string;
  error?: string;
}

// LLM Models API
export const llmModels = {
  list: () => request<LLMModelInfo[]>('/system/llm-models'),

  getCurrent: () =>
    request<{ model_id: string; name: string; available: boolean }>(
      '/system/llm-models/current'
    ),

  setCurrent: (modelId: string) =>
    request<{ success: boolean; model_id?: string; error?: string }>(
      '/system/llm-models/current',
      {
        method: 'POST',
        body: JSON.stringify({ model_id: modelId }),
      }
    ),

  pull: (modelId: string) =>
    request<{ success: boolean; status: string; message: string }>(
      `/system/llm-models/${modelId}/pull`,
      { method: 'POST' }
    ),

  /**
   * Pull an LLM model with streaming progress updates.
   * Uses Server-Sent Events for real-time progress.
   *
   * @param modelId - The model ID (e.g., 'gemma3:4b')
   * @param onProgress - Callback for progress updates
   * @param onComplete - Callback when download completes
   * @param onError - Callback for errors
   * @returns Cleanup function to abort the stream
   */
  pullWithProgress: (
    modelId: string,
    onProgress: (progress: LLMPullProgress) => void,
    onComplete?: () => void,
    onError?: (error: string) => void,
  ): (() => void) => {
    const url = `${API_BASE}/system/llm-models/${encodeURIComponent(modelId)}/pull-stream`;
    const eventSource = new EventSource(url);

    eventSource.onmessage = (event) => {
      try {
        const data: LLMPullProgress = JSON.parse(event.data);

        if (data.error) {
          onError?.(data.error);
          eventSource.close();
          return;
        }

        if (data.status === 'completed' || data.status === 'already_available') {
          onProgress(data);
          onComplete?.();
          eventSource.close();
          return;
        }

        onProgress(data);
      } catch (e) {
        console.error('Failed to parse SSE data:', e);
      }
    };

    eventSource.onerror = () => {
      onError?.('Connection lost');
      eventSource.close();
    };

    // Return cleanup function
    return () => {
      eventSource.close();
    };
  },
};

// Target Roles API
export const targetRoles = {
  list: (category?: string, search?: string) => {
    const params = new URLSearchParams();
    if (category) params.append('category', category);
    if (search) params.append('search', search);
    const query = params.toString();
    return request<TargetRole[]>(`/target-roles${query ? `?${query}` : ''}`);
  },

  listGrouped: () =>
    request<GroupedTargetRoles>('/target-roles/grouped'),

  get: (roleId: string) =>
    request<TargetRole>(`/target-roles/${roleId}`),

  getCategories: () =>
    request<string[]>('/target-roles/categories'),
};

// Applications API
export interface ExtractedJobData {
  company?: string;
  company_url?: string;
  role?: string;
  location?: string;
  salary_range?: string;
  description?: string;
  requirements?: string[];
}

export interface URLImportResponse {
  success: boolean;
  extracted_data: ExtractedJobData | null;
  pdf_path: string | null;
  error: string | null;
}

export const applications = {
  // URL Import
  importFromUrl: (profileId: string, url: string, fallbackText?: string) =>
    request<URLImportResponse>(
      `/profiles/${profileId}/applications/import-url`,
      {
        method: 'POST',
        body: JSON.stringify({ url, fallback_text: fallbackText }),
      }
    ),

  extractFromText: (profileId: string, text: string) =>
    request<URLImportResponse>(
      `/profiles/${profileId}/applications/extract-text`,
      {
        method: 'POST',
        body: JSON.stringify({ text }),
      }
    ),

  // CRUD Operations
  list: (profileId: string, statusFilter?: string) => {
    const params = statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : '';
    return request<JobApplication[]>(`/profiles/${profileId}/applications${params}`);
  },

  get: (profileId: string, applicationId: string) =>
    request<JobApplication>(`/profiles/${profileId}/applications/${applicationId}`),

  create: (profileId: string, data: CreateJobApplicationRequest) =>
    request<JobApplication>(`/profiles/${profileId}/applications`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  update: (profileId: string, applicationId: string, data: UpdateJobApplicationRequest) =>
    request<JobApplication>(`/profiles/${profileId}/applications/${applicationId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  delete: (profileId: string, applicationId: string) =>
    request<void>(`/profiles/${profileId}/applications/${applicationId}`, {
      method: 'DELETE',
    }),
};

export { ApiError };
