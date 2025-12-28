import { useState, useEffect } from 'react';
import { Card } from '@/components/ui';

interface ModelInfo {
  name: string;
  description: string;
  size_bytes: number;
  downloaded: boolean;
  required: boolean;
}

interface DownloadProgress {
  model: string;
  status: 'pending' | 'downloading' | 'completed' | 'error';
  progress_percentage: number;
  downloaded_bytes: number;
  total_bytes: number;
  speed_bps: number;
  eta_seconds: number;
  error?: string;
}

interface ModelDownloadProgressProps {
  models: ModelInfo[];
  progress: Record<string, DownloadProgress>;
  isDownloading: boolean;
  onDownload: (models?: string[]) => void;
  onSkip?: () => void;
}

export function ModelDownloadProgress({
  models,
  progress,
  isDownloading,
  onDownload,
  onSkip,
}: ModelDownloadProgressProps) {
  const allDownloaded = models.every((m) => m.downloaded);
  const requiredModels = models.filter((m) => m.required);
  const requiredDownloaded = requiredModels.every((m) => m.downloaded);

  const totalSize = models.reduce((acc, m) => acc + m.size_bytes, 0);
  const downloadedSize = models.reduce(
    (acc, m) => acc + (m.downloaded ? m.size_bytes : 0),
    0
  );

  const overallProgress = totalSize > 0 ? (downloadedSize / totalSize) * 100 : 0;

  return (
    <div className="space-y-6">
      {/* Overall Progress */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
            AI Models
          </h2>
          <span className="text-sm text-gray-500 dark:text-gray-400">
            {formatBytes(downloadedSize)} / {formatBytes(totalSize)}
          </span>
        </div>

        <div className="w-full h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden mb-2">
          <div
            className="h-full bg-primary-500 rounded-full transition-all duration-300"
            style={{ width: `${overallProgress}%` }}
          />
        </div>

        <p className="text-sm text-gray-500 dark:text-gray-400">
          {allDownloaded
            ? 'All models are downloaded and ready'
            : `${models.filter((m) => m.downloaded).length} of ${models.length} models downloaded`}
        </p>
      </Card>

      {/* Individual Models */}
      <div className="space-y-3">
        {models.map((model) => {
          const modelProgress = progress[model.name];
          const isModelDownloading =
            modelProgress?.status === 'downloading';

          return (
            <Card key={model.name} className="p-4">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-medium text-gray-900 dark:text-white">
                      {model.name}
                    </h3>
                    {model.required && (
                      <span className="px-2 py-0.5 text-xs bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300 rounded">
                        Required
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {model.description}
                  </p>
                  <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">
                    {formatBytes(model.size_bytes)}
                  </p>
                </div>

                <div className="ml-4">
                  {model.downloaded ? (
                    <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
                      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                        <path
                          fillRule="evenodd"
                          d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                          clipRule="evenodd"
                        />
                      </svg>
                      <span className="text-sm">Ready</span>
                    </span>
                  ) : isModelDownloading ? (
                    <div className="flex items-center gap-2">
                      <div className="w-16">
                        <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary-500 rounded-full"
                            style={{
                              width: `${modelProgress?.progress_percentage || 0}%`,
                            }}
                          />
                        </div>
                      </div>
                      <span className="text-xs text-gray-500 dark:text-gray-400">
                        {modelProgress?.progress_percentage?.toFixed(0)}%
                      </span>
                    </div>
                  ) : (
                    <span className="text-sm text-gray-400 dark:text-gray-500">
                      Pending
                    </span>
                  )}
                </div>
              </div>

              {/* Download details when active */}
              {isModelDownloading && modelProgress && (
                <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
                  <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
                    <span>
                      {formatBytes(modelProgress.downloaded_bytes)} /{' '}
                      {formatBytes(modelProgress.total_bytes)}
                    </span>
                    <span>
                      {formatSpeed(modelProgress.speed_bps)} -{' '}
                      {formatEta(modelProgress.eta_seconds)}
                    </span>
                  </div>
                </div>
              )}

              {/* Error state */}
              {modelProgress?.status === 'error' && (
                <div className="mt-3 p-2 bg-red-50 dark:bg-red-900/20 rounded text-sm text-red-600 dark:text-red-400">
                  {modelProgress.error || 'Download failed'}
                </div>
              )}
            </Card>
          );
        })}
      </div>

      {/* Actions */}
      <div className="flex gap-3">
        {!allDownloaded && (
          <button
            onClick={() => onDownload()}
            disabled={isDownloading}
            className="flex-1 py-3 bg-primary-500 hover:bg-primary-600 disabled:bg-gray-400 text-white font-medium rounded-lg transition-colors"
          >
            {isDownloading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                  />
                </svg>
                Downloading...
              </span>
            ) : (
              'Download All Models'
            )}
          </button>
        )}

        {onSkip && requiredDownloaded && !allDownloaded && (
          <button
            onClick={onSkip}
            disabled={isDownloading}
            className="px-6 py-3 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 text-gray-700 dark:text-gray-300 font-medium rounded-lg transition-colors"
          >
            Skip Optional
          </button>
        )}
      </div>
    </div>
  );
}

function formatBytes(bytes: number): string {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`;
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`;
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`;
  return `${bytes} B`;
}

function formatSpeed(bps: number): string {
  if (bps >= 1e6) return `${(bps / 1e6).toFixed(1)} MB/s`;
  if (bps >= 1e3) return `${(bps / 1e3).toFixed(1)} KB/s`;
  return `${bps} B/s`;
}

function formatEta(seconds: number): string {
  if (seconds <= 0) return 'calculating...';
  if (seconds < 60) return `${Math.round(seconds)}s remaining`;
  if (seconds < 3600) return `${Math.round(seconds / 60)}m remaining`;
  return `${Math.round(seconds / 3600)}h remaining`;
}

export function ModelDownloadProgressSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <Card className="p-6">
        <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-24 mb-4" />
        <div className="h-3 bg-gray-200 dark:bg-gray-700 rounded-full mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-48" />
      </Card>
      {[1, 2, 3].map((i) => (
        <Card key={i} className="p-4">
          <div className="flex justify-between">
            <div>
              <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-32 mb-2" />
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-48" />
            </div>
            <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-16" />
          </div>
        </Card>
      ))}
    </div>
  );
}
