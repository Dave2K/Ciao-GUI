//! Azioni condivise per la modifica dell'archivio To Do nelle viste Web.

use ciao_core::{TodoArchive, TodoError};
use leptos::prelude::*;

use super::{
    TodoState, persist_todo_archive, todo_error_message, todo_select_duplicate_group,
    todo_select_duplicate_task,
};

/// Crea un gruppo e aggiorna selezione, focus e persistenza.
pub(super) fn add_group(state: &TodoState) {
    if !state.todo_archive_writable.get() {
        state.set_todo_status.set(
            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo."
                .to_owned(),
        );
        return;
    }

    let mut archive = state.todo_archive.get();
    let name = state.todo_group_input.get();

    match archive.add_group(&name) {
        Ok(id) => {
            state.set_todo_expanded_group_id.set(id.clone());
            state.set_todo_selected_group_id.set(id);
            state.set_todo_selected_task_id.set(String::new());
            state.set_todo_group_input.set(String::new());
            state
                .set_todo_task_focus_request
                .update(|request| *request += 1);
            persist_todo_archive(
                archive,
                state.todo_archive_writable,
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
    if !state.todo_archive_writable.get() {
        state.set_todo_status.set(
            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo."
                .to_owned(),
        );
        return;
    }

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
                state.todo_archive_writable,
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
    archive_writable: ReadSignal<bool>,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    group_id: &str,
    task_id: &str,
) {
    if !archive_writable.get() {
        set_status.set(
            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo."
                .to_owned(),
        );
        return;
    }

    let mut archive = archive_signal.get();

    match archive.toggle_task(group_id, task_id) {
        Ok(_) => {
            set_selected_group_id.set(group_id.to_owned());
            set_selected_task_id.set(task_id.to_owned());
            set_expanded_group_id.set(group_id.to_owned());
            persist_todo_archive(archive, archive_writable, set_archive, set_status);
        }
        Err(error) => set_status.set(todo_error_message(&error)),
    }
}
