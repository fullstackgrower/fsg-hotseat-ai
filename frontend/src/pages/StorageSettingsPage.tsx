import { useEffect, useState, useCallback } from 'react';
import { system } from '@/services/api';
import { PageContainer } from '@/components/layout';
import { Button, Card } from '@/components/ui';
import type { StorageStatus } from '../../shared/types/api';
import {
  getConfiguredDataDir,
  getDefaultDataDir,
  setConfiguredDataDir,
  validateStoragePath,
  pickStorageFolder,
  isTauriEnvironment,
  type StorageValidation,
} from '@/services/storage';

export default function StorageSettingsPage() {
  const [storage, setStorage] = useState<StorageStatus | null>(null);
  const [currentPath, setCurrentPath] = useState('');
  const [defaultPath, setDefaultPath] = useState('');
  const [newPath, setNewPath] = useState('');
  const [validation, setValidation] = useState<StorageValidation | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isValidating, setIsValidating] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error' | 'warning'; text: string } | null>(null);

  const isTauri = isTauriEnvironment();

  useEffect(() => {
    loadStorage();
  }, []);

  async function loadStorage() {
    try {
      setIsLoading(true);

      if (isTauri) {
        // Get paths from Tauri config
        const [configuredPath, defaultDataDir] = await Promise.all([
          getConfiguredDataDir(),
          getDefaultDataDir(),
        ]);
        setCurrentPath(configuredPath);
        setDefaultPath(defaultDataDir);
        setNewPath(configuredPath);
      }

      // Get storage stats from backend
      const data = await system.storage();
      setStorage(data);

      if (!isTauri) {
        setCurrentPath(data.path);
        setNewPath(data.path);
      }
    } catch (err) {
      console.error('Failed to load storage info:', err);
      setMessage({ type: 'error', text: 'Failed to load storage information' });
    } finally {
      setIsLoading(false);
    }
  }

  const handleChooseFolder = useCallback(async () => {
    if (!isTauri) return;

    try {
      const selected = await pickStorageFolder(newPath || currentPath);
      if (selected) {
        setNewPath(selected);
        setMessage(null);

        // Validate the path
        setIsValidating(true);
        const result = await validateStoragePath(selected);
        setValidation(result);
        setIsValidating(false);

        if (!result.valid) {
          setMessage({ type: 'error', text: result.error || 'Invalid path' });
        }
      }
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to open folder picker' });
    }
  }, [isTauri, newPath, currentPath]);

  const handleResetToDefault = useCallback(() => {
    setNewPath(defaultPath);
    setValidation(null);
    setMessage(null);
  }, [defaultPath]);

  async function handleSave() {
    if (!isTauri) {
      // Fall back to backend API for non-Tauri environments
      try {
        setIsSaving(true);
        setMessage(null);
        const result = await system.updateStorage(newPath);
        if (result.success) {
          setMessage({ type: 'success', text: 'Storage location updated' });
        } else {
          setMessage({ type: 'error', text: result.error || 'Failed to update' });
        }
      } catch (err) {
        setMessage({ type: 'error', text: 'Failed to update storage location' });
      } finally {
        setIsSaving(false);
      }
      return;
    }

    try {
      setIsSaving(true);
      setMessage(null);

      // Validate the path first
      const validationResult = await validateStoragePath(newPath);
      if (!validationResult.valid) {
        setMessage({ type: 'error', text: validationResult.error || 'Invalid path' });
        setIsSaving(false);
        return;
      }

      // Save to Tauri config
      await setConfiguredDataDir(newPath);

      setCurrentPath(newPath);
      setMessage({
        type: 'warning',
        text: 'Storage location updated. Please restart the app for changes to take effect. Your existing data will remain at the old location.',
      });
    } catch (err) {
      setMessage({
        type: 'error',
        text: err instanceof Error ? err.message : 'Failed to update storage location',
      });
    } finally {
      setIsSaving(false);
    }
  }

  function formatBytes(bytes: number): string {
    if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`;
    if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
    return `${bytes} bytes`;
  }

  const hasChanges = newPath !== currentPath;
  const isDefault = newPath === defaultPath;
  const hasError = validation && !validation.valid;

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
      backTo="/"
      backLabel="Back to Profiles"
      footerActions={
        <Button
          onClick={handleSave}
          disabled={isSaving || !hasChanges || !!hasError}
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
          <div className="flex gap-2">
            <input
              type="text"
              id="path"
              value={newPath}
              onChange={(e) => {
                setNewPath(e.target.value);
                setValidation(null);
              }}
              className="flex-1 px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            />
            {isTauri && (
              <Button variant="secondary" onClick={handleChooseFolder}>
                Browse
              </Button>
            )}
          </div>
          <div className="mt-2 flex items-center justify-between">
            <p className="text-sm text-gray-500 dark:text-gray-400">
              This is where your session recordings, reports, and AI models are stored.
            </p>
            {isTauri && !isDefault && (
              <button
                onClick={handleResetToDefault}
                className="text-sm text-primary-600 dark:text-primary-400 hover:underline"
              >
                Reset to default
              </button>
            )}
          </div>
        </div>

        {/* Validation status */}
        {isValidating && (
          <div className="mb-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <p className="text-sm text-blue-700 dark:text-blue-300 flex items-center gap-2">
              <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
              Validating path...
            </p>
          </div>
        )}

        {validation && validation.valid && hasChanges && (
          <div className="mb-4 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
            <p className="text-sm text-green-700 dark:text-green-300 flex items-center gap-2">
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
              Path is valid and writable
            </p>
          </div>
        )}

        {message && (
          <div
            className={`p-3 rounded-lg ${
              message.type === 'success'
                ? 'bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800'
                : message.type === 'warning'
                ? 'bg-yellow-50 dark:bg-yellow-900/30 border border-yellow-200 dark:border-yellow-800'
                : 'bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800'
            }`}
          >
            <p
              className={`text-sm ${
                message.type === 'success'
                  ? 'text-green-700 dark:text-green-300'
                  : message.type === 'warning'
                  ? 'text-yellow-700 dark:text-yellow-300'
                  : 'text-red-700 dark:text-red-300'
              }`}
            >
              {message.text}
            </p>
          </div>
        )}

        {/* Info about data migration */}
        {hasChanges && (
          <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <h4 className="text-sm font-medium text-blue-900 dark:text-blue-100 mb-1">
              Important
            </h4>
            <p className="text-sm text-blue-700 dark:text-blue-300">
              Changing the storage location requires restarting the app. Your existing data will
              remain at the old location and will need to be moved manually if desired.
            </p>
          </div>
        )}
      </Card>
    </PageContainer>
  );
}
