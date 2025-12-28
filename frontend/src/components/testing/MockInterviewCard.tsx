/**
 * MockInterviewCard - Quick test interview with pre-defined content.
 * Creates a session with greeting + 1 question + closing for testing.
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, Button } from '@/components/ui';
import { profiles, personas, sessions } from '@/services/api';
import type { UserProfile, InterviewerPersona } from '../../../shared/types/api';

export function MockInterviewCard() {
  const navigate = useNavigate();
  const [profilesList, setProfilesList] = useState<UserProfile[]>([]);
  const [personasList, setPersonasList] = useState<InterviewerPersona[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [selectedPersonaId, setSelectedPersonaId] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [isPreparing, setIsPreparing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string>('');

  // Load profiles on mount
  useEffect(() => {
    loadProfiles();
  }, []);

  // Load personas when profile changes
  useEffect(() => {
    if (selectedProfileId) {
      loadPersonas(selectedProfileId);
    } else {
      setPersonasList([]);
      setSelectedPersonaId('');
    }
  }, [selectedProfileId]);

  async function loadProfiles() {
    try {
      setIsLoading(true);
      const data = await profiles.list();
      setProfilesList(data);
      if (data.length > 0) {
        setSelectedProfileId(data[0].id);
      }
    } catch (err) {
      setError('Failed to load profiles');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  async function loadPersonas(profileId: string) {
    try {
      const data = await personas.list(profileId);
      setPersonasList(data);
      if (data.length > 0) {
        setSelectedPersonaId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load personas:', err);
      setPersonasList([]);
    }
  }

  async function handleStartMock() {
    if (!selectedProfileId || !selectedPersonaId) {
      setError('Please select a profile and persona');
      return;
    }

    try {
      setIsPreparing(true);
      setError(null);
      setStatus('Creating session...');

      console.log('[MockInterview] Creating session with profile:', selectedProfileId, 'persona:', selectedPersonaId);

      // Create a new session (5 minutes is enough for mock)
      const session = await sessions.create(selectedProfileId, {
        persona_id: selectedPersonaId,
        duration_minutes: 5,
        video_enabled: false,
      });

      console.log('[MockInterview] Session created:', session.id);
      setStatus('Preparing mock interview content...');

      // Prepare mock content
      const prepResult = await sessions.prepareMock(selectedProfileId, session.id);
      console.log('[MockInterview] Mock preparation result:', prepResult);

      setStatus('Ready! Redirecting to interview...');

      // Navigate to the interview session page
      // Note: route is /session/ (singular), not /sessions/
      const targetUrl = `/profiles/${selectedProfileId}/session/${session.id}`;
      console.log('[MockInterview] Navigating to:', targetUrl);

      setTimeout(() => {
        navigate(targetUrl);
      }, 500);
    } catch (err) {
      console.error('[MockInterview] Error:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to start mock interview';
      setError(errorMessage);
      setIsPreparing(false);
      setStatus('');
    }
  }

  return (
    <Card className="p-6">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 rounded-lg bg-purple-100 dark:bg-purple-900/30 flex items-center justify-center">
          <svg className="w-5 h-5 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <div>
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            Quick Mock Interview
          </h2>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            Test the full interview flow with pre-defined content
          </p>
        </div>
      </div>

      <div className="space-y-4">
        {/* Description */}
        <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
          <p className="text-sm text-gray-600 dark:text-gray-400">
            Starts a quick interview session with:
          </p>
          <ul className="mt-2 space-y-1 text-sm text-gray-600 dark:text-gray-400">
            <li className="flex items-center gap-2">
              <span className="w-5 h-5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 flex items-center justify-center text-xs">1</span>
              Greeting introduction
            </li>
            <li className="flex items-center gap-2">
              <span className="w-5 h-5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 flex items-center justify-center text-xs">2</span>
              "Tell me about yourself" intro
            </li>
            <li className="flex items-center gap-2">
              <span className="w-5 h-5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 flex items-center justify-center text-xs">3</span>
              One behavioral question
            </li>
            <li className="flex items-center gap-2">
              <span className="w-5 h-5 rounded-full bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 flex items-center justify-center text-xs">4</span>
              Closing remarks
            </li>
          </ul>
        </div>

        {/* Profile Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Profile
          </label>
          <select
            value={selectedProfileId}
            onChange={(e) => setSelectedProfileId(e.target.value)}
            disabled={isLoading || isPreparing || profilesList.length === 0}
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 px-3 py-2 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
          >
            {profilesList.length === 0 ? (
              <option value="">No profiles available</option>
            ) : (
              profilesList.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))
            )}
          </select>
        </div>

        {/* Persona Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Interviewer
          </label>
          <select
            value={selectedPersonaId}
            onChange={(e) => setSelectedPersonaId(e.target.value)}
            disabled={isLoading || isPreparing || personasList.length === 0}
            className="w-full rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 px-3 py-2 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
          >
            {personasList.length === 0 ? (
              <option value="">
                {selectedProfileId ? 'No personas available' : 'Select a profile first'}
              </option>
            ) : (
              personasList.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} - {p.role}
                </option>
              ))
            )}
          </select>
        </div>

        {/* Error Message */}
        {error && (
          <div className="p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
            <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
          </div>
        )}

        {/* Status Message */}
        {status && (
          <div className="flex items-center gap-2 p-3 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
            <svg className="animate-spin h-4 w-4 text-blue-600 dark:text-blue-400" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            <p className="text-sm text-blue-600 dark:text-blue-400">{status}</p>
          </div>
        )}

        {/* Start Button */}
        <Button
          onClick={handleStartMock}
          disabled={isPreparing || !selectedProfileId || !selectedPersonaId}
          className="w-full"
        >
          {isPreparing ? 'Preparing...' : 'Start Mock Interview'}
        </Button>

        <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
          No job description or resume required. Perfect for testing transcription and audio.
        </p>
      </div>
    </Card>
  );
}
