import { useState, useCallback } from 'react';
import { Button, Card } from '@/components/ui';

interface JobDescriptionInputProps {
  onSubmit: (text: string) => Promise<void>;
  isLoading?: boolean;
  initialValue?: string;
  onClear?: () => void;
}

export function JobDescriptionInput({
  onSubmit,
  isLoading = false,
  initialValue = '',
  onClear,
}: JobDescriptionInputProps) {
  const [text, setText] = useState(initialValue);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = useCallback(async () => {
    if (text.trim().length < 50) {
      setError('Please enter a more detailed job description (at least 50 characters)');
      return;
    }
    setError(null);
    try {
      await onSubmit(text.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to analyze job description');
    }
  }, [text, onSubmit]);

  const handleClear = useCallback(() => {
    setText('');
    setError(null);
    onClear?.();
  }, [onClear]);

  const handlePaste = useCallback(async () => {
    try {
      const clipboardText = await navigator.clipboard.readText();
      setText(clipboardText);
      setError(null);
    } catch (err) {
      setError('Unable to paste from clipboard');
    }
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">
          Job Description
        </h3>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={handlePaste}
          >
            Paste from clipboard
          </Button>
          {text && (
            <Button
              variant="secondary"
              size="sm"
              onClick={handleClear}
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      <p className="text-sm text-gray-500 dark:text-gray-400">
        Paste the job description to get tailored interview questions based on the requirements.
      </p>

      <div className="relative">
        <textarea
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setError(null);
          }}
          placeholder="Paste the job description here...

Example:
Senior Software Engineer
We are looking for an experienced software engineer to join our team. You will be responsible for designing and implementing scalable systems..."
          rows={8}
          className={`
            w-full px-4 py-3 border rounded-lg resize-none
            bg-white dark:bg-gray-800
            text-gray-900 dark:text-white
            placeholder-gray-400 dark:placeholder-gray-500
            focus:outline-none focus:ring-2 focus:ring-primary-500
            ${error ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'}
          `}
          disabled={isLoading}
        />

        {/* Character count */}
        <div className="absolute bottom-2 right-2 text-xs text-gray-400">
          {text.length} characters
        </div>
      </div>

      {error && (
        <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
      )}

      <div className="flex justify-end">
        <Button
          onClick={handleSubmit}
          disabled={text.trim().length < 10 || isLoading}
          isLoading={isLoading}
        >
          {isLoading ? 'Analyzing...' : 'Analyze Job Description'}
        </Button>
      </div>
    </div>
  );
}

// Skeleton loader for the component
export function JobDescriptionInputSkeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-1/4" />
      <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-3/4" />
      <div className="h-48 bg-gray-200 dark:bg-gray-700 rounded" />
      <div className="flex justify-end">
        <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded w-40" />
      </div>
    </div>
  );
}
