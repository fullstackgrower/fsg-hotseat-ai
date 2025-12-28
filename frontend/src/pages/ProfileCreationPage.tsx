import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { profiles } from '@/services/api';
import { useProfileStore } from '@/services/store';
import { PageContainer } from '@/components/layout';
import { Button, Card } from '@/components/ui';

export default function ProfileCreationPage() {
  const navigate = useNavigate();
  const { addProfile, setCurrentProfile } = useProfileStore();
  const [name, setName] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();

    if (!name.trim()) {
      setError('Please enter a name');
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);

      const profile = await profiles.create({ name: name.trim() });

      addProfile(profile);
      setCurrentProfile(profile);
      navigate(`/profiles/${profile.id}/session/config`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create profile');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <PageContainer
      title="Create Your Profile"
      maxWidth="md"
      backTo="/"
      backLabel="Back to Profiles"
      footerActions={
        <Button
          onClick={handleSubmit}
          disabled={isSubmitting || !name.trim()}
          isLoading={isSubmitting}
        >
          Create Profile
        </Button>
      }
    >
      <Card padding="lg">
        <form onSubmit={handleSubmit}>
          <div className="mb-6">
            <label
              htmlFor="name"
              className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
            >
              Your Name
            </label>
            <input
              type="text"
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              placeholder="Enter your name"
              autoFocus
            />
          </div>

          {error && (
            <div className="p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg">
              <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
            </div>
          )}
        </form>
      </Card>

      <p className="text-center text-sm text-gray-500 dark:text-gray-400 mt-6">
        You can optionally upload a resume later to get personalized questions.
      </p>
    </PageContainer>
  );
}
