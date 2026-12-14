//! Gestione degli eventi e coordinamento dell'archivio To Do.

mod storage;
mod view;

use std::fs;
use std::sync::{Arc, Mutex};

use ciao_core::TodoArchive;
use robius_file_picker::FileDialog;

use crate::MainWindow;
use self::storage::{load_todo_archive, save_todo_archive, todo_storage_path, update_todo_archive};
use self::view::{
    refresh_todo_task_rows, refresh_todo_window, select_duplicate_group, select_duplicate_task,
    sorted_todo_groups, sorted_todo_tasks, todo_group_list_index, todo_group_row_index,
    todo_task_list_index, todo_task_row_index,
};

pub(super) fn connect(window: &MainWindow) {
        // Archivio locale: una copia privata per ogni installazione del programma.
        // Il percorso segue le directory dati standard di Linux, Windows, macOS,
        // Android e iOS; sul Web viene usato IndexedDB nell'app dedicata.
        let todo_archive = Arc::new(Mutex::new(load_todo_archive()));
        {
            let archive = todo_archive.lock().expect("lock archivio To Do");
            refresh_todo_window(&window, &archive);
            if let Err(error) = todo_storage_path() {
                window.set_todo_status(format!("Archivio locale non disponibile: {error}").into());
            }
        }
    
        let selection_state = Arc::clone(&todo_archive);
        let selection_window = window.as_weak();
        window.on_todo_group_selection_changed(move |group_id| {
            if let Some(window) = selection_window.upgrade() {
                if let Ok(archive) = selection_state.lock() {
                    refresh_todo_task_rows(&window, &archive, group_id.as_str());
                }
            }
        });
    
        let add_group_state = Arc::clone(&todo_archive);
        let add_group_window = window.as_weak();
        window.on_add_todo_group(move |name| {
            let result = update_todo_archive(&add_group_state, |archive| {
                archive.add_group(name.as_str())
            });
            if let Some(window) = add_group_window.upgrade() {
                match result {
                    Ok((id, archive)) => {
                        refresh_todo_window(&window, &archive);
                        window.set_todo_selected_group_id(id.clone().into());
                        window.set_todo_expanded_group_id(id.into());
                        window.set_todo_selected_task_id("".into());
                        window.set_todo_group_input("".into());
                        window.set_todo_focus_task_token(
                            window.get_todo_focus_task_token() + 1
                        );
                        window.set_todo_status("Gruppo creato e salvato.".into());
                    }
                    Err(error) => {
                        let is_duplicate = error.starts_with("Esiste già ");
                        window.set_todo_status(error.into());
                        if is_duplicate {
                            dismiss_todo_mobile_keyboard(&window);
                            if let Ok(archive) = add_group_state.lock() {
                                select_duplicate_group(&window, &archive, name.as_str());
                            }
                            window.set_todo_duplicate_alert_open(true);
                        }
                    },
                }
            }
        });
    
        let add_task_state = Arc::clone(&todo_archive);
        let add_task_window = window.as_weak();
        window.on_add_todo_task(move |group_id, text| {
            let result = update_todo_archive(&add_task_state, |archive| {
                archive.add_task(group_id.as_str(), text.as_str())
            });
            if let Some(window) = add_task_window.upgrade() {
                match result {
                    Ok((id, archive)) => {
                        refresh_todo_window(&window, &archive);
                        window.set_todo_selected_task_id(id.into());
                        window.set_todo_task_input("".into());
                        window.set_todo_status("Attività aggiunta e salvata.".into());
                    }
                    Err(error) => {
                        let is_duplicate = error.starts_with("Esiste già ");
                        window.set_todo_status(error.into());
                        if is_duplicate {
                            dismiss_todo_mobile_keyboard(&window);
                            if let Ok(archive) = add_task_state.lock() {
                                select_duplicate_task(&window, &archive, group_id.as_str(), text.as_str());
                            }
                            window.set_todo_duplicate_alert_open(true);
                        }
                    },
                }
            }
        });
    
        let toggle_state = Arc::clone(&todo_archive);
        let toggle_window = window.as_weak();
        window.on_toggle_todo_task(move |group_id, task_id| {
            let result = update_todo_archive(&toggle_state, |archive| {
                archive.toggle_task(group_id.as_str(), task_id.as_str())
            });
            if let Some(window) = toggle_window.upgrade() {
                match result {
                    Ok((completed, archive)) => {
                        refresh_todo_window(&window, &archive);
                        window.set_todo_selected_group_id(group_id);
                        window.set_todo_selected_task_id(task_id);
                        window.set_todo_status(
                            if completed { "Attività completata." } else { "Attività riaperta." }.into()
                        );
                    }
                    Err(error) => window.set_todo_status(error.into()),
                }
            }
        });
    
        // La navigazione da tastiera seleziona la voce precedente o successiva
        // nel gruppo attivo e riutilizza il token di scorrimento della ListView.
        let navigate_state = Arc::clone(&todo_archive);
        let navigate_window = window.as_weak();
        window.on_navigate_todo_task(move |direction| {
            let Some(window) = navigate_window.upgrade() else {
                return;
            };
            if direction == 0 {
                return;
            }
    
            let group_id = window.get_todo_selected_group_id().to_string();
            let selected_task_id = window.get_todo_selected_task_id().to_string();
            if group_id.is_empty() {
                return;
            }
    
            let selection = navigate_state.lock().ok().and_then(|archive| {
                let group = archive.groups.iter().find(|group| group.id == group_id)?;
                if group.tasks.is_empty() {
                    return None;
                }
    
                let tasks = sorted_todo_tasks(group);
                let current_index = tasks.iter()
                    .position(|task| task.id == selected_task_id);
                let next_index = match (current_index, direction > 0) {
                    (Some(index), true) => (index + 1).min(tasks.len() - 1),
                    (Some(index), false) => index.saturating_sub(1),
                    (None, true) => 0,
                    (None, false) => tasks.len() - 1,
                };
    
                let task_id = tasks[next_index].id.clone();
                let row_index = todo_task_row_index(&archive, &group_id, &task_id)?;
                let list_index = todo_task_list_index(&archive, &group_id, &task_id)?;
                Some((task_id, row_index, list_index))
            });
    
            if let Some((task_id, row_index, list_index)) = selection {
                window.set_todo_selected_task_id(task_id.into());
                window.set_todo_task_list_row_index(list_index);
                window.set_todo_duplicate_row_index(row_index);
                window.set_todo_duplicate_is_group(false);
                window.set_todo_duplicate_scroll_token(
                    window.get_todo_duplicate_scroll_token() + 1
                );
            }
        });
    
        // La navigazione da tastiera seleziona il gruppo precedente o successivo
        // e chiede alla ListView di mantenerlo visibile.
        let navigate_group_state = Arc::clone(&todo_archive);
        let navigate_group_window = window.as_weak();
        window.on_navigate_todo_group(move |direction| {
            let Some(window) = navigate_group_window.upgrade() else {
                return;
            };
            if direction == 0 {
                return;
            }
    
            let selected_group_id = window.get_todo_selected_group_id().to_string();
            let selection = navigate_group_state.lock().ok().and_then(|archive| {
                let groups = sorted_todo_groups(&archive);
                if groups.is_empty() {
                    return None;
                }
    
                let current_index = groups.iter()
                    .position(|group| group.id == selected_group_id);
                let next_index = match (current_index, direction > 0) {
                    (Some(index), true) => (index + 1).min(groups.len() - 1),
                    (Some(index), false) => index.saturating_sub(1),
                    (None, true) => 0,
                    (None, false) => groups.len() - 1,
                };
    
                let group_id = groups[next_index].id.clone();
                let row_index = todo_group_row_index(&archive, &group_id)?;
                let list_index = todo_group_list_index(&archive, &group_id)?;
                Some((group_id, row_index, list_index))
            });
    
            if let Some((group_id, row_index, list_index)) = selection {
                window.set_todo_expanded_group_id(group_id.clone().into());
                window.set_todo_selected_group_id(group_id.into());
                window.set_todo_selected_task_id("".into());
                window.set_todo_duplicate_row_index(row_index);
                window.set_todo_group_list_row_index(list_index);
                window.set_todo_duplicate_is_group(true);
                window.set_todo_duplicate_scroll_token(
                    window.get_todo_duplicate_scroll_token() + 1
                );
            }
        });
    
        let delete_state = Arc::clone(&todo_archive);
        let delete_window = window.as_weak();
        window.on_delete_todo_selection(move |group_id, task_id| {
            let result = update_todo_archive(&delete_state, |archive| {
                if task_id.is_empty() {
                    archive.delete_group(group_id.as_str())
                } else {
                    archive.delete_task(group_id.as_str(), task_id.as_str())
                }
            });
            if let Some(window) = delete_window.upgrade() {
                match result {
                    Ok(((), archive)) => {
                        refresh_todo_window(&window, &archive);
                        if task_id.is_empty() {
                            window.set_todo_selected_group_id("".into());
                        } else {
                            // Mantiene selezionato il gruppo dopo l'eliminazione di una sola attività.
                            window.set_todo_selected_group_id(group_id);
                        }
                        window.set_todo_selected_task_id("".into());
                        window.set_todo_status("Elemento eliminato.".into());
                    }
                    Err(error) => window.set_todo_status(error.into()),
                }
            }
        });
    
        // Il selettore di sistema apre e salva JSON anche su Android e iOS.
        // Le callback del selettore arrivano da un thread secondario: gli aggiornamenti
        // della finestra vengono riportati al thread Slint tramite upgrade_in_event_loop.
        let import_state = Arc::clone(&todo_archive);
        let import_window = window.as_weak();
        window.on_import_todo(move || {
            let state = Arc::clone(&import_state);
            let weak = import_window.clone();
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
                            TodoArchive::from_json(&json)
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
    
        let export_state = Arc::clone(&todo_archive);
        let export_window = window.as_weak();
        window.on_export_todo(move || {
            let json = {
                let archive = export_state.lock().expect("lock archivio To Do");
                archive.to_json()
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

/// Chiude la tastiera virtuale quando un duplicato viene rilevato su mobile.
/// Su desktop non rimuove il focus: non c'è una tastiera virtuale da nascondere.
fn dismiss_todo_mobile_keyboard(window: &MainWindow) {
    #[cfg(any(target_os = "ios", target_os = "android"))]
    window.set_dismiss_keyboard_token(window.get_dismiss_keyboard_token() + 1);

    #[cfg(not(any(target_os = "ios", target_os = "android")))]
    let _ = window;
}
