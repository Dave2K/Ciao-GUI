//! Azioni condivise per la modifica dell'archivio To Do nelle viste Web.

use ciao_core::{TodoArchive, TodoError};
use leptos::prelude::*;

use super::{persist_todo_archive, todo_error_message, TodoState};

/// Crea un gruppo e aggiorna selezione, focus e persistenza.
pub(super) fn add_group(state: &TodoState) {
    let mut archive = state.todo_archive.get();
    let name = state.todo_group_input.get();

    match archive.add_group(&name) {
        Ok(id) => {
            select_todo_group(
                state.set_todo_selected_group_id,
                state.set_todo_selected_task_id,
                state.set_todo_expanded_group_id,
                &id,
            );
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
            select_todo_task(
                set_selected_group_id,
                set_selected_task_id,
                set_expanded_group_id,
                group_id,
                task_id,
            );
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
    let current_group_id = expanded_group_id.get();
    set_todo_group_selection(set_selected_group_id, set_selected_task_id, group_id);
    set_expanded_group_id.set(todo_expanded_group_after_toggle(
        &current_group_id,
        group_id,
    ));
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
    set_delete_request.set(todo_group_delete_request(group_id));
}

/// Richiede la conferma per eliminare un'attività.
pub(super) fn request_todo_task_delete(
    set_delete_request: WriteSignal<(String, String)>,
    group_id: &str,
    task_id: &str,
) {
    set_delete_request.set(todo_task_delete_request(group_id, task_id));
}

/// Normalizza i nomi con le stesse regole dei controlli duplicati di ciao-core.
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Seleziona il gruppo già esistente quando si tenta di crearne un duplicato.
fn todo_select_duplicate_group(
    archive: &TodoArchive,
    name: &str,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    set_duplicate_target: WriteSignal<(String, String)>,
) -> bool {
    let key = todo_duplicate_key(name);
    let Some(group) = archive.groups.iter().find(|group| todo_duplicate_key(&group.name) == key) else {
        return false;
    };
    let group_id = group.id.clone();
    select_todo_group(
        set_selected_group_id,
        set_selected_task_id,
        set_expanded_group_id,
        &group_id,
    );
    set_duplicate_target.set((group_id, String::new()));
    true
}

/// Seleziona l'attività già esistente nel gruppo quando si tenta di duplicarla.
fn todo_select_duplicate_task(
    archive: &TodoArchive,
    group_id: &str,
    text: &str,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    set_duplicate_target: WriteSignal<(String, String)>,
) -> bool {
    let key = todo_duplicate_key(text);
    let Some(group) = archive.groups.iter().find(|group| group.id == group_id) else {
        return false;
    };
    let Some(task) = group.tasks.iter().find(|task| todo_duplicate_key(&task.text) == key) else {
        return false;
    };
    let task_id = task.id.clone();
    select_todo_task(
        set_selected_group_id,
        set_selected_task_id,
        set_expanded_group_id,
        group_id,
        &task_id,
    );
    set_duplicate_target.set((group_id.to_owned(), task_id));
    true
}

/// Calcola l'ID del gruppo espanso dopo un tocco nella vista mobile.
fn todo_expanded_group_after_toggle(current_group_id: &str, requested_group_id: &str) -> String {
    if current_group_id == requested_group_id {
        String::new()
    } else {
        requested_group_id.to_owned()
    }
}

/// Costruisce la richiesta di conferma per l'eliminazione di un gruppo.
fn todo_group_delete_request(group_id: &str) -> (String, String) {
    (group_id.to_owned(), String::new())
}

/// Costruisce la richiesta di conferma per l'eliminazione di un'attività.
fn todo_task_delete_request(group_id: &str, task_id: &str) -> (String, String) {
    (group_id.to_owned(), task_id.to_owned())
}

#[cfg(test)]
mod tests {
    use super::{
        todo_expanded_group_after_toggle, todo_group_delete_request,
        todo_task_delete_request,
    };

    #[test]
    fn espande_un_gruppo_chiuso_e_cambia_gruppo_espanso() {
        assert_eq!(todo_expanded_group_after_toggle("", "group-1"), "group-1");
        assert_eq!(
            todo_expanded_group_after_toggle("group-1", "group-2"),
            "group-2"
        );
    }

    #[test]
    fn richiude_il_gruppo_gia_espanso() {
        assert_eq!(todo_expanded_group_after_toggle("group-1", "group-1"), "");
    }

    #[test]
    fn distingue_le_richieste_di_eliminazione_di_gruppi_e_attivita() {
        assert_eq!(
            todo_group_delete_request("group-1"),
            ("group-1".to_owned(), String::new())
        );
        assert_eq!(
            todo_task_delete_request("group-1", "task-1"),
            ("group-1".to_owned(), "task-1".to_owned())
        );
    }
}
