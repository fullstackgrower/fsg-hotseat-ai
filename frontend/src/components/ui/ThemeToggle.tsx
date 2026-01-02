import { Sun, Moon, Monitor } from 'lucide-react';
import { useUIStore } from '@/services/store';
import { applyTheme, type ThemeMode } from '@/styles/theme';

interface ThemeToggleProps {
  className?: string;
  showLabels?: boolean;
}

const themeOptions: { mode: ThemeMode; icon: typeof Sun; label: string }[] = [
  { mode: 'light', icon: Sun, label: 'Light' },
  { mode: 'dark', icon: Moon, label: 'Dark' },
  { mode: 'system', icon: Monitor, label: 'System' },
];

export function ThemeToggle({ className = '', showLabels = true }: ThemeToggleProps) {
  const { theme, setTheme } = useUIStore();

  const handleThemeChange = (mode: ThemeMode) => {
    setTheme(mode);
    applyTheme(mode);
  };

  return (
    <div className={`flex items-center gap-1 ${className}`}>
      {themeOptions.map(({ mode, icon: Icon, label }) => {
        const isActive = theme === mode;

        return (
          <button
            key={mode}
            onClick={() => handleThemeChange(mode)}
            className={`
              inline-flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium
              transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500
              ${
                isActive
                  ? 'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300'
                  : 'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800'
              }
            `}
            title={label}
          >
            <Icon className="w-4 h-4" />
            {showLabels && <span>{label}</span>}
          </button>
        );
      })}
    </div>
  );
}

// Compact version for use in dropdowns
export function ThemeToggleCompact({ className = '' }: { className?: string }) {
  const { theme, setTheme } = useUIStore();

  const handleThemeChange = (mode: ThemeMode) => {
    setTheme(mode);
    applyTheme(mode);
  };

  const _currentIcon = theme === 'light' ? Sun : theme === 'dark' ? Moon : Monitor;

  return (
    <div className={`space-y-1 ${className}`}>
      <div className="px-3 py-1.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
        Theme
      </div>
      {themeOptions.map(({ mode, icon: Icon, label }) => {
        const isActive = theme === mode;

        return (
          <button
            key={mode}
            onClick={() => handleThemeChange(mode)}
            className={`
              w-full flex items-center gap-3 px-3 py-2 text-sm rounded-md
              transition-colors
              ${
                isActive
                  ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-700 dark:text-primary-300'
                  : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
              }
            `}
          >
            <Icon className="w-4 h-4" />
            <span>{label}</span>
            {isActive && (
              <svg className="w-4 h-4 ml-auto text-primary-500" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
              </svg>
            )}
          </button>
        );
      })}
    </div>
  );
}
