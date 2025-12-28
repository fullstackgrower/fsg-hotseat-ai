import { useState, useRef, useCallback, useEffect } from 'react';

export interface UseAudioRecordingOptions {
  deviceId?: string;
  sampleRate?: number;
  channelCount?: number;
  chunkInterval?: number; // ms
  bufferSize?: number; // optimized buffer size for streaming
  onChunk?: (chunk: ArrayBuffer) => void;
  onError?: (error: Error) => void;
  onDeviceDisconnected?: () => void;
  onDeviceReconnected?: () => void;
}

export interface AudioLevel {
  current: number;
  peak: number;
  average: number;
}

export interface UseAudioRecordingReturn {
  isRecording: boolean;
  isPaused: boolean;
  isDeviceConnected: boolean;
  audioLevel: AudioLevel;
  duration: number;
  start: () => Promise<void>;
  stop: () => Promise<Blob | null>;
  pause: () => void;
  resume: () => void;
  getStream: () => MediaStream | null;
  reconnect: () => Promise<void>;
}

export function useAudioRecording(
  options: UseAudioRecordingOptions = {}
): UseAudioRecordingReturn {
  const {
    deviceId,
    sampleRate = 16000,
    channelCount = 1,
    chunkInterval = 100, // Optimized: reduced from 250ms for better streaming (T157)
    bufferSize = 4096, // Optimized buffer size (T157)
    onChunk,
    onError,
    onDeviceDisconnected,
    onDeviceReconnected,
  } = options;

  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [isDeviceConnected, setIsDeviceConnected] = useState(true);
  const [audioLevel, setAudioLevel] = useState<AudioLevel>({
    current: 0,
    peak: 0,
    average: 0,
  });
  const [duration, setDuration] = useState(0);

  const streamRef = useRef<MediaStream | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startTimeRef = useRef<number>(0);
  const pausedTimeRef = useRef<number>(0);
  const durationIntervalRef = useRef<number | null>(null);
  const levelAnimationRef = useRef<number | null>(null);
  const deviceCheckIntervalRef = useRef<number | null>(null);
  const currentDeviceIdRef = useRef<string | undefined>(deviceId);
  const silenceCountRef = useRef<number>(0);

  const updateAudioLevel = useCallback(() => {
    if (!analyserRef.current || !isRecording || isPaused) {
      return;
    }

    const analyser = analyserRef.current;
    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    analyser.getByteFrequencyData(dataArray);

    // Calculate current level (RMS)
    let sum = 0;
    for (let i = 0; i < dataArray.length; i++) {
      sum += dataArray[i] * dataArray[i];
    }
    const rms = Math.sqrt(sum / dataArray.length);
    const normalized = rms / 255;

    // Detect prolonged silence (possible device disconnect) - T144
    if (normalized < 0.001) {
      silenceCountRef.current++;
      // If silence for more than 3 seconds (at 60fps = 180 frames), consider disconnected
      if (silenceCountRef.current > 180 && isDeviceConnected) {
        setIsDeviceConnected(false);
        onDeviceDisconnected?.();
      }
    } else {
      // Reset silence counter and reconnect if was disconnected
      if (silenceCountRef.current > 180 && !isDeviceConnected) {
        setIsDeviceConnected(true);
        onDeviceReconnected?.();
      }
      silenceCountRef.current = 0;
    }

    setAudioLevel((prev) => ({
      current: normalized,
      peak: Math.max(prev.peak, normalized),
      average: (prev.average * 0.9 + normalized * 0.1),
    }));

    levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);
  }, [isRecording, isPaused, isDeviceConnected, onDeviceDisconnected, onDeviceReconnected]);

  // Listen for device changes (T144)
  useEffect(() => {
    const handleDeviceChange = async () => {
      if (!isRecording) return;

      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const audioInputs = devices.filter((d) => d.kind === 'audioinput');

        // Check if current device is still available
        if (currentDeviceIdRef.current) {
          const deviceStillExists = audioInputs.some(
            (d) => d.deviceId === currentDeviceIdRef.current
          );

          if (!deviceStillExists && isDeviceConnected) {
            setIsDeviceConnected(false);
            onDeviceDisconnected?.();
          } else if (deviceStillExists && !isDeviceConnected) {
            setIsDeviceConnected(true);
            onDeviceReconnected?.();
          }
        }

        // Check if any audio input is available
        if (audioInputs.length === 0 && isDeviceConnected) {
          setIsDeviceConnected(false);
          onDeviceDisconnected?.();
        }
      } catch (err) {
        console.error('Device enumeration failed:', err);
      }
    };

    navigator.mediaDevices.addEventListener('devicechange', handleDeviceChange);
    return () => {
      navigator.mediaDevices.removeEventListener('devicechange', handleDeviceChange);
    };
  }, [isRecording, isDeviceConnected, onDeviceDisconnected, onDeviceReconnected]);

  const start = useCallback(async () => {
    try {
      const constraints: MediaStreamConstraints = {
        audio: {
          deviceId: deviceId ? { exact: deviceId } : undefined,
          sampleRate,
          channelCount,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;

      // Store the actual device ID being used
      const audioTrack = stream.getAudioTracks()[0];
      if (audioTrack) {
        const settings = audioTrack.getSettings();
        currentDeviceIdRef.current = settings.deviceId;

        // Listen for track ending (device disconnect) - T144
        audioTrack.onended = () => {
          setIsDeviceConnected(false);
          onDeviceDisconnected?.();
        };
      }

      // Set up audio analysis with optimized buffer size (T157)
      audioContextRef.current = new AudioContext({ sampleRate });
      analyserRef.current = audioContextRef.current.createAnalyser();
      analyserRef.current.fftSize = bufferSize >= 2048 ? 2048 : 256; // Optimized FFT size

      const source = audioContextRef.current.createMediaStreamSource(stream);
      source.connect(analyserRef.current);

      // Set up MediaRecorder
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';

      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);

          if (onChunk) {
            event.data.arrayBuffer().then(onChunk);
          }
        }
      };

      mediaRecorder.onerror = () => {
        onError?.(new Error('Recording error'));
      };

      mediaRecorder.start(chunkInterval);
      startTimeRef.current = Date.now();
      pausedTimeRef.current = 0;
      silenceCountRef.current = 0;
      setIsRecording(true);
      setIsPaused(false);
      setIsDeviceConnected(true);
      setDuration(0);

      // Start duration timer
      durationIntervalRef.current = window.setInterval(() => {
        if (!isPaused) {
          setDuration((Date.now() - startTimeRef.current - pausedTimeRef.current) / 1000);
        }
      }, 100);

      // Start audio level updates
      levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);
    } catch (err) {
      onError?.(err instanceof Error ? err : new Error('Failed to start recording'));
    }
  }, [deviceId, sampleRate, channelCount, chunkInterval, bufferSize, onChunk, onError, onDeviceDisconnected, updateAudioLevel, isPaused]);

  const stop = useCallback(async (): Promise<Blob | null> => {
    return new Promise((resolve) => {
      if (!mediaRecorderRef.current || !isRecording) {
        resolve(null);
        return;
      }

      mediaRecorderRef.current.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        resolve(blob);
      };

      mediaRecorderRef.current.stop();

      // Clean up
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }

      if (audioContextRef.current) {
        audioContextRef.current.close();
        audioContextRef.current = null;
      }

      if (durationIntervalRef.current) {
        clearInterval(durationIntervalRef.current);
        durationIntervalRef.current = null;
      }

      if (levelAnimationRef.current) {
        cancelAnimationFrame(levelAnimationRef.current);
        levelAnimationRef.current = null;
      }

      setIsRecording(false);
      setIsPaused(false);
      setAudioLevel({ current: 0, peak: 0, average: 0 });
    });
  }, [isRecording]);

  const pause = useCallback(() => {
    if (mediaRecorderRef.current && isRecording && !isPaused) {
      mediaRecorderRef.current.pause();
      setIsPaused(true);
    }
  }, [isRecording, isPaused]);

  const resume = useCallback(() => {
    if (mediaRecorderRef.current && isRecording && isPaused) {
      mediaRecorderRef.current.resume();
      setIsPaused(false);
      levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);
    }
  }, [isRecording, isPaused, updateAudioLevel]);

  const getStream = useCallback(() => {
    return streamRef.current;
  }, []);

  // Reconnect to audio device after disconnect (T144)
  const reconnect = useCallback(async () => {
    if (!isRecording) return;

    try {
      // Stop current stream
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }

      // Get new stream
      const constraints: MediaStreamConstraints = {
        audio: {
          deviceId: deviceId ? { exact: deviceId } : undefined,
          sampleRate,
          channelCount,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;

      // Update device ID
      const audioTrack = stream.getAudioTracks()[0];
      if (audioTrack) {
        const settings = audioTrack.getSettings();
        currentDeviceIdRef.current = settings.deviceId;

        audioTrack.onended = () => {
          setIsDeviceConnected(false);
          onDeviceDisconnected?.();
        };
      }

      // Reconnect audio context
      if (audioContextRef.current) {
        const source = audioContextRef.current.createMediaStreamSource(stream);
        if (analyserRef.current) {
          source.connect(analyserRef.current);
        }
      }

      // Resume MediaRecorder with new stream
      if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop();
      }

      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';

      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
          if (onChunk) {
            event.data.arrayBuffer().then(onChunk);
          }
        }
      };

      mediaRecorder.onerror = () => {
        onError?.(new Error('Recording error'));
      };

      if (!isPaused) {
        mediaRecorder.start(chunkInterval);
      }

      setIsDeviceConnected(true);
      silenceCountRef.current = 0;
      onDeviceReconnected?.();
    } catch (err) {
      onError?.(err instanceof Error ? err : new Error('Failed to reconnect'));
    }
  }, [isRecording, isPaused, deviceId, sampleRate, channelCount, chunkInterval, onChunk, onError, onDeviceDisconnected, onDeviceReconnected]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
      if (durationIntervalRef.current) {
        clearInterval(durationIntervalRef.current);
      }
      if (levelAnimationRef.current) {
        cancelAnimationFrame(levelAnimationRef.current);
      }
      if (deviceCheckIntervalRef.current) {
        clearInterval(deviceCheckIntervalRef.current);
      }
    };
  }, []);

  return {
    isRecording,
    isPaused,
    isDeviceConnected,
    audioLevel,
    duration,
    start,
    stop,
    pause,
    resume,
    getStream,
    reconnect,
  };
}

export interface AudioLevelMeterProps {
  level: number;
  className?: string;
}

export function AudioLevelMeter({ level, className = '' }: AudioLevelMeterProps) {
  const bars = 10;
  const activeCount = Math.round(level * bars);

  return (
    <div className={`flex items-end gap-0.5 h-6 ${className}`}>
      {Array.from({ length: bars }).map((_, i) => (
        <div
          key={i}
          className={`w-1 rounded-sm transition-all duration-75 ${
            i < activeCount
              ? i < bars * 0.6
                ? 'bg-green-500'
                : i < bars * 0.8
                  ? 'bg-yellow-500'
                  : 'bg-red-500'
              : 'bg-gray-300 dark:bg-gray-600'
          }`}
          style={{ height: `${((i + 1) / bars) * 100}%` }}
        />
      ))}
    </div>
  );
}
