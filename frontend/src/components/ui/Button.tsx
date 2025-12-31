import { forwardRef, type ButtonHTMLAttributes, type ReactElement } from 'react';
import type { LucideProps } from 'lucide-react';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
  size?: 'sm' | 'md' | 'lg';
  isLoading?: boolean;
  leftIcon?: ReactElement<LucideProps> | React.ReactNode;
  rightIcon?: ReactElement<LucideProps> | React.ReactNode;
  iconOnly?: boolean;
}

const variantStyles = {
  primary:
    'bg-primary-500 hover:bg-primary-600 text-white disabled:bg-gray-400 dark:disabled:bg-gray-600',
  secondary:
    'bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 text-gray-900 dark:text-white border border-gray-200 dark:border-gray-600',
  ghost:
    'bg-transparent hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-700 dark:text-gray-300',
  danger:
    'bg-red-500 hover:bg-red-600 text-white disabled:bg-gray-400',
};

const sizeStyles = {
  sm: 'px-3 py-1.5 text-sm',
  md: 'px-4 py-2 text-base',
  lg: 'px-6 py-3 text-lg',
};

const iconOnlySizeStyles = {
  sm: 'p-1.5',
  md: 'p-2',
  lg: 'p-3',
};

const iconSizeStyles = {
  sm: 'w-4 h-4',
  md: 'w-5 h-5',
  lg: 'w-6 h-6',
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      isLoading = false,
      leftIcon,
      rightIcon,
      iconOnly = false,
      className = '',
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const iconClassName = iconSizeStyles[size];

    // Clone icon with proper sizing
    const renderIcon = (icon: React.ReactNode) => {
      if (!icon) return null;
      if (typeof icon === 'object' && 'type' in (icon as ReactElement)) {
        const iconElement = icon as ReactElement;
        return (
          <span className={iconClassName}>
            {iconElement}
          </span>
        );
      }
      return icon;
    };

    return (
      <button
        ref={ref}
        disabled={disabled || isLoading}
        className={`
          inline-flex items-center justify-center gap-2
          font-medium rounded-lg transition-colors
          focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 dark:focus:ring-offset-gray-900
          disabled:cursor-not-allowed disabled:opacity-60
          ${variantStyles[variant]}
          ${iconOnly ? iconOnlySizeStyles[size] : sizeStyles[size]}
          ${className}
        `}
        {...props}
      >
        {isLoading ? (
          <span className={`animate-spin border-2 border-current border-t-transparent rounded-full ${iconClassName}`} />
        ) : (
          renderIcon(leftIcon)
        )}
        {!iconOnly && children}
        {!isLoading && renderIcon(rightIcon)}
      </button>
    );
  }
);

Button.displayName = 'Button';
