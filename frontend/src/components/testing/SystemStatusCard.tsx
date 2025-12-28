import { useEffect, useState } from 'react';
import { Card, Button, Spinner } from '@/components/ui';
import { system } from '@/services/api';

interface ModelStatus {
  name: string;
  downloaded: boolean;
  size_bytes: number;
}

interface StorageStatus {
  path: string;
  total_bytes: number;
  available_bytes: number;
}

interface SystemStatus {
  status: string;
  models: ModelStatus[];
  storage: StorageStatus;
  uptime_seconds: number;
}

export function SystemStatusCard() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStatus = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await system.status();
      setStatus(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load system status');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const formatBytes = (bytes: number) => {
    if (bytes >= 1024 * 1024 * 1024) {
      return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
    } else if (bytes >= 1024 * 1024) {
      return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    }
    return `${(bytes / 1024).toFixed(1)} KB`;
  };

  const formatUptime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    if (hours > 0) {
      return `${hours}h ${minutes}m`;
    }
    return `${minutes}m`;
  };

  if (isLoading) {
    return (
      <Card className="p-6">
        <div className="flex items-center justify-center py-8">
          <Spinner size="lg" />
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="p-6">
        <div className="text-center py-4">
          <p className="text-red-600 dark:text-red-400 mb-4">{error}</p>
          <Button onClick={loadStatus} variant="secondary" size="sm">
            Retry
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <Card className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
          System Status
        </h3>
        <Button onClick={loadStatus} variant="secondary" size="sm">
          Refresh
        </Button>
      </div>

      {/* Overall Status */}
      <div className="mb-6">
        <div className="flex items-center gap-3">
          <div
            className={`w-3 h-3 rounded-full ${
              status?.status === 'healthy'
                ? 'bg-green-500'
                : 'bg-yellow-500'
            }`}
          />
          <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
            {status?.status === 'healthy' ? 'All Systems Operational' : 'Some Components Degraded'}
          </span>
          {status?.uptime_seconds && (
            <span className="text-xs text-gray-500 dark:text-gray-400 ml-auto">
              Uptime: {formatUptime(status.uptime_seconds)}
            </span>
          )}
        </div>
      </div>

      {/* Models */}
      <div className="mb-6">
        <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
          AI Models
        </h4>
        <div className="space-y-2">
          {status?.models.map((model) => (
            <div
              key={model.name}
              className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
            >
              <div className="flex items-center gap-2">
                {model.downloaded ? (
                  <svg className="w-4 h-4 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                  </svg>
                )}
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {model.name}
                </span>
              </div>
              <span className="text-xs text-gray-500 dark:text-gray-400">
                {model.downloaded ? formatBytes(model.size_bytes) : 'Not downloaded'}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Storage */}
      <div>
        <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">
          Storage
        </h4>
        <div className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
          <div className="flex justify-between text-sm mb-2">
            <span className="text-gray-600 dark:text-gray-400">Available</span>
            <span className="text-gray-900 dark:text-white font-medium">
              {status?.storage && formatBytes(status.storage.available_bytes)}
            </span>
          </div>
          {status?.storage && (
            <div className="w-full h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary-500"
                style={{
                  width: `${((status.storage.total_bytes - status.storage.available_bytes) / status.storage.total_bytes) * 100}%`,
                }}
              />
            </div>
          )}
          <p className="mt-2 text-xs text-gray-500 dark:text-gray-400 truncate">
            {status?.storage?.path}
          </p>
        </div>
      </div>
    </Card>
  );
}
