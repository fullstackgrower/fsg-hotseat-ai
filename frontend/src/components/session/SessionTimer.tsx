import { useEffect, useState, useCallback } from 'react';

export interface SessionTimerProps {
  durationMinutes: number;
  isPaused?: boolean;
  onTimeUp?: () => void;
  onTick?: (elapsedSeconds: number) => void;
  showProgress?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export function SessionTimer({
  durationMinutes,
  isPaused = false,
  onTimeUp,
  onTick,
  showProgress = true,
  size = 'md',
}: SessionTimerProps) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const totalSeconds = durationMinutes * 60;
  const remainingSeconds = Math.max(0, totalSeconds - elapsedSeconds);
  const progress = (elapsedSeconds / totalSeconds) * 100;

  useEffect(() => {
    if (isPaused) return;

    const interval = setInterval(() => {
      setElapsedSeconds((prev) => {
        const next = prev + 1;
        onTick?.(next);

        if (next >= totalSeconds) {
          onTimeUp?.();
          clearInterval(interval);
          return totalSeconds;
        }

        return next;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [isPaused, totalSeconds, onTimeUp, onTick]);

  const formatTime = useCallback((seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }, []);

  const sizeStyles = {
    sm: 'text-lg',
    md: 'text-2xl',
    lg: 'text-4xl',
  };

  const isLowTime = remainingSeconds < 60;
  const isCriticalTime = remainingSeconds < 30;

  return (
    <div className="flex flex-col items-center gap-2">
      {/* Time display */}
      <div
        className={`
          font-mono font-bold tabular-nums
          ${sizeStyles[size]}
          ${isCriticalTime ? 'text-red-500 animate-pulse' : isLowTime ? 'text-yellow-500' : 'text-gray-900 dark:text-white'}
        `}
      >
        {formatTime(remainingSeconds)}
      </div>

      {/* Progress bar */}
      {showProgress && (
        <div className="w-full max-w-xs">
          <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <div
              className={`
                h-full transition-all duration-1000 ease-linear rounded-full
                ${isCriticalTime ? 'bg-red-500' : isLowTime ? 'bg-yellow-500' : 'bg-primary-500'}
              `}
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="flex justify-between mt-1 text-xs text-gray-500 dark:text-gray-400">
            <span>{formatTime(elapsedSeconds)}</span>
            <span>{formatTime(totalSeconds)}</span>
          </div>
        </div>
      )}

      {/* Status label */}
      {isPaused && (
        <span className="text-sm font-medium text-yellow-500 flex items-center gap-1">
          <PauseIcon className="w-4 h-4" />
          Paused
        </span>
      )}
    </div>
  );
}

function PauseIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 24 24">
      <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z" />
    </svg>
  );
}

export interface CompactTimerProps {
  durationMinutes: number;
  elapsedSeconds: number;
  isPaused?: boolean;
}

export function CompactTimer({
  durationMinutes,
  elapsedSeconds,
  isPaused = false,
}: CompactTimerProps) {
  const totalSeconds = durationMinutes * 60;
  const remainingSeconds = Math.max(0, totalSeconds - elapsedSeconds);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const isLowTime = remainingSeconds < 60;

  return (
    <div className="flex items-center gap-2">
      <ClockIcon className={`w-4 h-4 ${isLowTime ? 'text-yellow-500' : 'text-gray-500 dark:text-gray-400'}`} />
      <span
        className={`
          text-sm font-mono tabular-nums
          ${isLowTime ? 'text-yellow-500 font-bold' : 'text-gray-700 dark:text-gray-300'}
          ${isPaused ? 'opacity-50' : ''}
        `}
      >
        {formatTime(remainingSeconds)}
      </span>
      {isPaused && <span className="text-xs text-yellow-500">(paused)</span>}
    </div>
  );
}

function ClockIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
      />
    </svg>
  );
}

export interface CountdownTimerProps {
  targetDate: Date;
  onComplete?: () => void;
}

export function CountdownTimer({ targetDate, onComplete }: CountdownTimerProps) {
  const [timeLeft, setTimeLeft] = useState(() => {
    const now = new Date();
    return Math.max(0, Math.floor((targetDate.getTime() - now.getTime()) / 1000));
  });

  useEffect(() => {
    if (timeLeft <= 0) {
      onComplete?.();
      return;
    }

    const interval = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          onComplete?.();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [timeLeft, onComplete]);

  const formatTime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hours > 0) {
      return `${hours}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <span className="font-mono text-2xl font-bold text-gray-900 dark:text-white tabular-nums">
      {formatTime(timeLeft)}
    </span>
  );
}
