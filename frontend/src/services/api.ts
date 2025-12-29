/**
 * API client for Hotseat AI backend
 */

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
  SystemStatus,
  ModelStatus,
  StorageStatus,
  PaginatedResponse,
  SkillMatchAnalysis,
  TargetRole,
  GroupedTargetRoles,
  TemplatePersona,
  TemplatePersonasByCategory,
} from '../../shared/types/api';

const API_BASE = '/api/v1';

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

  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new ApiError(
      response.status,
      error.code || 'UNKNOWN_ERROR',
      error.error || response.statusText,
      error.detail
    );
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return null as T;
  }

  return response.json();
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

  update: (id: string, data: Partial<CreateProfileRequest>) =>
    request<UserProfile>(`/profiles/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/profiles/${id}`, { method: 'DELETE' }),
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
    onError: (error: string) => void
  ): Promise<void> => {
    // Get user's local time for time-aware greeting
    const now = new Date();
    const hour = now.getHours();
    const timeOfDay = hour < 12 ? 'morning' : hour < 17 ? 'afternoon' : 'evening';

    const url = `${API_BASE}/profiles/${profileId}/sessions/${sessionId}/prepare?time_of_day=${timeOfDay}`;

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
interface ResumeUploadResponse {
  message: string;
  extracted_skills: string[];
  enhanced_skills?: Array<{
    name: string;
    category: string;
    proficiency: 'beginner' | 'intermediate' | 'advanced' | 'expert';
    years_experience?: number | null;
    context?: string | null;
  }>;
  key_achievements?: Array<{
    text: string;
    action_verb: string;
    impact_metrics?: string | null;
    category?: string | null;
  }>;
  name?: string;
  email?: string;
  detected_industry?: string | null;
  experience_level?: 'entry' | 'mid' | 'senior' | 'executive' | null;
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

  parseText: (profileId: string, text: string) =>
    request<ResumeUploadResponse>(`/profiles/${profileId}/resume/parse`, {
      method: 'POST',
      body: JSON.stringify({ text }),
    }),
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

export { ApiError };
