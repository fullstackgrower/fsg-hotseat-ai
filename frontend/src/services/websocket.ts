/**
 * WebSocket client for real-time interview sessions
 */

import { logger } from './logger';

type MessageHandler = (payload: unknown) => void;

interface WebSocketMessage {
  type: string;
  timestamp: number;
  payload: unknown;
}

// In Tauri (production), use absolute URL since there's no proxy
const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private handlers: Map<string, Set<MessageHandler>> = new Map();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private sessionId: string | null = null;

  constructor(private baseUrl: string = '') {
    // Default to backend URL - use absolute URL in Tauri, relative in dev
    if (!baseUrl) {
      if (isTauri) {
        this.baseUrl = 'ws://127.0.0.1:8000';
      } else {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        this.baseUrl = `${protocol}//${window.location.host}`;
      }
    }
  }

  connect(sessionId: string): Promise<void> {
    return new Promise((resolve, reject) => {
      this.sessionId = sessionId;
      const url = `${this.baseUrl}/ws/session/${sessionId}`;

      try {
        this.ws = new WebSocket(url);

        this.ws.onopen = () => {
          this.reconnectAttempts = 0;
          logger.logWebSocket('connected', { sessionId, url });
          resolve();
        };

        this.ws.onerror = (error) => {
          logger.error('WebSocket error', { sessionId, error: String(error) });
          reject(error);
        };

        this.ws.onclose = (event) => {
          logger.logWebSocket('disconnected', {
            sessionId,
            code: event.code,
            reason: event.reason,
            wasClean: event.wasClean
          });
          if (!event.wasClean && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.attemptReconnect();
          }
          this.emit('_disconnect', { code: event.code, reason: event.reason });
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            this.emit(message.type, message.payload);
          } catch (e) {
            logger.error('Failed to parse WebSocket message', { error: String(e) });
          }
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close(1000, 'Client disconnect');
      this.ws = null;
      this.sessionId = null;
    }
  }

  private attemptReconnect(): void {
    if (!this.sessionId) return;

    this.reconnectAttempts++;
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);

    logger.logWebSocket('reconnecting', {
      sessionId: this.sessionId,
      attempt: this.reconnectAttempts,
      maxAttempts: this.maxReconnectAttempts,
      delayMs: delay
    });

    setTimeout(() => {
      if (this.sessionId) {
        this.connect(this.sessionId).catch(() => {
          // Reconnect failed, will try again if attempts remaining
        });
      }
    }, delay);
  }

  send(type: string, payload: unknown): void {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      logger.warn('WebSocket send failed - not connected', { type });
      return;
    }

    const message: WebSocketMessage = {
      type,
      timestamp: Date.now(),
      payload: payload as Record<string, unknown>,
    };

    this.ws.send(JSON.stringify(message));
  }

  on(type: string, handler: MessageHandler): () => void {
    if (!this.handlers.has(type)) {
      this.handlers.set(type, new Set());
    }
    this.handlers.get(type)!.add(handler);

    // Return unsubscribe function
    return () => {
      this.handlers.get(type)?.delete(handler);
    };
  }

  off(type: string, handler: MessageHandler): void {
    this.handlers.get(type)?.delete(handler);
  }

  private emit(type: string, payload: unknown): void {
    const handlers = this.handlers.get(type);
    if (handlers) {
      handlers.forEach((handler) => {
        try {
          handler(payload);
        } catch (e) {
          logger.error(`Error in WebSocket handler for ${type}`, { error: String(e) });
        }
      });
    }
  }

  // Convenience methods for common message types

  sendAudioChunk(data: string, format: string, sampleRate: number, durationMs: number): void {
    this.send('AUDIO_CHUNK', {
      data,
      format,
      sampleRate,
      channels: 1,
      durationMs,
    });
  }

  sendVideoFrame(data: string, width: number, height: number): void {
    this.send('VIDEO_FRAME', {
      data,
      width,
      height,
    });
  }

  sendControl(action: string): void {
    this.send('CONTROL', { action });
  }

  sendCandidateResponse(endOfResponse: boolean): void {
    this.send('CANDIDATE_RESPONSE', { endOfResponse });
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

// Global WebSocket client instance
export const wsClient = new WebSocketClient();
