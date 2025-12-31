import { useEffect, useState, useRef, useCallback } from 'react';
import { Card } from '@/components/ui';

export interface MediaDevice {
  deviceId: string;
  label: string;
  kind: 'audioinput' | 'audiooutput' | 'videoinput';
}

export interface DeviceSelectorProps {
  audioInputId?: string;
  audioOutputId?: string;
  videoInputId?: string;
  onAudioInputChange?: (deviceId: string) => void;
  onAudioOutputChange?: (deviceId: string) => void;
  onVideoInputChange?: (deviceId: string) => void;
  showVideo?: boolean;
  showAudioOutput?: boolean;
}

export function DeviceSelector({
  audioInputId,
  audioOutputId,
  videoInputId,
  onAudioInputChange,
  onAudioOutputChange,
  onVideoInputChange,
  showVideo = true,
  showAudioOutput = true,
}: DeviceSelectorProps) {
  const [devices, setDevices] = useState<MediaDevice[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Mic test state
  const [isMicTesting, setIsMicTesting] = useState(false);
  const [micLevel, setMicLevel] = useState(0);
  const micTestRef = useRef<{
    stream: MediaStream | null;
    audioContext: AudioContext | null;
    animationId: number | null;
  }>({ stream: null, audioContext: null, animationId: null });

  // Speaker test state
  const [isSpeakerTesting, setIsSpeakerTesting] = useState(false);
  const speakerTestRef = useRef<{
    audioContext: AudioContext | null;
    oscillator: OscillatorNode | null;
  }>({ audioContext: null, oscillator: null });

  useEffect(() => {
    loadDevices();
  }, []);

  async function loadDevices() {
    try {
      setIsLoading(true);
      setError(null);

      // Request permissions first
      await navigator.mediaDevices.getUserMedia({ audio: true, video: showVideo });

      const deviceList = await navigator.mediaDevices.enumerateDevices();
      const mediaDevices: MediaDevice[] = deviceList
        .filter((d) => d.kind.includes('audio') || d.kind === 'videoinput')
        .map((d) => ({
          deviceId: d.deviceId,
          label: d.label || `${d.kind} (${d.deviceId.slice(0, 8)}...)`,
          kind: d.kind as MediaDevice['kind'],
        }));

      setDevices(mediaDevices);

      // Set defaults if not already set
      if (!audioInputId && onAudioInputChange) {
        const defaultMic = mediaDevices.find((d) => d.kind === 'audioinput');
        if (defaultMic) onAudioInputChange(defaultMic.deviceId);
      }

      if (showVideo && !videoInputId && onVideoInputChange) {
        const defaultCam = mediaDevices.find((d) => d.kind === 'videoinput');
        if (defaultCam) onVideoInputChange(defaultCam.deviceId);
      }

      if (showAudioOutput && !audioOutputId && onAudioOutputChange) {
        const defaultSpeaker = mediaDevices.find((d) => d.kind === 'audiooutput');
        if (defaultSpeaker) onAudioOutputChange(defaultSpeaker.deviceId);
      }
    } catch (err) {
      setError('Could not access media devices. Please grant permission.');
      console.error('Device enumeration error:', err);
    } finally {
      setIsLoading(false);
    }
  }

  // Microphone test - shows live audio level
  const startMicTest = useCallback(async (deviceId: string) => {
    // Stop any existing test
    stopMicTest();

    try {
      setIsMicTesting(true);

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { deviceId: { exact: deviceId } },
      });

      const audioContext = new AudioContext();
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 256;
      const source = audioContext.createMediaStreamSource(stream);
      source.connect(analyser);

      const dataArray = new Uint8Array(analyser.frequencyBinCount);

      micTestRef.current = { stream, audioContext, animationId: null };

      const updateLevel = () => {
        analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
          sum += dataArray[i];
        }
        const average = sum / dataArray.length;
        setMicLevel(average / 255);

        micTestRef.current.animationId = requestAnimationFrame(updateLevel);
      };

      updateLevel();

      // Auto-stop after 5 seconds
      setTimeout(() => {
        stopMicTest();
      }, 5000);
    } catch (err) {
      console.error('Microphone test error:', err);
      setIsMicTesting(false);
    }
  }, []);

  const stopMicTest = useCallback(() => {
    const { stream, audioContext, animationId } = micTestRef.current;

    if (animationId) {
      cancelAnimationFrame(animationId);
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
    if (audioContext) {
      audioContext.close();
    }

    micTestRef.current = { stream: null, audioContext: null, animationId: null };
    setIsMicTesting(false);
    setMicLevel(0);
  }, []);

  // Speaker test - plays a test tone
  const startSpeakerTest = useCallback(async (deviceId: string) => {
    // Stop any existing test
    stopSpeakerTest();

    try {
      setIsSpeakerTesting(true);

      const audioContext = new AudioContext();

      // Try to set the output device (if supported)
      if ('setSinkId' in audioContext) {
        try {
          await (audioContext as AudioContext & { setSinkId: (id: string) => Promise<void> }).setSinkId(deviceId);
        } catch (e) {
          console.warn('Could not set audio output device:', e);
        }
      }

      // Create oscillator for test tone
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();

      oscillator.type = 'sine';
      oscillator.frequency.setValueAtTime(440, audioContext.currentTime); // A4 note

      // Ramp up and down for pleasant sound
      gainNode.gain.setValueAtTime(0, audioContext.currentTime);
      gainNode.gain.linearRampToValueAtTime(0.3, audioContext.currentTime + 0.1);
      gainNode.gain.linearRampToValueAtTime(0.3, audioContext.currentTime + 0.4);
      gainNode.gain.linearRampToValueAtTime(0, audioContext.currentTime + 0.5);

      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);

      oscillator.start(audioContext.currentTime);
      oscillator.stop(audioContext.currentTime + 0.5);

      speakerTestRef.current = { audioContext, oscillator };

      // Play three beeps
      setTimeout(() => {
        if (speakerTestRef.current.audioContext) {
          playBeep(speakerTestRef.current.audioContext, 523.25); // C5
        }
      }, 600);

      setTimeout(() => {
        if (speakerTestRef.current.audioContext) {
          playBeep(speakerTestRef.current.audioContext, 659.25); // E5
        }
      }, 1200);

      // Clean up after test
      setTimeout(() => {
        stopSpeakerTest();
      }, 2000);
    } catch (err) {
      console.error('Speaker test error:', err);
      setIsSpeakerTesting(false);
    }
  }, []);

  const playBeep = (audioContext: AudioContext, frequency: number) => {
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();

    oscillator.type = 'sine';
    oscillator.frequency.setValueAtTime(frequency, audioContext.currentTime);

    gainNode.gain.setValueAtTime(0, audioContext.currentTime);
    gainNode.gain.linearRampToValueAtTime(0.3, audioContext.currentTime + 0.1);
    gainNode.gain.linearRampToValueAtTime(0.3, audioContext.currentTime + 0.3);
    gainNode.gain.linearRampToValueAtTime(0, audioContext.currentTime + 0.4);

    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);

    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.4);
  };

  const stopSpeakerTest = useCallback(() => {
    const { audioContext } = speakerTestRef.current;

    if (audioContext) {
      audioContext.close();
    }

    speakerTestRef.current = { audioContext: null, oscillator: null };
    setIsSpeakerTesting(false);
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopMicTest();
      stopSpeakerTest();
    };
  }, [stopMicTest, stopSpeakerTest]);

  const audioInputs = devices.filter((d) => d.kind === 'audioinput');
  const audioOutputs = devices.filter((d) => d.kind === 'audiooutput');
  const videoInputs = devices.filter((d) => d.kind === 'videoinput');

  // Truncate long device labels for cleaner dropdown
  const truncateLabel = (label: string, maxLength: number = 40) => {
    if (label.length <= maxLength) return label;
    return label.slice(0, maxLength - 3) + '...';
  };

  if (isLoading) {
    return <DeviceSelectorSkeleton />;
  }

  if (error) {
    return (
      <Card padding="md" className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
        <div className="flex items-start gap-3">
          <svg
            className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5"
            fill="currentColor"
            viewBox="0 0 20 20"
          >
            <path
              fillRule="evenodd"
              d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
              clipRule="evenodd"
            />
          </svg>
          <div>
            <p className="text-sm font-medium text-red-800 dark:text-red-200">
              {error}
            </p>
            <button
              onClick={loadDevices}
              className="mt-2 text-sm text-red-600 dark:text-red-400 underline"
            >
              Try again
            </button>
          </div>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <h3 className="text-lg font-medium text-gray-900 dark:text-white">
        Audio & Video Settings
      </h3>

      {/* Microphone Selection */}
      <div className="space-y-2">
        <label className="flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-300">
          <MicrophoneIcon />
          Microphone
        </label>
        <div className="flex gap-2">
          <select
            value={audioInputId || ''}
            onChange={(e) => onAudioInputChange?.(e.target.value)}
            className="flex-1 min-w-0 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            {audioInputs.length === 0 ? (
              <option value="">No microphones found</option>
            ) : (
              audioInputs.map((device) => (
                <option key={device.deviceId} value={device.deviceId}>
                  {truncateLabel(device.label)}
                </option>
              ))
            )}
          </select>
          {audioInputId && (
            <button
              onClick={() => isMicTesting ? stopMicTest() : startMicTest(audioInputId)}
              className={`px-3 py-2 text-sm font-medium border rounded-lg transition-colors flex-shrink-0 ${
                isMicTesting
                  ? 'border-red-300 bg-red-50 text-red-700 hover:bg-red-100 dark:border-red-600 dark:bg-red-900/20 dark:text-red-400'
                  : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-300 dark:hover:bg-gray-600'
              }`}
            >
              {isMicTesting ? 'Stop' : 'Test'}
            </button>
          )}
        </div>

        {/* Mic level meter */}
        {isMicTesting && (
          <div className="mt-2 space-y-1">
            <div className="flex items-center gap-2">
              <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-75 ${
                    micLevel > 0.7 ? 'bg-red-500' : micLevel > 0.4 ? 'bg-yellow-500' : 'bg-green-500'
                  }`}
                  style={{ width: `${micLevel * 100}%` }}
                />
              </div>
              <span className="text-xs text-gray-500 dark:text-gray-400 w-8">
                {Math.round(micLevel * 100)}%
              </span>
            </div>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Speak into your microphone to test. Stops automatically in 5 seconds.
            </p>
          </div>
        )}
      </div>

      {/* Speaker Selection */}
      {showAudioOutput && audioOutputs.length > 0 && (
        <div className="space-y-2">
          <label className="flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-300">
            <SpeakerIcon />
            Speaker
          </label>
          <div className="flex gap-2">
            <select
              value={audioOutputId || ''}
              onChange={(e) => onAudioOutputChange?.(e.target.value)}
              className="flex-1 min-w-0 px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            >
              {audioOutputs.map((device) => (
                <option key={device.deviceId} value={device.deviceId}>
                  {truncateLabel(device.label)}
                </option>
              ))}
            </select>
            {audioOutputId && (
              <button
                onClick={() => isSpeakerTesting ? stopSpeakerTest() : startSpeakerTest(audioOutputId)}
                disabled={isSpeakerTesting}
                className={`px-3 py-2 text-sm font-medium border rounded-lg transition-colors flex-shrink-0 ${
                  isSpeakerTesting
                    ? 'border-primary-300 bg-primary-50 text-primary-700 dark:border-primary-600 dark:bg-primary-900/20 dark:text-primary-400'
                    : 'border-gray-300 bg-white text-gray-700 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-300 dark:hover:bg-gray-600'
                }`}
              >
                {isSpeakerTesting ? (
                  <span className="flex items-center gap-1">
                    <span className="animate-pulse">🔊</span>
                    Playing...
                  </span>
                ) : (
                  'Test'
                )}
              </button>
            )}
          </div>
          {isSpeakerTesting && (
            <p className="text-xs text-gray-500 dark:text-gray-400">
              You should hear three test tones...
            </p>
          )}
        </div>
      )}

      {/* Camera Selection */}
      {showVideo && (
        <div className="space-y-2">
          <label className="flex items-center gap-2 text-sm font-medium text-gray-700 dark:text-gray-300">
            <CameraIcon />
            Camera
          </label>
          <select
            value={videoInputId || ''}
            onChange={(e) => onVideoInputChange?.(e.target.value)}
            className="w-full max-w-[calc(100%-60px)] px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          >
            {videoInputs.length === 0 ? (
              <option value="">No cameras found</option>
            ) : (
              videoInputs.map((device) => (
                <option key={device.deviceId} value={device.deviceId}>
                  {truncateLabel(device.label)}
                </option>
              ))
            )}
          </select>
        </div>
      )}
    </div>
  );
}

function DeviceSelectorSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-48" />
      {Array.from({ length: 3 }).map((_, i) => (
        <div key={i} className="space-y-2">
          <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-24" />
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded" />
        </div>
      ))}
    </div>
  );
}

function MicrophoneIcon() {
  return (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
      />
    </svg>
  );
}

function SpeakerIcon() {
  return (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z"
      />
    </svg>
  );
}

function CameraIcon() {
  return (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"
      />
    </svg>
  );
}
