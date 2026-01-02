/**
 * PCM Audio Capture Hook
 *
 * Captures raw PCM audio data suitable for real-time speech processing.
 * Unlike MediaRecorder which outputs compressed formats (webm/opus),
 * this outputs raw 16-bit PCM at 16kHz - the format expected by whisper.cpp.
 */

import { useState, useRef, useCallback, useEffect } from 'react';

export interface UsePCMAudioCaptureOptions {
  deviceId?: string;
  sampleRate?: number;
  bufferSize?: number;
  onAudioData?: (pcmData: ArrayBuffer) => void;
  onError?: (error: Error) => void;
  onDeviceDisconnected?: () => void;
  onDeviceReconnected?: () => void;
}

export interface AudioLevel {
  current: number;
  peak: number;
  average: number;
}

export interface UsePCMAudioCaptureReturn {
  isCapturing: boolean;
  isPaused: boolean;
  isDeviceConnected: boolean;
  audioLevel: AudioLevel;
  duration: number;
  start: () => Promise<void>;
  stop: () => void;
  pause: () => void;
  resume: () => void;
  getStream: () => MediaStream | null;
}

export function usePCMAudioCapture(
  options: UsePCMAudioCaptureOptions = {}
): UsePCMAudioCaptureReturn {
  const {
    deviceId,
    sampleRate = 16000,
    bufferSize = 4096,
    onAudioData,
    onError,
    onDeviceDisconnected,
    onDeviceReconnected: _onDeviceReconnected,
  } = options;

  const [isCapturing, setIsCapturing] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [isDeviceConnected, setIsDeviceConnected] = useState(true);
  const [audioLevel, setAudioLevel] = useState<AudioLevel>({
    current: 0,
    peak: 0,
    average: 0,
  });
  const [duration, setDuration] = useState(0);

  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const workletNodeRef = useRef<AudioWorkletNode | ScriptProcessorNode | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const startTimeRef = useRef<number>(0);
  const durationIntervalRef = useRef<number | null>(null);
  const levelAnimationRef = useRef<number | null>(null);
  const isPausedRef = useRef(false);

  // Keep isPausedRef in sync
  useEffect(() => {
    isPausedRef.current = isPaused;
  }, [isPaused]);

  const updateAudioLevel = useCallback(() => {
    if (!analyserRef.current || !isCapturing || isPaused) {
      return;
    }

    const analyser = analyserRef.current;
    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    analyser.getByteFrequencyData(dataArray);

    let sum = 0;
    for (let i = 0; i < dataArray.length; i++) {
      sum += dataArray[i] * dataArray[i];
    }
    const rms = Math.sqrt(sum / dataArray.length);
    const normalized = rms / 255;

    setAudioLevel((prev) => ({
      current: normalized,
      peak: Math.max(prev.peak, normalized),
      average: prev.average * 0.9 + normalized * 0.1,
    }));

    levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);
  }, [isCapturing, isPaused]);

  const start = useCallback(async () => {
    try {
      // Get audio stream
      const constraints: MediaStreamConstraints = {
        audio: {
          deviceId: deviceId ? { exact: deviceId } : undefined,
          sampleRate: { ideal: sampleRate },
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;

      // Create audio context at desired sample rate
      const audioContext = new AudioContext({ sampleRate });
      audioContextRef.current = audioContext;

      // Create analyser for level metering
      const analyser = audioContext.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;

      // Create source from stream
      const source = audioContext.createMediaStreamSource(stream);
      source.connect(analyser);

      // Try to use AudioWorklet, fall back to ScriptProcessor
      try {
        // Define the worklet processor inline
        const workletCode = `
          class PCMProcessor extends AudioWorkletProcessor {
            constructor() {
              super();
              this.buffer = [];
              this.bufferSize = 4096;
            }

            process(inputs, outputs, parameters) {
              const input = inputs[0];
              if (input && input[0]) {
                const samples = input[0];

                // Convert float32 to int16
                for (let i = 0; i < samples.length; i++) {
                  const s = Math.max(-1, Math.min(1, samples[i]));
                  this.buffer.push(s < 0 ? s * 0x8000 : s * 0x7FFF);
                }

                // Send when buffer is full
                if (this.buffer.length >= this.bufferSize) {
                  const int16Array = new Int16Array(this.buffer.splice(0, this.bufferSize));
                  this.port.postMessage(int16Array.buffer, [int16Array.buffer]);
                }
              }
              return true;
            }
          }
          registerProcessor('pcm-processor', PCMProcessor);
        `;

        const blob = new Blob([workletCode], { type: 'application/javascript' });
        const workletUrl = URL.createObjectURL(blob);

        await audioContext.audioWorklet.addModule(workletUrl);
        URL.revokeObjectURL(workletUrl);

        const workletNode = new AudioWorkletNode(audioContext, 'pcm-processor');
        workletNode.port.onmessage = (event) => {
          if (!isPausedRef.current && onAudioData) {
            onAudioData(event.data);
          }
        };

        source.connect(workletNode);
        workletNode.connect(audioContext.destination);
        workletNodeRef.current = workletNode;

      } catch (workletError) {
        // Fall back to ScriptProcessorNode (deprecated but widely supported)
        console.warn('AudioWorklet not available, using ScriptProcessor:', workletError);

        const scriptNode = audioContext.createScriptProcessor(bufferSize, 1, 1);
        scriptNode.onaudioprocess = (event) => {
          if (isPausedRef.current || !onAudioData) return;

          const inputData = event.inputBuffer.getChannelData(0);
          const int16Array = new Int16Array(inputData.length);

          // Convert float32 [-1, 1] to int16 [-32768, 32767]
          for (let i = 0; i < inputData.length; i++) {
            const s = Math.max(-1, Math.min(1, inputData[i]));
            int16Array[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
          }

          onAudioData(int16Array.buffer);
        };

        source.connect(scriptNode);
        scriptNode.connect(audioContext.destination);
        workletNodeRef.current = scriptNode;
      }

      // Track device disconnection
      const audioTrack = stream.getAudioTracks()[0];
      if (audioTrack) {
        audioTrack.onended = () => {
          setIsDeviceConnected(false);
          onDeviceDisconnected?.();
        };
      }

      startTimeRef.current = Date.now();
      setIsCapturing(true);
      setIsPaused(false);
      setIsDeviceConnected(true);
      setDuration(0);

      // Start duration timer
      durationIntervalRef.current = window.setInterval(() => {
        if (!isPausedRef.current) {
          setDuration((Date.now() - startTimeRef.current) / 1000);
        }
      }, 100);

      // Start audio level updates
      levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);

    } catch (err) {
      onError?.(err instanceof Error ? err : new Error('Failed to start audio capture'));
    }
  }, [deviceId, sampleRate, bufferSize, onAudioData, onError, onDeviceDisconnected, updateAudioLevel]);

  const stop = useCallback(() => {
    // Stop duration timer
    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }

    // Stop level animation
    if (levelAnimationRef.current) {
      cancelAnimationFrame(levelAnimationRef.current);
      levelAnimationRef.current = null;
    }

    // Disconnect and close audio nodes
    if (workletNodeRef.current) {
      workletNodeRef.current.disconnect();
      workletNodeRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close();
      audioContextRef.current = null;
    }

    // Stop media stream
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    setIsCapturing(false);
    setIsPaused(false);
    setAudioLevel({ current: 0, peak: 0, average: 0 });
  }, []);

  const pause = useCallback(() => {
    if (isCapturing && !isPaused) {
      setIsPaused(true);
    }
  }, [isCapturing, isPaused]);

  const resume = useCallback(() => {
    if (isCapturing && isPaused) {
      setIsPaused(false);
      levelAnimationRef.current = requestAnimationFrame(updateAudioLevel);
    }
  }, [isCapturing, isPaused, updateAudioLevel]);

  const getStream = useCallback(() => streamRef.current, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stop();
    };
  }, [stop]);

  return {
    isCapturing,
    isPaused,
    isDeviceConnected,
    audioLevel,
    duration,
    start,
    stop,
    pause,
    resume,
    getStream,
  };
}
