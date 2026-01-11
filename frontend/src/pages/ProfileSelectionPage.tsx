import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { User, Monitor, Database, Plus, Upload } from 'lucide-react';
import { profiles } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { ProfileCard, ProfileCardSkeleton } from '@/components/profile';
import { DeleteProfileDialog } from '@/components/profile/DeleteProfileDialog';
import { Button, Card } from '@/components/ui';
import type { UserProfile } from '../../shared/types/api';

export default function ProfileSelectionPage() {
  const navigate = useNavigate();
  const { setProfiles, setCurrentProfile } = useProfileStore();
  const [profileList, setProfileList] = useState<UserProfile[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // Delete dialog state
  const [deleteProfile, setDeleteProfile] = useState<UserProfile | null>(null);

  // Import file input ref
  const importInputRef = useRef<HTMLInputElement>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [isExporting, setIsExporting] = useState<string | null>(null);

  useEffect(() => {
    loadProfiles();
  }, []);

  // Auto-dismiss notification
  useEffect(() => {
    if (notification) {
      const timer = setTimeout(() => setNotification(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [notification]);

  async function loadProfiles() {
    try {
      setIsLoading(true);
      const data = await profiles.list();
      setProfileList(data);
      setProfiles(data);

      // Validate that persisted currentProfile still exists in backend
      const { currentProfile } = useProfileStore.getState();
      if (currentProfile) {
        const profileExists = data.some(p => p.id === currentProfile.id);
        if (!profileExists) {
          // Clear stale profile reference
          setCurrentProfile(null);
          console.log('[ProfileSelection] Cleared stale profile reference:', currentProfile.name);
        }
      }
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

  function handleEditProfile(profile: UserProfile) {
    navigate(`/profiles/${profile.id}/edit`);
  }

  async function handleExportProfile(profile: UserProfile) {
    try {
      setIsExporting(profile.id);
      const result = await profiles.export(profile.id, { includeAudio: true });
      setNotification({
        type: 'success',
        message: `Exported "${profile.name}" with ${result.sessionsExported} sessions`,
      });
    } catch (err) {
      console.error('Export failed:', err);
      setNotification({
        type: 'error',
        message: err instanceof Error ? err.message : 'Export failed',
      });
    } finally {
      setIsExporting(null);
    }
  }

  function handleDeleteProfile(profile: UserProfile) {
    setDeleteProfile(profile);
  }

  async function confirmDelete() {
    if (!deleteProfile) return;
    try {
      await profiles.delete(deleteProfile.id);
      setNotification({
        type: 'success',
        message: `Deleted profile "${deleteProfile.name}"`,
      });
      setDeleteProfile(null);
      loadProfiles();
    } catch (err) {
      console.error('Delete failed:', err);
      setNotification({
        type: 'error',
        message: err instanceof Error ? err.message : 'Delete failed',
      });
    }
  }

  function handleImportClick() {
    importInputRef.current?.click();
  }

  async function handleImportFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      setIsImporting(true);
      const result = await profiles.import(file);
      setNotification({
        type: 'success',
        message: `Imported "${result.profile_name}" with ${result.sessions_imported} sessions`,
      });
      loadProfiles();
    } catch (err) {
      console.error('Import failed:', err);
      setNotification({
        type: 'error',
        message: err instanceof Error ? err.message : 'Import failed',
      });
    } finally {
      setIsImporting(false);
      // Reset input so same file can be selected again
      if (importInputRef.current) {
        importInputRef.current.value = '';
      }
    }
  }

  return (
    <div className="py-8 px-4">
      <div className="max-w-4xl mx-auto">
        <header className="text-center mb-12">
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">
            Welcome to HotSeatAI
          </h1>
          <p className="text-lg text-gray-600 dark:text-gray-300">
            Select a profile to start practicing interviews
          </p>
        </header>

        {/* Notification */}
        {notification && (
          <Card
            padding="md"
            className={`mb-6 ${
              notification.type === 'success'
                ? 'bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800'
                : 'bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800'
            }`}
          >
            <div className="flex items-center justify-between">
              <p className={notification.type === 'success' ? 'text-green-700 dark:text-green-300' : 'text-red-700 dark:text-red-300'}>
                {notification.message}
              </p>
              <button
                onClick={() => setNotification(null)}
                className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
              >
                ×
              </button>
            </div>
          </Card>
        )}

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
            <div className="flex items-center gap-2">
              {/* Hidden file input for import */}
              <input
                ref={importInputRef}
                type="file"
                accept=".zip"
                onChange={handleImportFile}
                className="hidden"
              />
              <Button
                variant="secondary"
                size="sm"
                onClick={handleImportClick}
                disabled={isImporting}
                leftIcon={<Upload className="w-4 h-4" />}
              >
                {isImporting ? 'Importing...' : 'Import'}
              </Button>
              <Button onClick={handleCreateProfile} size="sm" leftIcon={<Plus className="w-4 h-4" />}>
                New Profile
              </Button>
            </div>
          </div>

          {isLoading ? (
            <div className="space-y-4">
              <ProfileCardSkeleton count={3} />
            </div>
          ) : profileList.length === 0 ? (
            <Card padding="lg" className="text-center">
              <div className="py-8">
                <div className="inline-flex items-center justify-center w-16 h-16 bg-gray-100 dark:bg-gray-700 rounded-full mb-4">
                  <User className="w-8 h-8 text-gray-400" />
                </div>
                <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
                  No profiles yet
                </h3>
                <p className="text-gray-600 dark:text-gray-400 mb-6">
                  Create your first profile to start practicing interviews.
                </p>
                <div className="flex items-center justify-center gap-3">
                  <Button onClick={handleCreateProfile} size="lg" leftIcon={<Plus className="w-5 h-5" />}>
                    Create Your First Profile
                  </Button>
                  <Button variant="secondary" size="lg" onClick={handleImportClick} leftIcon={<Upload className="w-5 h-5" />}>
                    Import Profile
                  </Button>
                </div>
              </div>
            </Card>
          ) : (
            <div className="space-y-4">
              {profileList.map((profile) => (
                <div key={profile.id} className="relative">
                  <ProfileCard
                    profile={profile}
                    onSelect={handleSelectProfile}
                    onEdit={handleEditProfile}
                    onExport={handleExportProfile}
                    onDelete={handleDeleteProfile}
                  />
                  {isExporting === profile.id && (
                    <div className="absolute inset-0 bg-white/50 dark:bg-gray-900/50 flex items-center justify-center rounded-lg">
                      <span className="text-sm text-gray-600 dark:text-gray-300">Exporting...</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="grid gap-4 md:grid-cols-2 mt-12">
          <Card padding="md" className="hover:shadow-lg transition-shadow cursor-pointer" onClick={() => navigate('/setup/models')}>
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/30 rounded-lg flex items-center justify-center">
                <Monitor className="w-6 h-6 text-blue-600 dark:text-blue-400" />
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
                <Database className="w-6 h-6 text-purple-600 dark:text-purple-400" />
              </div>
              <div>
                <h3 className="font-medium text-gray-900 dark:text-white">Storage Settings</h3>
                <p className="text-sm text-gray-500 dark:text-gray-400">Configure data storage location</p>
              </div>
            </div>
          </Card>
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      <DeleteProfileDialog
        profileName={deleteProfile?.name || ''}
        sessionCount={0}
        isOpen={!!deleteProfile}
        onClose={() => setDeleteProfile(null)}
        onConfirm={confirmDelete}
      />
    </div>
  );
}
