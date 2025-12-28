#![cfg_attr(
    all(not(debug_assertions), target_os = "windows"),
    windows_subsystem = "windows"
)]

use std::process::Command;
use tauri::{Manager, RunEvent};

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            // Start the Python backend as a sidecar process
            let sidecar_command = app.shell().sidecar("hotseat-backend").unwrap();

            let (mut rx, _child) = sidecar_command
                .args(["--host", "127.0.0.1", "--port", "8000"])
                .spawn()
                .expect("Failed to spawn backend sidecar");

            // Log sidecar output in debug mode
            #[cfg(debug_assertions)]
            tauri::async_runtime::spawn(async move {
                use tauri::api::process::CommandEvent;
                while let Some(event) = rx.recv().await {
                    match event {
                        CommandEvent::Stdout(line) => println!("[Backend] {}", line),
                        CommandEvent::Stderr(line) => eprintln!("[Backend Error] {}", line),
                        _ => {}
                    }
                }
            });

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            check_backend_health,
            get_storage_path,
            set_storage_path,
            download_models,
            get_model_status,
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}

#[tauri::command]
async fn check_backend_health() -> Result<bool, String> {
    match reqwest::get("http://127.0.0.1:8000/api/v1/system/health").await {
        Ok(response) => Ok(response.status().is_success()),
        Err(_) => Ok(false),
    }
}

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
