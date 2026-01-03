import { useState, useCallback, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { invoke } from '@tauri-apps/api/tauri';
import { Card, Button } from '@/components/ui';
import { system, llmModels } from '@/services/api';
import { useUIStore } from '@/services/store';
import { logger } from '@/services/logger';
import {
  getDefaultDataDir,
  getConfiguredDataDir,
  setConfiguredDataDir,
  validateStoragePath,
  pickStorageFolder,
  type StorageValidation,
} from '@/services/storage';

type SetupStep =
  | 'welcome'
  | 'storage-location'
  | 'starting-ollama'
  | 'starting-backend'
  | 'downloading-models'
  | 'complete'
  | 'error';

// Individual model download state
interface ModelDownloadState {
  name: string;
  size: string;
  status: 'pending' | 'downloading' | 'completed' | 'error';
  progress: number;
  speedMbps?: number;
  etaSeconds?: number;
  error?: string;
}

export default function SetupWizardPage() {
  const navigate = useNavigate();
  const { setModelsDownloaded } = useUIStore();
  const [step, setStep] = useState<SetupStep>('welcome');
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState('');
  const [_downloadProgress, setDownloadProgress] = useState(0);
  const [_currentModel, setCurrentModel] = useState('');

  // Storage location state
  const [defaultPath, setDefaultPath] = useState<string>('');
  const [chosenPath, setChosenPath] = useState<string>('');
  const [pathValidation, setPathValidation] = useState<StorageValidation | null>(null);
  const [isValidating, setIsValidating] = useState(false);

  // Detailed model download states
  const [modelStates, setModelStates] = useState<Record<string, ModelDownloadState>>({
    llm: { name: 'Gemma 3 4B (Language Model)', size: '3 GB', status: 'pending', progress: 0 },
    whisper: { name: 'Whisper (Speech Recognition)', size: '466 MB', status: 'pending', progress: 0 },
    tts: { name: 'Piper TTS (Voice Synthesis)', size: '80 MB', status: 'pending', progress: 0 },
  });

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

      // Continue to start services - inline to avoid dependency issues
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

      // Step 3: Check if models need downloading
      logger.info('Checking if models need downloading...');
      const isFirstRun = await invoke<boolean>('check_first_run');
      if (isFirstRun) {
        setStep('downloading-models');
        await downloadAllModels();
      }

      // Mark setup as complete
      await invoke('mark_setup_complete');
      setModelsDownloaded(true);
      setStep('complete');
    } catch (err) {
      logger.error('Setup failed', { error: err instanceof Error ? err.message : String(err) });
      setError(err instanceof Error ? err.message : 'Setup failed');
      setStep('error');
    }
  }, [isTauri, chosenPath, defaultPath, setModelsDownloaded]);

  // Start the orchestrated setup sequence (services and downloads)
  const startServices = useCallback(async () => {
    try {
      setError(null);

      // Step 1: Start Ollama
      setStep('starting-ollama');
      setStatusMessage('Starting AI engine...');
      await invoke('start_ollama');

      // Wait for Ollama to be ready (poll with timeout)
      let ollamaReady = false;
      for (let i = 0; i < 60; i++) {
        // 60 seconds timeout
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
      await invoke('start_backend');

      // Wait for backend to be ready
      let backendReady = false;
      for (let i = 0; i < 30; i++) {
        // 30 seconds timeout
        await sleep(1000);
        backendReady = await invoke<boolean>('check_backend_health');
        if (backendReady) break;
        setStatusMessage(`Starting application server... (${i + 1}s)`);
      }

      if (!backendReady) {
        throw new Error('Application server failed to start. Please try again.');
      }

      // Step 3: Check if models need downloading
      const isFirstRun = await invoke<boolean>('check_first_run');
      if (isFirstRun) {
        setStep('downloading-models');
        await downloadAllModels();
      }

      // Mark setup as complete
      await invoke('mark_setup_complete');
      setModelsDownloaded(true);
      setStep('complete');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Setup failed');
      setStep('error');
    }
  }, [setModelsDownloaded]);

  // Start setup - move to storage location step
  const startSetup = useCallback(() => {
    if (!isTauri) {
      // In dev mode without Tauri, skip to complete
      setStep('complete');
      return;
    }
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

  // Helper to update a single model state
  const updateModelState = (key: string, updates: Partial<ModelDownloadState>) => {
    setModelStates(prev => ({
      ...prev,
      [key]: { ...prev[key], ...updates },
    }));
  };

  // Calculate overall progress from individual model states
  const calculateOverallProgress = (states: Record<string, ModelDownloadState>): number => {
    // Weights based on file sizes (LLM is ~80% of total)
    const weights = { llm: 0.8, whisper: 0.15, tts: 0.05 };
    let total = 0;
    for (const [key, state] of Object.entries(states)) {
      const weight = weights[key as keyof typeof weights] || 0;
      total += state.progress * weight;
    }
    return Math.round(total);
  };

  // Format ETA for display
  const formatEta = (seconds?: number): string => {
    if (!seconds || seconds <= 0) return '';
    if (seconds < 60) return `${Math.round(seconds)}s`;
    const mins = Math.floor(seconds / 60);
    const secs = Math.round(seconds % 60);
    return `${mins}m ${secs}s`;
  };

  // Download LLM with polling fallback (SSE doesn't work well in Tauri)
  const downloadLLMWithPolling = async () => {
    updateModelState('llm', { status: 'downloading', progress: 0 });
    setCurrentModel('Gemma 3 4B Language Model');

    // Start the pull
    await llmModels.pull('gemma3:4b');

    // Poll for completion
    const startTime = Date.now();
    for (let i = 0; i < 600; i++) { // 10 minute timeout
      await sleep(2000);

      const models = await llmModels.list();
      const gemma = models.find((m) => m.id === 'gemma3:4b');

      if (gemma?.available) {
        updateModelState('llm', { status: 'completed', progress: 100 });
        logger.info('LLM download completed');
        return;
      }

      // Estimate progress based on time (rough estimate: 3GB at ~2MB/s = ~25 min)
      const elapsed = (Date.now() - startTime) / 1000;
      const estimatedProgress = Math.min(95, (elapsed / 1500) * 100); // Cap at 95% until complete

      updateModelState('llm', {
        progress: estimatedProgress,
        status: 'downloading',
      });

      const mins = Math.floor(elapsed / 60);
      const secs = Math.floor(elapsed % 60);
      setStatusMessage(`Downloading language model... (${mins}m ${secs}s elapsed)`);
    }

    throw new Error('LLM download timed out');
  };

  // Download all required models with parallel downloads
  const downloadAllModels = async () => {
    logger.info('Starting model downloads');

    try {
      // Start LLM download (use polling - more reliable in Tauri)
      const llmPromise = downloadLLMWithPolling();

      // Start whisper and TTS downloads in parallel (don't wait for LLM)
      const otherModelsPromise = (async () => {
        // Start backend model downloads
        updateModelState('whisper', { status: 'downloading', progress: 0 });
        updateModelState('tts', { status: 'downloading', progress: 0 });

        await system.downloadModels();

        // Poll for completion with detailed progress
        for (let i = 0; i < 600; i++) {
          await sleep(1000);
          const progress = await system.downloadProgress();

          // Update individual model states
          for (const model of progress.models) {
            if (model.model.includes('Whisper')) {
              updateModelState('whisper', {
                progress: model.progress_percentage,
                speedMbps: model.speed_bps / 1024 / 1024,
                etaSeconds: model.eta_seconds,
                status: model.status === 'completed' ? 'completed' :
                        model.status === 'error' ? 'error' : 'downloading',
                error: model.error || undefined,
              });
            } else if (model.model.includes('Piper') || model.model.includes('TTS')) {
              updateModelState('tts', {
                progress: model.progress_percentage,
                speedMbps: model.speed_bps / 1024 / 1024,
                etaSeconds: model.eta_seconds,
                status: model.status === 'completed' ? 'completed' :
                        model.status === 'error' ? 'error' : 'downloading',
                error: model.error || undefined,
              });
            }
          }

          // Check if all other models completed
          const whisperDone = progress.models.some(m =>
            m.model.includes('Whisper') && m.status === 'completed'
          );
          const ttsDone = progress.models.some(m =>
            (m.model.includes('Piper') || m.model.includes('Amy')) && m.status === 'completed'
          );

          if (whisperDone && ttsDone) {
            logger.info('Whisper and TTS downloads completed');
            break;
          }

          // Check for errors
          const failedModel = progress.models.find(m => m.status === 'error');
          if (failedModel) {
            throw new Error(`Failed to download ${failedModel.model}: ${failedModel.error}`);
          }
        }
      })();

      // Wait for all downloads to complete
      await Promise.all([llmPromise, otherModelsPromise]);

      setDownloadProgress(100);
      setStatusMessage('All models downloaded successfully!');
      logger.info('All model downloads completed');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unknown error';
      logger.error('Model download failed', { error: message });
      throw new Error(`Model download failed: ${message}`);
    }
  };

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

        {step === 'downloading-models' && (
          <DownloadingModelsStep
            message={statusMessage}
            progress={calculateOverallProgress(modelStates)}
            modelStates={modelStates}
            formatEta={formatEta}
          />
        )}

        {step === 'complete' && <CompleteStep onContinue={() => navigate('/')} />}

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
        Welcome to Hotseat AI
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
            Download AI models (~3.5 GB, one-time)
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

// Downloading Models Step
function DownloadingModelsStep({
  message,
  progress,
  modelStates,
  formatEta,
}: {
  message: string;
  progress: number;
  modelStates: Record<string, ModelDownloadState>;
  formatEta: (seconds?: number) => string;
}) {
  return (
    <div>
      <div className="text-center mb-6">
        <div className="w-16 h-16 mx-auto mb-4">
          <svg
            className="w-full h-full text-primary-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M9 19l3 3m0 0l3-3m-3 3V10"
            />
          </svg>
        </div>

        <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
          Downloading AI Models
        </h2>
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Downloading in parallel for faster setup. All models run locally.
        </p>
      </div>

      {/* Overall progress bar */}
      <div className="mb-4">
        <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-2">
          <span>Overall Progress</span>
          <span>{Math.round(progress)}%</span>
        </div>
        <div className="w-full h-3 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary-500 rounded-full transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <p className="text-sm text-center text-gray-500 dark:text-gray-400 mb-4">{message}</p>

      {/* Model list with detailed progress */}
      <div className="space-y-3">
        <ModelStatusItemDetailed
          state={modelStates.llm}
          formatEta={formatEta}
        />
        <ModelStatusItemDetailed
          state={modelStates.whisper}
          formatEta={formatEta}
        />
        <ModelStatusItemDetailed
          state={modelStates.tts}
          formatEta={formatEta}
        />
      </div>
    </div>
  );
}

function ModelStatusItemDetailed({
  state,
  formatEta,
}: {
  state: ModelDownloadState;
  formatEta: (seconds?: number) => string;
}) {
  const isCompleted = state.status === 'completed';
  const isDownloading = state.status === 'downloading';
  const isError = state.status === 'error';

  return (
    <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-3">
          {isCompleted ? (
            <svg className="w-5 h-5 text-green-500 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
          ) : isError ? (
            <svg className="w-5 h-5 text-red-500 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                clipRule="evenodd"
              />
            </svg>
          ) : isDownloading ? (
            <svg className="w-5 h-5 animate-spin text-primary-500 flex-shrink-0" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
          ) : (
            <div className="w-5 h-5 rounded-full border-2 border-gray-300 dark:border-gray-600 flex-shrink-0" />
          )}
          <span className={`text-sm font-medium ${isCompleted ? 'text-gray-500' : isError ? 'text-red-600 dark:text-red-400' : 'text-gray-900 dark:text-white'}`}>
            {state.name}
          </span>
        </div>
        <span className="text-xs text-gray-500 dark:text-gray-400">{state.size}</span>
      </div>

      {/* Progress bar for downloading models */}
      {isDownloading && (
        <div className="mt-2">
          <div className="w-full h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-primary-400 rounded-full transition-all duration-300"
              style={{ width: `${state.progress}%` }}
            />
          </div>
          <div className="flex justify-between mt-1 text-xs text-gray-500 dark:text-gray-400">
            <span>{Math.round(state.progress)}%</span>
            <span>
              {state.speedMbps ? `${state.speedMbps.toFixed(1)} MB/s` : ''}
              {state.speedMbps && state.etaSeconds ? ' • ' : ''}
              {state.etaSeconds ? formatEta(state.etaSeconds) : ''}
            </span>
          </div>
        </div>
      )}

      {/* Error message */}
      {isError && state.error && (
        <p className="mt-1 text-xs text-red-600 dark:text-red-400">{state.error}</p>
      )}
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
        Hotseat AI is ready to help you practice for your next interview.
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

// Helper function
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
