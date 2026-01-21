import { useRef, useEffect, useState } from 'react';

export interface VideoFeedProps {
  deviceId?: string;
  isActive?: boolean;
  isMirrored?: boolean;
  showOverlay?: boolean;
  userName?: string;
  onStreamReady?: (stream: MediaStream) => void;
  onVideoReady?: (video: HTMLVideoElement) => void;
  onError?: (error: Error) => void;
  className?: string;
}

export function VideoFeed({
  deviceId,
  isActive = true,
  isMirrored = true,
  showOverlay = true,
  userName,
  onStreamReady,
  onVideoReady,
  onError,
  className = '',
}: VideoFeedProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!isActive) {
      stopStream();
      return;
    }

    startStream();

    return () => {
      stopStream();
    };
  }, [deviceId, isActive]);

  async function startStream() {
    try {
      setIsLoading(true);
      setError(null);

      const constraints: MediaStreamConstraints = {
        video: deviceId
          ? { deviceId: { exact: deviceId } }
          : { facingMode: 'user' },
      };

      const mediaStream = await navigator.mediaDevices.getUserMedia(constraints);
      setStream(mediaStream);

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }

      onStreamReady?.(mediaStream);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to access camera';
      setError(errorMessage);
      onError?.(err instanceof Error ? err : new Error(errorMessage));
    } finally {
      setIsLoading(false);
    }
  }

  function stopStream() {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }

  if (error) {
    return (
      <div
        className={`
          flex items-center justify-center
          bg-gray-900 rounded-lg
          ${className}
        `}
      >
        <div className="text-center p-6">
          <CameraOffIcon className="w-12 h-12 mx-auto text-gray-500 mb-3" />
          <p className="text-gray-400 text-sm">{error}</p>
          <button
            onClick={startStream}
            className="mt-3 px-4 py-2 bg-primary-500 hover:bg-primary-600 text-white text-sm rounded-lg transition-colors"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`relative overflow-hidden rounded-lg bg-gray-900 ${className}`}>
      {isLoading && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-900">
          <div className="animate-spin rounded-full h-10 w-10 border-2 border-primary-500 border-t-transparent" />
        </div>
      )}

      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className={`
          w-full h-full object-cover
          ${isMirrored ? 'scale-x-[-1]' : ''}
          ${isLoading ? 'opacity-0' : 'opacity-100'}
          transition-opacity duration-300
        `}
        onLoadedData={() => {
          setIsLoading(false);
          if (videoRef.current) {
            onVideoReady?.(videoRef.current);
          }
        }}
      />

      {/* Overlay elements */}
      {showOverlay && !isLoading && (
        <>
          {/* Corner frame */}
          <div className="absolute inset-0 pointer-events-none">
            <CornerFrame />
          </div>

          {/* Recording indicator */}
          {isActive && (
            <div className="absolute top-3 left-3 flex items-center gap-2 bg-black/40 px-2 py-1 rounded">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500"></span>
              </span>
              <span className="text-[10px] text-white font-medium tracking-wide">YOUR LIVE VIDEO</span>
            </div>
          )}

          {/* User name */}
          {userName && (
            <div className="absolute bottom-3 right-3 bg-black/40 px-2 py-1 rounded">
              <span className="text-xs text-white font-medium">{userName}</span>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function CornerFrame() {
  return (
    <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
      {/* Top left corner */}
      <path
        d="M0 10 L0 0 L10 0"
        fill="none"
        stroke="white"
        strokeWidth="0.5"
        strokeOpacity="0.5"
      />
      {/* Top right corner */}
      <path
        d="M90 0 L100 0 L100 10"
        fill="none"
        stroke="white"
        strokeWidth="0.5"
        strokeOpacity="0.5"
      />
      {/* Bottom left corner */}
      <path
        d="M0 90 L0 100 L10 100"
        fill="none"
        stroke="white"
        strokeWidth="0.5"
        strokeOpacity="0.5"
      />
      {/* Bottom right corner */}
      <path
        d="M90 100 L100 100 L100 90"
        fill="none"
        stroke="white"
        strokeWidth="0.5"
        strokeOpacity="0.5"
      />
    </svg>
  );
}

function CameraOffIcon({ className }: { className?: string }) {
  return (
    <svg className={className} fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"
      />
    </svg>
  );
}

export interface VideoPreviewProps {
  stream: MediaStream | null;
  isMirrored?: boolean;
  className?: string;
}

export function VideoPreview({ stream, isMirrored = true, className = '' }: VideoPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
    }
  }, [stream]);

  if (!stream) {
    return (
      <div className={`flex items-center justify-center bg-gray-900 rounded-lg ${className}`}>
        <CameraOffIcon className="w-8 h-8 text-gray-500" />
      </div>
    );
  }

  return (
    <video
      ref={videoRef}
      autoPlay
      playsInline
      muted
      className={`
        rounded-lg bg-gray-900 object-cover
        ${isMirrored ? 'scale-x-[-1]' : ''}
        ${className}
      `}
    />
  );
}
