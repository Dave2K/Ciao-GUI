//! Callback To Do per selezione e modifiche dell'archivio.

use std::sync::{
    Arc, Mutex,
    atomic::{AtomicBool, Ordering},
};

use ciao_core::{TodoArchive, TodoError};
use slint::ComponentHandle;

use super::schedule_group_focus_if_empty;
use super::storage::{TodoActionError, update_todo_archive};
use super::view::{
    refresh_todo_task_rows, refresh_todo_window, select_duplicate_group, select_duplicate_task,
};
use crate::MainWindow;

pub(super) fn connect(
    window: &MainWindow,
    todo_archive: &Arc<Mutex<TodoArchive>>,
    storage_ready: &Arc<AtomicBool>,
) {
    let selection_state = Arc::clone(todo_archive);
    let selection_window = window.as_weak();
    window.on_todo_group_selection_changed(move |group_id| {
        if let Some(window) = selection_window.upgrade() {
            if let Ok(archive) = selection_state.lock() {
                refresh_todo_task_rows(&window, &archive, group_id.as_str());
            }
        }
    });

    let add_group_state = Arc::clone(todo_archive);
    let add_group_storage_ready = Arc::clone(storage_ready);
    let add_group_window = window.as_weak();
    window.on_add_todo_group(move |name| {
        let result = update_todo_archive(&add_group_state, &add_group_storage_ready, |archive| {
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
                    window.set_todo_focus_task_token(window.get_todo_focus_task_token() + 1);
                    window.set_todo_status("Gruppo creato e salvato.".into());
                }
                Err(error) => {
                    let is_duplicate = matches!(
                        &error,
                        TodoActionError::Domain(TodoError::DuplicateGroupName)
                    );
                    report_todo_action_error(&window, &error, &add_group_storage_ready);
                    if is_duplicate {
                        dismiss_todo_mobile_keyboard(&window);
                        if let Ok(archive) = add_group_state.lock() {
                            select_duplicate_group(&window, &archive, name.as_str());
                        }
                        window.set_todo_duplicate_alert_open(true);
                    }
                }
            }
        }
    });

    let add_task_state = Arc::clone(todo_archive);
    let add_task_storage_ready = Arc::clone(storage_ready);
    let add_task_window = window.as_weak();
    window.on_add_todo_task(move |group_id, text| {
        let result = update_todo_archive(&add_task_state, &add_task_storage_ready, |archive| {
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
                    let is_duplicate = matches!(
                        &error,
                        TodoActionError::Domain(TodoError::DuplicateTaskText)
                    );
                    report_todo_action_error(&window, &error, &add_task_storage_ready);
                    if is_duplicate {
                        dismiss_todo_mobile_keyboard(&window);
                        if let Ok(archive) = add_task_state.lock() {
                            select_duplicate_task(
                                &window,
                                &archive,
                                group_id.as_str(),
                                text.as_str(),
                            );
                        }
                        window.set_todo_duplicate_alert_open(true);
                    }
                }
            }
        }
    });

    let toggle_state = Arc::clone(todo_archive);
    let toggle_storage_ready = Arc::clone(storage_ready);
    let toggle_window = window.as_weak();
    window.on_toggle_todo_task(move |group_id, task_id| {
        let result = update_todo_archive(&toggle_state, &toggle_storage_ready, |archive| {
            archive.toggle_task(group_id.as_str(), task_id.as_str())
        });
        if let Some(window) = toggle_window.upgrade() {
            match result {
                Ok((completed, archive)) => {
                    refresh_todo_window(&window, &archive);
                    window.set_todo_selected_group_id(group_id);
                    window.set_todo_selected_task_id(task_id);
                    window.set_todo_status(
                        if completed {
                            "Attività completata."
                        } else {
                            "Attività riaperta."
                        }
                        .into(),
                    );
                }
                Err(error) => report_todo_action_error(&window, &error, &toggle_storage_ready),
            }
        }
    });

    let delete_state = Arc::clone(todo_archive);
    let delete_storage_ready = Arc::clone(storage_ready);
    let delete_window = window.as_weak();
    window.on_delete_todo_selection(move |group_id, task_id| {
        let result = update_todo_archive(&delete_state, &delete_storage_ready, |archive| {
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
                        if archive.groups.is_empty() {
                            // Il gruppo appena eliminato era l'ultimo: porta il cursore
                            // su Nuovo gruppo dopo l'aggiornamento del modello Slint.
                            schedule_group_focus_if_empty(
                                delete_window.clone(),
                                Arc::clone(&delete_state),
                            );
                        }
                    } else {
                        // Mantiene selezionato il gruppo dopo l'eliminazione di una sola attività.
                        window.set_todo_selected_group_id(group_id);
                    }
                    window.set_todo_selected_task_id("".into());
                    window.set_todo_status("Elemento eliminato.".into());
                }
                Err(error) => report_todo_action_error(&window, &error, &delete_storage_ready),
            }
        }
    });
}

fn report_todo_action_error(
    window: &MainWindow,
    error: &TodoActionError,
    storage_ready: &AtomicBool,
) {
    if !storage_ready.load(Ordering::Acquire) {
        window.set_todo_storage_error_open(true);
    } else {
        window.set_todo_status(error.message().into());
    }
}

/// Chiude la tastiera virtuale quando un duplicato viene rilevato su mobile.
/// Su desktop non rimuove il focus: non c'è una tastiera virtuale da nascondere.
fn dismiss_todo_mobile_keyboard(window: &MainWindow) {
    #[cfg(any(target_os = "ios", target_os = "android"))]
    window.set_dismiss_keyboard_token(window.get_dismiss_keyboard_token() + 1);

    #[cfg(not(any(target_os = "ios", target_os = "android")))]
    let _ = window;
}
