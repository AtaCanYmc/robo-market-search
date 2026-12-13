use std::sync::Mutex;
use tauri::{Manager, RunEvent};
use tauri_plugin_shell::{process::CommandChild, ShellExt};

struct BackendProcess(Mutex<Option<CommandChild>>);

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .manage(BackendProcess(Mutex::new(None)))
        .setup(|app| {
            // Tauri bundles externalBin beside the main executable, without
            // the source directory prefix or target triple.
            let sidecar_result = app.shell().sidecar("robo-backend");

            match sidecar_result {
                Ok(cmd) => match cmd.set_process_group(true).kill_on_drop(true).spawn() {
                    Ok((mut rx, child)) => {
                        *app.state::<BackendProcess>().0.lock().unwrap() = Some(child);
                        println!("Python sidecar backend started successfully");
                        tauri::async_runtime::spawn(async move {
                            while let Some(event) = rx.recv().await {
                                match event {
                                    tauri_plugin_shell::process::CommandEvent::Stdout(line) => {
                                        println!("[backend] {}", String::from_utf8_lossy(&line));
                                    }
                                    tauri_plugin_shell::process::CommandEvent::Stderr(line) => {
                                        eprintln!("[backend err] {}", String::from_utf8_lossy(&line));
                                    }
                                    _ => {}
                                }
                            }
                        });
                    }
                    Err(e) => {
                        eprintln!(
                            "Info: Sidecar spawn skipped (run backend separately in dev or build sidecar): {}",
                            e
                        );
                    }
                },
                Err(e) => {
                    eprintln!("Info: Sidecar configuration note: {}", e);
                }
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building tauri application")
        .run(|app, event| {
            if let RunEvent::Exit = event {
                if let Some(child) = app.state::<BackendProcess>().0.lock().unwrap().take() {
                    // Include the PyInstaller worker, not just its bootloader.
                    let _ = child.kill();
                }
            }
        });
}
