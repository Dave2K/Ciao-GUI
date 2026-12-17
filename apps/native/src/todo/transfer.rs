//! Importazione ed esportazione JSON dell'archivio To Do.

use std::{
    fs,
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc, Mutex,
    },
};

use ciao_core::TodoArchive;
use robius_file_picker::FileDialog;
use slint::ComponentHandle;

use crate::MainWindow;
use super::storage::save_todo_archive;
use super::messages::todo_error_message;
use super::view::{refresh_todo_window, sorted_todo_groups};

pub(super) fn connect(
    window: &MainWindow,
    todo_archive: &Arc<Mutex<TodoArchive>>,
    storage_ready: &Arc<AtomicBool>,
) {

    // Il selettore di sistema apre e salva JSON anche su Android e iOS.
    // Le callback del selettore arrivano da un thread secondario: gli aggiornamenti
    // della finestra vengono riportati al thread Slint tramite upgrade_in_event_loop.
    let import_state = Arc::clone(todo_archive);
    let import_storage_ready = Arc::clone(storage_ready);
    let import_window = window.as_weak();
    window.on_import_todo(move || {
        let state = Arc::clone(&import_state);
        let weak = import_window.clone();
        // La callback esterna è FnMut: crea una nuova Arc per ogni apertura
        // del selettore, così la callback asincrona interna può acquisirla.
        let callback_storage_ready = Arc::clone(&import_storage_ready);
        let picker = FileDialog::new()
            .add_filter("Archivio To Do JSON", &["json"])
            .pick_file(move |result| {
                let imported = result
                    .map_err(|error| error.to_string())
                    .and_then(|file| file.ok_or_else(|| "Importazione annullata.".to_owned()))
                    .and_then(|file| {
                        let local = file.into_local_file().map_err(|error| error.to_string())?;
                        let json = fs::read_to_string(local.path())
                            .map_err(|error| format!("Lettura del file fallita: {error}"))?;
                        TodoArchive::from_json(&json).map_err(|error| todo_error_message(&error))
                    });

                let _ = weak.upgrade_in_event_loop(move |window| {
                    match imported {
                        Ok(archive) => {
                            // Seleziona il primo gruppo importato: il pannello delle
                            // attività mostra subito i task senza richiedere un tocco.
                            let selected_group_id = sorted_todo_groups(&archive)
                                .first()
                                .map(|group| group.id.clone())
                                .unwrap_or_default();
                            let group_count = archive.groups.len();
                            let task_count = archive.groups.iter()
                                .map(|group| group.tasks.len())
                                .sum::<usize>();

                            // Persisti prima di sostituire lo stato in memoria:
                            // un errore di I/O non deve lasciare dati diversi tra UI e disco.
                            match save_todo_archive(&archive) {
                                Ok(()) => {
                                    *state.lock().expect("lock archivio To Do") = archive.clone();
                                    callback_storage_ready.store(true, Ordering::Release);
                                    window.set_todo_storage_error_message("".into());
                                    window.set_todo_storage_error_open(false);
                                    window.set_todo_storage_error_acknowledged(false);
                                    refresh_todo_window(&window, &archive);
                                    window.set_todo_selected_group_id(selected_group_id.into());
                                    window.set_todo_selected_task_id("".into());
                                    window.set_todo_status(
                                        format!("Importazione completata: {group_count} gruppi e {task_count} attività.").into()
                                    );
                                }
                                Err(error) => window.set_todo_status(error.into()),
                            }
                        }
                        Err(error) => window.set_todo_status(error.into()),
                    }
                });
            });
        if let Err(error) = picker {
            if let Some(window) = import_window.upgrade() {
                window.set_todo_status(format!("Apertura del selettore fallita: {error}").into());
            }
        }
    });

    let export_state = Arc::clone(todo_archive);
    let export_storage_ready = Arc::clone(storage_ready);
    let export_window = window.as_weak();
    window.on_export_todo(move || {
        if !export_storage_ready.load(Ordering::Acquire) {
            if let Some(window) = export_window.upgrade() {
                window.set_todo_storage_error_open(true);
            }
            return;
        }

        let json = {
            let archive = export_state.lock().expect("lock archivio To Do");
            archive.to_json().map_err(|error| todo_error_message(&error))
        };
        let json = match json {
            Ok(json) => json,
            Err(error) => {
                if let Some(window) = export_window.upgrade() {
                    window.set_todo_status(error.into());
                }
                return;
            }
        };
        let weak = export_window.clone();
        let picker = FileDialog::new()
            .set_file_name("todo.json")
            .set_mime_type("application/json")
            .save_data(json.into_bytes(), move |result| {
                let message = match result {
                    Ok(Some(_)) => "Archivio esportato.".to_owned(),
                    Ok(None) => "Esportazione annullata.".to_owned(),
                    Err(error) => format!("Esportazione fallita: {error}"),
                };
                let _ = weak.upgrade_in_event_loop(move |window| {
                    window.set_todo_status(message.into());
                });
            });
        if let Err(error) = picker {
            if let Some(window) = export_window.upgrade() {
                window.set_todo_status(format!("Salvataggio del file fallito: {error}").into());
            }
        }
    });

}
