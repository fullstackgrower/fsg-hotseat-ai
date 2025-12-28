import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { profiles } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { ProfileCard, ProfileCardSkeleton } from '@/components/profile';
import { Button, Card } from '@/components/ui';
import type { UserProfile } from '../../shared/types/api';

export default function ProfileSelectionPage() {
  const navigate = useNavigate();
  const { setProfiles, setCurrentProfile } = useProfileStore();
  const [profileList, setProfileList] = useState<UserProfile[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadProfiles();
  }, []);

  async function loadProfiles() {
    try {
      setIsLoading(true);
      const data = await profiles.list();
      setProfileList(data);
      setProfiles(data);
    } catch (err) {
      setError('Failed to load profiles');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  function handleSelectProfile(profile: UserProfile) {
    setCurrentProfile(profile);
  }

  function handleCreateProfile() {
    navigate('/profiles/new');
  }

  return (
    <div className="py-8 px-4">
      <div className="max-w-4xl mx-auto">
        <header className="text-center mb-12">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Welcome to Hotseat AI
          </h1>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Select a profile to start practicing interviews
          </p>
        </header>

        {error && (
          <Card padding="md" className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 mb-8">
            <p className="text-red-700 dark:text-red-300">{error}</p>
            <Button variant="ghost" size="sm" onClick={loadProfiles} className="mt-2">
              Retry
            </Button>
          </Card>
        )}

        <div className="mb-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-semibold text-gray-800 dark:text-gray-200">
              Select a Profile
            </h2>
            <Button onClick={handleCreateProfile} size="sm">
              + New Profile
            </Button>
          </div>

          {isLoading ? (
            <div className="space-y-4">
              <ProfileCardSkeleton count={3} />
            </div>
          ) : profileList.length === 0 ? (
            <Card padding="lg" className="text-center">
              <div className="py-8">
                <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
                  <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                </div>
                <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                  No profiles yet
                </h3>
                <p className="text-gray-600 dark:text-gray-400 mb-6">
                  Create your first profile to start practicing interviews.
                </p>
                <Button onClick={handleCreateProfile} size="lg">
                  Create Your First Profile
                </Button>
              </div>
            </Card>
          ) : (
            <div className="space-y-4">
              {profileList.map((profile) => (
                <ProfileCard
                  key={profile.id}
                  profile={profile}
                  onSelect={handleSelectProfile}
                />
              ))}
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="grid gap-4 md:grid-cols-2 mt-12">
          <Card padding="md" className="hover:shadow-lg transition-shadow cursor-pointer" onClick={() => navigate('/setup/models')}>
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-blue-600 dark:text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
              </div>
              <div>
                <h3 className="font-medium text-gray-900 dark:text-white">AI Models</h3>
                <p className="text-sm text-gray-500 dark:text-gray-400">Download and manage AI models</p>
              </div>
            </div>
          </Card>
          <Card padding="md" className="hover:shadow-lg transition-shadow cursor-pointer" onClick={() => navigate('/settings/storage')}>
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-purple-100 dark:bg-purple-900/30 rounded-lg flex items-center justify-center">
                <svg className="w-6 h-6 text-purple-600 dark:text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4" />
                </svg>
              </div>
              <div>
                <h3 className="font-medium text-gray-900 dark:text-white">Storage Settings</h3>
                <p className="text-sm text-gray-500 dark:text-gray-400">Configure data storage location</p>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
