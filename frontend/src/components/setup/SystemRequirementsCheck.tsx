import { useState, useEffect } from 'react';
import { Card } from '@/components/ui';

interface SystemRequirement {
  name: string;
  description: string;
  status: 'checking' | 'passed' | 'warning' | 'failed';
  message?: string;
  required: boolean;
}

interface SystemRequirementsCheckProps {
  onComplete?: (allPassed: boolean) => void;
  showSkip?: boolean;
  onSkip?: () => void;
}

export function SystemRequirementsCheck({
  onComplete,
  showSkip = false,
  onSkip,
}: SystemRequirementsCheckProps) {
  const [requirements, setRequirements] = useState<SystemRequirement[]>([
    {
      name: 'Microphone Access',
      description: 'Required for voice input during interviews',
      status: 'checking',
      required: true,
    },
    {
      name: 'Camera Access',
      description: 'Optional for body language analysis',
      status: 'checking',
      required: false,
    },
    {
      name: 'Disk Space',
      description: 'At least 5 GB free space recommended',
      status: 'checking',
      required: true,
    },
    {
      name: 'Browser Support',
      description: 'Modern browser with WebRTC support',
      status: 'checking',
      required: true,
    },
  ]);

  const [isChecking, setIsChecking] = useState(true);

  useEffect(() => {
    runChecks();
  }, []);

  async function runChecks() {
    setIsChecking(true);
    const updatedRequirements = [...requirements];

    // Check microphone
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      updateRequirement(updatedRequirements, 'Microphone Access', 'passed', 'Microphone available');
    } catch (err) {
      updateRequirement(
        updatedRequirements,
        'Microphone Access',
        'failed',
        'Microphone access denied. Please enable microphone permissions.'
      );
    }

    // Check camera
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      stream.getTracks().forEach((track) => track.stop());
      updateRequirement(updatedRequirements, 'Camera Access', 'passed', 'Camera available');
    } catch {
      updateRequirement(
        updatedRequirements,
        'Camera Access',
        'warning',
        'Camera not available. Body language analysis will be disabled.'
      );
    }

    // Check disk space (if available via Storage API)
    try {
      if ('storage' in navigator && 'estimate' in navigator.storage) {
        const estimate = await navigator.storage.estimate();
        const freeSpace = (estimate.quota || 0) - (estimate.usage || 0);
        const freeGB = freeSpace / 1e9;

        if (freeGB >= 5) {
          updateRequirement(
            updatedRequirements,
            'Disk Space',
            'passed',
            `${freeGB.toFixed(1)} GB available`
          );
        } else if (freeGB >= 2) {
          updateRequirement(
            updatedRequirements,
            'Disk Space',
            'warning',
            `Only ${freeGB.toFixed(1)} GB available. 5 GB recommended.`
          );
        } else {
          updateRequirement(
            updatedRequirements,
            'Disk Space',
            'failed',
            `Only ${freeGB.toFixed(1)} GB available. Need at least 2 GB.`
          );
        }
      } else {
        updateRequirement(
          updatedRequirements,
          'Disk Space',
          'passed',
          'Cannot check disk space, assuming sufficient'
        );
      }
    } catch {
      updateRequirement(
        updatedRequirements,
        'Disk Space',
        'passed',
        'Cannot verify disk space'
      );
    }

    // Check browser support
    const hasWebRTC = !!(
      navigator.mediaDevices &&
      typeof navigator.mediaDevices.getUserMedia === 'function' &&
      window.RTCPeerConnection
    );
    const hasAudioContext = !!(window.AudioContext || (window as any).webkitAudioContext);

    if (hasWebRTC && hasAudioContext) {
      updateRequirement(
        updatedRequirements,
        'Browser Support',
        'passed',
        'All required APIs available'
      );
    } else {
      updateRequirement(
        updatedRequirements,
        'Browser Support',
        'failed',
        'Your browser is missing required features. Please use Chrome, Firefox, or Edge.'
      );
    }

    setRequirements(updatedRequirements);
    setIsChecking(false);

    // Notify parent
    const allRequiredPassed = updatedRequirements
      .filter((r) => r.required)
      .every((r) => r.status === 'passed' || r.status === 'warning');
    onComplete?.(allRequiredPassed);
  }

  function updateRequirement(
    reqs: SystemRequirement[],
    name: string,
    status: SystemRequirement['status'],
    message: string
  ) {
    const req = reqs.find((r) => r.name === name);
    if (req) {
      req.status = status;
      req.message = message;
    }
  }

  const _allRequiredPassed = requirements
    .filter((r) => r.required)
    .every((r) => r.status === 'passed' || r.status === 'warning');

  const hasFailures = requirements.some((r) => r.status === 'failed' && r.required);

  return (
    <Card className="p-6">
      <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        System Requirements
      </h2>

      <div className="space-y-4">
        {requirements.map((req) => (
          <div
            key={req.name}
            className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
          >
            <div className="flex-shrink-0 mt-0.5">
              <StatusIcon status={req.status} />
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <h3 className="font-medium text-gray-900 dark:text-white">
                  {req.name}
                </h3>
                {!req.required && (
                  <span className="text-xs text-gray-500 dark:text-gray-400">
                    (Optional)
                  </span>
                )}
              </div>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {req.description}
              </p>
              {req.message && (
                <p
                  className={`text-sm mt-1 ${
                    req.status === 'passed'
                      ? 'text-green-600 dark:text-green-400'
                      : req.status === 'warning'
                      ? 'text-yellow-600 dark:text-yellow-400'
                      : 'text-red-600 dark:text-red-400'
                  }`}
                >
                  {req.message}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>

      {!isChecking && (
        <div className="mt-6 pt-4 border-t border-gray-200 dark:border-gray-700">
          {hasFailures ? (
            <div className="flex items-center gap-3">
              <button
                onClick={runChecks}
                className="flex-1 py-2 bg-primary-500 hover:bg-primary-600 text-white font-medium rounded-lg transition-colors"
              >
                Re-check Requirements
              </button>
              {showSkip && onSkip && (
                <button
                  onClick={onSkip}
                  className="px-4 py-2 text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white"
                >
                  Skip for now
                </button>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2 text-green-600 dark:text-green-400">
              <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
              <span className="font-medium">All requirements met!</span>
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

function StatusIcon({ status }: { status: SystemRequirement['status'] }) {
  switch (status) {
    case 'checking':
      return (
        <svg className="w-5 h-5 text-gray-400 animate-spin" fill="none" viewBox="0 0 24 24">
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
      );
    case 'passed':
      return (
        <svg className="w-5 h-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
            clipRule="evenodd"
          />
        </svg>
      );
    case 'warning':
      return (
        <svg className="w-5 h-5 text-yellow-500" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
      );
    case 'failed':
      return (
        <svg className="w-5 h-5 text-red-500" fill="currentColor" viewBox="0 0 20 20">
          <path
            fillRule="evenodd"
            d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
            clipRule="evenodd"
          />
        </svg>
      );
  }
}
