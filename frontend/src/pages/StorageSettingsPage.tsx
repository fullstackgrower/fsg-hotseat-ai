import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { system } from '@/services/api';
import { PageContainer } from '@/components/layout';
import { Button, Card } from '@/components/ui';
import type { StorageStatus } from '../../shared/types/api';

export default function StorageSettingsPage() {
  const navigate = useNavigate();
  const [storage, setStorage] = useState<StorageStatus | null>(null);
  const [newPath, setNewPath] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    loadStorage();
  }, []);

  async function loadStorage() {
    try {
      setIsLoading(true);
      const data = await system.storage();
      setStorage(data);
      setNewPath(data.path);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  }

  async function handleSave() {
    try {
      setIsSaving(true);
      setMessage(null);
      const result = await system.updateStorage(newPath);
      if (result.success) {
        setMessage({ type: 'success', text: result.message || 'Storage location updated' });
      } else {
        setMessage({ type: 'error', text: result.error || 'Failed to update' });
      }
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to update storage location' });
    } finally {
      setIsSaving(false);
    }
  }

  function formatBytes(bytes: number): string {
    if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`;
    if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
    return `${bytes} bytes`;
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  return (
    <PageContainer
      title="Storage Settings"
      maxWidth="2xl"
      backTo="/"
      backLabel="Back to Profiles"
      footerActions={
        <Button
          onClick={handleSave}
          disabled={isSaving || newPath === storage?.path}
          isLoading={isSaving}
        >
          Save Changes
        </Button>
      }
    >
      <Card padding="lg">
        {/* Storage Usage */}
        <div className="mb-8 p-4 bg-gray-50 dark:bg-gray-700 rounded-lg">
          <h2 className="text-lg font-medium text-gray-900 dark:text-white mb-4">
            Storage Usage
          </h2>
          <div className="space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">Total</span>
              <span className="font-medium text-gray-900 dark:text-white">
                {storage && formatBytes(storage.total_bytes)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">Available</span>
              <span className="font-medium text-gray-900 dark:text-white">
                {storage && formatBytes(storage.available_bytes)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600 dark:text-gray-400">Database Size</span>
              <span className="font-medium text-gray-900 dark:text-white">
                {storage && formatBytes(storage.database_size_bytes)}
              </span>
            </div>
          </div>
        </div>

        {/* Storage Location */}
        <div className="mb-6">
          <label
            htmlFor="path"
            className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
          >
            Storage Location
          </label>
          <input
            type="text"
            id="path"
            value={newPath}
            onChange={(e) => setNewPath(e.target.value)}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
          <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
            This is where your session recordings, reports, and AI models are stored.
          </p>
        </div>

        {message && (
          <div
            className={`p-3 rounded-lg ${
              message.type === 'success'
                ? 'bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800'
                : 'bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800'
            }`}
          >
            <p
              className={`text-sm ${
                message.type === 'success'
                  ? 'text-green-700 dark:text-green-300'
                  : 'text-red-700 dark:text-red-300'
              }`}
            >
              {message.text}
            </p>
          </div>
        )}
      </Card>
    </PageContainer>
  );
}
