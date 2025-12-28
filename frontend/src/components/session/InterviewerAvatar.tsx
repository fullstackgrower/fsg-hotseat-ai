import { useState, useEffect } from 'react';

export type InterviewerState = 'idle' | 'speaking' | 'listening' | 'thinking';

export interface InterviewerAvatarProps {
  name: string;
  style?: 'friendly' | 'balanced' | 'challenging' | 'technical';
  state?: InterviewerState;
  isMuted?: boolean;
  className?: string;
}

export function InterviewerAvatar({
  name,
  style = 'balanced',
  state = 'idle',
  isMuted = false,
  className = '',
}: InterviewerAvatarProps) {
  const [pulseIntensity, setPulseIntensity] = useState(0);

  // Simulate speaking animation
  useEffect(() => {
    if (state !== 'speaking') {
      setPulseIntensity(0);
      return;
    }

    const interval = setInterval(() => {
      setPulseIntensity(Math.random() * 0.5 + 0.5);
    }, 100);

    return () => clearInterval(interval);
  }, [state]);

  const styleColors = {
    friendly: {
      bg: 'from-green-400 to-emerald-600',
      ring: 'ring-green-400',
    },
    balanced: {
      bg: 'from-blue-400 to-indigo-600',
      ring: 'ring-blue-400',
    },
    challenging: {
      bg: 'from-orange-400 to-red-600',
      ring: 'ring-orange-400',
    },
    technical: {
      bg: 'from-purple-400 to-violet-600',
      ring: 'ring-purple-400',
    },
  };

  const colors = styleColors[style];

  return (
    <div className={`relative ${className}`}>
      {/* Speaking/listening indicator ring */}
      <div
        className={`
          absolute inset-0 rounded-full transition-all duration-200
          ${state === 'speaking' ? `ring-4 ${colors.ring} ring-opacity-50` : ''}
          ${state === 'listening' ? 'ring-2 ring-primary-400 ring-opacity-75 animate-pulse' : ''}
        `}
        style={{
          transform: state === 'speaking' ? `scale(${1 + pulseIntensity * 0.1})` : 'scale(1)',
        }}
      />

      {/* Avatar */}
      <div
        className={`
          relative w-full h-full rounded-full
          bg-gradient-to-br ${colors.bg}
          flex items-center justify-center
          shadow-lg
        `}
      >
        {/* Initial or icon */}
        <span className="text-white font-bold" style={{ fontSize: '40%' }}>
          {name.charAt(0).toUpperCase()}
        </span>

        {/* State indicator */}
        <StateIndicator state={state} isMuted={isMuted} />
      </div>

      {/* Name label */}
      <div className="absolute -bottom-6 left-1/2 transform -translate-x-1/2 whitespace-nowrap">
        <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
          {name}
        </span>
      </div>
    </div>
  );
}

interface StateIndicatorProps {
  state: InterviewerState;
  isMuted: boolean;
}

function StateIndicator({ state, isMuted }: StateIndicatorProps) {
  if (isMuted) {
    return (
      <div className="absolute bottom-0 right-0 w-6 h-6 bg-red-500 rounded-full flex items-center justify-center border-2 border-white dark:border-gray-800">
        <MutedIcon className="w-3 h-3 text-white" />
      </div>
    );
  }

  if (state === 'thinking') {
    return (
      <div className="absolute bottom-0 right-0 w-6 h-6 bg-yellow-500 rounded-full flex items-center justify-center border-2 border-white dark:border-gray-800">
        <ThinkingIcon className="w-3 h-3 text-white" />
      </div>
    );
  }

  if (state === 'speaking') {
    return (
      <div className="absolute bottom-0 right-0 w-6 h-6 bg-green-500 rounded-full flex items-center justify-center border-2 border-white dark:border-gray-800">
        <SpeakingIcon className="w-3 h-3 text-white" />
      </div>
    );
  }

  if (state === 'listening') {
    return (
      <div className="absolute bottom-0 right-0 w-6 h-6 bg-blue-500 rounded-full flex items-center justify-center border-2 border-white dark:border-gray-800 animate-pulse">
        <ListeningIcon className="w-3 h-3 text-white" />
      </div>
    );
  }

  return null;
}

function MutedIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"
        clipRule="evenodd"
      />
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2" />
    </svg>
  );
}

function SpeakingIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728"
      />
    </svg>
  );
}

function ListeningIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4"
      />
    </svg>
  );
}

function ThinkingIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 24 24">
      <circle cx="6" cy="12" r="2" className="animate-bounce" style={{ animationDelay: '0ms' }} />
      <circle cx="12" cy="12" r="2" className="animate-bounce" style={{ animationDelay: '150ms' }} />
      <circle cx="18" cy="12" r="2" className="animate-bounce" style={{ animationDelay: '300ms' }} />
    </svg>
  );
}

export interface CompactInterviewerAvatarProps {
  name: string;
  style?: 'friendly' | 'balanced' | 'challenging' | 'technical';
  state?: InterviewerState;
}

export function CompactInterviewerAvatar({
  name,
  style = 'balanced',
  state = 'idle',
}: CompactInterviewerAvatarProps) {
  const stateLabels = {
    idle: 'Ready',
    speaking: 'Speaking...',
    listening: 'Listening...',
    thinking: 'Thinking...',
  };

  return (
    <div className="flex items-center gap-3">
      <InterviewerAvatar name={name} style={style} state={state} className="w-10 h-10" />
      <div className="ml-2">
        <p className="text-sm font-medium text-gray-900 dark:text-white">{name}</p>
        <p className="text-xs text-gray-500 dark:text-gray-400">{stateLabels[state]}</p>
      </div>
    </div>
  );
}
