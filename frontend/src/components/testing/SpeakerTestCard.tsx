import { useEffect, useState, useRef, useCallback } from 'react';
import { Card, Button } from '@/components/ui';

interface MediaDevice {
  deviceId: string;
  label: string;
}

export function SpeakerTestCard() {
  const [devices, setDevices] = useState<MediaDevice[]>([]);
  const [selectedDevice, setSelectedDevice] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isTesting, setIsTesting] = useState(false);
  const [currentTone, setCurrentTone] = useState<number>(0);

  const audioContextRef = useRef<AudioContext | null>(null);

  // Load devices
  useEffect(() => {
    loadDevices();
  }, []);

  const loadDevices = async () => {
    try {
      setIsLoading(true);
      setError(null);

      // Request audio permission to enumerate devices
      await navigator.mediaDevices.getUserMedia({ audio: true });

      const deviceList = await navigator.mediaDevices.enumerateDevices();
      const audioOutputs = deviceList
        .filter((d) => d.kind === 'audiooutput')
        .map((d) => ({
          deviceId: d.deviceId,
          label: d.label || `Speaker (${d.deviceId.slice(0, 8)}...)`,
        }));

      setDevices(audioOutputs);
      if (audioOutputs.length > 0 && !selectedDevice) {
        setSelectedDevice(audioOutputs[0].deviceId);
      }
    } catch (err) {
      // Speaker enumeration may fail but we can still play audio
      setDevices([{ deviceId: 'default', label: 'Default Speaker' }]);
      setSelectedDevice('default');
    } finally {
      setIsLoading(false);
    }
  };

  const playTone = useCallback((frequency: number, duration: number, startDelay: number = 0) => {
    if (!audioContextRef.current) return;

    const ctx = audioContextRef.current;
    const oscillator = ctx.createOscillator();
    const gainNode = ctx.createGain();

    oscillator.type = 'sine';
    oscillator.frequency.setValueAtTime(frequency, ctx.currentTime + startDelay);

    // Smooth envelope
    gainNode.gain.setValueAtTime(0, ctx.currentTime + startDelay);
    gainNode.gain.linearRampToValueAtTime(0.3, ctx.currentTime + startDelay + 0.05);
    gainNode.gain.linearRampToValueAtTime(0.3, ctx.currentTime + startDelay + duration - 0.05);
    gainNode.gain.linearRampToValueAtTime(0, ctx.currentTime + startDelay + duration);

    oscillator.connect(gainNode);
    gainNode.connect(ctx.destination);

    oscillator.start(ctx.currentTime + startDelay);
    oscillator.stop(ctx.currentTime + startDelay + duration);
  }, []);

  const startTest = useCallback(async () => {
    try {
      setIsTesting(true);
      setCurrentTone(0);

      // Create audio context
      audioContextRef.current = new AudioContext();

      // Try to set output device if supported
      if (selectedDevice !== 'default' && 'setSinkId' in audioContextRef.current) {
        try {
          await (audioContextRef.current as AudioContext & { setSinkId: (id: string) => Promise<void> }).setSinkId(selectedDevice);
        } catch (e) {
          console.warn('Could not set audio output device:', e);
        }
      }

      // Play three tones: A4, C5, E5
      const tones = [
        { freq: 440, delay: 0, label: 1 },     // A4
        { freq: 523.25, delay: 0.5, label: 2 }, // C5
        { freq: 659.25, delay: 1.0, label: 3 }, // E5
      ];

      for (const tone of tones) {
        playTone(tone.freq, 0.4, tone.delay);
        setTimeout(() => setCurrentTone(tone.label), tone.delay * 1000);
      }

      // Clean up after test
      setTimeout(() => {
        if (audioContextRef.current) {
          audioContextRef.current.close();
          audioContextRef.current = null;
        }
        setIsTesting(false);
        setCurrentTone(0);
      }, 1800);

    } catch (err) {
      console.error('Speaker test error:', err);
      setError('Failed to play test tones');
      setIsTesting(false);
    }
  }, [selectedDevice, playTone]);

  // Cleanup
  useEffect(() => {
    return () => {
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
    };
  }, []);

  if (isLoading) {
    return (
      <Card className="p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-36 mb-4" />
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded mb-4" />
          <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded w-32" />
        </div>
      </Card>
    );
  }

  return (
    <Card className="p-6">
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
        Speaker Test
      </h3>

      {/* Device selector */}
      {devices.length > 1 && (
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Select Speaker
          </label>
          <select
            value={selectedDevice}
            onChange={(e) => setSelectedDevice(e.target.value)}
            disabled={isTesting}
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500"
          >
            {devices.map((device) => (
              <option key={device.deviceId} value={device.deviceId}>
                {device.label}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Test button and status */}
      <div className="space-y-4">
        <Button
          onClick={startTest}
          disabled={isTesting}
          variant={isTesting ? 'secondary' : 'primary'}
        >
          {isTesting ? 'Playing...' : 'Play Test Tones'}
        </Button>

        {isTesting && (
          <div className="flex items-center gap-3">
            <div className="flex gap-2">
              {[1, 2, 3].map((n) => (
                <div
                  key={n}
                  className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium transition-all ${
                    currentTone === n
                      ? 'bg-primary-500 text-white scale-110'
                      : currentTone > n
                        ? 'bg-green-500 text-white'
                        : 'bg-gray-200 dark:bg-gray-600 text-gray-500 dark:text-gray-400'
                  }`}
                >
                  {currentTone > n ? (
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  ) : (
                    n
                  )}
                </div>
              ))}
            </div>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              Playing tone {currentTone} of 3
            </span>
          </div>
        )}

        {error && (
          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
        )}

        <p className="text-sm text-gray-500 dark:text-gray-400">
          You should hear three ascending tones (A4, C5, E5).
        </p>
      </div>
    </Card>
  );
}
