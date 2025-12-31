import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Save, User } from 'lucide-react';
import { profiles } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { Button, Card } from '@/components/ui';
import type { UserProfile } from '../../shared/types/api';

type ExperienceLevel = 'junior' | 'mid' | 'senior' | 'lead';

const EXPERIENCE_LEVELS: { value: ExperienceLevel; label: string; description: string }[] = [
  { value: 'junior', label: 'Junior', description: '0-2 years experience' },
  { value: 'mid', label: 'Mid-Level', description: '2-5 years experience' },
  { value: 'senior', label: 'Senior', description: '5-10 years experience' },
  { value: 'lead', label: 'Lead', description: '10+ years experience' },
];

export default function ProfileEditPage() {
  const { profileId } = useParams<{ profileId: string }>();
  const navigate = useNavigate();
  const { setCurrentProfile } = useProfileStore();

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  // Form state
  const [name, setName] = useState('');
  const [targetRole, setTargetRole] = useState('');
  const [experienceLevel, setExperienceLevel] = useState<ExperienceLevel>('mid');

  useEffect(() => {
    if (profileId) {
      loadProfile(profileId);
    }
  }, [profileId]);

  async function loadProfile(id: string) {
    try {
      setIsLoading(true);
      setError(null);
      const data = await profiles.get(id);
      setProfile(data);
      setName(data.name);
      setTargetRole(data.target_role || data.preferences?.target_role || '');
      setExperienceLevel(
        (data.experience_level || data.preferences?.experience_level || 'mid') as ExperienceLevel
      );
    } catch (err) {
      setError('Failed to load profile');
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  async function handleSave() {
    if (!profileId || !profile) return;

    try {
      setIsSaving(true);
      setError(null);
      setSuccessMessage(null);

      const updated = await profiles.update(profileId, {
        name,
        target_role: targetRole || undefined,
        experience_level: experienceLevel,
      });

      setProfile(updated);
      setCurrentProfile(updated);
      setSuccessMessage('Profile updated successfully');

      // Clear success message after 3 seconds
      setTimeout(() => setSuccessMessage(null), 3000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update profile');
      console.error(err);
    } finally {
      setIsSaving(false);
    }
  }

  function handleBack() {
    navigate('/');
  }

  if (isLoading) {
    return (
      <div className="py-8 px-4">
        <div className="max-w-2xl mx-auto">
          <Card padding="lg" className="animate-pulse">
            <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-1/3 mb-6" />
            <div className="space-y-4">
              <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded" />
            </div>
          </Card>
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="py-8 px-4">
        <div className="max-w-2xl mx-auto">
          <Card padding="lg" className="text-center">
            <p className="text-gray-600 dark:text-gray-400">Profile not found</p>
            <Button onClick={handleBack} className="mt-4">
              Back to Profiles
            </Button>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="flex items-center gap-4 mb-6">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back
          </Button>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Edit Profile
          </h1>
        </div>

        {/* Error/Success Messages */}
        {error && (
          <Card padding="md" className="mb-6 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800">
            <p className="text-red-700 dark:text-red-300">{error}</p>
          </Card>
        )}
        {successMessage && (
          <Card padding="md" className="mb-6 bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800">
            <p className="text-green-700 dark:text-green-300">{successMessage}</p>
          </Card>
        )}

        {/* Profile Form */}
        <Card padding="lg">
          {/* Avatar */}
          <div className="flex items-center gap-4 mb-8 pb-6 border-b border-gray-200 dark:border-gray-700">
            <div className="w-16 h-16 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center">
              <span className="text-2xl font-bold text-white">
                {name.charAt(0).toUpperCase() || <User className="w-8 h-8" />}
              </span>
            </div>
            <div>
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                {name || 'New Profile'}
              </h2>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Edit your profile settings
              </p>
            </div>
          </div>

          <div className="space-y-6">
            {/* Name */}
            <div>
              <label
                htmlFor="name"
                className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
              >
                Profile Name
              </label>
              <input
                id="name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                placeholder="Enter your name"
              />
            </div>

            {/* Target Role */}
            <div>
              <label
                htmlFor="targetRole"
                className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
              >
                Target Role
              </label>
              <input
                id="targetRole"
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                placeholder="e.g., Software Engineer, Product Manager"
              />
              <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
                The job role you're preparing for
              </p>
            </div>

            {/* Experience Level */}
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                Experience Level
              </label>
              <div className="grid grid-cols-2 gap-3">
                {EXPERIENCE_LEVELS.map((level) => (
                  <button
                    key={level.value}
                    type="button"
                    onClick={() => setExperienceLevel(level.value)}
                    className={`
                      p-4 rounded-lg border-2 text-left transition-all
                      ${
                        experienceLevel === level.value
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/30'
                          : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                      }
                    `}
                  >
                    <div className="font-medium text-gray-900 dark:text-white">
                      {level.label}
                    </div>
                    <div className="text-sm text-gray-500 dark:text-gray-400">
                      {level.description}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex justify-end gap-3 mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
            <Button variant="secondary" onClick={handleBack}>
              Cancel
            </Button>
            <Button
              onClick={handleSave}
              disabled={isSaving || !name.trim()}
              leftIcon={<Save className="w-4 h-4" />}
            >
              {isSaving ? 'Saving...' : 'Save Changes'}
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
