/**
 * Responsive design hooks and utilities (T156)
 */

import { useState, useEffect, useCallback } from 'react';

// Breakpoints matching Tailwind CSS defaults
export const breakpoints = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  '2xl': 1536,
} as const;

export type Breakpoint = keyof typeof breakpoints;

/**
 * Get current window dimensions
 */
export function useWindowSize() {
  const [size, setSize] = useState({
    width: typeof window !== 'undefined' ? window.innerWidth : 1024,
    height: typeof window !== 'undefined' ? window.innerHeight : 768,
  });

  useEffect(() => {
    const handleResize = () => {
      setSize({
        width: window.innerWidth,
        height: window.innerHeight,
      });
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return size;
}

/**
 * Check if viewport is at or above a breakpoint
 */
export function useBreakpoint(breakpoint: Breakpoint): boolean {
  const { width } = useWindowSize();
  return width >= breakpoints[breakpoint];
}

/**
 * Get current breakpoint name
 */
export function useCurrentBreakpoint(): Breakpoint | 'xs' {
  const { width } = useWindowSize();

  if (width >= breakpoints['2xl']) return '2xl';
  if (width >= breakpoints.xl) return 'xl';
  if (width >= breakpoints.lg) return 'lg';
  if (width >= breakpoints.md) return 'md';
  if (width >= breakpoints.sm) return 'sm';
  return 'xs';
}

/**
 * Check if device is mobile (< md breakpoint)
 */
export function useIsMobile(): boolean {
  return !useBreakpoint('md');
}

/**
 * Check if device is tablet (>= md and < lg)
 */
export function useIsTablet(): boolean {
  const { width } = useWindowSize();
  return width >= breakpoints.md && width < breakpoints.lg;
}

/**
 * Check if device is desktop (>= lg)
 */
export function useIsDesktop(): boolean {
  return useBreakpoint('lg');
}

/**
 * Media query hook
 */
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(() => {
    if (typeof window === 'undefined') return false;
    return window.matchMedia(query).matches;
  });

  useEffect(() => {
    const mediaQuery = window.matchMedia(query);
    setMatches(mediaQuery.matches);

    const handler = (event: MediaQueryListEvent) => {
      setMatches(event.matches);
    };

    mediaQuery.addEventListener('change', handler);
    return () => mediaQuery.removeEventListener('change', handler);
  }, [query]);

  return matches;
}

/**
 * Check for touch device
 */
export function useIsTouchDevice(): boolean {
  return useMediaQuery('(pointer: coarse)');
}

/**
 * Check for reduced motion preference
 */
export function usePrefersReducedMotion(): boolean {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}

/**
 * Orientation hook
 */
export function useOrientation(): 'portrait' | 'landscape' {
  const { width, height } = useWindowSize();
  return height > width ? 'portrait' : 'landscape';
}

/**
 * Responsive value based on breakpoint
 */
export function useResponsiveValue<T>(values: {
  xs?: T;
  sm?: T;
  md?: T;
  lg?: T;
  xl?: T;
  '2xl'?: T;
}): T | undefined {
  const breakpoint = useCurrentBreakpoint();

  // Find the appropriate value by checking from current breakpoint down
  const breakpointOrder: (Breakpoint | 'xs')[] = ['2xl', 'xl', 'lg', 'md', 'sm', 'xs'];
  const currentIndex = breakpointOrder.indexOf(breakpoint);

  for (let i = currentIndex; i < breakpointOrder.length; i++) {
    const bp = breakpointOrder[i];
    if (values[bp] !== undefined) {
      return values[bp];
    }
  }

  return undefined;
}

/**
 * Safe area insets for mobile devices (notches, etc.)
 */
export function useSafeAreaInsets() {
  const [insets, setInsets] = useState({
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
  });

  useEffect(() => {
    const computeInsets = () => {
      const style = getComputedStyle(document.documentElement);
      setInsets({
        top: parseInt(style.getPropertyValue('--sat') || '0', 10),
        right: parseInt(style.getPropertyValue('--sar') || '0', 10),
        bottom: parseInt(style.getPropertyValue('--sab') || '0', 10),
        left: parseInt(style.getPropertyValue('--sal') || '0', 10),
      });
    };

    computeInsets();
    window.addEventListener('resize', computeInsets);
    return () => window.removeEventListener('resize', computeInsets);
  }, []);

  return insets;
}

/**
 * Responsive container classes
 */
export const containerClasses = {
  // Full width on mobile, centered with max-width on larger screens
  default: 'w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8',
  // Narrower for content-focused pages
  narrow: 'w-full max-w-3xl mx-auto px-4 sm:px-6',
  // Wide for dashboards
  wide: 'w-full max-w-screen-2xl mx-auto px-4 sm:px-6 lg:px-8',
  // Full width with padding
  fluid: 'w-full px-4 sm:px-6 lg:px-8',
};

/**
 * Responsive grid classes
 */
export const gridClasses = {
  // Responsive grid that adjusts columns
  cards: 'grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 sm:gap-6',
  // Two column layout
  twoCol: 'grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6',
  // Sidebar layout
  sidebar: 'grid grid-cols-1 lg:grid-cols-[280px,1fr] gap-4 lg:gap-8',
  // Form layout
  form: 'grid grid-cols-1 gap-4 sm:gap-6',
};

/**
 * Responsive stack classes (vertical on mobile, horizontal on larger)
 */
export const stackClasses = {
  // Stack vertically on mobile, row on sm+
  smRow: 'flex flex-col sm:flex-row gap-4',
  // Stack vertically on mobile, row on md+
  mdRow: 'flex flex-col md:flex-row gap-4',
  // Stack vertically on mobile, row on lg+
  lgRow: 'flex flex-col lg:flex-row gap-4',
};

/**
 * Hide/show at breakpoints
 */
export const visibilityClasses = {
  // Hide on mobile
  hideMobile: 'hidden md:block',
  // Show only on mobile
  mobileOnly: 'block md:hidden',
  // Hide on desktop
  hideDesktop: 'block lg:hidden',
  // Show only on desktop
  desktopOnly: 'hidden lg:block',
};

/**
 * Responsive text sizes
 */
export const textClasses = {
  heading1: 'text-2xl sm:text-3xl lg:text-4xl font-bold',
  heading2: 'text-xl sm:text-2xl lg:text-3xl font-semibold',
  heading3: 'text-lg sm:text-xl font-semibold',
  body: 'text-sm sm:text-base',
  small: 'text-xs sm:text-sm',
};
