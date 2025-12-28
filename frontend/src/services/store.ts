/**
 * Global state management using Zustand
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type {
  UserProfile,
  InterviewerPersona,
  InterviewSession,
  SessionStatus,
  SessionPhase,
} from '../../shared/types/api';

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
      partialize: (state) => ({
        currentProfile: state.currentProfile,
      }),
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
