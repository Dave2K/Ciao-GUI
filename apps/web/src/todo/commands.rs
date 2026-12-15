//! Azioni condivise per la modifica dell'archivio To Do nelle viste Web.

use ciao_core::{TodoArchive, TodoError};
use leptos::prelude::*;

use super::{
    persist_todo_archive, todo_error_message, todo_select_duplicate_group,
    todo_select_duplicate_task, TodoState,
};

/// Crea un gruppo e aggiorna selezione, focus e persistenza.
pub(super) fn add_group(state: &TodoState) {
    let mut archive = state.todo_archive.get();
    let name = state.todo_group_input.get();

    match archive.add_group(&name) {
        Ok(id) => {
            state.set_todo_expanded_group_id.set(id.clone());
            state.set_todo_selected_group_id.set(id);
            state.set_todo_selected_task_id.set(String::new());
            state.set_todo_group_input.set(String::new());
            state.set_todo_task_focus_request
                .update(|request| *request += 1);
            persist_todo_archive(
                archive,
                state.set_todo_archive,
                state.set_todo_status,
            );
        }
        Err(error) => {
            if matches!(&error, TodoError::DuplicateGroupName) {
                todo_select_duplicate_group(
                    &archive,
                    &name,
                    state.set_todo_selected_group_id,
                    state.set_todo_selected_task_id,
                    state.set_todo_expanded_group_id,
                    state.set_todo_duplicate_target,
                );
                state.set_todo_duplicate_alert_open.set(true);
            }
            state.set_todo_status.set(todo_error_message(&error));
        }
    }
}

/// Crea un'attività nel gruppo indicato e aggiorna selezione e persistenza.
pub(super) fn add_task(state: &TodoState, group_id: &str) {
    if group_id.is_empty() {
        return;
    }

    let mut archive = state.todo_archive.get();
    let text = state.todo_task_input.get();

    match archive.add_task(group_id, &text) {
        Ok(id) => {
            state.set_todo_selected_task_id.set(id);
            state.set_todo_expanded_group_id.set(group_id.to_owned());
            state.set_todo_task_input.set(String::new());
            persist_todo_archive(
                archive,
                state.set_todo_archive,
                state.set_todo_status,
            );
        }
        Err(error) => {
            if matches!(&error, TodoError::DuplicateTaskText) {
                todo_select_duplicate_task(
                    &archive,
                    group_id,
                    &text,
                    state.set_todo_selected_group_id,
                    state.set_todo_selected_task_id,
                    state.set_todo_expanded_group_id,
                    state.set_todo_duplicate_target,
                );
                state.set_todo_duplicate_alert_open.set(true);
            }
            state.set_todo_status.set(todo_error_message(&error));
        }
    }
}

/// Inverte lo stato di un'attività e aggiorna in modo uniforme entrambe le viste.
pub(super) fn toggle_todo_task(
    archive_signal: ReadSignal<TodoArchive>,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    group_id: &str,
    task_id: &str,
) {
    let mut archive = archive_signal.get();

    match archive.toggle_task(group_id, task_id) {
        Ok(_) => {
            set_selected_group_id.set(group_id.to_owned());
            set_selected_task_id.set(task_id.to_owned());
            set_expanded_group_id.set(group_id.to_owned());
            persist_todo_archive(archive, set_archive, set_status);
        }
        Err(error) => set_status.set(todo_error_message(&error)),
    }
}

/// Aggiorna la selezione del gruppo e azzera quella dell'attività.
fn set_todo_group_selection(
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    group_id: &str,
) {
    set_selected_group_id.set(group_id.to_owned());
    set_selected_task_id.set(String::new());
}

/// Seleziona un gruppo e lo mantiene aperto.
pub(super) fn select_todo_group(
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    group_id: &str,
) {
    set_todo_group_selection(set_selected_group_id, set_selected_task_id, group_id);
    set_expanded_group_id.set(group_id.to_owned());
}

/// Seleziona un gruppo e ne inverte l'espansione nella vista mobile.
pub(super) fn toggle_todo_group_expansion(
    expanded_group_id: ReadSignal<String>,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    group_id: &str,
) {
    let is_expanded = expanded_group_id.get() == group_id;
    set_todo_group_selection(set_selected_group_id, set_selected_task_id, group_id);
    set_expanded_group_id.set(if is_expanded {
        String::new()
    } else {
        group_id.to_owned()
    });
}

/// Seleziona un'attività e apre il gruppo che la contiene.
pub(super) fn select_todo_task(
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    group_id: &str,
    task_id: &str,
) {
    set_selected_group_id.set(group_id.to_owned());
    set_selected_task_id.set(task_id.to_owned());
    set_expanded_group_id.set(group_id.to_owned());
}

/// Richiede la conferma per eliminare un gruppo.
pub(super) fn request_todo_group_delete(
    set_delete_request: WriteSignal<(String, String)>,
    group_id: &str,
) {
    set_delete_request.set((group_id.to_owned(), String::new()));
}

/// Richiede la conferma per eliminare un'attività.
pub(super) fn request_todo_task_delete(
    set_delete_request: WriteSignal<(String, String)>,
    group_id: &str,
    task_id: &str,
) {
    set_delete_request.set((group_id.to_owned(), task_id.to_owned()));
}
