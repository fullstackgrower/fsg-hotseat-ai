import { useState, useRef, useCallback, useEffect } from 'react';

export type WebSocketStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

export interface UseWebSocketOptions {
  url: string;
  autoConnect?: boolean;
  reconnect?: boolean;
  reconnectDelay?: number;
  maxReconnectAttempts?: number;
  onOpen?: (event: Event) => void;
  onMessage?: (data: unknown) => void;
  onBinaryMessage?: (data: ArrayBuffer) => void;
  onClose?: (event: CloseEvent) => void;
  onError?: (event: Event) => void;
}

export interface UseWebSocketReturn {
  status: WebSocketStatus;
  isConnected: boolean;
  connect: () => void;
  disconnect: () => void;
  send: (data: unknown) => void;
  sendBinary: (data: ArrayBuffer | Blob) => void;
  reconnectAttempts: number;
}

export function useWebSocket(options: UseWebSocketOptions): UseWebSocketReturn {
  const {
    url,
    autoConnect = true,
    reconnect = true,
    reconnectDelay = 1000,
    maxReconnectAttempts = 5,
    onOpen,
    onMessage,
    onBinaryMessage,
    onClose,
    onError,
  } = options;

  const [status, setStatus] = useState<WebSocketStatus>('disconnected');
  const [reconnectAttempts, setReconnectAttempts] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);
  const shouldReconnectRef = useRef(reconnect);
  const isConnectingRef = useRef(false);
  const reconnectAttemptsRef = useRef(0);

  // Store callbacks in refs to avoid dependency issues
  const onOpenRef = useRef(onOpen);
  const onMessageRef = useRef(onMessage);
  const onBinaryMessageRef = useRef(onBinaryMessage);
  const onCloseRef = useRef(onClose);
  const onErrorRef = useRef(onError);

  // Update callback refs when they change
  useEffect(() => { onOpenRef.current = onOpen; }, [onOpen]);
  useEffect(() => { onMessageRef.current = onMessage; }, [onMessage]);
  useEffect(() => { onBinaryMessageRef.current = onBinaryMessage; }, [onBinaryMessage]);
  useEffect(() => { onCloseRef.current = onClose; }, [onClose]);
  useEffect(() => { onErrorRef.current = onError; }, [onError]);

  const clearReconnectTimeout = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
  }, []);

  const connect = useCallback(() => {
    // Prevent multiple concurrent connection attempts
    if (isConnectingRef.current) {
      console.log('[WebSocket] Connection already in progress, skipping');
      return;
    }

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      console.log('[WebSocket] Already connected to:', url);
      return;
    }

    // Also check for CONNECTING state
    if (wsRef.current?.readyState === WebSocket.CONNECTING) {
      console.log('[WebSocket] Already connecting to:', url);
      return;
    }

    console.log('[WebSocket] Connecting to:', url);
    isConnectingRef.current = true;
    clearReconnectTimeout();
    setStatus('connecting');

    try {
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = (event) => {
        console.log('[WebSocket] Connected successfully to:', url);
        isConnectingRef.current = false;
        reconnectAttemptsRef.current = 0;
        setStatus('connected');
        setReconnectAttempts(0);
        onOpenRef.current?.(event);
      };

      ws.onmessage = (event) => {
        if (event.data instanceof ArrayBuffer) {
          onBinaryMessageRef.current?.(event.data);
        } else if (event.data instanceof Blob) {
          event.data.arrayBuffer().then((buffer) => {
            onBinaryMessageRef.current?.(buffer);
          });
        } else {
          try {
            const data = JSON.parse(event.data);
            onMessageRef.current?.(data);
          } catch {
            onMessageRef.current?.(event.data);
          }
        }
      };

      ws.onclose = (event) => {
        console.log('[WebSocket] Connection closed:', event.code, event.reason);
        isConnectingRef.current = false;
        wsRef.current = null;
        setStatus('disconnected');
        onCloseRef.current?.(event);

        // Attempt reconnection using ref values
        if (shouldReconnectRef.current && reconnect && reconnectAttemptsRef.current < maxReconnectAttempts) {
          const delay = reconnectDelay * Math.pow(2, reconnectAttemptsRef.current);
          console.log(`[WebSocket] Will attempt reconnect in ${delay}ms (attempt ${reconnectAttemptsRef.current + 1}/${maxReconnectAttempts})`);
          reconnectTimeoutRef.current = window.setTimeout(() => {
            reconnectAttemptsRef.current += 1;
            setReconnectAttempts(reconnectAttemptsRef.current);
            connect();
          }, delay);
        }
      };

      ws.onerror = (event) => {
        console.error('[WebSocket] Connection error:', event);
        isConnectingRef.current = false;
        setStatus('error');
        onErrorRef.current?.(event);
      };
    } catch (err) {
      console.error('[WebSocket] Failed to create connection:', err);
      isConnectingRef.current = false;
      setStatus('error');
    }
  }, [url, reconnect, reconnectDelay, maxReconnectAttempts, clearReconnectTimeout]);

  const disconnect = useCallback(() => {
    shouldReconnectRef.current = false;
    isConnectingRef.current = false;
    reconnectAttemptsRef.current = 0;
    clearReconnectTimeout();

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    setStatus('disconnected');
    setReconnectAttempts(0);
  }, [clearReconnectTimeout]);

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  const sendBinary = useCallback((data: ArrayBuffer | Blob) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(data);
    }
  }, []);

  // Store url in ref to detect changes
  const urlRef = useRef(url);
  const hasConnectedRef = useRef(false);

  // Update reconnect ref when it changes
  useEffect(() => {
    shouldReconnectRef.current = reconnect;
  }, [reconnect]);

  // Auto-connect when autoConnect becomes true
  useEffect(() => {
    console.log('[WebSocket] autoConnect effect: autoConnect=', autoConnect, 'hasConnected=', hasConnectedRef.current, 'wsRef=', !!wsRef.current, 'url=', url);
    if (autoConnect && !hasConnectedRef.current && !wsRef.current) {
      console.log('[WebSocket] autoConnect enabled, connecting...');
      hasConnectedRef.current = true;
      connect();
    }
  }, [autoConnect, connect, url]);

  // Handle URL changes (new session) - disconnect old and connect to new
  useEffect(() => {
    if (urlRef.current !== url) {
      console.log('[WebSocket] URL changed, reconnecting to new URL');
      urlRef.current = url;

      // Close existing connection
      if (wsRef.current) {
        shouldReconnectRef.current = false;
        wsRef.current.close();
        wsRef.current = null;
      }

      // Reset state
      isConnectingRef.current = false;
      reconnectAttemptsRef.current = 0;
      hasConnectedRef.current = false;

      // Connect to new URL if autoConnect is enabled
      if (autoConnect) {
        hasConnectedRef.current = true;
        // Small delay to let cleanup complete
        setTimeout(() => connect(), 50);
      }
    }
  }, [url, autoConnect, connect]);

  // Cleanup only on unmount
  useEffect(() => {
    return () => {
      console.log('[WebSocket] Component unmounting, closing connection');
      shouldReconnectRef.current = false;
      isConnectingRef.current = false;
      clearReconnectTimeout();
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // Only run on unmount

  return {
    status,
    isConnected: status === 'connected',
    connect,
    disconnect,
    send,
    sendBinary,
    reconnectAttempts,
  };
}

export interface SessionWebSocketMessage {
  type: string;
  timestamp?: string;
  [key: string]: unknown;
}

export interface UseSessionWebSocketOptions {
  sessionId: string;
  baseUrl?: string;
  autoConnect?: boolean;
  onTranscription?: (text: string, confidence: number) => void;
  onQuestion?: (question: string, questionNumber: number) => void;
  onInterviewerSpeaking?: (text: string, phase: string, metadata?: Record<string, any>) => void;
  onAudioGenerated?: (audio: ArrayBuffer) => void;
  onStateChange?: (state: string) => void;
  onPhaseChange?: (phase: string) => void;
  onPhaseTransition?: (fromPhase: string, toPhase: string) => void;
  onCandidateQuestionsStarted?: () => void;
  onCandidateQuestionAnswered?: (question: string, answer: string, questionNumber: number) => void;
  onError?: (error: string) => void;
}

// In Tauri (production), use absolute URL since there's no proxy
const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;
const defaultWsBaseUrl = isTauri ? 'ws://127.0.0.1:8000' : `ws://${window.location.host}`;

export function useSessionWebSocket(options: UseSessionWebSocketOptions) {
  const {
    sessionId,
    baseUrl = defaultWsBaseUrl,
    autoConnect: autoConnectOption,
    onTranscription,
    onQuestion,
    onInterviewerSpeaking,
    onAudioGenerated,
    onStateChange,
    onPhaseChange,
    onPhaseTransition,
    onCandidateQuestionsStarted,
    onCandidateQuestionAnswered,
    onError,
  } = options;

  const url = `${baseUrl}/api/v1/ws/session/${sessionId}`;

  // Only auto-connect if we have a valid session ID and autoConnect is not explicitly disabled
  const shouldAutoConnect = autoConnectOption !== false && Boolean(sessionId);

  const handleMessage = useCallback(
    (data: unknown) => {
      const message = data as SessionWebSocketMessage;
      console.log('[WebSocket] Received message:', message.type, message);

      switch (message.type) {
        case 'connected':
          console.log('[WebSocket] Connected to session');
          break;
        case 'transcription_complete':
          onTranscription?.(message.text as string, message.confidence as number);
          break;
        case 'question_asked':
          console.log('[WebSocket] Question asked:', message.question);
          onQuestion?.(message.question as string, message.question_number as number);
          break;
        case 'interviewer_speaking':
          console.log('[WebSocket] Interviewer speaking:', message.text, 'phase:', message.phase, 'metadata:', message);
          onInterviewerSpeaking?.(message.text as string, message.phase as string, message);
          break;
        case 'interview_started':
        case 'interview_ended':
        case 'paused':
        case 'resumed':
        case 'listening_started':
          console.log('[WebSocket] State change:', message.type);
          onStateChange?.(message.type);
          break;
        case 'questions_prepared':
          console.log('[WebSocket] Questions prepared:', message);
          break;
        case 'audio_generated':
          console.log('[WebSocket] Audio generated event (binary will follow)');
          break;
        case 'question_skipped':
          console.log('[WebSocket] Question skipped, moving to next');
          onStateChange?.(message.type);
          break;
        case 'processing_started':
          console.log('[WebSocket] Processing user speech');
          onStateChange?.(message.type);
          break;
        case 'generating_question':
          console.log('[WebSocket] Generating next question...');
          onStateChange?.(message.type);
          break;
        case 'phase_changed':
          console.log('[WebSocket] Phase changed to:', message.phase);
          onPhaseChange?.(message.phase as string);
          break;
        case 'phase_transition':
          console.log('[WebSocket] Phase transition from', message.from_phase, 'to', message.to_phase);
          onPhaseTransition?.(message.from_phase as string, message.to_phase as string);
          break;
        case 'candidate_questions_started':
          console.log('[WebSocket] Candidate questions phase started');
          onCandidateQuestionsStarted?.();
          break;
        case 'candidate_question_answered':
          console.log('[WebSocket] Candidate question answered:', message.question);
          onCandidateQuestionAnswered?.(
            message.question as string,
            message.answer as string,
            message.question_number as number
          );
          break;
        case 'error':
          console.error('[WebSocket] Error:', message.error);
          onError?.(message.error as string);
          break;
        default:
          console.log('[WebSocket] Unknown message type:', message.type);
      }
    },
    [onTranscription, onQuestion, onInterviewerSpeaking, onStateChange, onPhaseChange, onPhaseTransition, onCandidateQuestionsStarted, onCandidateQuestionAnswered, onError]
  );

  const handleBinaryMessage = useCallback(
    (data: ArrayBuffer) => {
      console.log('[WebSocket] Received binary audio data, size:', data.byteLength);
      onAudioGenerated?.(data);
    },
    [onAudioGenerated]
  );

  const ws = useWebSocket({
    url,
    autoConnect: shouldAutoConnect,
    reconnect: shouldAutoConnect,
    onMessage: handleMessage,
    onBinaryMessage: handleBinaryMessage,
  });

  const sendAudio = useCallback(
    (audioData: ArrayBuffer) => {
      ws.sendBinary(audioData);
    },
    [ws]
  );

  const sendControl = useCallback(
    (command: 'pause' | 'resume' | 'stop' | 'skip' | 'speech_end' | 'finish_candidate_questions') => {
      console.log(`[WebSocket] Sending control command: ${command}, connected: ${ws.isConnected}`);
      ws.send({ type: command });
    },
    [ws]
  );

  return {
    ...ws,
    sendAudio,
    sendControl,
  };
}
