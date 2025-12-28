import { type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';

export interface PageContainerProps {
  children: ReactNode;
  title?: string;
  subtitle?: string;
  backTo?: string;
  backLabel?: string;
  actions?: ReactNode;
  footerActions?: ReactNode;
  maxWidth?: 'sm' | 'md' | 'lg' | 'xl' | '2xl' | '3xl' | '4xl' | '6xl' | 'full';
  padding?: boolean;
}

const maxWidthStyles = {
  sm: 'max-w-sm',
  md: 'max-w-md',
  lg: 'max-w-lg',
  xl: 'max-w-xl',
  '2xl': 'max-w-2xl',
  '3xl': 'max-w-3xl',
  '4xl': 'max-w-4xl',
  '6xl': 'max-w-6xl',
  full: 'max-w-full',
};

export function PageContainer({
  children,
  title,
  subtitle,
  backTo,
  backLabel = 'Back',
  actions,
  footerActions,
  maxWidth = '4xl',
  padding = true,
}: PageContainerProps) {
  const navigate = useNavigate();

  return (
    <div>
      <div
        className={`
          mx-auto
          ${maxWidthStyles[maxWidth]}
          ${padding ? 'py-8 px-4' : ''}
        `}
      >
        {/* Header */}
        {(title || actions) && (
          <header className="flex items-center justify-between mb-8">
            <div>
              {title && (
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                  {title}
                </h1>
              )}
              {subtitle && (
                <p className="mt-1 text-gray-500 dark:text-gray-400">{subtitle}</p>
              )}
            </div>
            {actions && <div className="flex items-center gap-4">{actions}</div>}
          </header>
        )}

        {/* Content */}
        {children}

        {/* Footer Actions - Back button + other actions on single row */}
        {(backTo || footerActions) && (
          <footer className="flex items-center justify-between mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
            {backTo ? (
              <button
                onClick={() => navigate(backTo)}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 rounded-lg transition-colors border border-gray-300 dark:border-gray-600"
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M10 19l-7-7m0 0l7-7m-7 7h18"
                  />
                </svg>
                {backLabel}
              </button>
            ) : (
              <div />
            )}
            {footerActions && (
              <div className="flex items-center gap-3">{footerActions}</div>
            )}
          </footer>
        )}
      </div>
    </div>
  );
}

export interface PageSectionProps {
  children: ReactNode;
  title?: string;
  description?: string;
  className?: string;
}

export function PageSection({
  children,
  title,
  description,
  className = '',
}: PageSectionProps) {
  return (
    <section className={`mb-8 ${className}`}>
      {(title || description) && (
        <div className="mb-4">
          {title && (
            <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
              {title}
            </h2>
          )}
          {description && (
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {description}
            </p>
          )}
        </div>
      )}
      {children}
    </section>
  );
}
