#![cfg_attr(
    all(not(debug_assertions), target_os = "windows"),
    windows_subsystem = "windows"
)]

mod config;

use std::collections::HashMap;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use tauri::api::process::{Command, CommandChild, CommandEvent};
use tauri::{Manager, State};
use tokio::sync::Mutex;
use chrono::Local;

/// Global state for managing sidecar processes
struct AppState {
    ollama_process: Arc<Mutex<Option<CommandChild>>>,
    backend_process: Arc<Mutex<Option<CommandChild>>>,
    ollama_ready: Arc<AtomicBool>,
    backend_ready: Arc<AtomicBool>,
    setup_complete: Arc<AtomicBool>,
}

impl Default for AppState {
    fn default() -> Self {
        Self {
            ollama_process: Arc::new(Mutex::new(None)),
            backend_process: Arc::new(Mutex::new(None)),
            ollama_ready: Arc::new(AtomicBool::new(false)),
            backend_ready: Arc::new(AtomicBool::new(false)),
            setup_complete: Arc::new(AtomicBool::new(false)),
        }
    }
}

fn main() {
    let app_state = AppState::default();

    tauri::Builder::default()
        .manage(app_state)
        .setup(|_app| {
            // Don't start sidecars here - let frontend control the startup sequence
            // This allows the setup wizard to orchestrate: Ollama -> Backend -> UI
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            // Startup orchestration commands
            start_ollama,
            start_backend,
            stop_ollama,
            stop_backend,
            check_ollama_health,
            check_backend_health,
            get_startup_status,
            // Setup commands
            check_first_run,
            get_models_dir,
            mark_setup_complete,
            // Storage configuration commands
            get_configured_data_dir,
            get_default_data_dir,
            set_configured_data_dir,
            validate_storage_path,
            is_setup_required,
            check_legacy_data,
            // Existing commands
            get_storage_path,
            set_storage_path,
            download_models,
            get_model_status,
            // Logging command
            log_to_file,
        ])
        .on_window_event(|event| {
            use tauri::WindowEvent;
            match event.event() {
                WindowEvent::CloseRequested { .. } | WindowEvent::Destroyed => {
                    log_info("app", "Window close detected, initiating graceful shutdown...");

                    // Get the app state to access process handles
                    let app_handle = event.window().app_handle();
                    let state: tauri::State<AppState> = app_handle.state();

                    // Clone Arc handles for use in async block
                    let backend_process = state.backend_process.clone();
                    let ollama_process = state.ollama_process.clone();
                    let backend_ready = state.backend_ready.clone();
                    let ollama_ready = state.ollama_ready.clone();

                    // Stop sidecars gracefully using async runtime
                    tauri::async_runtime::block_on(async move {
                        // Stop backend first (it may depend on Ollama)
                        let mut backend_guard: tokio::sync::MutexGuard<'_, Option<CommandChild>> =
                            backend_process.lock().await;
                        if let Some(child) = backend_guard.take() {
                            log_info("app", "Stopping backend process via handle...");
                            let _ = child.kill();
                            backend_ready.store(false, Ordering::SeqCst);
                        }
                        drop(backend_guard);

                        // Then stop Ollama
                        let mut ollama_guard: tokio::sync::MutexGuard<'_, Option<CommandChild>> =
                            ollama_process.lock().await;
                        if let Some(child) = ollama_guard.take() {
                            log_info("app", "Stopping Ollama process via handle...");
                            let _ = child.kill();
                            ollama_ready.store(false, Ordering::SeqCst);
                        }
                        drop(ollama_guard);

                        // Brief delay to allow processes to terminate
                        tokio::time::sleep(tokio::time::Duration::from_millis(300)).await;
                    });

                    // Fallback: Force kill any processes still on ports
                    // This catches child processes that might have been orphaned
                    log_info("app", "Ensuring ports are released...");
                    kill_process_on_port(8000);
                    kill_process_on_port(11434);

                    log_info("app", "Graceful shutdown complete");
                }
                _ => {}
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

// ============================================================================
// Startup Orchestration Commands
// ============================================================================

/// Start Ollama sidecar process
#[tauri::command]
async fn start_ollama(
    _app_handle: tauri::AppHandle,
    state: State<'_, AppState>,
) -> Result<bool, String> {
    let mut process_guard = state.ollama_process.lock().await;

    // Already running
    if process_guard.is_some() {
        return Ok(true);
    }

    // Kill any stale Ollama process on port 11434
    kill_process_on_port(11434);
    tokio::time::sleep(tokio::time::Duration::from_millis(500)).await;

    // Get model storage directory
    let models_dir = get_ollama_models_dir()?;

    // Build environment variables
    let mut env_vars: HashMap<String, String> = HashMap::new();
    env_vars.insert("OLLAMA_MODELS".to_string(), models_dir.to_string_lossy().to_string());
    env_vars.insert("OLLAMA_HOST".to_string(), "127.0.0.1:11434".to_string());

    // Spawn Ollama sidecar with environment variables
    let (mut rx, child) = Command::new_sidecar("ollama")
        .map_err(|e| format!("Failed to create Ollama sidecar: {}", e))?
        .envs(env_vars)
        .args(["serve"])
        .spawn()
        .map_err(|e| format!("Failed to spawn Ollama: {}", e))?;

    *process_guard = Some(child);

    // Monitor stdout/stderr in background and log to file
    let ollama_ready = state.ollama_ready.clone();
    log_info("ollama", "Starting Ollama service...");
    tauri::async_runtime::spawn(async move {
        while let Some(event) = rx.recv().await {
            match event {
                CommandEvent::Stdout(line) => {
                    log_info("ollama", &line);
                    #[cfg(debug_assertions)]
                    println!("[Ollama] {}", line);
                    // Detect when Ollama is ready
                    if line.contains("Listening on") {
                        ollama_ready.store(true, Ordering::SeqCst);
                        log_info("ollama", "Ollama is ready and listening");
                    }
                }
                CommandEvent::Stderr(line) => {
                    log_error("ollama", &line);
                    #[cfg(debug_assertions)]
                    eprintln!("[Ollama Error] {}", line);
                }
                CommandEvent::Terminated(status) => {
                    log_info("ollama", &format!("Ollama terminated with status: {:?}", status));
                    ollama_ready.store(false, Ordering::SeqCst);
                    break;
                }
                _ => {}
            }
        }
    });

    Ok(true)
}

/// Kill any process using a specific port (macOS/Linux)
fn kill_process_on_port(port: u16) {
    #[cfg(unix)]
    {
        use std::process::Command as StdCommand;

        // Use lsof to find process on port, then kill it
        if let Ok(output) = StdCommand::new("lsof")
            .args(["-t", "-i", &format!(":{}", port)])
            .output()
        {
            let pids = String::from_utf8_lossy(&output.stdout);
            for pid in pids.lines() {
                if let Ok(pid_num) = pid.trim().parse::<i32>() {
                    log_info("backend", &format!("Killing stale process on port {}: PID {}", port, pid_num));
                    let _ = StdCommand::new("kill").arg(pid.trim()).output();
                }
            }
        }
    }
}

/// Start the Python backend sidecar
#[tauri::command]
async fn start_backend(state: State<'_, AppState>) -> Result<bool, String> {
    let mut process_guard = state.backend_process.lock().await;

    // Already running
    if process_guard.is_some() {
        return Ok(true);
    }

    // Kill any stale process on port 8000
    kill_process_on_port(8000);

    // Give the OS a moment to release the port
    tokio::time::sleep(tokio::time::Duration::from_millis(500)).await;

    // Get configured data directory and pass to backend via environment
    let data_dir = config::get_data_dir()?;
    let models_dir = data_dir.join("models");
    let mut env_vars: HashMap<String, String> = HashMap::new();
    env_vars.insert("HOTSEAT_DATA_DIR".to_string(), data_dir.to_string_lossy().to_string());
    env_vars.insert("HOTSEAT_MODEL_DIR".to_string(), models_dir.to_string_lossy().to_string());
    log_info("backend", &format!("Starting backend with data dir: {}, models dir: {}", data_dir.display(), models_dir.display()));

    // Spawn backend sidecar with environment variables
    let (mut rx, child) = Command::new_sidecar("hotseat-backend")
        .map_err(|e| format!("Failed to create backend sidecar: {}", e))?
        .envs(env_vars)
        .args(["--host", "127.0.0.1", "--port", "8000"])
        .spawn()
        .map_err(|e| format!("Failed to spawn backend: {}", e))?;

    *process_guard = Some(child);

    // Monitor stdout/stderr in background and log to file
    let backend_ready = state.backend_ready.clone();
    log_info("backend", "Starting backend service...");
    tauri::async_runtime::spawn(async move {
        while let Some(event) = rx.recv().await {
            match event {
                CommandEvent::Stdout(line) => {
                    log_info("backend", &line);
                    #[cfg(debug_assertions)]
                    println!("[Backend] {}", line);
                    // Detect when backend is ready
                    if line.contains("Application startup complete") || line.contains("Uvicorn running") {
                        backend_ready.store(true, Ordering::SeqCst);
                        log_info("backend", "Backend is ready and running");
                    }
                }
                CommandEvent::Stderr(line) => {
                    log_error("backend", &line);
                    #[cfg(debug_assertions)]
                    eprintln!("[Backend Error] {}", line);
                }
                CommandEvent::Terminated(status) => {
                    log_info("backend", &format!("Backend terminated with status: {:?}", status));
                    backend_ready.store(false, Ordering::SeqCst);
                    break;
                }
                _ => {}
            }
        }
    });

    Ok(true)
}

/// Stop Ollama sidecar
#[tauri::command]
async fn stop_ollama(state: State<'_, AppState>) -> Result<bool, String> {
    let mut process_guard = state.ollama_process.lock().await;
    if let Some(child) = process_guard.take() {
        child.kill().map_err(|e| e.to_string())?;
        state.ollama_ready.store(false, Ordering::SeqCst);
    }
    Ok(true)
}

/// Stop backend sidecar
#[tauri::command]
async fn stop_backend(state: State<'_, AppState>) -> Result<bool, String> {
    let mut process_guard = state.backend_process.lock().await;
    if let Some(child) = process_guard.take() {
        child.kill().map_err(|e| e.to_string())?;
        state.backend_ready.store(false, Ordering::SeqCst);
    }
    Ok(true)
}

/// Check if Ollama is responding
#[tauri::command]
async fn check_ollama_health(state: State<'_, AppState>) -> Result<bool, String> {
    match reqwest::get("http://127.0.0.1:11434/api/tags").await {
        Ok(response) => {
            let is_ready = response.status().is_success();
            state.ollama_ready.store(is_ready, Ordering::SeqCst);
            Ok(is_ready)
        }
        Err(_) => {
            state.ollama_ready.store(false, Ordering::SeqCst);
            Ok(false)
        }
    }
}

/// Check if backend is responding
#[tauri::command]
async fn check_backend_health(state: State<'_, AppState>) -> Result<bool, String> {
    match reqwest::get("http://127.0.0.1:8000/api/v1/system/health").await {
        Ok(response) => {
            let is_ready = response.status().is_success();
            state.backend_ready.store(is_ready, Ordering::SeqCst);
            Ok(is_ready)
        }
        Err(_) => {
            state.backend_ready.store(false, Ordering::SeqCst);
            Ok(false)
        }
    }
}

/// Get current startup status for all services
#[derive(serde::Serialize)]
struct StartupStatus {
    ollama_running: bool,
    ollama_ready: bool,
    backend_running: bool,
    backend_ready: bool,
    setup_complete: bool,
}

#[tauri::command]
async fn get_startup_status(state: State<'_, AppState>) -> Result<StartupStatus, String> {
    let ollama_running = state.ollama_process.lock().await.is_some();
    let backend_running = state.backend_process.lock().await.is_some();

    Ok(StartupStatus {
        ollama_running,
        ollama_ready: state.ollama_ready.load(Ordering::SeqCst),
        backend_running,
        backend_ready: state.backend_ready.load(Ordering::SeqCst),
        setup_complete: state.setup_complete.load(Ordering::SeqCst),
    })
}

// ============================================================================
// Setup Commands
// ============================================================================

/// Check if this is a first run (required models missing)
#[tauri::command]
async fn check_first_run() -> Result<bool, String> {
    let models_dir = get_hotseat_models_dir()?;
    let ollama_models_dir = get_ollama_models_dir()?;

    // Check for whisper model
    let whisper_exists = models_dir.join("whisper-small.bin").exists();

    // Check for Ollama models (gemma3 or qwen)
    // Ollama stores models in manifests/registry.ollama.ai/library/{model}
    let gemma_path = ollama_models_dir
        .join("manifests")
        .join("registry.ollama.ai")
        .join("library")
        .join("gemma3");
    let qwen_path = ollama_models_dir
        .join("manifests")
        .join("registry.ollama.ai")
        .join("library")
        .join("qwen2.5");

    let llm_exists = gemma_path.exists() || qwen_path.exists();

    // First run if any required model is missing
    Ok(!whisper_exists || !llm_exists)
}

/// Get the models directory path
#[tauri::command]
fn get_models_dir() -> Result<String, String> {
    get_hotseat_models_dir().map(|p| p.to_string_lossy().to_string())
}

/// Mark setup as complete
#[tauri::command]
async fn mark_setup_complete(state: State<'_, AppState>) -> Result<bool, String> {
    state.setup_complete.store(true, Ordering::SeqCst);
    // Also persist to config file
    config::mark_setup_complete()?;
    Ok(true)
}

// ============================================================================
// Storage Configuration Commands
// ============================================================================

/// Get the configured data directory (custom or default)
#[tauri::command]
fn get_configured_data_dir() -> Result<String, String> {
    config::get_data_dir().map(|p| p.to_string_lossy().to_string())
}

/// Get the platform-standard default data directory
#[tauri::command]
fn get_default_data_dir() -> Result<String, String> {
    config::get_default_data_dir().map(|p| p.to_string_lossy().to_string())
}

/// Set a custom data directory
#[tauri::command]
fn set_configured_data_dir(path: String) -> Result<bool, String> {
    // Validate the path first
    let validation = config::validate_storage_path(&path);
    if !validation.valid {
        return Err(validation.error.unwrap_or_else(|| "Invalid path".to_string()));
    }

    config::set_data_dir(&path)?;
    Ok(true)
}

/// Validate a storage path
#[tauri::command]
fn validate_storage_path(path: String) -> Result<config::StorageValidation, String> {
    Ok(config::validate_storage_path(&path))
}

/// Check if setup is required (config incomplete or models missing)
#[tauri::command]
fn is_setup_required() -> Result<bool, String> {
    config::is_setup_required()
}

/// Check if any legacy data directory contains data that should be migrated
/// Returns the path to legacy data if found, None otherwise
#[tauri::command]
fn check_legacy_data() -> Option<String> {
    config::find_legacy_data().map(|p| p.to_string_lossy().to_string())
}

// ============================================================================
// Existing Commands (preserved from original)
// ============================================================================

#[tauri::command]
fn get_storage_path(app_handle: tauri::AppHandle) -> Result<String, String> {
    let app_dir = app_handle
        .path_resolver()
        .app_data_dir()
        .ok_or("Failed to get app data directory")?;

    Ok(app_dir.to_string_lossy().to_string())
}

#[tauri::command]
async fn set_storage_path(path: String) -> Result<bool, String> {
    let client = reqwest::Client::new();

    match client
        .patch("http://127.0.0.1:8000/api/v1/system/storage")
        .json(&serde_json::json!({ "path": path }))
        .send()
        .await
    {
        Ok(response) => Ok(response.status().is_success()),
        Err(e) => Err(e.to_string()),
    }
}

#[tauri::command]
async fn download_models(models: Option<Vec<String>>) -> Result<serde_json::Value, String> {
    let client = reqwest::Client::new();

    let body = match models {
        Some(m) => serde_json::json!({ "models": m }),
        None => serde_json::json!({}),
    };

    match client
        .post("http://127.0.0.1:8000/api/v1/system/models")
        .json(&body)
        .send()
        .await
    {
        Ok(response) => {
            let json: serde_json::Value = response.json().await.map_err(|e| e.to_string())?;
            Ok(json)
        }
        Err(e) => Err(e.to_string()),
    }
}

#[tauri::command]
async fn get_model_status() -> Result<serde_json::Value, String> {
    match reqwest::get("http://127.0.0.1:8000/api/v1/system/models").await {
        Ok(response) => {
            let json: serde_json::Value = response.json().await.map_err(|e| e.to_string())?;
            Ok(json)
        }
        Err(e) => Err(e.to_string()),
    }
}

// ============================================================================
// Logging Commands
// ============================================================================

/// Log a message from the frontend to a file
#[tauri::command]
fn log_to_file(service: String, level: String, message: String) -> Result<bool, String> {
    write_log(&service, &level, &message);
    Ok(true)
}

// ============================================================================
// Helper Functions
// ============================================================================

/// Get the HotSeatAI models directory ({data_dir}/models)
fn get_hotseat_models_dir() -> Result<PathBuf, String> {
    let data_dir = config::get_data_dir()?;
    let models_dir = data_dir.join("models");

    // Create if doesn't exist
    std::fs::create_dir_all(&models_dir)
        .map_err(|e| format!("Cannot create models directory: {}", e))?;

    Ok(models_dir)
}

/// Get the Ollama models directory ({data_dir}/ollama-models)
fn get_ollama_models_dir() -> Result<PathBuf, String> {
    let data_dir = config::get_data_dir()?;
    let models_dir = data_dir.join("ollama-models");

    // Create if doesn't exist
    std::fs::create_dir_all(&models_dir)
        .map_err(|e| format!("Cannot create Ollama models directory: {}", e))?;

    Ok(models_dir)
}

/// Get the logs directory ({data_dir}/logs)
fn get_logs_dir() -> Result<PathBuf, String> {
    let data_dir = config::get_data_dir()?;
    let logs_dir = data_dir.join("logs");

    // Create if doesn't exist
    fs::create_dir_all(&logs_dir)
        .map_err(|e| format!("Cannot create logs directory: {}", e))?;

    Ok(logs_dir)
}

/// Write a log entry to a file
fn write_log(service: &str, level: &str, message: &str) {
    if let Ok(logs_dir) = get_logs_dir() {
        let today = Local::now().format("%Y-%m-%d").to_string();
        let log_file = logs_dir.join(format!("{}-{}.log", service, today));

        if let Ok(mut file) = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&log_file)
        {
            let timestamp = Local::now().format("%Y-%m-%d %H:%M:%S%.3f");
            let _ = writeln!(file, "[{}] [{}] {}", timestamp, level, message);
        }
    }
}

/// Log info message
fn log_info(service: &str, message: &str) {
    write_log(service, "INFO", message);
}

/// Log error message
fn log_error(service: &str, message: &str) {
    write_log(service, "ERROR", message);
}
