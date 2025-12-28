import { useEffect, useState, useRef, useCallback } from 'react';
import { Card, Button } from '@/components/ui';

interface MediaDevice {
  deviceId: string;
  label: string;
}

export function MicrophoneTestCard() {
  const [devices, setDevices] = useState<MediaDevice[]>([]);
  const [selectedDevice, setSelectedDevice] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Recording state
  const [isRecording, setIsRecording] = useState(false);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [micLevel, setMicLevel] = useState(0);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);

  const recordingRef = useRef<{
    stream: MediaStream | null;
    audioContext: AudioContext | null;
    analyser: AnalyserNode | null;
    mediaRecorder: MediaRecorder | null;
    chunks: Blob[];
    animationId: number | null;
    startTime: number;
    intervalId: number | null;
  }>({
    stream: null,
    audioContext: null,
    analyser: null,
    mediaRecorder: null,
    chunks: [],
    animationId: null,
    startTime: 0,
    intervalId: null,
  });

  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Load devices
  useEffect(() => {
    loadDevices();
  }, []);

  const loadDevices = async () => {
    try {
      setIsLoading(true);
      setError(null);

      // Request permission
      await navigator.mediaDevices.getUserMedia({ audio: true });

      const deviceList = await navigator.mediaDevices.enumerateDevices();
      const audioInputs = deviceList
        .filter((d) => d.kind === 'audioinput')
        .map((d) => ({
          deviceId: d.deviceId,
          label: d.label || `Microphone (${d.deviceId.slice(0, 8)}...)`,
        }));

      setDevices(audioInputs);
      if (audioInputs.length > 0 && !selectedDevice) {
        setSelectedDevice(audioInputs[0].deviceId);
      }
    } catch (err) {
      setError('Could not access microphone. Please grant permission.');
    } finally {
      setIsLoading(false);
    }
  };

  const startRecording = useCallback(async () => {
    if (!selectedDevice) return;

    try {
      setRecordedBlob(null);
      setRecordingDuration(0);

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { deviceId: { exact: selectedDevice } },
      });

      // Set up audio analysis for level meter
      const audioContext = new AudioContext();
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 256;
      const source = audioContext.createMediaStreamSource(stream);
      source.connect(analyser);

      // Set up MediaRecorder
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/mp4',
      });

      const chunks: Blob[] = [];
      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunks.push(e.data);
        }
      };

      mediaRecorder.onstop = () => {
        const blob = new Blob(chunks, { type: mediaRecorder.mimeType });
        setRecordedBlob(blob);
      };

      recordingRef.current = {
        stream,
        audioContext,
        analyser,
        mediaRecorder,
        chunks,
        animationId: null,
        startTime: Date.now(),
        intervalId: null,
      };

      mediaRecorder.start(100);
      setIsRecording(true);

      // Update audio level
      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const updateLevel = () => {
        if (!recordingRef.current.analyser) return;
        recordingRef.current.analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) {
          sum += dataArray[i];
        }
        setMicLevel((sum / dataArray.length) / 255);
        recordingRef.current.animationId = requestAnimationFrame(updateLevel);
      };
      updateLevel();

      // Update duration counter
      const intervalId = window.setInterval(() => {
        setRecordingDuration(Math.floor((Date.now() - recordingRef.current.startTime) / 1000));
      }, 100);
      recordingRef.current.intervalId = intervalId;

      // Auto-stop after 10 seconds
      setTimeout(() => {
        if (recordingRef.current.mediaRecorder?.state === 'recording') {
          stopRecording();
        }
      }, 10000);

    } catch (err) {
      console.error('Recording error:', err);
      setError('Failed to start recording');
    }
  }, [selectedDevice]);

  const stopRecording = useCallback(() => {
    const { stream, audioContext, mediaRecorder, animationId, intervalId } = recordingRef.current;

    if (animationId) cancelAnimationFrame(animationId);
    if (intervalId) clearInterval(intervalId);
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
      mediaRecorder.stop();
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
    }
    if (audioContext) {
      audioContext.close();
    }

    recordingRef.current = {
      stream: null,
      audioContext: null,
      analyser: null,
      mediaRecorder: null,
      chunks: [],
      animationId: null,
      startTime: 0,
      intervalId: null,
    };

    setIsRecording(false);
    setMicLevel(0);
  }, []);

  const playRecording = useCallback(() => {
    if (!recordedBlob) return;

    if (audioRef.current) {
      audioRef.current.pause();
      URL.revokeObjectURL(audioRef.current.src);
    }

    const audio = new Audio(URL.createObjectURL(recordedBlob));
    audioRef.current = audio;

    audio.onplay = () => setIsPlaying(true);
    audio.onended = () => setIsPlaying(false);
    audio.onpause = () => setIsPlaying(false);

    audio.play();
  }, [recordedBlob]);

  const stopPlayback = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    setIsPlaying(false);
  }, []);

  // Cleanup
  useEffect(() => {
    return () => {
      stopRecording();
      if (audioRef.current) {
        audioRef.current.pause();
        URL.revokeObjectURL(audioRef.current.src);
      }
    };
  }, [stopRecording]);

  if (isLoading) {
    return (
      <Card className="p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-40 mb-4" />
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded mb-4" />
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded w-32" />
        </div>
      </Card>
    );
  }

  if (error) {
    return (
      <Card className="p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
          Microphone Test
        </h3>
        <div className="text-center py-4">
          <p className="text-red-600 dark:text-red-400 mb-4">{error}</p>
          <Button onClick={loadDevices} variant="secondary" size="sm">
            Retry
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <Card className="p-6">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        Microphone Test
      </h3>

      {/* Device selector */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
          Select Microphone
        </label>
        <select
          value={selectedDevice}
          onChange={(e) => setSelectedDevice(e.target.value)}
          disabled={isRecording}
          className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500"
        >
          {devices.map((device) => (
            <option key={device.deviceId} value={device.deviceId}>
              {device.label}
            </option>
          ))}
        </select>
      </div>

      {/* Recording controls */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          {!isRecording ? (
            <Button onClick={startRecording} disabled={!selectedDevice}>
              Start Recording
            </Button>
          ) : (
            <Button onClick={stopRecording} variant="danger">
              Stop Recording
            </Button>
          )}

          {recordedBlob && !isRecording && (
            <>
              {!isPlaying ? (
                <Button onClick={playRecording} variant="secondary">
                  Play Recording
                </Button>
              ) : (
                <Button onClick={stopPlayback} variant="secondary">
                  Stop Playback
                </Button>
              )}
            </>
          )}
        </div>

        {/* Recording status */}
        {isRecording && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-red-600 dark:text-red-400 flex items-center gap-2">
                <span className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
                Recording...
              </span>
              <span className="text-gray-500 dark:text-gray-400">
                {recordingDuration}s / 10s max
              </span>
            </div>

            {/* Audio level meter */}
            <div className="flex items-center gap-2">
              <div className="flex-1 h-3 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-75 ${
                    micLevel > 0.7 ? 'bg-red-500' : micLevel > 0.4 ? 'bg-yellow-500' : 'bg-green-500'
                  }`}
                  style={{ width: `${micLevel * 100}%` }}
                />
              </div>
              <span className="text-xs text-gray-500 dark:text-gray-400 w-10 text-right">
                {Math.round(micLevel * 100)}%
              </span>
            </div>
          </div>
        )}

        {/* Playback status */}
        {isPlaying && (
          <div className="flex items-center gap-2 text-sm text-primary-600 dark:text-primary-400">
            <span className="animate-pulse">Playing...</span>
          </div>
        )}

        {/* Success message after recording */}
        {recordedBlob && !isRecording && !isPlaying && (
          <p className="text-sm text-green-600 dark:text-green-400">
            Recording complete! Click "Play Recording" to listen.
          </p>
        )}
      </div>
    </Card>
  );
}
