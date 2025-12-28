/**
 * Keyboard shortcuts for session controls (T155)
 */

import { useEffect, useCallback, useRef } from 'react';

export interface KeyboardShortcut {
  key: string;
  ctrl?: boolean;
  shift?: boolean;
  alt?: boolean;
  meta?: boolean;
  action: () => void;
  description: string;
  disabled?: boolean;
}

export interface UseKeyboardShortcutsOptions {
  shortcuts: KeyboardShortcut[];
  enabled?: boolean;
  preventDefault?: boolean;
}

/**
 * Hook for registering keyboard shortcuts
 */
export function useKeyboardShortcuts({
  shortcuts,
  enabled = true,
  preventDefault = true,
}: UseKeyboardShortcutsOptions) {
  const shortcutsRef = useRef(shortcuts);
  shortcutsRef.current = shortcuts;

  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!enabled) return;

      // Don't trigger shortcuts when typing in inputs
      const target = event.target as HTMLElement;
      if (
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.isContentEditable
      ) {
        return;
      }

      for (const shortcut of shortcutsRef.current) {
        if (shortcut.disabled) continue;

        const keyMatch = event.key.toLowerCase() === shortcut.key.toLowerCase();
        const ctrlMatch = shortcut.ctrl ? event.ctrlKey || event.metaKey : !event.ctrlKey;
        const shiftMatch = shortcut.shift ? event.shiftKey : !event.shiftKey;
        const altMatch = shortcut.alt ? event.altKey : !event.altKey;
        const metaMatch = shortcut.meta ? event.metaKey : true;

        if (keyMatch && ctrlMatch && shiftMatch && altMatch && metaMatch) {
          if (preventDefault) {
            event.preventDefault();
          }
          shortcut.action();
          break;
        }
      }
    },
    [enabled, preventDefault]
  );

  useEffect(() => {
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [handleKeyDown]);
}

/**
 * Session-specific keyboard shortcuts
 */
export interface SessionShortcutActions {
  onToggleRecording?: () => void;
  onPause?: () => void;
  onResume?: () => void;
  onEnd?: () => void;
  onSkip?: () => void;
  onToggleMute?: () => void;
}

export function useSessionKeyboardShortcuts(
  actions: SessionShortcutActions,
  options?: { enabled?: boolean }
) {
  const shortcuts: KeyboardShortcut[] = [
    {
      key: ' ',
      action: () => actions.onToggleRecording?.(),
      description: 'Toggle recording (hold to speak)',
      disabled: !actions.onToggleRecording,
    },
    {
      key: 'p',
      ctrl: true,
      action: () => actions.onPause?.(),
      description: 'Pause session',
      disabled: !actions.onPause,
    },
    {
      key: 'r',
      ctrl: true,
      action: () => actions.onResume?.(),
      description: 'Resume session',
      disabled: !actions.onResume,
    },
    {
      key: 'e',
      ctrl: true,
      shift: true,
      action: () => actions.onEnd?.(),
      description: 'End session',
      disabled: !actions.onEnd,
    },
    {
      key: 's',
      ctrl: true,
      action: () => actions.onSkip?.(),
      description: 'Skip current question',
      disabled: !actions.onSkip,
    },
    {
      key: 'm',
      action: () => actions.onToggleMute?.(),
      description: 'Toggle mute',
      disabled: !actions.onToggleMute,
    },
  ];

  useKeyboardShortcuts({
    shortcuts,
    enabled: options?.enabled ?? true,
  });
}

/**
 * Navigation keyboard shortcuts
 */
export interface NavigationShortcutActions {
  onBack?: () => void;
  onHome?: () => void;
  onSettings?: () => void;
  onHelp?: () => void;
}

export function useNavigationKeyboardShortcuts(
  actions: NavigationShortcutActions,
  options?: { enabled?: boolean }
) {
  const shortcuts: KeyboardShortcut[] = [
    {
      key: 'Escape',
      action: () => actions.onBack?.(),
      description: 'Go back',
      disabled: !actions.onBack,
    },
    {
      key: 'h',
      ctrl: true,
      action: () => actions.onHome?.(),
      description: 'Go to home',
      disabled: !actions.onHome,
    },
    {
      key: ',',
      ctrl: true,
      action: () => actions.onSettings?.(),
      description: 'Open settings',
      disabled: !actions.onSettings,
    },
    {
      key: '?',
      shift: true,
      action: () => actions.onHelp?.(),
      description: 'Show help',
      disabled: !actions.onHelp,
    },
  ];

  useKeyboardShortcuts({
    shortcuts,
    enabled: options?.enabled ?? true,
  });
}

/**
 * Get formatted shortcut key for display
 */
export function formatShortcutKey(shortcut: KeyboardShortcut): string {
  const parts: string[] = [];

  // Use platform-specific modifier symbols
  const isMac = typeof navigator !== 'undefined' && /Mac|iPod|iPhone|iPad/.test(navigator.platform);

  if (shortcut.ctrl) {
    parts.push(isMac ? '⌘' : 'Ctrl');
  }
  if (shortcut.shift) {
    parts.push(isMac ? '⇧' : 'Shift');
  }
  if (shortcut.alt) {
    parts.push(isMac ? '⌥' : 'Alt');
  }

  // Format the key
  let key = shortcut.key;
  if (key === ' ') key = 'Space';
  if (key === 'Escape') key = 'Esc';
  if (key === 'ArrowUp') key = '↑';
  if (key === 'ArrowDown') key = '↓';
  if (key === 'ArrowLeft') key = '←';
  if (key === 'ArrowRight') key = '→';

  parts.push(key.toUpperCase());

  return parts.join(isMac ? '' : '+');
}

/**
 * Component to display keyboard shortcut hints
 */
export interface ShortcutHintProps {
  shortcut: KeyboardShortcut;
  className?: string;
}

export function getShortcutHintStyles(className?: string): string {
  return `inline-flex items-center gap-1 px-1.5 py-0.5 bg-gray-100 dark:bg-gray-700 border border-gray-300 dark:border-gray-600 rounded text-xs font-mono text-gray-600 dark:text-gray-400 ${className || ''}`;
}
