//! Configuration persistence for HotSeatAI
//!
//! Handles platform-standard config and data directory paths:
//! - macOS: ~/Library/Application Support/hotseat-ai/
//! - Windows: %LOCALAPPDATA%\hotseat-ai\
//! - Linux: ~/.config/hotseat-ai/ (config), ~/.local/share/hotseat-ai/ (data)

use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;

/// Application configuration persisted to disk
#[derive(Serialize, Deserialize, Default, Clone, Debug)]
pub struct HotseatConfig {
    /// Custom data directory path (None = use platform default)
    pub data_dir: Option<String>,
    /// Whether initial setup has been completed
    pub setup_complete: bool,
}

/// Result of validating a storage path
#[derive(Serialize, Clone, Debug)]
pub struct StorageValidation {
    pub valid: bool,
    pub exists: bool,
    pub writable: bool,
    pub error: Option<String>,
}

/// Get the platform-standard config file path
///
/// - macOS: ~/Library/Application Support/hotseat-ai/config.json
/// - Windows: %LOCALAPPDATA%\hotseat-ai\config.json
/// - Linux: ~/.config/hotseat-ai/config.json
pub fn get_config_path() -> Result<PathBuf, String> {
    #[cfg(target_os = "macos")]
    {
        let home = dirs::home_dir().ok_or("Cannot find home directory")?;
        Ok(home.join("Library/Application Support/hotseat-ai/config.json"))
    }

    #[cfg(target_os = "windows")]
    {
        let local_app_data = dirs::data_local_dir().ok_or("Cannot find local app data directory")?;
        Ok(local_app_data.join("hotseat-ai/config.json"))
    }

    #[cfg(target_os = "linux")]
    {
        let config_dir = dirs::config_dir().ok_or("Cannot find config directory")?;
        Ok(config_dir.join("hotseat-ai/config.json"))
    }
}

/// Get the default data directory (unified across all platforms)
///
/// Returns: ~/HotSeatAI/ on all platforms
/// (visible folder in home directory for easy user access)
pub fn get_default_data_dir() -> Result<PathBuf, String> {
    let home = dirs::home_dir().ok_or("Cannot find home directory")?;
    Ok(home.join("HotSeatAI"))
}

/// Load configuration from disk
pub fn load_config() -> Result<HotseatConfig, String> {
    let config_path = get_config_path()?;

    if !config_path.exists() {
        return Ok(HotseatConfig::default());
    }

    let content = fs::read_to_string(&config_path)
        .map_err(|e| format!("Failed to read config file: {}", e))?;

    serde_json::from_str(&content)
        .map_err(|e| format!("Failed to parse config file: {}", e))
}

/// Save configuration to disk
pub fn save_config(config: &HotseatConfig) -> Result<(), String> {
    let config_path = get_config_path()?;

    // Ensure parent directory exists
    if let Some(parent) = config_path.parent() {
        fs::create_dir_all(parent)
            .map_err(|e| format!("Failed to create config directory: {}", e))?;
    }

    let content = serde_json::to_string_pretty(config)
        .map_err(|e| format!("Failed to serialize config: {}", e))?;

    fs::write(&config_path, content)
        .map_err(|e| format!("Failed to write config file: {}", e))?;

    Ok(())
}

/// Get the configured data directory (custom or default)
pub fn get_data_dir() -> Result<PathBuf, String> {
    let config = load_config()?;

    match config.data_dir {
        Some(path) => Ok(PathBuf::from(path)),
        None => get_default_data_dir(),
    }
}

/// Set a custom data directory in the config
pub fn set_data_dir(path: &str) -> Result<(), String> {
    let mut config = load_config()?;
    config.data_dir = Some(path.to_string());
    save_config(&config)
}

/// Mark setup as complete in the config
pub fn mark_setup_complete() -> Result<(), String> {
    let mut config = load_config()?;
    config.setup_complete = true;
    save_config(&config)
}

/// Check if setup is required
///
/// Returns true if:
/// - Config doesn't exist or setup_complete is false
/// - No LLM model is available (catches interrupted setup or cleared data)
pub fn is_setup_required() -> Result<bool, String> {
    let config = load_config()?;

    // If config says setup not complete, definitely need setup
    if !config.setup_complete {
        return Ok(true);
    }

    // Setup was marked complete, but verify LLM is actually available
    // This catches cases where setup was interrupted or data was cleared
    let llm_available = check_llm_available()?;

    Ok(!llm_available)
}

/// Check if any LLM model is available in Ollama
///
/// Checks the ollama-models/manifests directory for supported model folders
fn check_llm_available() -> Result<bool, String> {
    let data_dir = get_data_dir()?;
    let manifests_dir = data_dir
        .join("ollama-models")
        .join("manifests")
        .join("registry.ollama.ai")
        .join("library");

    if !manifests_dir.exists() {
        return Ok(false);
    }

    // Check for any of our supported models
    let supported_models = ["gemma3", "gemma2", "qwen2.5"];
    for model in &supported_models {
        if manifests_dir.join(model).exists() {
            return Ok(true);
        }
    }

    Ok(false)
}

/// Validate a storage path
pub fn validate_storage_path(path: &str) -> StorageValidation {
    let path_buf = PathBuf::from(path);

    // Check if path exists
    let exists = path_buf.exists();

    // If it doesn't exist, try to create it
    let (can_create, create_error) = if !exists {
        match fs::create_dir_all(&path_buf) {
            Ok(_) => (true, None),
            Err(e) => (false, Some(format!("Cannot create directory: {}", e))),
        }
    } else {
        (true, None)
    };

    // Check if it's a directory
    let is_dir = path_buf.is_dir();

    // Check if we can write to it
    let writable = if is_dir || can_create {
        let test_file = path_buf.join(".hotseat-write-test");
        match fs::write(&test_file, "test") {
            Ok(_) => {
                let _ = fs::remove_file(&test_file);
                true
            }
            Err(_) => false,
        }
    } else {
        false
    };

    // Determine validity and error message
    let (valid, error) = if !can_create {
        (false, create_error)
    } else if exists && !is_dir {
        (false, Some("Path exists but is not a directory".to_string()))
    } else if !writable {
        (false, Some("Directory is not writable".to_string()))
    } else {
        (true, None)
    };

    StorageValidation {
        valid,
        exists,
        writable,
        error,
    }
}

/// Get legacy data directory paths that may contain existing data
/// Returns list of paths to check for migration
pub fn get_legacy_data_dirs() -> Vec<PathBuf> {
    let mut paths = Vec::new();

    // Old hidden directory (used in early development)
    if let Some(home) = dirs::home_dir() {
        paths.push(home.join(".hotseat-ai"));
    }

    // Old platform-specific paths
    #[cfg(target_os = "macos")]
    if let Some(home) = dirs::home_dir() {
        paths.push(home.join("Library/Application Support/hotseat-ai"));
    }

    #[cfg(target_os = "windows")]
    if let Some(local) = dirs::data_local_dir() {
        paths.push(local.join("hotseat-ai"));
    }

    #[cfg(target_os = "linux")]
    if let Some(data) = dirs::data_local_dir() {
        paths.push(data.join("hotseat-ai"));
    }

    paths
}

/// Check if any legacy data directory contains data that should be migrated
/// Returns the path to legacy data if found, None otherwise
pub fn find_legacy_data() -> Option<PathBuf> {
    for path in get_legacy_data_dirs() {
        // Check if path exists and contains hotseat.db (main database file)
        if path.join("hotseat.db").exists() {
            return Some(path);
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_default_config() {
        let config = HotseatConfig::default();
        assert!(config.data_dir.is_none());
        assert!(!config.setup_complete);
    }

    #[test]
    fn test_get_default_data_dir() {
        let result = get_default_data_dir();
        assert!(result.is_ok());
        let path = result.unwrap();
        assert!(path.to_string_lossy().contains("HotSeatAI"));
    }
}
