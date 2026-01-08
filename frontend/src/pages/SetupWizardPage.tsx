import { useState, useCallback, useEffect } from 'react';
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

type SetupStep =
  | 'welcome'
  | 'storage-location'
  | 'starting-ollama'
  | 'starting-backend'
  | 'complete'
  | 'error';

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

      // Mark setup as complete (models will be downloaded on-demand)
      await invoke('mark_setup_complete');
      logger.info('Setup complete - models will be downloaded when needed');
      setStep('complete');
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

// Helper function
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
