import { useState, useCallback, useRef } from 'react';
import { Button, Card, Spinner } from '@/components/ui';

interface ResumeData {
  name?: string;
  email?: string;
  extracted_skills: string[];
}

interface ResumeUploadProps {
  onUpload: (file: File) => Promise<ResumeData>;
  onTextSubmit?: (text: string) => Promise<ResumeData>;
  isLoading?: boolean;
  uploadedData?: ResumeData | null;
  onClear?: () => void;
}

export function ResumeUpload({
  onUpload,
  onTextSubmit,
  isLoading = false,
  uploadedData,
  onClear,
}: ResumeUploadProps) {
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'upload' | 'paste'>('upload');
  const [pasteText, setPasteText] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback(
    async (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);

      const file = e.dataTransfer.files?.[0];
      if (file) {
        await processFile(file);
      }
    },
    [onUpload]
  );

  const processFile = async (file: File) => {
    // Validate file type
    const allowedTypes = ['text/plain', 'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
    if (!allowedTypes.includes(file.type) && !file.name.endsWith('.txt')) {
      setError('Please upload a text file (.txt), PDF, or Word document');
      return;
    }

    // Validate file size (max 5MB)
    if (file.size > 5 * 1024 * 1024) {
      setError('File size must be less than 5MB');
      return;
    }

    setError(null);
    try {
      await onUpload(file);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process resume');
    }
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await processFile(file);
    }
  };

  const handleTextSubmit = async () => {
    if (!onTextSubmit || pasteText.trim().length < 100) {
      setError('Please enter more resume content (at least 100 characters)');
      return;
    }

    setError(null);
    try {
      await onTextSubmit(pasteText.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to parse resume');
    }
  };

  const handleClear = () => {
    setPasteText('');
    setError(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
    onClear?.();
  };

  // Show uploaded state
  if (uploadedData) {
    return (
      <Card className="p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-medium text-gray-900 dark:text-white">
            Resume Uploaded
          </h3>
          <Button
            variant="secondary"
            size="sm"
            onClick={handleClear}
          >
            Remove
          </Button>
        </div>

        <div className="space-y-2">
          {uploadedData.name && (
            <p className="text-sm text-gray-600 dark:text-gray-300">
              <span className="font-medium">Name:</span> {uploadedData.name}
            </p>
          )}
          {uploadedData.email && (
            <p className="text-sm text-gray-600 dark:text-gray-300">
              <span className="font-medium">Email:</span> {uploadedData.email}
            </p>
          )}
          {uploadedData.extracted_skills.length > 0 && (
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-300 mb-1">
                Extracted Skills:
              </p>
              <div className="flex flex-wrap gap-1">
                {uploadedData.extracted_skills.slice(0, 8).map((skill) => (
                  <span
                    key={skill}
                    className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300"
                  >
                    {skill}
                  </span>
                ))}
                {uploadedData.extracted_skills.length > 8 && (
                  <span className="text-xs text-gray-500">
                    +{uploadedData.extracted_skills.length - 8} more
                  </span>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="mt-3 flex items-center text-sm text-green-600 dark:text-green-400">
          <svg className="w-4 h-4 mr-1" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
          </svg>
          Resume parsed successfully
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">
          Resume (Optional)
        </h3>
        <div className="flex items-center rounded-lg border border-gray-300 dark:border-gray-600 overflow-hidden">
          <button
            type="button"
            onClick={() => setMode('upload')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors ${
              mode === 'upload'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'
            }`}
          >
            Upload File
          </button>
          <button
            type="button"
            onClick={() => setMode('paste')}
            className={`px-3 py-1.5 text-sm font-medium transition-colors border-l border-gray-300 dark:border-gray-600 ${
              mode === 'paste'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700'
            }`}
          >
            Paste Text
          </button>
        </div>
      </div>

      <p className="text-sm text-gray-500 dark:text-gray-400">
        Upload your resume to get personalized questions based on your experience.
      </p>

      {mode === 'upload' ? (
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`
            relative border-2 border-dashed rounded-lg p-6 text-center transition-colors
            ${dragActive
              ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
              : 'border-gray-300 dark:border-gray-600 hover:border-gray-400'
            }
            ${isLoading ? 'opacity-50 pointer-events-none' : ''}
          `}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".txt,.pdf,.doc,.docx"
            onChange={handleFileSelect}
            className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            disabled={isLoading}
          />

          {isLoading ? (
            <div className="flex flex-col items-center">
              <Spinner size="md" />
              <p className="mt-2 text-sm text-gray-500">Processing resume...</p>
            </div>
          ) : (
            <>
              <svg
                className="mx-auto h-12 w-12 text-gray-400"
                stroke="currentColor"
                fill="none"
                viewBox="0 0 48 48"
              >
                <path
                  d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                  strokeWidth={2}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
                <span className="font-medium text-primary-600 dark:text-primary-400">
                  Click to upload
                </span>{' '}
                or drag and drop
              </p>
              <p className="mt-1 text-xs text-gray-500">
                TXT, PDF, DOC up to 5MB
              </p>
            </>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          <textarea
            value={pasteText}
            onChange={(e) => {
              setPasteText(e.target.value);
              setError(null);
            }}
            placeholder="Paste your resume text here..."
            rows={6}
            className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg resize-none bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-primary-500"
            disabled={isLoading}
          />
          <div className="flex justify-end">
            <Button
              onClick={handleTextSubmit}
              disabled={pasteText.trim().length < 50 || isLoading}
              isLoading={isLoading}
              size="sm"
            >
              Parse Resume
            </Button>
          </div>
        </div>
      )}

      {error && (
        <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
      )}
    </div>
  );
}
