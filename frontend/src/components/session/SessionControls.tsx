import { Button } from '@/components/ui';

export type SessionState = 'idle' | 'active' | 'paused' | 'ending' | 'ended';

export interface SessionControlsProps {
  state: SessionState;
  onStart?: () => void;
  onPause?: () => void;
  onResume?: () => void;
  onEnd?: () => void;
  onSkip?: () => void;
  isMuted?: boolean;
  onMuteToggle?: () => void;
  isVideoEnabled?: boolean;
  onVideoToggle?: () => void;
  showSkip?: boolean;
  isLoading?: boolean;
}

export function SessionControls({
  state,
  onStart,
  onPause,
  onResume,
  onEnd,
  onSkip,
  isMuted = false,
  onMuteToggle,
  isVideoEnabled = true,
  onVideoToggle,
  showSkip = true,
  isLoading = false,
}: SessionControlsProps) {
  const isActive = state === 'active';
  const isPaused = state === 'paused';
  const isIdle = state === 'idle';
  const isEnded = state === 'ended' || state === 'ending';

  return (
    <div className="flex items-center justify-center gap-4">
      {/* Start button (only when idle) */}
      {isIdle && (
        <Button
          onClick={onStart}
          isLoading={isLoading}
          size="lg"
          className="min-w-[140px]"
        >
          Start Interview
        </Button>
      )}

      {/* Active/Paused controls */}
      {(isActive || isPaused) && (
        <>
          {/* Mute toggle */}
          {onMuteToggle && (
            <ControlButton
              onClick={onMuteToggle}
              isActive={!isMuted}
              icon={isMuted ? <MicOffIcon /> : <MicIcon />}
              label={isMuted ? 'Unmute' : 'Mute'}
              variant={isMuted ? 'danger' : 'default'}
            />
          )}

          {/* Video toggle */}
          {onVideoToggle && (
            <ControlButton
              onClick={onVideoToggle}
              isActive={isVideoEnabled}
              icon={isVideoEnabled ? <VideoIcon /> : <VideoOffIcon />}
              label={isVideoEnabled ? 'Hide Video' : 'Show Video'}
              variant={!isVideoEnabled ? 'danger' : 'default'}
            />
          )}

          {/* Pause/Resume */}
          {isActive ? (
            <ControlButton
              onClick={onPause}
              icon={<PauseIcon />}
              label="Pause"
              size="lg"
            />
          ) : (
            <ControlButton
              onClick={onResume}
              icon={<PlayIcon />}
              label="Resume"
              size="lg"
              variant="primary"
            />
          )}

          {/* Skip question */}
          {showSkip && isActive && (
            <ControlButton
              onClick={onSkip}
              icon={<SkipIcon />}
              label="Skip Question"
            />
          )}

          {/* End session */}
          <ControlButton
            onClick={onEnd}
            icon={<StopIcon />}
            label="End Session"
            variant="danger"
          />
        </>
      )}

      {/* Ended state */}
      {isEnded && (
        <div className="text-center">
          <p className="text-gray-500 dark:text-gray-400">
            Session ended. Generating your report...
          </p>
        </div>
      )}
    </div>
  );
}

interface ControlButtonProps {
  onClick?: () => void;
  icon: React.ReactNode;
  label: string;
  isActive?: boolean;
  variant?: 'default' | 'primary' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  disabled?: boolean;
}

function ControlButton({
  onClick,
  icon,
  label,
  isActive,
  variant = 'default',
  size = 'md',
  disabled,
}: ControlButtonProps) {
  const sizeStyles = {
    sm: 'w-10 h-10',
    md: 'w-12 h-12',
    lg: 'w-14 h-14',
  };

  const variantStyles = {
    default: `
      bg-gray-100 dark:bg-gray-700
      hover:bg-gray-200 dark:hover:bg-gray-600
      text-gray-700 dark:text-gray-300
    `,
    primary: `
      bg-primary-500
      hover:bg-primary-600
      text-white
    `,
    danger: `
      bg-red-100 dark:bg-red-900/30
      hover:bg-red-200 dark:hover:bg-red-900/50
      text-red-600 dark:text-red-400
    `,
  };

  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`
        ${sizeStyles[size]}
        ${variantStyles[variant]}
        rounded-full flex items-center justify-center
        transition-all duration-200
        focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2
        disabled:opacity-50 disabled:cursor-not-allowed
        ${isActive ? 'ring-2 ring-primary-500' : ''}
      `}
      title={label}
      aria-label={label}
    >
      <span className="w-5 h-5">{icon}</span>
    </button>
  );
}

// Icons
function MicIcon() {
  return (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
      />
    </svg>
  );
}

function MicOffIcon() {
  return (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"
      />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
    </svg>
  );
}

function VideoIcon() {
  return (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
      />
    </svg>
  );
}

function VideoOffIcon() {
  return (
    <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"
      />
    </svg>
  );
}

function PauseIcon() {
  return (
    <svg fill="currentColor" viewBox="0 0 24 24">
      <path d="M6 4h4v16H6V4zm8 0h4v16h-4V4z" />
    </svg>
  );
}

function PlayIcon() {
  return (
    <svg fill="currentColor" viewBox="0 0 24 24">
      <path d="M8 5v14l11-7z" />
    </svg>
  );
}

function StopIcon() {
  return (
    <svg fill="currentColor" viewBox="0 0 24 24">
      <path d="M6 6h12v12H6z" />
    </svg>
  );
}

function SkipIcon() {
  return (
    <svg fill="currentColor" viewBox="0 0 24 24">
      <path d="M5 4v16l10-8L5 4zm10 0v16h4V4h-4z" />
    </svg>
  );
}

export interface MiniControlsProps {
  isPaused: boolean;
  isMuted: boolean;
  onPauseToggle: () => void;
  onMuteToggle: () => void;
}

export function MiniControls({
  isPaused,
  isMuted,
  onPauseToggle,
  onMuteToggle,
}: MiniControlsProps) {
  return (
    <div className="flex items-center gap-2">
      <button
        onClick={onMuteToggle}
        className={`
          p-2 rounded-lg transition-colors
          ${isMuted ? 'bg-red-100 dark:bg-red-900/30 text-red-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-600 dark:text-gray-400'}
        `}
        title={isMuted ? 'Unmute' : 'Mute'}
      >
        <span className="w-4 h-4 block">{isMuted ? <MicOffIcon /> : <MicIcon />}</span>
      </button>
      <button
        onClick={onPauseToggle}
        className={`
          p-2 rounded-lg transition-colors
          ${isPaused ? 'bg-primary-100 dark:bg-primary-900/30 text-primary-600' : 'hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-600 dark:text-gray-400'}
        `}
        title={isPaused ? 'Resume' : 'Pause'}
      >
        <span className="w-4 h-4 block">{isPaused ? <PlayIcon /> : <PauseIcon />}</span>
      </button>
    </div>
  );
}
