import { useState, useEffect } from 'react';
import { Card, Button } from '@/components/ui';

interface StorageStats {
  path: string;
  total_bytes: number;
  available_bytes: number;
  database_size_bytes: number;
}

interface StorageLocationPickerProps {
  currentPath: string;
  stats?: StorageStats;
  onPathChange: (path: string) => Promise<{ success: boolean; error?: string }>;
  isLoading?: boolean;
}

export function StorageLocationPicker({
  currentPath,
  stats,
  onPathChange,
  isLoading = false,
}: StorageLocationPickerProps) {
  const [path, setPath] = useState(currentPath);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    setPath(currentPath);
  }, [currentPath]);

  const handleSave = async () => {
    if (path === currentPath) return;

    setIsSaving(true);
    setMessage(null);

    try {
      const result = await onPathChange(path);
      if (result.success) {
        setMessage({
          type: 'success',
          text: 'Storage location updated. Restart the application to apply changes.',
        });
      } else {
        setMessage({
          type: 'error',
          text: result.error || 'Failed to update storage location',
        });
      }
    } catch (err) {
      setMessage({
        type: 'error',
        text: 'An error occurred while updating storage location',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleBrowse = async () => {
    // In a Tauri app, this would open a native folder picker
    // For web, we just use a text input
    if (typeof window !== 'undefined' && (window as any).__TAURI__) {
      try {
        // @ts-expect-error - dialog module is provided by Tauri plugin at runtime
        const { open } = await import('@tauri-apps/plugin-dialog');
        const selected = await open({
          directory: true,
          multiple: false,
          defaultPath: path,
        });
        if (selected && typeof selected === 'string') {
          setPath(selected);
        }
      } catch (err) {
        console.error('Failed to open folder picker:', err);
      }
    }
  };

  const hasChanges = path !== currentPath;
  const usedPercentage = stats
    ? ((stats.total_bytes - stats.available_bytes) / stats.total_bytes) * 100
    : 0;

  return (
    <Card className="p-6">
      <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        Storage Location
      </h2>

      {/* Storage Stats */}
      {stats && (
        <div className="mb-6 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-gray-600 dark:text-gray-400">
              Disk Usage
            </span>
            <span className="text-sm font-medium text-gray-900 dark:text-white">
              {formatBytes(stats.total_bytes - stats.available_bytes)} /{' '}
              {formatBytes(stats.total_bytes)}
            </span>
          </div>

          <div className="w-full h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all ${
                usedPercentage > 90
                  ? 'bg-red-500'
                  : usedPercentage > 70
                  ? 'bg-yellow-500'
                  : 'bg-green-500'
              }`}
              style={{ width: `${usedPercentage}%` }}
            />
          </div>

          <div className="mt-3 grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-gray-500 dark:text-gray-400">Available</span>
              <p className="font-medium text-gray-900 dark:text-white">
                {formatBytes(stats.available_bytes)}
              </p>
            </div>
            <div>
              <span className="text-gray-500 dark:text-gray-400">App Data</span>
              <p className="font-medium text-gray-900 dark:text-white">
                {formatBytes(stats.database_size_bytes)}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Path Input */}
      <div className="mb-4">
        <label
          htmlFor="storage-path"
          className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2"
        >
          Storage Path
        </label>
        <div className="flex gap-2">
          <input
            type="text"
            id="storage-path"
            value={path}
            onChange={(e) => setPath(e.target.value)}
            className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            placeholder="/path/to/storage"
          />
          {typeof window !== 'undefined' && (window as any).__TAURI__ && (
            <Button variant="secondary" onClick={handleBrowse}>
              Browse
            </Button>
          )}
        </div>
        <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
          This is where session recordings, AI models, and database are stored.
        </p>
      </div>

      {/* Message */}
      {message && (
        <div
          className={`mb-4 p-3 rounded-lg ${
            message.type === 'success'
              ? 'bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800'
              : 'bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800'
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

      {/* Actions */}
      <div className="flex gap-3">
        <Button
          onClick={handleSave}
          disabled={!hasChanges || isSaving || isLoading}
          isLoading={isSaving}
        >
          Save Changes
        </Button>
        {hasChanges && (
          <Button
            variant="secondary"
            onClick={() => {
              setPath(currentPath);
              setMessage(null);
            }}
          >
            Cancel
          </Button>
        )}
      </div>

      {/* Warning */}
      {hasChanges && (
        <div className="mt-4 p-3 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg">
          <div className="flex items-start gap-2">
            <svg
              className="w-5 h-5 text-yellow-600 dark:text-yellow-400 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                clipRule="evenodd"
              />
            </svg>
            <div>
              <p className="text-sm font-medium text-yellow-800 dark:text-yellow-200">
                Important
              </p>
              <p className="text-sm text-yellow-700 dark:text-yellow-300">
                Changing the storage location requires restarting the application.
                Your existing data will remain in the previous location.
              </p>
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}

function formatBytes(bytes: number): string {
  if (bytes >= 1e12) return `${(bytes / 1e12).toFixed(1)} TB`;
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`;
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`;
  return `${bytes} B`;
}
