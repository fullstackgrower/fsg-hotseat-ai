import { useEffect, useState, useRef, useCallback } from 'react';
import { Card, Button, Spinner } from '@/components/ui';
import { system } from '@/services/api';

interface MediaDevice {
  deviceId: string;
  label: string;
}

export function TranscriptionTestCard() {
  const [devices, setDevices] = useState<MediaDevice[]>([]);
  const [selectedDevice, setSelectedDevice] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Recording state
  const [isRecording, setIsRecording] = useState(false);
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [micLevel, setMicLevel] = useState(0);
  const [audioData, setAudioData] = useState<Int16Array | null>(null);

  // Transcription state
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [transcriptionResult, setTranscriptionResult] = useState<{
    text: string;
    duration_ms: number;
    confidence: number;
  } | null>(null);
  const [transcriptionError, setTranscriptionError] = useState<string | null>(null);

  const recordingRef = useRef<{
    stream: MediaStream | null;
    audioContext: AudioContext | null;
    analyser: AnalyserNode | null;
    scriptProcessor: ScriptProcessorNode | null;
    samples: number[];
    animationId: number | null;
    startTime: number;
    intervalId: number | null;
  }>({
    stream: null,
    audioContext: null,
    analyser: null,
    scriptProcessor: null,
    samples: [],
    animationId: null,
    startTime: 0,
    intervalId: null,
  });

  // Load devices
  useEffect(() => {
    loadDevices();
  }, []);

  const loadDevices = async () => {
    try {
      setIsLoading(true);
      setError(null);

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
      setAudioData(null);
      setTranscriptionResult(null);
      setTranscriptionError(null);
      setRecordingDuration(0);

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId: { exact: selectedDevice },
          sampleRate: 16000,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });

      // Create audio context at 16kHz for Whisper
      const audioContext = new AudioContext({ sampleRate: 16000 });
      const source = audioContext.createMediaStreamSource(stream);

      // Create analyser for level meter
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);

      // Create script processor to capture raw samples
      const scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1);
      const samples: number[] = [];

      scriptProcessor.onaudioprocess = (e) => {
        const inputData = e.inputBuffer.getChannelData(0);
        // Convert Float32 to Int16 values (will be properly converted later)
        for (let i = 0; i < inputData.length; i++) {
          samples.push(inputData[i]);
        }
      };

      source.connect(scriptProcessor);
      scriptProcessor.connect(audioContext.destination);

      recordingRef.current = {
        stream,
        audioContext,
        analyser,
        scriptProcessor,
        samples,
        animationId: null,
        startTime: Date.now(),
        intervalId: null,
      };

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
        if (recordingRef.current.stream) {
          stopRecording();
        }
      }, 10000);

    } catch (err) {
      console.error('Recording error:', err);
      setError('Failed to start recording');
    }
  }, [selectedDevice]);

  const stopRecording = useCallback(() => {
    const { stream, audioContext, scriptProcessor, samples, animationId, intervalId } = recordingRef.current;

    if (animationId) cancelAnimationFrame(animationId);
    if (intervalId) clearInterval(intervalId);

    // Convert Float32 samples to Int16
    if (samples.length > 0) {
      const int16Array = new Int16Array(samples.length);
      for (let i = 0; i < samples.length; i++) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        int16Array[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
      }
      setAudioData(int16Array);
    }

    if (scriptProcessor) {
      scriptProcessor.disconnect();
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
      scriptProcessor: null,
      samples: [],
      animationId: null,
      startTime: 0,
      intervalId: null,
    };

    setIsRecording(false);
    setMicLevel(0);
  }, []);

  const transcribe = useCallback(async () => {
    if (!audioData) return;

    try {
      setIsTranscribing(true);
      setTranscriptionError(null);

      // Convert Int16Array to base64
      const bytes = new Uint8Array(audioData.buffer);
      let binary = '';
      for (let i = 0; i < bytes.length; i++) {
        binary += String.fromCharCode(bytes[i]);
      }
      const base64Audio = btoa(binary);

      // Send to API
      const result = await system.testTranscription(base64Audio, 16000);

      if (result.success) {
        setTranscriptionResult({
          text: result.text,
          duration_ms: result.duration_ms,
          confidence: result.confidence,
        });
      } else {
        setTranscriptionError(result.error || 'Transcription failed');
      }
    } catch (err) {
      setTranscriptionError(err instanceof Error ? err.message : 'Failed to transcribe');
    } finally {
      setIsTranscribing(false);
    }
  }, [audioData]);

  // Cleanup
  useEffect(() => {
    return () => {
      const { animationId, intervalId, stream, audioContext } = recordingRef.current;
      if (animationId) cancelAnimationFrame(animationId);
      if (intervalId) clearInterval(intervalId);
      if (stream) stream.getTracks().forEach((t) => t.stop());
      if (audioContext) audioContext.close();
    };
  }, []);

  if (isLoading) {
    return (
      <Card className="p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-44 mb-4" />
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
          Transcription Test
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
        Transcription Test
      </h3>

      <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
        Record your voice and test the speech-to-text transcription.
      </p>

      {/* Device selector */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
          Select Microphone
        </label>
        <select
          value={selectedDevice}
          onChange={(e) => setSelectedDevice(e.target.value)}
          disabled={isRecording || isTranscribing}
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
            <Button onClick={startRecording} disabled={!selectedDevice || isTranscribing}>
              Start Recording
            </Button>
          ) : (
            <Button onClick={stopRecording} variant="danger">
              Stop Recording
            </Button>
          )}

          {audioData && !isRecording && (
            <Button
              onClick={transcribe}
              disabled={isTranscribing}
              variant="secondary"
            >
              {isTranscribing ? (
                <span className="flex items-center gap-2">
                  <Spinner size="sm" />
                  Transcribing...
                </span>
              ) : (
                'Transcribe'
              )}
            </Button>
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

        {/* Audio ready status */}
        {audioData && !isRecording && !transcriptionResult && !isTranscribing && (
          <p className="text-sm text-green-600 dark:text-green-400">
            Recording complete ({(audioData.length / 16000).toFixed(1)}s). Click "Transcribe" to convert to text.
          </p>
        )}

        {/* Transcription result */}
        {transcriptionResult && (
          <div className="mt-4 p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                Transcription Result
              </span>
              <span className="text-xs text-gray-500 dark:text-gray-400">
                {transcriptionResult.duration_ms}ms
              </span>
            </div>
            <p className="text-gray-900 dark:text-white">
              {transcriptionResult.text || '(No speech detected)'}
            </p>
            {transcriptionResult.text && (
              <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
                Confidence: {Math.round(transcriptionResult.confidence * 100)}%
              </p>
            )}
          </div>
        )}

        {/* Transcription error */}
        {transcriptionError && (
          <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
            <p className="text-sm text-red-600 dark:text-red-400">
              {transcriptionError}
            </p>
          </div>
        )}

        {/* Record again button */}
        {(transcriptionResult || transcriptionError) && !isRecording && (
          <Button
            onClick={() => {
              setAudioData(null);
              setTranscriptionResult(null);
              setTranscriptionError(null);
            }}
            variant="secondary"
            size="sm"
          >
            Record Again
          </Button>
        )}
      </div>
    </Card>
  );
}
