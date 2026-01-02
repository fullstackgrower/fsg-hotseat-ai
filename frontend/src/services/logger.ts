import { invoke } from '@tauri-apps/api/tauri';

type LogLevel = 'DEBUG' | 'INFO' | 'WARN' | 'ERROR';

// Check if we're in Tauri environment
const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;

/**
 * Logs a message to both console and file (via Tauri)
 */
async function log(level: LogLevel, message: string, context?: Record<string, unknown>): Promise<void> {
  const timestamp = new Date().toISOString();
  const formattedMessage = context
    ? `${message} | ${JSON.stringify(context)}`
    : message;

  // Always log to console
  switch (level) {
    case 'DEBUG':
      console.debug(`[${timestamp}] ${formattedMessage}`);
      break;
    case 'INFO':
      console.info(`[${timestamp}] ${formattedMessage}`);
      break;
    case 'WARN':
      console.warn(`[${timestamp}] ${formattedMessage}`);
      break;
    case 'ERROR':
      console.error(`[${timestamp}] ${formattedMessage}`);
      break;
  }

  // Persist to file via Tauri (always log INFO and above, DEBUG only in dev)
  const isDev = process.env.NODE_ENV === 'development';
  if (isTauri && (level !== 'DEBUG' || isDev)) {
    try {
      await invoke('log_to_file', {
        service: 'frontend',
        level,
        message: formattedMessage,
      });
    } catch (err) {
      // Don't throw - logging should never break the app
      console.warn('Failed to persist log to file:', err);
    }
  }
}

/**
 * Frontend logger with file persistence
 * Logs are written to ~/.hotseat-ai/logs/frontend-YYYY-MM-DD.log
 */
export const logger = {
  debug: (message: string, context?: Record<string, unknown>) => log('DEBUG', message, context),
  info: (message: string, context?: Record<string, unknown>) => log('INFO', message, context),
  warn: (message: string, context?: Record<string, unknown>) => log('WARN', message, context),
  error: (message: string, context?: Record<string, unknown>) => log('ERROR', message, context),

  /**
   * Log an error object with stack trace
   */
  logError: (error: Error, context?: Record<string, unknown>) => {
    const errorContext = {
      ...context,
      name: error.name,
      message: error.message,
      stack: error.stack,
    };
    return log('ERROR', `${error.name}: ${error.message}`, errorContext);
  },

  /**
   * Log an API error with request details
   */
  logApiError: (endpoint: string, error: unknown, method = 'GET') => {
    const errorMessage = error instanceof Error ? error.message : String(error);
    return log('ERROR', `API ${method} ${endpoint} failed`, { error: errorMessage });
  },

  /**
   * Log a WebSocket event
   */
  logWebSocket: (event: string, details?: Record<string, unknown>) => {
    return log('INFO', `WebSocket: ${event}`, details);
  },
};

export default logger;
