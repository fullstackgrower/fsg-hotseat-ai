/**
 * Infinite scroll hook using Intersection Observer (T159)
 */

import { useEffect, useRef, useCallback, useState } from 'react';

export interface UseInfiniteScrollOptions {
  /** Threshold for triggering load (0-1, where 1 = fully visible) */
  threshold?: number;
  /** Root margin for intersection observer */
  rootMargin?: string;
  /** Whether infinite scroll is enabled */
  enabled?: boolean;
  /** Whether there are more items to load */
  hasMore: boolean;
  /** Whether currently loading */
  isLoading: boolean;
  /** Callback when sentinel becomes visible */
  onLoadMore: () => void;
}

export interface UseInfiniteScrollReturn {
  /** Ref to attach to the sentinel element */
  sentinelRef: React.RefObject<HTMLDivElement>;
  /** Whether the sentinel is currently visible */
  isIntersecting: boolean;
}

export function useInfiniteScroll({
  threshold = 0.1,
  rootMargin = '100px',
  enabled = true,
  hasMore,
  isLoading,
  onLoadMore,
}: UseInfiniteScrollOptions): UseInfiniteScrollReturn {
  const sentinelRef = useRef<HTMLDivElement>(null);
  const [isIntersecting, setIsIntersecting] = useState(false);
  const observerRef = useRef<IntersectionObserver | null>(null);

  const handleIntersect = useCallback(
    (entries: IntersectionObserverEntry[]) => {
      const [entry] = entries;
      setIsIntersecting(entry.isIntersecting);

      if (entry.isIntersecting && hasMore && !isLoading && enabled) {
        onLoadMore();
      }
    },
    [hasMore, isLoading, enabled, onLoadMore]
  );

  useEffect(() => {
    const sentinel = sentinelRef.current;
    if (!sentinel || !enabled) return;

    // Disconnect previous observer
    if (observerRef.current) {
      observerRef.current.disconnect();
    }

    // Create new observer
    observerRef.current = new IntersectionObserver(handleIntersect, {
      threshold,
      rootMargin,
    });

    observerRef.current.observe(sentinel);

    return () => {
      if (observerRef.current) {
        observerRef.current.disconnect();
      }
    };
  }, [handleIntersect, threshold, rootMargin, enabled]);

  return {
    sentinelRef,
    isIntersecting,
  };
}

/**
 * Component to render at the end of a list for infinite scroll
 */
export interface InfiniteScrollSentinelProps {
  sentinelRef: React.RefObject<HTMLDivElement>;
  isLoading: boolean;
  hasMore: boolean;
  loadingComponent?: React.ReactNode;
  endComponent?: React.ReactNode;
}

export function InfiniteScrollSentinel({
  sentinelRef,
  isLoading,
  hasMore,
  loadingComponent,
  endComponent,
}: InfiniteScrollSentinelProps) {
  return (
    <div ref={sentinelRef} className="py-4">
      {isLoading && (loadingComponent || <DefaultLoadingSpinner />)}
      {!hasMore && !isLoading && (endComponent || <DefaultEndMessage />)}
    </div>
  );
}

function DefaultLoadingSpinner() {
  return (
    <div className="flex justify-center items-center gap-2 text-gray-500 dark:text-gray-400">
      <svg
        className="w-5 h-5 animate-spin"
        fill="none"
        viewBox="0 0 24 24"
      >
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
          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
        />
      </svg>
      <span>Loading more...</span>
    </div>
  );
}

function DefaultEndMessage() {
  return (
    <p className="text-center text-sm text-gray-500 dark:text-gray-400">
      No more items to load
    </p>
  );
}

/**
 * Lazy image loading hook
 */
export function useLazyImage(src: string): {
  imgRef: React.RefObject<HTMLImageElement>;
  isLoaded: boolean;
  error: boolean;
} {
  const imgRef = useRef<HTMLImageElement>(null);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    const img = imgRef.current;
    if (!img) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const [entry] = entries;
        if (entry.isIntersecting) {
          img.src = src;
          observer.disconnect();
        }
      },
      { rootMargin: '50px' }
    );

    observer.observe(img);

    const handleLoad = () => setIsLoaded(true);
    const handleError = () => setError(true);

    img.addEventListener('load', handleLoad);
    img.addEventListener('error', handleError);

    return () => {
      observer.disconnect();
      img.removeEventListener('load', handleLoad);
      img.removeEventListener('error', handleError);
    };
  }, [src]);

  return { imgRef, isLoaded, error };
}

/**
 * Debounce hook for scroll handlers
 */
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(timer);
    };
  }, [value, delay]);

  return debouncedValue;
}
