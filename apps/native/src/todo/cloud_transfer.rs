//! Importazione ed esportazione esplicite dell'archivio To Do su Google Drive.

use std::sync::{
    atomic::{AtomicBool, Ordering},
    Arc, Mutex,
};
use std::thread;

use ciao_core::TodoArchive;
use slint::ComponentHandle;

use crate::{cloud, MainWindow};
use super::{
    messages::todo_error_message,
    storage::save_todo_archive,
    view::refresh_todo_window,
};

enum PendingCloudOperation {
    Export(String),
    Import,
}

pub(super) fn connect(
    window: &MainWindow,
    todo_archive: &Arc<Mutex<TodoArchive>>,
    storage_ready: &Arc<AtomicBool>,
) {
    let operation_busy = Arc::new(AtomicBool::new(false));
    let pending_operation = Arc::new(Mutex::new(None::<PendingCloudOperation>));

    let export_state = Arc::clone(todo_archive);
    let export_storage_ready = Arc::clone(storage_ready);
    let export_busy = Arc::clone(&operation_busy);
    let export_pending = Arc::clone(&pending_operation);
    let export_window = window.as_weak();
    window.on_export_todo_cloud(move || {
        if !export_storage_ready.load(Ordering::Acquire) {
            if let Some(window) = export_window.upgrade() {
                window.set_todo_storage_error_open(true);
            }
            return;
        }

        let json = match export_state.lock() {
            Ok(archive) if archive.groups.is_empty() => return,
            Ok(archive) => archive
                .to_json()
                .map_err(|error| todo_error_message(&error)),
            Err(_) => Err("Archivio To Do bloccato da un errore interno.".to_owned()),
        };
        let json = match json {
            Ok(json) => json,
            Err(error) => {
                if let Some(window) = export_window.upgrade() {
                    show_cloud_error(&window, error);
                }
                return;
            }
        };

        match cloud::authorization_required() {
            Ok(true) => {
                *export_pending.lock().expect("lock operazione cloud in attesa") =
                    Some(PendingCloudOperation::Export(json));
                if let Some(window) = export_window.upgrade() {
                    window.set_todo_cloud_auth_notice_open(true);
                }
            }
            Ok(false) => start_export(
                export_window.clone(),
                Arc::clone(&export_busy),
                json,
            ),
            Err(error) => {
                if let Some(window) = export_window.upgrade() {
                    show_cloud_error(&window, error);
                }
            }
        }
    });

    let import_state = Arc::clone(todo_archive);
    let import_storage_ready = Arc::clone(storage_ready);
    let import_busy = Arc::clone(&operation_busy);
    let import_pending = Arc::clone(&pending_operation);
    let import_window = window.as_weak();
    window.on_import_todo_cloud(move || {
        match cloud::authorization_required() {
            Ok(true) => {
                *import_pending.lock().expect("lock operazione cloud in attesa") =
                    Some(PendingCloudOperation::Import);
                if let Some(window) = import_window.upgrade() {
                    window.set_todo_cloud_auth_notice_open(true);
                }
            }
            Ok(false) => start_import(
                import_window.clone(),
                Arc::clone(&import_busy),
                Arc::clone(&import_state),
                Arc::clone(&import_storage_ready),
            ),
            Err(error) => {
                if let Some(window) = import_window.upgrade() {
                    show_cloud_error(&window, error);
                }
            }
        }
    });

    let continue_pending = Arc::clone(&pending_operation);
    let continue_window = window.as_weak();
    let continue_busy = Arc::clone(&operation_busy);
    let continue_state = Arc::clone(todo_archive);
    let continue_storage_ready = Arc::clone(storage_ready);
    window.on_continue_todo_cloud_operation(move || {
        let pending = continue_pending
            .lock()
            .expect("lock operazione cloud in attesa")
            .take();
        match pending {
            Some(PendingCloudOperation::Export(json)) => start_export(
                continue_window.clone(),
                Arc::clone(&continue_busy),
                json,
            ),
            Some(PendingCloudOperation::Import) => start_import(
                continue_window.clone(),
                Arc::clone(&continue_busy),
                Arc::clone(&continue_state),
                Arc::clone(&continue_storage_ready),
            ),
            None => {}
        }
    });

    let cancel_pending = Arc::clone(&pending_operation);
    window.on_cancel_todo_cloud_operation(move || {
        cancel_pending
            .lock()
            .expect("lock operazione cloud in attesa")
            .take();
    });
}

fn start_export(
    window: slint::Weak<MainWindow>,
    busy: Arc<AtomicBool>,
    json: String,
) {
    if !begin_operation(&window, &busy) {
        return;
    }
    if let Some(window) = window.upgrade() {
        window.set_todo_cloud_export_in_progress(true);
        window.set_todo_status("Esportazione su Google Drive in corso…".into());
    }

    let worker_window = window.clone();
    let spawn_error_window = window.clone();
    let worker_busy = Arc::clone(&busy);
    let spawn_result = thread::Builder::new()
        .name("ciao-gui-google-drive-export".to_owned())
        .spawn(move || {
            let result = run_cloud_operation("Esportazione Google Drive", || {
                cloud::upload_todo_json(&json)
            });
            worker_busy.store(false, Ordering::Release);
            if let Err(error) = worker_window.upgrade_in_event_loop(move |window| {
                window.set_todo_cloud_export_in_progress(false);
                window.set_todo_cloud_actions_busy(false);
                match result {
                    Ok(()) => {
                        window.set_todo_status(
                            "Archivio To Do esportato su Google Drive.".into()
                        );
                        window.set_todo_cloud_export_success_open(true);
                    },
                    Err(error) => show_cloud_error(&window, error),
                }
            }) {
                crate::logging::error(format_args!(
                    "Aggiornamento della UI dopo l'esportazione cloud fallito: {error}"
                ));
            }
        });
    if let Err(error) = spawn_result {
        busy.store(false, Ordering::Release);
        if let Some(window) = spawn_error_window.upgrade() {
            window.set_todo_cloud_export_in_progress(false);
            window.set_todo_cloud_actions_busy(false);
            show_cloud_error(
                &window,
                format!("Avvio dell'esportazione cloud fallito: {error}"),
            );
        }
    }
}

fn start_import(
    window: slint::Weak<MainWindow>,
    busy: Arc<AtomicBool>,
    state: Arc<Mutex<TodoArchive>>,
    storage_ready: Arc<AtomicBool>,
) {
    if !begin_operation(&window, &busy) {
        return;
    }
    if let Some(window) = window.upgrade() {
        window.set_todo_cloud_import_in_progress(true);
        window.set_todo_status("Download da Google Drive in corso…".into());
    }

    let worker_window = window.clone();
    let spawn_error_window = window.clone();
    let worker_busy = Arc::clone(&busy);
    let spawn_result = thread::Builder::new()
        .name("ciao-gui-google-drive-import".to_owned())
        .spawn(move || {
            let result = run_cloud_operation("Importazione Google Drive", || {
                cloud::download_todo_json().and_then(|json| {
                    TodoArchive::from_json(&json).map_err(|error| todo_error_message(&error))
                })
            });
            worker_busy.store(false, Ordering::Release);
            if let Err(error) = worker_window.upgrade_in_event_loop(move |window| {
                let outcome = match result {
                    Ok(archive) => {
                        let group_count = archive.groups.len();
                        let task_count = archive.groups.iter()
                            .map(|group| group.tasks.len())
                            .sum::<usize>();

                        save_todo_archive(&archive).map(|()| {
                            *state.lock().expect("lock archivio To Do") = archive.clone();
                            storage_ready.store(true, Ordering::Release);
                            window.set_todo_storage_error_message("".into());
                            window.set_todo_storage_error_open(false);
                            window.set_todo_storage_error_acknowledged(false);
                            // L'importazione sostituisce l'archivio: chiude ogni gruppo
                            // eventualmente aperto e azzera la selezione precedente.
                            window.set_todo_expanded_group_id("".into());
                            window.set_todo_selected_group_id("".into());
                            window.set_todo_selected_task_id("".into());
                            refresh_todo_window(&window, &archive);
                            format!(
                                "Importazione da Google Drive completata: {group_count} gruppi e {task_count} attività."
                            )
                        })
                    }
                    Err(error) => Err(error),
                };
                window.set_todo_cloud_import_in_progress(false);
                window.set_todo_cloud_actions_busy(false);
                match outcome {
                    Ok(message) => window.set_todo_status(message.into()),
                    Err(error) => show_cloud_error(&window, error),
                }
            }) {
                crate::logging::error(format_args!(
                    "Aggiornamento della UI dopo l'importazione cloud fallito: {error}"
                ));
            }
        });
    if let Err(error) = spawn_result {
        busy.store(false, Ordering::Release);
        if let Some(window) = spawn_error_window.upgrade() {
            window.set_todo_cloud_import_in_progress(false);
            window.set_todo_cloud_actions_busy(false);
            show_cloud_error(
                &window,
                format!("Avvio dell'importazione cloud fallito: {error}"),
            );
        }
    }
}

fn run_cloud_operation<T>(
    operation_name: &str,
    operation: impl FnOnce() -> Result<T, String>,
) -> Result<T, String> {
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(operation)) {
        Ok(result) => result,
        Err(payload) => {
            let detail = payload
                .downcast_ref::<String>()
                .map(String::as_str)
                .or_else(|| payload.downcast_ref::<&str>().copied())
                .unwrap_or("dettagli non disponibili");
            Err(format!(
                "{operation_name} interrotta da un errore interno: {detail}"
            ))
        }
    }
}

fn show_cloud_error(window: &MainWindow, message: String) {
    crate::logging::error(format_args!("Errore Google Drive: {message}"));
    window.set_todo_status(message.clone().into());
    window.set_todo_cloud_error_message(message.into());
    window.set_todo_cloud_error_open(true);
}

fn begin_operation(window: &slint::Weak<MainWindow>, busy: &AtomicBool) -> bool {
    if busy
        .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
        .is_err()
    {
        if let Some(window) = window.upgrade() {
            window.set_todo_status("È già in corso un'operazione Google Drive.".into());
        }
        return false;
    }

    if let Some(window) = window.upgrade() {
        window.set_todo_cloud_actions_busy(true);
    }
    true
}
