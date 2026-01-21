import { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { system, llmModels, LLMModelInfo } from '@/services/api';
import { useUIStore } from '@/services/store';
import { PageContainer } from '@/components/layout';
import { Button, Card } from '@/components/ui';

interface ModelProgress {
  model: string;
  status: 'pending' | 'downloading' | 'verifying' | 'completed' | 'error' | 'cancelled' | 'resuming';
  progress_percentage: number;
  downloaded_bytes: number;
  total_bytes: number;
  speed_bps: number;
  eta_seconds: number;
  error?: string;
  can_resume?: boolean;
}

export default function ModelDownloadPage() {
  const navigate = useNavigate();
  const { setModelsDownloaded } = useUIStore();
  const [models, setModels] = useState<ModelProgress[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isDownloading, setIsDownloading] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [cancelMessage, setCancelMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const pollIntervalRef = useRef<number | null>(null);

  // LLM model selection state
  const [llmModelList, setLlmModelList] = useState<LLMModelInfo[]>([]);
  const [isPullingLLM, setIsPullingLLM] = useState<string | null>(null);
  const [llmError, setLlmError] = useState<string | null>(null);

  useEffect(() => {
    loadProgress();
    loadLLMModels();
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, []);

  async function loadLLMModels() {
    try {
      const models = await llmModels.list();
      setLlmModelList(models);
    } catch (err) {
      console.error('Failed to load LLM models:', err);
    }
  }

  async function handleSelectLLM(modelId: string) {
    const model = llmModelList.find(m => m.id === modelId);
    if (!model) return;

    if (!model.available) {
      // Need to download first
      await handlePullLLM(modelId);
      return;
    }

    try {
      setLlmError(null);
      const result = await llmModels.setCurrent(modelId);
      if (result.success) {
        await loadLLMModels();
      } else {
        setLlmError(result.error || 'Failed to switch model');
      }
    } catch (err) {
      setLlmError('Failed to switch model');
    }
  }

  async function handlePullLLM(modelId: string) {
    try {
      setIsPullingLLM(modelId);
      setLlmError(null);
      const result = await llmModels.pull(modelId);

      if (result.status === 'pulling') {
        // Poll for completion
        const pollLLM = setInterval(async () => {
          const models = await llmModels.list();
          const model = models.find(m => m.id === modelId);
          if (model?.available) {
            clearInterval(pollLLM);
            setIsPullingLLM(null);
            setLlmModelList(models);
            // Auto-select after download
            await llmModels.setCurrent(modelId);
            await loadLLMModels();
          }
        }, 2000);

        // Timeout after 10 minutes
        setTimeout(() => {
          clearInterval(pollLLM);
          if (isPullingLLM === modelId) {
            setIsPullingLLM(null);
            loadLLMModels();
          }
        }, 600000);
      } else if (result.status === 'already_available') {
        setIsPullingLLM(null);
        await llmModels.setCurrent(modelId);
        await loadLLMModels();
      }
    } catch (err) {
      setIsPullingLLM(null);
      setLlmError('Failed to download model');
    }
  }

  async function loadProgress() {
    try {
      setIsLoading(true);
      const data = await system.downloadProgress();
      setModels(data.models);
      setIsDownloading(data.is_downloading);

      // Check if all models are downloaded
      if (data.models.every((m) => m.status === 'completed')) {
        setModelsDownloaded(true);
      }

      // If downloading, start polling
      if (data.is_downloading && !pollIntervalRef.current) {
        startPolling();
      }
    } catch (err) {
      console.error('Failed to load model progress:', err);
      setError('Failed to check model status');
    } finally {
      setIsLoading(false);
    }
  }

  function startPolling() {
    if (pollIntervalRef.current) return;

    pollIntervalRef.current = window.setInterval(async () => {
      try {
        const data = await system.downloadProgress();
        setModels(data.models);
        setIsDownloading(data.is_downloading);

        // Stop polling if all done
        if (!data.is_downloading) {
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }

          // Check if all completed successfully
          if (data.models.every((m) => m.status === 'completed')) {
            setModelsDownloaded(true);
          }
        }
      } catch (err) {
        console.error('Polling error:', err);
      }
    }, 500); // Poll every 500ms for smoother updates
  }

  async function handleDownload() {
    try {
      setError(null);
      setCancelMessage(null);
      setIsDownloading(true);
      await system.downloadModels();
      startPolling();
    } catch (err) {
      console.error('Download error:', err);
      setError('Failed to start download');
      setIsDownloading(false);
    }
  }

  async function handleCancelDownloads() {
    // Confirm before cancelling
    const confirmed = window.confirm(
      'Cancel all downloads? Partial progress will be saved and you can resume later.'
    );
    if (!confirmed) return;

    try {
      setIsCancelling(true);
      setError(null);
      const result = await system.cancelDownload();
      if (result.cancelled) {
        setCancelMessage('Downloads cancelled. You can resume later.');
        // Reload progress to show updated status
        await loadProgress();
      } else {
        setCancelMessage(result.message);
      }
    } catch (err) {
      console.error('Cancel error:', err);
      setError('Failed to cancel downloads');
    } finally {
      setIsCancelling(false);
    }
  }

  const allDownloaded = models.every((m) => m.status === 'completed');
  const hasErrors = models.some((m) => m.status === 'error');
  const hasCancelled = models.some((m) => m.status === 'cancelled');
  const hasFailedOrCancelled = hasErrors || hasCancelled;
  const totalSize = models.reduce((acc, m) => acc + m.total_bytes, 0);
  const downloadedSize = models.reduce((acc, m) => acc + m.downloaded_bytes, 0);

  // Count resumable and failed downloads for button labels
  const resumableCount = models.filter((m) => m.can_resume && m.status !== 'completed').length;
  const failedCount = models.filter((m) => m.status === 'error').length;
  const incompleteCount = models.filter((m) => m.status !== 'completed').length;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  return (
    <PageContainer
      title="AI Models Setup"
      subtitle="Download the required AI models for offline interview practice"
      backTo="/"
      backLabel="Back to Profiles"
    >
      <Card className="p-8">
        {/* Overall Progress */}
          {isDownloading && (
            <div className="mb-6 p-4 bg-primary-50 dark:bg-primary-900/20 rounded-lg">
              <div className="flex justify-between text-sm text-primary-700 dark:text-primary-300 mb-2">
                <span>Overall Progress</span>
                <div className="flex items-center gap-4">
                  <span>{formatBytes(downloadedSize)} / {formatBytes(totalSize)}</span>
                  <button
                    onClick={handleCancelDownloads}
                    disabled={isCancelling}
                    className="text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-200 text-sm font-medium disabled:opacity-50"
                  >
                    {isCancelling ? 'Cancelling...' : 'Cancel Downloads'}
                  </button>
                </div>
              </div>
              <div className="w-full h-2 bg-primary-200 dark:bg-primary-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-primary-500 rounded-full transition-all duration-300"
                  style={{ width: `${totalSize > 0 ? (downloadedSize / totalSize) * 100 : 0}%` }}
                />
              </div>
            </div>
          )}

          {/* Error Banner */}
          {error && (
            <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-700 dark:text-red-300">
              {error}
            </div>
          )}

          {/* Cancel Message Banner */}
          {cancelMessage && (
            <div className="mb-6 p-4 bg-amber-50 dark:bg-amber-900/20 rounded-lg text-amber-700 dark:text-amber-300 flex items-center justify-between">
              <span>{cancelMessage}</span>
              <button
                onClick={() => setCancelMessage(null)}
                className="text-amber-600 dark:text-amber-400 hover:text-amber-800 dark:hover:text-amber-200"
              >
                <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
            </div>
          )}

          {/* Required Models Section */}
          <div className="mb-8">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
              Required Models
            </h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              These models run locally on your device for privacy-first interview practice. No data leaves your machine.
            </p>

            <div className="space-y-4">
              {models.map((model) => (
                <ModelCard key={model.model} model={model} />
              ))}
            </div>
          </div>

          {/* LLM Model Selection */}
          <div className="mb-8 border-t border-gray-200 dark:border-gray-700 pt-6">
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
              Language Model Selection
            </h2>
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Choose which AI model to use for generating interview questions. Download additional models on demand.
            </p>

            {llmError && (
              <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg text-red-700 dark:text-red-300 text-sm">
                {llmError}
              </div>
            )}

            <div className="space-y-3">
              {llmModelList.map((model) => (
                <div
                  key={model.id}
                  className={`p-4 rounded-lg border-2 transition-all cursor-pointer ${
                    model.selected
                      ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                      : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                  }`}
                  onClick={() => handleSelectLLM(model.id)}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className={`w-4 h-4 rounded-full border-2 flex items-center justify-center ${
                        model.selected
                          ? 'border-primary-500 bg-primary-500'
                          : 'border-gray-400'
                      }`}>
                        {model.selected && (
                          <div className="w-2 h-2 rounded-full bg-white" />
                        )}
                      </div>
                      <div>
                        <h3 className="font-medium text-gray-900 dark:text-white">
                          {model.name}
                        </h3>
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                          {model.id} &bull; ~{model.size_gb} GB
                        </p>
                        <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                          {LLM_DESCRIPTIONS[model.id] || 'Language model for interview questions.'}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      {isPullingLLM === model.id ? (
                        <span className="flex items-center gap-2 text-primary-600 dark:text-primary-400">
                          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                          </svg>
                          <span className="text-sm">Downloading...</span>
                        </span>
                      ) : model.available ? (
                        <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
                          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                            <path
                              fillRule="evenodd"
                              d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                              clipRule="evenodd"
                            />
                          </svg>
                          <span className="text-sm">Available</span>
                        </span>
                      ) : (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={(e) => {
                            e.stopPropagation();
                            handlePullLLM(model.id);
                          }}
                        >
                          Download
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Summary and Actions */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-6">
            <div className="flex items-center justify-between mb-4">
              <span className="text-gray-600 dark:text-gray-400">Total Download Size</span>
              <span className="font-semibold text-gray-900 dark:text-white">
                {formatBytes(totalSize)}
              </span>
            </div>

            {allDownloaded ? (
              <div className="space-y-4">
                <div className="flex items-center justify-center gap-2 text-green-600 dark:text-green-400 mb-4">
                  <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fillRule="evenodd"
                      d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                      clipRule="evenodd"
                    />
                  </svg>
                  <span className="font-medium">All models downloaded and verified</span>
                </div>
                <Button
                  onClick={() => navigate('/')}
                  className="w-full"
                  size="lg"
                >
                  Continue to App
                </Button>
              </div>
            ) : hasFailedOrCancelled ? (
              <div className="space-y-4">
                <div className={`flex items-center justify-center gap-2 mb-4 ${
                  hasErrors
                    ? 'text-red-600 dark:text-red-400'
                    : 'text-amber-600 dark:text-amber-400'
                }`}>
                  {hasErrors ? (
                    <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                      <path
                        fillRule="evenodd"
                        d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                        clipRule="evenodd"
                      />
                    </svg>
                  ) : (
                    <svg className="w-6 h-6" fill="currentColor" viewBox="0 0 20 20">
                      <path
                        fillRule="evenodd"
                        d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 002 0V8a1 1 0 00-1-1zm4 0a1 1 0 00-1 1v4a1 1 0 002 0V8a1 1 0 00-1-1z"
                        clipRule="evenodd"
                      />
                    </svg>
                  )}
                  <span className="font-medium">
                    {hasErrors ? 'Some downloads failed' : 'Downloads cancelled'}
                  </span>
                </div>
                <Button
                  onClick={handleDownload}
                  disabled={isDownloading}
                  className="w-full"
                  size="lg"
                >
                  {resumableCount > 0 && !hasErrors
                    ? `Resume ${resumableCount} Download${resumableCount > 1 ? 's' : ''}`
                    : failedCount > 0
                    ? `Retry ${failedCount} Failed Download${failedCount > 1 ? 's' : ''}`
                    : `Download ${incompleteCount} Model${incompleteCount > 1 ? 's' : ''}`}
                </Button>
              </div>
            ) : (
              <Button
                onClick={handleDownload}
                disabled={isDownloading}
                isLoading={isDownloading}
                className="w-full"
                size="lg"
              >
                {isDownloading ? 'Downloading...' : 'Download All Models'}
              </Button>
            )}
          </div>
        </Card>
    </PageContainer>
  );
}

// Model display names (keyed by backend model key)
const MODEL_DISPLAY_NAMES: Record<string, string> = {
  'whisper': 'Whisper Small',
  'tts_amy': 'Piper Amy (Female Voice)',
  'tts_joe': 'Piper Joe (Male Voice)',
  'mediapipe': 'MediaPipe',
  'Whisper Small': 'Whisper Small',
  'Piper Amy (Female)': 'Piper Amy (Female Voice)',
  'Piper Joe (Male)': 'Piper Joe (Male Voice)',
  'MediaPipe': 'MediaPipe',
};

// Model descriptions for user clarity (keyed by backend model key)
const MODEL_DESCRIPTIONS: Record<string, string> = {
  'whisper': 'Speech-to-text model that transcribes your spoken responses in real-time.',
  'tts_amy': 'Female voice for the AI interviewer to speak questions naturally.',
  'tts_joe': 'Male voice for the AI interviewer to speak questions naturally.',
  'mediapipe': 'Analyzes body language, eye contact, and facial expressions via webcam.',
  // Legacy keys (for backwards compatibility)
  'Whisper Small': 'Speech-to-text model that transcribes your spoken responses in real-time.',
  'Piper Amy (Female)': 'Female voice for the AI interviewer to speak questions naturally.',
  'Piper Joe (Male)': 'Male voice for the AI interviewer to speak questions naturally.',
  'MediaPipe': 'Analyzes body language, eye contact, and facial expressions via webcam.',
};

// LLM model descriptions with maintainer credits
const LLM_DESCRIPTIONS: Record<string, string> = {
  'gemma3:4b': 'By Google DeepMind. Recommended - works on 8GB+ RAM machines.',
  'qwen2.5:3b': 'By Alibaba Cloud. Lightweight option with fastest response times.',
  'gemma2:9b': 'By Google DeepMind. Higher quality, requires 16GB+ RAM.',
  'qwen2.5:7b': 'By Alibaba Cloud. Better quality, requires 16GB+ RAM.',
};

function ModelCard({ model }: { model: ModelProgress }) {
  const displayName = MODEL_DISPLAY_NAMES[model.model] || model.model;
  const description = MODEL_DESCRIPTIONS[model.model] || 'Required for interview practice functionality.';

  return (
    <div className="p-4 bg-gray-50 dark:bg-gray-700 rounded-lg">
      <div className="flex items-center justify-between mb-1">
        <div className="flex items-center gap-2">
          <h3 className="font-medium text-gray-900 dark:text-white">
            {displayName}
          </h3>
          <span className="text-xs text-gray-500 dark:text-gray-400">
            ({formatBytes(model.total_bytes)})
          </span>
        </div>
        <StatusBadge status={model.status} />
      </div>
      <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">
        {description}
      </p>

      {/* Progress bar for active downloads or resuming */}
      {(model.status === 'downloading' || model.status === 'verifying' || model.status === 'resuming') && (
        <div className="mt-3">
          <div className="w-full h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                model.status === 'verifying' ? 'bg-yellow-500' :
                model.status === 'resuming' ? 'bg-blue-500' : 'bg-primary-500'
              }`}
              style={{ width: `${model.progress_percentage}%` }}
            />
          </div>
          <div className="flex justify-between mt-1 text-xs text-gray-500 dark:text-gray-400">
            <span>
              {formatBytes(model.downloaded_bytes)} / {formatBytes(model.total_bytes)}
            </span>
            {(model.status === 'downloading' || model.status === 'resuming') && model.speed_bps > 0 && (
              <span>
                {formatSpeed(model.speed_bps)} &bull; {formatEta(model.eta_seconds)}
              </span>
            )}
            {model.status === 'verifying' && (
              <span className="text-yellow-600 dark:text-yellow-400">Verifying checksum...</span>
            )}
          </div>
        </div>
      )}

      {/* Error message */}
      {model.status === 'error' && model.error && (
        <div className="mt-2 text-sm text-red-600 dark:text-red-400">
          Error: {model.error}
        </div>
      )}

      {/* Resumable indicator for cancelled/error downloads */}
      {model.can_resume && (model.status === 'cancelled' || model.status === 'error') && (
        <div className="mt-2 flex items-center gap-1 text-sm text-blue-600 dark:text-blue-400">
          <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-11a1 1 0 10-2 0v3.586L7.707 9.293a1 1 0 00-1.414 1.414l3 3a1 1 0 001.414 0l3-3a1 1 0 00-1.414-1.414L11 10.586V7z" clipRule="evenodd" />
          </svg>
          <span>Resumable from {formatBytes(model.downloaded_bytes)}</span>
        </div>
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: ModelProgress['status'] }) {
  switch (status) {
    case 'completed':
      return (
        <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
              clipRule="evenodd"
            />
          </svg>
          <span className="text-sm font-medium">Verified</span>
        </span>
      );
    case 'downloading':
      return (
        <span className="flex items-center gap-1 text-primary-600 dark:text-primary-400">
          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <span className="text-sm font-medium">Downloading</span>
        </span>
      );
    case 'resuming':
      return (
        <span className="flex items-center gap-1 text-blue-600 dark:text-blue-400">
          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <span className="text-sm font-medium">Resuming...</span>
        </span>
      );
    case 'verifying':
      return (
        <span className="flex items-center gap-1 text-yellow-600 dark:text-yellow-400">
          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          <span className="text-sm font-medium">Verifying</span>
        </span>
      );
    case 'error':
      return (
        <span className="flex items-center gap-1 text-red-600 dark:text-red-400">
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
              clipRule="evenodd"
            />
          </svg>
          <span className="text-sm font-medium">Failed</span>
        </span>
      );
    case 'cancelled':
      return (
        <span className="flex items-center gap-1 text-amber-600 dark:text-amber-400">
          <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8 7a1 1 0 00-1 1v4a1 1 0 002 0V8a1 1 0 00-1-1zm4 0a1 1 0 00-1 1v4a1 1 0 002 0V8a1 1 0 00-1-1z"
              clipRule="evenodd"
            />
          </svg>
          <span className="text-sm font-medium">Cancelled</span>
        </span>
      );
    default:
      return (
        <span className="text-sm text-gray-400 dark:text-gray-500">Pending</span>
      );
  }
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
  return `${bps.toFixed(0)} B/s`;
}

function formatEta(seconds: number): string {
  if (seconds <= 0 || !isFinite(seconds)) return 'calculating...';
  if (seconds < 60) return `${Math.round(seconds)}s left`;
  if (seconds < 3600) return `${Math.round(seconds / 60)}m left`;
  return `${(seconds / 3600).toFixed(1)}h left`;
}
