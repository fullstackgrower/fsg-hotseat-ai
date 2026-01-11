import { useState, useCallback, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { invoke } from '@tauri-apps/api/tauri';
import { Card, Button } from '@/components/ui';
import { logger } from '@/services/logger';
import {
  getDefaultDataDir,
  setConfiguredDataDir,
  validateStoragePath,
  pickStorageFolder,
  type StorageValidation,
} from '@/services/storage';
import { llmModels, system, type LLMModelInfo, type LLMPullProgress } from '@/services/api';

type SetupStep =
  | 'welcome'
  | 'storage-location'
  | 'starting-ollama'
  | 'starting-backend'
  | 'required-models'
  | 'model-download'
  | 'complete'
  | 'error';

interface ModelDownloadStatus {
  status: 'pending' | 'downloading' | 'completed' | 'error';
  progress: number;
}

interface RequiredModelProgress {
  whisper: ModelDownloadStatus;
  tts_amy: ModelDownloadStatus;
  tts_joe: ModelDownloadStatus;
}

export default function SetupWizardPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState<SetupStep>('welcome');
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState('');

  // Storage location state
  const [defaultPath, setDefaultPath] = useState<string>('');
  const [chosenPath, setChosenPath] = useState<string>('');
  const [pathValidation, setPathValidation] = useState<StorageValidation | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // Required models download state (Whisper + TTS voices)
  const [requiredModelsProgress, setRequiredModelsProgress] = useState<RequiredModelProgress>({
    whisper: { status: 'pending', progress: 0 },
    tts_amy: { status: 'pending', progress: 0 },
    tts_joe: { status: 'pending', progress: 0 },
  });
  const [isDownloadingRequired, setIsDownloadingRequired] = useState(false);
  const [requiredModelsError, setRequiredModelsError] = useState<string | null>(null);
  const requiredModelsPollingRef = useRef<NodeJS.Timeout | null>(null);

  // LLM model download state
  const [availableLLMs, setAvailableLLMs] = useState<LLMModelInfo[]>([]);
  const [selectedLLM, setSelectedLLM] = useState<string | null>(null);
  const [isPullingLLM, setIsPullingLLM] = useState(false);
  const [llmDownloaded, setLlmDownloaded] = useState(false);
  const [llmError, setLlmError] = useState<string | null>(null);
  const [llmProgress, setLlmProgress] = useState<LLMPullProgress | null>(null);
  const pullCleanupRef = useRef<(() => void) | null>(null);

  // Check if we're in a browser (dev mode) vs Tauri (v1 uses __TAURI__)
  const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;

  // Load default path on mount
  useEffect(() => {
    if (isTauri) {
      getDefaultDataDir().then((path) => {
        setDefaultPath(path);
        setChosenPath(path);
      });
    }
  }, [isTauri]);

  // Handle storage location selection and continue to setup
  const handleStorageConfirm = useCallback(async () => {
    if (!isTauri) {
      setStep('complete');
      return;
    }

    try {
      setError(null);

      // Save the chosen path if it's different from default
      if (chosenPath && chosenPath !== defaultPath) {
        logger.info('Setting storage location', { path: chosenPath });
        await setConfiguredDataDir(chosenPath);
        logger.info('Storage location set successfully');
      }

      // Step 1: Start Ollama
      setStep('starting-ollama');
      setStatusMessage('Starting AI engine...');
      logger.info('Starting Ollama...');
      try {
        await invoke('start_ollama');
        logger.info('Ollama started');
      } catch (e) {
        logger.error('Failed to start Ollama', { error: e });
        throw new Error(`Failed to start Ollama: ${e}`);
      }

      // Wait for Ollama to be ready (poll with timeout)
      let ollamaReady = false;
      for (let i = 0; i < 60; i++) {
        await sleep(1000);
        ollamaReady = await invoke<boolean>('check_ollama_health');
        if (ollamaReady) break;
        setStatusMessage(`Starting AI engine... (${i + 1}s)`);
      }

      if (!ollamaReady) {
        throw new Error('AI engine failed to start. Please try again.');
      }

      // Step 2: Start Backend
      setStep('starting-backend');
      setStatusMessage('Starting application server...');
      logger.info('Starting backend...');
      try {
        await invoke('start_backend');
        logger.info('Backend started');
      } catch (e) {
        logger.error('Failed to start backend', { error: e });
        throw new Error(`Failed to start backend: ${e}`);
      }

      // Wait for backend to be ready
      let backendReady = false;
      for (let i = 0; i < 30; i++) {
        await sleep(1000);
        backendReady = await invoke<boolean>('check_backend_health');
        if (backendReady) break;
        setStatusMessage(`Starting application server... (${i + 1}s)`);
      }

      if (!backendReady) {
        throw new Error('Application server failed to start. Please try again.');
      }

      // Check existing models and go to required models download step
      logger.info('Checking existing models...');
      try {
        const modelStatus = await system.models();
        const whisperReady = modelStatus.some(m => m.name === 'whisper' && m.downloaded);
        const ttsAmyReady = modelStatus.some(m => m.name === 'tts_amy' && m.downloaded);
        const ttsJoeReady = modelStatus.some(m => m.name === 'tts_joe' && m.downloaded);

        if (whisperReady) {
          setRequiredModelsProgress(prev => ({ ...prev, whisper: { status: 'completed', progress: 100 } }));
        }
        if (ttsAmyReady) {
          setRequiredModelsProgress(prev => ({ ...prev, tts_amy: { status: 'completed', progress: 100 } }));
        }
        if (ttsJoeReady) {
          setRequiredModelsProgress(prev => ({ ...prev, tts_joe: { status: 'completed', progress: 100 } }));
        }

        // If all required models are ready, skip to LLM download
        if (whisperReady && ttsAmyReady && ttsJoeReady) {
          logger.info('Required models already downloaded, checking LLM...');
          const llmList = await llmModels.list();
          setAvailableLLMs(llmList);
          const existingLLM = llmList.find(m => m.available);
          if (existingLLM) {
            setLlmDownloaded(true);
            logger.info('Found existing LLM model', { model: existingLLM.id });
          }
          setStep('model-download');
        } else {
          // Need to download required models first
          setStep('required-models');
        }
      } catch (e) {
        logger.warn('Failed to check models, continuing to required models step', { error: e });
        setStep('required-models');
      }
    } catch (err) {
      logger.error('Setup failed', { error: err instanceof Error ? err.message : String(err) });
      setError(err instanceof Error ? err.message : 'Setup failed');
      setStep('error');
    }
  }, [isTauri, chosenPath, defaultPath]);

  // Start setup - move to storage location step
  const startSetup = useCallback(() => {
    if (!isTauri) {
      // In dev mode without Tauri, skip to complete
      setStep('complete');
      return;
    }

    // Clear any stale localStorage data from previous installations
    // This ensures a fresh start for new users
    localStorage.removeItem('hotseat-profiles');
    localStorage.removeItem('hotseat-ui');
    localStorage.removeItem('hotseat-settings');
    logger.info('Cleared localStorage for fresh setup');

    setStep('storage-location');
  }, [isTauri]);

  // Handle choosing a custom storage folder
  const handleChooseFolder = useCallback(async () => {
    try {
      const selected = await pickStorageFolder(chosenPath || defaultPath);
      if (selected) {
        setChosenPath(selected);
        setIsValidating(true);
        const validation = await validateStoragePath(selected);
        setPathValidation(validation);
        setIsValidating(false);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to open folder picker');
    }
  }, [chosenPath, defaultPath]);

  // Reset to default path
  const handleUseDefault = useCallback(() => {
    setChosenPath(defaultPath);
    setPathValidation(null);
  }, [defaultPath]);

  // Handle required models download (Whisper + both TTS voices)
  const handleDownloadRequiredModels = useCallback(async () => {
    setIsDownloadingRequired(true);
    setRequiredModelsError(null);
    logger.info('Starting required models download (Whisper + TTS voices)');

    try {
      // Start downloading whisper and both TTS voices
      await system.downloadModels(['whisper', 'tts_amy', 'tts_joe']);

      // Poll for progress
      const pollProgress = async () => {
        try {
          const progress = await system.downloadProgress();

          // Update progress state for each model
          const whisperModel = progress.models.find(m => m.model === 'whisper');
          const ttsAmyModel = progress.models.find(m => m.model === 'tts_amy');
          const ttsJoeModel = progress.models.find(m => m.model === 'tts_joe');

          const getStatus = (model: typeof whisperModel): ModelDownloadStatus => {
            if (!model) return { status: 'pending', progress: 0 };
            return {
              status: model.status === 'completed' ? 'completed' :
                     model.status === 'error' ? 'error' : 'downloading',
              progress: model.progress_percentage
            };
          };

          setRequiredModelsProgress({
            whisper: getStatus(whisperModel),
            tts_amy: getStatus(ttsAmyModel),
            tts_joe: getStatus(ttsJoeModel),
          });

          // Check if all are complete
          const whisperDone = whisperModel?.status === 'completed';
          const ttsAmyDone = ttsAmyModel?.status === 'completed';
          const ttsJoeDone = ttsJoeModel?.status === 'completed';

          if (whisperDone && ttsAmyDone && ttsJoeDone) {
            // All done, move to LLM download step
            if (requiredModelsPollingRef.current) {
              clearInterval(requiredModelsPollingRef.current);
              requiredModelsPollingRef.current = null;
            }
            setIsDownloadingRequired(false);
            logger.info('Required models download complete, loading LLM models...');

            // Load LLM models and go to next step
            try {
              const llmList = await llmModels.list();
              setAvailableLLMs(llmList);
              const existingLLM = llmList.find(m => m.available);
              if (existingLLM) {
                setLlmDownloaded(true);
                logger.info('Found existing LLM model', { model: existingLLM.id });
              }
            } catch (e) {
              logger.warn('Failed to load LLM models', { error: e });
            }
            setStep('model-download');
          } else if (whisperModel?.status === 'error' || ttsAmyModel?.status === 'error' || ttsJoeModel?.status === 'error') {
            // Error occurred
            if (requiredModelsPollingRef.current) {
              clearInterval(requiredModelsPollingRef.current);
              requiredModelsPollingRef.current = null;
            }
            setIsDownloadingRequired(false);
            setRequiredModelsError(whisperModel?.error || ttsAmyModel?.error || ttsJoeModel?.error || 'Download failed');
          }
        } catch (e) {
          logger.error('Failed to get download progress', { error: e });
        }
      };

      // Start polling
      requiredModelsPollingRef.current = setInterval(pollProgress, 500);
      // Initial poll
      pollProgress();
    } catch (err) {
      logger.error('Failed to start required models download', { error: err });
      setIsDownloadingRequired(false);
      setRequiredModelsError(err instanceof Error ? err.message : 'Failed to start download');
    }
  }, []);

  // Handle LLM model download
  const handleLLMDownload = useCallback((modelId: string) => {
    // Cancel any existing download
    if (pullCleanupRef.current) {
      pullCleanupRef.current();
    }

    setIsPullingLLM(true);
    setLlmError(null);
    setSelectedLLM(modelId);
    setLlmProgress(null);
    logger.info('Starting LLM download', { model: modelId });

    const cleanup = llmModels.pullWithProgress(
      modelId,
      (progress) => {
        setLlmProgress(progress);
      },
      async () => {
        // Download complete
        setIsPullingLLM(false);
        setLlmDownloaded(true);
        setLlmProgress(null);
        logger.info('LLM download complete', { model: modelId });

        // Refresh the model list
        try {
          const models = await llmModels.list();
          setAvailableLLMs(models);
        } catch (e) {
          logger.warn('Failed to refresh model list', { error: e });
        }
      },
      (errorMsg) => {
        setIsPullingLLM(false);
        setLlmError(errorMsg);
        setLlmProgress(null);
        logger.error('LLM download failed', { model: modelId, error: errorMsg });
      }
    );

    pullCleanupRef.current = cleanup;
  }, []);

  // Complete setup after LLM download
  const handleCompleteSetup = useCallback(async () => {
    try {
      await invoke('mark_setup_complete');
      logger.info('Setup complete - LLM model downloaded');
      setStep('complete');
    } catch (err) {
      logger.error('Failed to mark setup complete', { error: err });
      setError(err instanceof Error ? err.message : 'Failed to complete setup');
      setStep('error');
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pullCleanupRef.current) {
        pullCleanupRef.current();
      }
      if (requiredModelsPollingRef.current) {
        clearInterval(requiredModelsPollingRef.current);
      }
    };
  }, []);

  // Render based on current step
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-b from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800 p-4">
      <Card className="max-w-lg w-full p-8">
        {step === 'welcome' && <WelcomeStep onContinue={startSetup} />}

        {step === 'storage-location' && (
          <StorageLocationStep
            defaultPath={defaultPath}
            chosenPath={chosenPath}
            validation={pathValidation}
            isValidating={isValidating}
            onChooseFolder={handleChooseFolder}
            onUseDefault={handleUseDefault}
            onContinue={handleStorageConfirm}
          />
        )}

        {step === 'starting-ollama' && (
          <StartingServiceStep service="AI Engine" message={statusMessage} />
        )}

        {step === 'starting-backend' && (
          <StartingServiceStep service="Application Server" message={statusMessage} />
        )}

        {step === 'required-models' && (
          <RequiredModelsStep
            progress={requiredModelsProgress}
            isDownloading={isDownloadingRequired}
            error={requiredModelsError}
            onStartDownload={handleDownloadRequiredModels}
          />
        )}

        {step === 'model-download' && (
          <ModelDownloadStep
            models={availableLLMs}
            selectedModel={selectedLLM}
            isPulling={isPullingLLM}
            isDownloaded={llmDownloaded}
            error={llmError}
            progress={llmProgress}
            onSelectModel={handleLLMDownload}
            onContinue={handleCompleteSetup}
          />
        )}

        {step === 'complete' && <CompleteStep onContinue={() => {
          // Use full page reload to reset App state (needsSetup flag)
          window.location.href = '/';
        }} />}

        {step === 'error' && <ErrorStep error={error} onRetry={startSetup} />}
      </Card>
    </div>
  );
}

// Welcome Step
function WelcomeStep({ onContinue }: { onContinue: () => void }) {
  return (
    <div className="text-center">
      <div className="w-20 h-20 mx-auto mb-6 bg-primary-100 dark:bg-primary-900/30 rounded-full flex items-center justify-center">
        <svg
          className="w-10 h-10 text-primary-600 dark:text-primary-400"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
          />
        </svg>
      </div>

      <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
        Welcome to HotSeatAI
      </h1>
      <p className="text-gray-600 dark:text-gray-400 mb-8">
        Your AI-powered interview practice simulator. Let's set up your local AI environment.
      </p>

      <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4 mb-6 text-left">
        <h3 className="font-medium text-blue-900 dark:text-blue-100 mb-2">What happens next:</h3>
        <ul className="text-sm text-blue-700 dark:text-blue-300 space-y-1">
          <li className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
            Choose where to store your data
          </li>
          <li className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
            Start local AI services
          </li>
          <li className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
            Download an AI model (~3 GB)
          </li>
          <li className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-500" />
            All processing happens on your device
          </li>
        </ul>
      </div>

      <Button onClick={onContinue} size="lg" className="w-full">
        Get Started
      </Button>
    </div>
  );
}

// Storage Location Step
function StorageLocationStep({
  defaultPath,
  chosenPath,
  validation,
  isValidating,
  onChooseFolder,
  onUseDefault,
  onContinue,
}: {
  defaultPath: string;
  chosenPath: string;
  validation: StorageValidation | null;
  isValidating: boolean;
  onChooseFolder: () => void;
  onUseDefault: () => void;
  onContinue: () => void;
}) {
  const isDefault = chosenPath === defaultPath;
  const hasError = validation && !validation.valid;

  return (
    <div>
      <div className="text-center mb-6">
        <div className="w-16 h-16 mx-auto mb-4 bg-primary-100 dark:bg-primary-900/30 rounded-full flex items-center justify-center">
          <svg
            className="w-8 h-8 text-primary-600 dark:text-primary-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
            />
          </svg>
        </div>

        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
          Choose Storage Location
        </h2>
        <p className="text-sm text-gray-600 dark:text-gray-400">
          This is where your AI models, interview recordings, and data will be stored.
        </p>
      </div>

      {/* Current path display */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
          Storage Location
        </label>
        <div className="flex gap-2">
          <div className="flex-1 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
            <code className="text-sm text-gray-700 dark:text-gray-300 break-all">
              {chosenPath || defaultPath || 'Loading...'}
            </code>
          </div>
          <Button
            variant="secondary"
            onClick={onChooseFolder}
            className="shrink-0"
          >
            Browse
          </Button>
        </div>
        {isDefault && (
          <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
            Using default location
          </p>
        )}
        {!isDefault && (
          <button
            onClick={onUseDefault}
            className="mt-1 text-xs text-primary-600 dark:text-primary-400 hover:underline"
          >
            Reset to default
          </button>
        )}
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

      {hasError && (
        <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
          <p className="text-sm text-red-700 dark:text-red-300">
            {validation?.error || 'Invalid path'}
          </p>
        </div>
      )}

      {validation && validation.valid && !isDefault && (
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

      {/* Info box */}
      <div className="mb-6 p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
        <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          What will be stored here:
        </h4>
        <ul className="text-xs text-gray-500 dark:text-gray-400 space-y-0.5">
          <li>• AI models (~3.5 GB)</li>
          <li>• Interview recordings and transcripts</li>
          <li>• Your profile and resume data</li>
          <li>• Application logs</li>
        </ul>
      </div>

      <Button
        onClick={onContinue}
        size="lg"
        className="w-full"
        disabled={isValidating || !!hasError}
      >
        Continue
      </Button>
    </div>
  );
}

// Starting Service Step
function StartingServiceStep({ service, message }: { service: string; message: string }) {
  return (
    <div className="text-center">
      <div className="w-16 h-16 mx-auto mb-6">
        <svg className="w-full h-full animate-spin text-primary-500" fill="none" viewBox="0 0 24 24">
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
      </div>

      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
        Starting {service}
      </h2>
      <p className="text-gray-600 dark:text-gray-400">{message}</p>
    </div>
  );
}

// Required Models Step (Whisper + TTS)
function RequiredModelsStep({
  progress,
  isDownloading,
  error,
  onStartDownload,
}: {
  progress: RequiredModelProgress;
  isDownloading: boolean;
  error: string | null;
  onStartDownload: () => void;
}) {
  const whisperDone = progress.whisper.status === 'completed';
  const ttsAmyDone = progress.tts_amy.status === 'completed';
  const ttsJoeDone = progress.tts_joe.status === 'completed';
  const allDone = whisperDone && ttsAmyDone && ttsJoeDone;

  // Reusable checkmark icon
  const ReadyIcon = () => (
    <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
      </svg>
      <span className="text-sm font-medium">Ready</span>
    </span>
  );

  // Reusable progress bar
  const ProgressBar = ({ value }: { value: number }) => (
    <div className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
      <div
        className="h-full bg-primary-500 transition-all duration-300"
        style={{ width: `${value}%` }}
      />
    </div>
  );

  return (
    <div>
      <div className="text-center mb-6">
        <div className="w-16 h-16 mx-auto mb-4 bg-primary-100 dark:bg-primary-900/30 rounded-full flex items-center justify-center">
          <svg
            className="w-8 h-8 text-primary-600 dark:text-primary-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
            />
          </svg>
        </div>

        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
          Download Speech Models
        </h2>
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Download the models required for voice conversations.
          This enables speech recognition and AI voice output.
        </p>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
          <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
        </div>
      )}

      {/* Model progress cards */}
      <div className="space-y-3 mb-6">
        {/* Whisper model */}
        <div className={`p-4 rounded-lg border-2 ${
          whisperDone
            ? 'border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20'
            : 'border-gray-200 dark:border-gray-700'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <div>
              <h3 className="font-medium text-gray-900 dark:text-white">Whisper Speech Recognition</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">~466 MB - Transcribes your spoken responses</p>
            </div>
            {whisperDone ? (
              <ReadyIcon />
            ) : progress.whisper.status === 'downloading' ? (
              <span className="text-sm text-primary-600 dark:text-primary-400">
                {Math.round(progress.whisper.progress)}%
              </span>
            ) : null}
          </div>
          {progress.whisper.status === 'downloading' && (
            <ProgressBar value={progress.whisper.progress} />
          )}
        </div>

        {/* TTS Amy (Female voice) */}
        <div className={`p-4 rounded-lg border-2 ${
          ttsAmyDone
            ? 'border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20'
            : 'border-gray-200 dark:border-gray-700'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <div>
              <h3 className="font-medium text-gray-900 dark:text-white">Voice Output (Amy)</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">~40 MB - Female voice for the AI interviewer</p>
            </div>
            {ttsAmyDone ? (
              <ReadyIcon />
            ) : progress.tts_amy.status === 'downloading' ? (
              <span className="text-sm text-primary-600 dark:text-primary-400">
                {Math.round(progress.tts_amy.progress)}%
              </span>
            ) : null}
          </div>
          {progress.tts_amy.status === 'downloading' && (
            <ProgressBar value={progress.tts_amy.progress} />
          )}
        </div>

        {/* TTS Joe (Male voice) */}
        <div className={`p-4 rounded-lg border-2 ${
          ttsJoeDone
            ? 'border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20'
            : 'border-gray-200 dark:border-gray-700'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <div>
              <h3 className="font-medium text-gray-900 dark:text-white">Voice Output (Joe)</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400">~40 MB - Male voice for the AI interviewer</p>
            </div>
            {ttsJoeDone ? (
              <ReadyIcon />
            ) : progress.tts_joe.status === 'downloading' ? (
              <span className="text-sm text-primary-600 dark:text-primary-400">
                {Math.round(progress.tts_joe.progress)}%
              </span>
            ) : null}
          </div>
          {progress.tts_joe.status === 'downloading' && (
            <ProgressBar value={progress.tts_joe.progress} />
          )}
        </div>
      </div>

      <Button
        onClick={onStartDownload}
        size="lg"
        className="w-full"
        disabled={isDownloading || allDone}
      >
        {isDownloading ? (
          <span className="flex items-center gap-2">
            <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            Downloading...
          </span>
        ) : allDone ? (
          'Models Ready'
        ) : (
          'Download Models (~550 MB)'
        )}
      </Button>
    </div>
  );
}

// Complete Step
function CompleteStep({ onContinue }: { onContinue: () => void }) {
  return (
    <div className="text-center">
      <div className="w-20 h-20 mx-auto mb-6 bg-green-100 dark:bg-green-900/30 rounded-full flex items-center justify-center">
        <svg className="w-10 h-10 text-green-600 dark:text-green-400" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
            clipRule="evenodd"
          />
        </svg>
      </div>

      <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">You're All Set!</h2>
      <p className="text-gray-600 dark:text-gray-400 mb-8">
        HotSeatAI is ready to help you practice for your next interview.
      </p>

      <Button onClick={onContinue} size="lg" className="w-full">
        Start Practicing
      </Button>
    </div>
  );
}

// Error Step
function ErrorStep({ error, onRetry }: { error: string | null; onRetry: () => void }) {
  return (
    <div className="text-center">
      <div className="w-20 h-20 mx-auto mb-6 bg-red-100 dark:bg-red-900/30 rounded-full flex items-center justify-center">
        <svg className="w-10 h-10 text-red-600 dark:text-red-400" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
            clipRule="evenodd"
          />
        </svg>
      </div>

      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">Setup Error</h2>
      <p className="text-red-600 dark:text-red-400 mb-6">{error}</p>

      <Button onClick={onRetry} size="lg" className="w-full">
        Retry Setup
      </Button>
    </div>
  );
}

// Model Download Step
function ModelDownloadStep({
  models,
  selectedModel,
  isPulling,
  isDownloaded,
  error,
  progress,
  onSelectModel,
  onContinue,
}: {
  models: LLMModelInfo[];
  selectedModel: string | null;
  isPulling: boolean;
  isDownloaded: boolean;
  error: string | null;
  progress: LLMPullProgress | null;
  onSelectModel: (modelId: string) => void;
  onContinue: () => void;
}) {
  const hasAvailableModel = models.some(m => m.available);
  const canContinue = isDownloaded || hasAvailableModel;

  // Model tier labels for display
  const getTierLabel = (model: LLMModelInfo) => {
    if (model.id === 'gemma3:4b') return { label: 'Recommended', color: 'green' };
    if (model.id === 'qwen2.5:3b') return { label: 'Lightweight', color: 'blue' };
    return { label: 'Performance', color: 'purple' };
  };

  return (
    <div>
      <div className="text-center mb-6">
        <div className="w-16 h-16 mx-auto mb-4 bg-primary-100 dark:bg-primary-900/30 rounded-full flex items-center justify-center">
          <svg
            className="w-8 h-8 text-primary-600 dark:text-primary-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
            />
          </svg>
        </div>

        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
          Download AI Model
        </h2>
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Download at least one language model to generate interview questions.
          This is required for the app to function.
        </p>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg">
          <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
        </div>
      )}

      {/* Download progress */}
      {isPulling && progress && (
        <div className="mb-4 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-blue-900 dark:text-blue-100">
              Downloading {selectedModel}...
            </span>
            {progress.percentage !== undefined && (
              <span className="text-sm text-blue-700 dark:text-blue-300">
                {Math.round(progress.percentage)}%
              </span>
            )}
          </div>
          {progress.percentage !== undefined && (
            <div className="w-full h-2 bg-blue-200 dark:bg-blue-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all duration-300"
                style={{ width: `${progress.percentage}%` }}
              />
            </div>
          )}
          <div className="flex justify-between mt-2 text-xs text-blue-600 dark:text-blue-400">
            {progress.speed_mbps !== undefined && (
              <span>{progress.speed_mbps.toFixed(1)} MB/s</span>
            )}
            {progress.eta_seconds !== undefined && progress.eta_seconds > 0 && (
              <span>
                {Math.floor(progress.eta_seconds / 60)}m {Math.round(progress.eta_seconds % 60)}s remaining
              </span>
            )}
          </div>
        </div>
      )}

      {/* Model list */}
      <div className="space-y-3 mb-6">
        {models.map((model) => {
          const tier = getTierLabel(model);
          const isSelected = selectedModel === model.id;
          const isThisModelPulling = isPulling && isSelected;

          return (
            <div
              key={model.id}
              className={`p-4 rounded-lg border-2 transition-all ${
                model.available
                  ? 'border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20'
                  : isSelected
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-medium text-gray-900 dark:text-white">
                      {model.name}
                    </h3>
                    <span
                      className={`text-xs px-2 py-0.5 rounded-full ${
                        tier.color === 'green'
                          ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
                          : tier.color === 'blue'
                            ? 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300'
                            : 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300'
                      }`}
                    >
                      {tier.label}
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                    ~{model.size_gb} GB download
                    {tier.color === 'purple' && ' • Requires 16GB+ RAM'}
                  </p>
                </div>

                {model.available ? (
                  <span className="flex items-center gap-1 text-green-600 dark:text-green-400">
                    <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                      <path
                        fillRule="evenodd"
                        d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                        clipRule="evenodd"
                      />
                    </svg>
                    <span className="text-sm font-medium">Ready</span>
                  </span>
                ) : isThisModelPulling ? (
                  <span className="flex items-center gap-2 text-primary-600 dark:text-primary-400">
                    <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
                    <span className="text-sm">Downloading...</span>
                  </span>
                ) : (
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => onSelectModel(model.id)}
                    disabled={isPulling}
                  >
                    Download
                  </Button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Info box */}
      {!canContinue && (
        <div className="mb-4 p-3 bg-amber-50 dark:bg-amber-900/20 rounded-lg">
          <p className="text-sm text-amber-700 dark:text-amber-300 flex items-center gap-2">
            <svg className="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path
                fillRule="evenodd"
                d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                clipRule="evenodd"
              />
            </svg>
            At least one language model is required to continue.
          </p>
        </div>
      )}

      <Button
        onClick={onContinue}
        size="lg"
        className="w-full"
        disabled={!canContinue || isPulling}
      >
        {isPulling
          ? 'Downloading...'
          : canContinue
            ? 'Continue'
            : 'Download a model to continue'}
      </Button>
    </div>
  );
}

// Helper function
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
