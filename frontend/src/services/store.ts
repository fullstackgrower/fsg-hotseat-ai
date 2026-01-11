/**
 * Global state management using Zustand
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type {
  UserProfile,
  InterviewSession,
  SessionStatus,
  SessionPhase,
  GradingScale,
} from '../../shared/types/api';

// Profile store version - increment to clear stale localStorage data
const PROFILE_STORE_VERSION = 1;

// Profile store
interface ProfileState {
  profiles: UserProfile[];
  currentProfile: UserProfile | null;
  isLoading: boolean;
  error: string | null;
  setProfiles: (profiles: UserProfile[]) => void;
  setCurrentProfile: (profile: UserProfile | null) => void;
  addProfile: (profile: UserProfile) => void;
  updateProfile: (id: string, updates: Partial<UserProfile>) => void;
  removeProfile: (id: string) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
}

export const useProfileStore = create<ProfileState>()(
  persist(
    (set) => ({
      profiles: [],
      currentProfile: null,
      isLoading: false,
      error: null,
      setProfiles: (profiles) => set({ profiles }),
      setCurrentProfile: (profile) => set({ currentProfile: profile }),
      addProfile: (profile) =>
        set((state) => ({ profiles: [...state.profiles, profile] })),
      updateProfile: (id, updates) =>
        set((state) => ({
          profiles: state.profiles.map((p) =>
            p.id === id ? { ...p, ...updates } : p
          ),
          currentProfile:
            state.currentProfile?.id === id
              ? { ...state.currentProfile, ...updates }
              : state.currentProfile,
        })),
      removeProfile: (id) =>
        set((state) => ({
          profiles: state.profiles.filter((p) => p.id !== id),
          currentProfile:
            state.currentProfile?.id === id ? null : state.currentProfile,
        })),
      setLoading: (isLoading) => set({ isLoading }),
      setError: (error) => set({ error }),
    }),
    {
      name: 'hotseat-profiles',
      version: PROFILE_STORE_VERSION,
      partialize: (state) => ({
        currentProfile: state.currentProfile,
      }),
      migrate: (persistedState: unknown, version: number) => {
        // If no version or old version, clear the profile selection
        // This handles stale profile data from previous installations
        if (version < PROFILE_STORE_VERSION) {
          console.log('[ProfileStore] Migrating from version', version, 'to', PROFILE_STORE_VERSION);
          return { currentProfile: null };
        }
        return persistedState as { currentProfile: UserProfile | null };
      },
    }
  )
);

// Session store
interface SessionState {
  currentSession: InterviewSession | null;
  sessionStatus: SessionStatus;
  sessionPhase: SessionPhase;
  elapsedSeconds: number;
  currentQuestion: string | null;
  questionNumber: number;
  totalQuestions: number;
  isConnected: boolean;
  setSession: (session: InterviewSession | null) => void;
  setCurrentSession: (session: InterviewSession | null) => void;
  setStatus: (status: SessionStatus) => void;
  setPhase: (phase: SessionPhase) => void;
  setElapsed: (seconds: number) => void;
  setQuestion: (question: string | null, number: number, total: number) => void;
  setConnected: (connected: boolean) => void;
  reset: () => void;
  clearSession: () => void;
}

export const useSessionStore = create<SessionState>((set) => ({
  currentSession: null,
  sessionStatus: 'active',
  sessionPhase: 'greeting',
  elapsedSeconds: 0,
  currentQuestion: null,
  questionNumber: 0,
  totalQuestions: 0,
  isConnected: false,
  setSession: (session) => set({ currentSession: session }),
  setCurrentSession: (session) => set({ currentSession: session }),
  setStatus: (status) => set({ sessionStatus: status }),
  setPhase: (phase) => set({ sessionPhase: phase }),
  setElapsed: (seconds) => set({ elapsedSeconds: seconds }),
  setQuestion: (question, number, total) =>
    set({
      currentQuestion: question,
      questionNumber: number,
      totalQuestions: total,
    }),
  setConnected: (connected) => set({ isConnected: connected }),
  reset: () =>
    set({
      currentSession: null,
      sessionStatus: 'active',
      sessionPhase: 'greeting',
      elapsedSeconds: 0,
      currentQuestion: null,
      questionNumber: 0,
      totalQuestions: 0,
      isConnected: false,
    }),
  clearSession: () =>
    set({
      currentSession: null,
      sessionStatus: 'active',
      sessionPhase: 'greeting',
      elapsedSeconds: 0,
      currentQuestion: null,
      questionNumber: 0,
      totalQuestions: 0,
      isConnected: false,
    }),
}));

// Transcript store for real-time updates
interface TranscriptEntry {
  timestamp_ms: number;
  speaker: 'interviewer' | 'candidate';
  text: string;
  isFinal: boolean;
  entryType?: string;
  questionNumber?: number;
  phase?: string;
}

interface TranscriptState {
  entries: TranscriptEntry[];
  partialText: string;
  addEntry: (entry: TranscriptEntry) => void;
  updatePartial: (text: string) => void;
  clearPartial: () => void;
  clear: () => void;
}

export const useTranscriptStore = create<TranscriptState>((set) => ({
  entries: [],
  partialText: '',
  addEntry: (entry) =>
    set((state) => ({ entries: [...state.entries, entry] })),
  updatePartial: (text) => set({ partialText: text }),
  clearPartial: () => set({ partialText: '' }),
  clear: () => set({ entries: [], partialText: '' }),
}));

// UI state store
interface UIState {
  theme: 'light' | 'dark' | 'system';
  isSidebarOpen: boolean;
  modelsDownloaded: boolean;
  setTheme: (theme: 'light' | 'dark' | 'system') => void;
  toggleSidebar: () => void;
  setModelsDownloaded: (downloaded: boolean) => void;
}

export const useUIStore = create<UIState>()(
  persist(
    (set) => ({
      theme: 'system',
      isSidebarOpen: true,
      modelsDownloaded: false,
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () =>
        set((state) => ({ isSidebarOpen: !state.isSidebarOpen })),
      setModelsDownloaded: (downloaded) => set({ modelsDownloaded: downloaded }),
    }),
    {
      name: 'hotseat-ui',
    }
  )
);

// Application settings store
interface SettingsState {
  // General settings
  defaultCandidateName: string;
  defaultCandidateTitle: string;
  defaultCompanyName: string;
  defaultGradingScale: GradingScale;

  // Analysis thresholds
  eyeContactThreshold: number;  // 0-1, deviation threshold for "looking at camera"
  faceDetectionConfidence: number; // 0-1, minimum confidence for face detection
  gestureDetectionEnabled: boolean;  // Whether to analyze gestures (crossed arms, etc.)
  crossedArmsWristVisibility: number;  // 0-1, minimum wrist visibility for detection
  crossedArmsElbowVisibility: number;  // 0-1, minimum elbow visibility for detection
  crossedArmsWristCrossThreshold: number;  // 0-1, how far wrists must cross

  // Facial Expression settings
  facialExpressionEnabled: boolean; // Whether to analyze smiles and nervous habits

  // Video capture settings
  videoCaptureInterval: number;  // milliseconds between captures
  maxVideoCaptures: number;  // maximum frames to capture per session
  videoCaptureQuality: number;  // 0-1, JPEG quality for captured frames

  // Setters
  setDefaultCandidateName: (name: string) => void;
  setDefaultCandidateTitle: (title: string) => void;
  setDefaultCompanyName: (name: string) => void;
  setDefaultGradingScale: (scale: GradingScale) => void;
  setEyeContactThreshold: (value: number) => void;
  setFaceDetectionConfidence: (value: number) => void;
  setGestureDetectionEnabled: (enabled: boolean) => void;
  setCrossedArmsWristVisibility: (value: number) => void;
  setCrossedArmsElbowVisibility: (value: number) => void;
  setCrossedArmsWristCrossThreshold: (value: number) => void;
  setFacialExpressionEnabled: (value: boolean) => void;
  setVideoCaptureInterval: (value: number) => void;
  setMaxVideoCaptures: (value: number) => void;
  setVideoCaptureQuality: (value: number) => void;
  resetToDefaults: () => void;
}

const defaultSettings = {
  defaultCandidateName: '',
  defaultCandidateTitle: '',
  defaultCompanyName: 'Acme',
  defaultGradingScale: 'normal' as GradingScale,
  eyeContactThreshold: 0.35,
  faceDetectionConfidence: 0.4,
  gestureDetectionEnabled: false,  // Disabled by default - most webcam setups don't show arms
  crossedArmsWristVisibility: 0.6,
  crossedArmsElbowVisibility: 0.5,
  crossedArmsWristCrossThreshold: 0.15,
  facialExpressionEnabled: true,
  videoCaptureInterval: 5000,
  maxVideoCaptures: 100,
  videoCaptureQuality: 0.7,
};

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      ...defaultSettings,
      setDefaultCandidateName: (name) => set({ defaultCandidateName: name }),
      setDefaultCandidateTitle: (title) => set({ defaultCandidateTitle: title }),
      setDefaultCompanyName: (name) => set({ defaultCompanyName: name }),
      setDefaultGradingScale: (scale) => set({ defaultGradingScale: scale }),
      setEyeContactThreshold: (value) => set({ eyeContactThreshold: value }),
      setFaceDetectionConfidence: (value) => set({ faceDetectionConfidence: value }),
      setGestureDetectionEnabled: (enabled) => set({ gestureDetectionEnabled: enabled }),
      setCrossedArmsWristVisibility: (value) => set({ crossedArmsWristVisibility: value }),
      setCrossedArmsElbowVisibility: (value) => set({ crossedArmsElbowVisibility: value }),
      setCrossedArmsWristCrossThreshold: (value) => set({ crossedArmsWristCrossThreshold: value }),
      setFacialExpressionEnabled: (value) => set({ facialExpressionEnabled: value }),
      setVideoCaptureInterval: (value) => set({ videoCaptureInterval: value }),
      setMaxVideoCaptures: (value) => set({ maxVideoCaptures: value }),
      setVideoCaptureQuality: (value) => set({ videoCaptureQuality: value }),
      resetToDefaults: () => set(defaultSettings),
    }),
    {
      name: 'hotseat-settings',
    }
  )
);
