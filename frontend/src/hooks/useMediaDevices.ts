import { useState, useEffect, useCallback } from 'react';

export interface MediaDevice {
  deviceId: string;
  label: string;
  kind: 'audioinput' | 'audiooutput' | 'videoinput';
}

export interface UseMediaDevicesOptions {
  requestPermissions?: boolean;
  requestAudio?: boolean;
  requestVideo?: boolean;
}

export interface UseMediaDevicesReturn {
  devices: MediaDevice[];
  audioInputs: MediaDevice[];
  audioOutputs: MediaDevice[];
  videoInputs: MediaDevice[];
  selectedAudioInput: string | null;
  selectedAudioOutput: string | null;
  selectedVideoInput: string | null;
  setSelectedAudioInput: (deviceId: string) => void;
  setSelectedAudioOutput: (deviceId: string) => void;
  setSelectedVideoInput: (deviceId: string) => void;
  isLoading: boolean;
  error: Error | null;
  hasPermission: boolean;
  requestPermission: () => Promise<boolean>;
  refreshDevices: () => Promise<void>;
}

export function useMediaDevices(
  options: UseMediaDevicesOptions = {}
): UseMediaDevicesReturn {
  const {
    requestPermissions = false,
    requestAudio = true,
    requestVideo = false,
  } = options;

  const [devices, setDevices] = useState<MediaDevice[]>([]);
  const [selectedAudioInput, setSelectedAudioInput] = useState<string | null>(null);
  const [selectedAudioOutput, setSelectedAudioOutput] = useState<string | null>(null);
  const [selectedVideoInput, setSelectedVideoInput] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [hasPermission, setHasPermission] = useState(false);

  const enumerateDevices = useCallback(async () => {
    try {
      const deviceList = await navigator.mediaDevices.enumerateDevices();
      const mediaDevices: MediaDevice[] = deviceList
        .filter((d) => ['audioinput', 'audiooutput', 'videoinput'].includes(d.kind))
        .map((d) => ({
          deviceId: d.deviceId,
          label: d.label || `${d.kind} (${d.deviceId.slice(0, 8)}...)`,
          kind: d.kind as MediaDevice['kind'],
        }));

      setDevices(mediaDevices);

      // Set defaults if not already set
      if (!selectedAudioInput) {
        const defaultMic = mediaDevices.find((d) => d.kind === 'audioinput');
        if (defaultMic) setSelectedAudioInput(defaultMic.deviceId);
      }

      if (!selectedAudioOutput) {
        const defaultSpeaker = mediaDevices.find((d) => d.kind === 'audiooutput');
        if (defaultSpeaker) setSelectedAudioOutput(defaultSpeaker.deviceId);
      }

      if (!selectedVideoInput) {
        const defaultCamera = mediaDevices.find((d) => d.kind === 'videoinput');
        if (defaultCamera) setSelectedVideoInput(defaultCamera.deviceId);
      }

      // Check if we have labels (indicates permission)
      const hasLabels = mediaDevices.some((d) => d.label && !d.label.includes('...'));
      setHasPermission(hasLabels);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to enumerate devices'));
    }
  }, [selectedAudioInput, selectedAudioOutput, selectedVideoInput]);

  const requestPermission = useCallback(async (): Promise<boolean> => {
    try {
      setIsLoading(true);
      setError(null);

      const constraints: MediaStreamConstraints = {};
      if (requestAudio) constraints.audio = true;
      if (requestVideo) constraints.video = true;

      const stream = await navigator.mediaDevices.getUserMedia(constraints);

      // Stop all tracks after getting permission
      stream.getTracks().forEach((track) => track.stop());

      setHasPermission(true);
      await enumerateDevices();

      return true;
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Permission denied'));
      setHasPermission(false);
      return false;
    } finally {
      setIsLoading(false);
    }
  }, [requestAudio, requestVideo, enumerateDevices]);

  const refreshDevices = useCallback(async () => {
    setIsLoading(true);
    await enumerateDevices();
    setIsLoading(false);
  }, [enumerateDevices]);

  // Initial load
  useEffect(() => {
    const init = async () => {
      setIsLoading(true);

      if (requestPermissions) {
        await requestPermission();
      } else {
        await enumerateDevices();
      }

      setIsLoading(false);
    };

    init();
  }, [requestPermissions, requestPermission, enumerateDevices]);

  // Listen for device changes
  useEffect(() => {
    const handleDeviceChange = () => {
      enumerateDevices();
    };

    navigator.mediaDevices.addEventListener('devicechange', handleDeviceChange);
    return () => {
      navigator.mediaDevices.removeEventListener('devicechange', handleDeviceChange);
    };
  }, [enumerateDevices]);

  return {
    devices,
    audioInputs: devices.filter((d) => d.kind === 'audioinput'),
    audioOutputs: devices.filter((d) => d.kind === 'audiooutput'),
    videoInputs: devices.filter((d) => d.kind === 'videoinput'),
    selectedAudioInput,
    selectedAudioOutput,
    selectedVideoInput,
    setSelectedAudioInput,
    setSelectedAudioOutput,
    setSelectedVideoInput,
    isLoading,
    error,
    hasPermission,
    requestPermission,
    refreshDevices,
  };
}
