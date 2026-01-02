import { useCallback, useRef, useState, useEffect } from 'react';
import { API_BASE } from '@/services/api';

interface VideoCaptureOptions {
  captureInterval?: number; // Interval between captures in ms
  maxCaptures?: number; // Maximum number of captures
  quality?: number; // JPEG quality (0-1)
  enabled?: boolean; // Whether capture is enabled
}

interface CaptureResult {
  blob: Blob;
  timestamp: number;
  frameNumber: number;
}

interface UseVideoCaptureResult {
  isCapturing: boolean;
  frameCount: number;
  lastCapture: CaptureResult | null;
  startCapture: (videoElement: HTMLVideoElement) => void;
  stopCapture: () => void;
  captureFrame: () => Promise<Blob | null>;
  error: string | null;
}

export function useVideoCapture(
  options: VideoCaptureOptions = {}
): UseVideoCaptureResult {
  const {
    captureInterval = 5000, // 5 seconds default
    maxCaptures = 100,
    quality = 0.8,
    enabled = true,
  } = options;

  const [isCapturing, setIsCapturing] = useState(false);
  const [frameCount, setFrameCount] = useState(0);
  const [lastCapture, setLastCapture] = useState<CaptureResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const intervalRef = useRef<number | null>(null);
  const frameCountRef = useRef(0); // Ref for interval callback to avoid stale closure
  const performCaptureRef = useRef<() => Promise<void>>(); // Ref for latest capture function

  // Initialize canvas
  useEffect(() => {
    canvasRef.current = document.createElement('canvas');
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, []);

  const captureFrame = useCallback(async (): Promise<Blob | null> => {
    const video = videoRef.current;
    const canvas = canvasRef.current;

    if (!video || !canvas) {
      console.warn('[VideoCapture] captureFrame: video or canvas not available', { video: !!video, canvas: !!canvas });
      return null;
    }

    if (video.readyState < 2) {
      // Video not ready (HAVE_CURRENT_DATA or higher required)
      console.warn('[VideoCapture] captureFrame: video not ready, readyState:', video.readyState);
      return null;
    }

    if (video.videoWidth === 0 || video.videoHeight === 0) {
      console.warn('[VideoCapture] captureFrame: video has zero dimensions', {
        videoWidth: video.videoWidth,
        videoHeight: video.videoHeight
      });
      return null;
    }

    try {
      // Set canvas dimensions to match video
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;

      // Draw video frame to canvas
      const ctx = canvas.getContext('2d');
      if (!ctx) {
        throw new Error('Failed to get canvas context');
      }

      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      // Convert to blob
      return new Promise((resolve, reject) => {
        canvas.toBlob(
          (blob) => {
            if (blob) {
              resolve(blob);
            } else {
              reject(new Error('Failed to capture frame'));
            }
          },
          'image/jpeg',
          quality
        );
      });
    } catch (err) {
      console.error('Frame capture failed:', err);
      setError(err instanceof Error ? err.message : 'Capture failed');
      return null;
    }
  }, [quality]);

  // Define stopCapture first (no dependencies)
  const stopCapture = useCallback(() => {
    console.log('[VideoCapture] Stopping capture');
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setIsCapturing(false);
    videoRef.current = null;
  }, []);

  // performCapture uses stopCapture
  const performCapture = useCallback(async () => {
    // Use ref to avoid stale closure in setInterval
    const currentFrame = frameCountRef.current;

    if (currentFrame >= maxCaptures) {
      console.log('[VideoCapture] Max captures reached, stopping');
      stopCapture();
      return;
    }

    const blob = await captureFrame();
    if (blob) {
      const result: CaptureResult = {
        blob,
        timestamp: Date.now(),
        frameNumber: currentFrame,
      };
      console.log(`[VideoCapture] Captured frame ${currentFrame + 1}`);
      setLastCapture(result);
      frameCountRef.current = currentFrame + 1;
      setFrameCount(currentFrame + 1);
    } else {
      console.warn('[VideoCapture] Failed to capture frame (blob is null)');
    }
  }, [captureFrame, maxCaptures, stopCapture]);

  // Keep ref updated with latest performCapture
  performCaptureRef.current = performCapture;

  // startCapture uses performCapture via ref to avoid stale closures
  const startCapture = useCallback(
    (videoElement: HTMLVideoElement) => {
      if (!enabled || isCapturing) {
        console.log('[VideoCapture] startCapture called but skipped:', { enabled, isCapturing });
        return;
      }

      console.log('[VideoCapture] Starting capture');
      videoRef.current = videoElement;
      setIsCapturing(true);
      frameCountRef.current = 0; // Reset the ref
      setFrameCount(0);
      setError(null);

      // Initial capture - use ref to get latest function
      performCaptureRef.current?.();

      // Set up interval that calls via ref (always gets latest performCapture)
      intervalRef.current = window.setInterval(() => {
        performCaptureRef.current?.();
      }, captureInterval);
    },
    [enabled, isCapturing, captureInterval]
  );

  // Clean up on unmount
  useEffect(() => {
    return () => {
      stopCapture();
    };
  }, [stopCapture]);

  return {
    isCapturing,
    frameCount,
    lastCapture,
    startCapture,
    stopCapture,
    captureFrame,
    error,
  };
}

// Hook for sending captured frames to the backend
interface UseFrameUploadOptions {
  profileId: string;
  sessionId: string;
  onUploadComplete?: (snapshotId: string) => void;
  onUploadError?: (error: Error) => void;
}

export function useFrameUpload(options: UseFrameUploadOptions) {
  const { profileId, sessionId, onUploadComplete, onUploadError } = options;
  const [isUploading, setIsUploading] = useState(false);
  const [uploadCount, setUploadCount] = useState(0);
  const frameNumberRef = useRef(0);

  const uploadFrame = useCallback(
    async (blob: Blob): Promise<string | null> => {
      setIsUploading(true);

      try {
        const formData = new FormData();
        formData.append('frame', blob, `frame_${frameNumberRef.current}.jpg`);
        formData.append('frame_number', String(frameNumberRef.current));

        const response = await fetch(
          `${API_BASE}/profiles/${profileId}/sessions/${sessionId}/snapshot`,
          {
            method: 'POST',
            body: formData,
          }
        );

        if (!response.ok) {
          throw new Error('Failed to upload frame');
        }

        const data = await response.json();
        const snapshotId = data.snapshot_id;

        frameNumberRef.current += 1;
        setUploadCount((prev) => prev + 1);

        onUploadComplete?.(snapshotId);
        return snapshotId;
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Upload failed');
        onUploadError?.(error);
        return null;
      } finally {
        setIsUploading(false);
      }
    },
    [profileId, sessionId, onUploadComplete, onUploadError]
  );

  const reset = useCallback(() => {
    frameNumberRef.current = 0;
    setUploadCount(0);
  }, []);

  return {
    uploadFrame,
    isUploading,
    uploadCount,
    reset,
  };
}
