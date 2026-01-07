/**
 * Storage configuration service for Tauri
 *
 * Provides functions to manage the application's data directory,
 * integrating with the Tauri backend for persistent configuration.
 *
 * Default data directory: ~/HotSeatAI/ (same on all platforms)
 * This visible folder allows easy user access to data and models.
 */

import { invoke } from '@tauri-apps/api/tauri';
import { open } from '@tauri-apps/api/dialog';

/**
 * Result of validating a storage path
 */
export interface StorageValidation {
  valid: boolean;
  exists: boolean;
  writable: boolean;
  error?: string;
}

/**
 * Get the currently configured data directory
 * Returns the custom path if set, otherwise the platform default
 */
export async function getConfiguredDataDir(): Promise<string> {
  return invoke<string>('get_configured_data_dir');
}

/**
 * Get the default data directory
 * Returns ~/HotSeatAI/ on all platforms (visible folder in home directory)
 */
export async function getDefaultDataDir(): Promise<string> {
  return invoke<string>('get_default_data_dir');
}

/**
 * Set a custom data directory
 * The path is validated before being saved
 * Requires app restart to take effect
 */
export async function setConfiguredDataDir(path: string): Promise<boolean> {
  return invoke<boolean>('set_configured_data_dir', { path });
}

/**
 * Validate a storage path without saving it
 */
export async function validateStoragePath(path: string): Promise<StorageValidation> {
  return invoke<StorageValidation>('validate_storage_path', { path });
}

/**
 * Check if initial setup is required
 * Returns true if config is incomplete or required models are missing
 */
export async function isSetupRequired(): Promise<boolean> {
  return invoke<boolean>('is_setup_required');
}

/**
 * Check if legacy data exists at old storage locations
 * Returns the path of legacy data if found, null otherwise
 *
 * Legacy locations checked:
 * - ~/.hotseat-ai (old hidden directory)
 * - ~/Library/Application Support/hotseat-ai (old macOS default)
 * - %LOCALAPPDATA%\hotseat-ai (old Windows default)
 * - ~/.local/share/hotseat-ai (old Linux default)
 */
export async function checkLegacyData(): Promise<string | null> {
  return invoke<string | null>('check_legacy_data');
}

/**
 * Open a folder picker dialog for selecting a storage directory
 * Returns the selected path or null if cancelled
 */
export async function pickStorageFolder(defaultPath?: string): Promise<string | null> {
  const selected = await open({
    directory: true,
    multiple: false,
    title: 'Choose Storage Location',
    defaultPath,
  });

  // open() returns string | string[] | null for directory mode
  if (typeof selected === 'string') {
    return selected;
  }
  return null;
}

/**
 * Check if the app is running in Tauri environment
 */
export function isTauriEnvironment(): boolean {
  return typeof window !== 'undefined' && '__TAURI__' in window;
}
