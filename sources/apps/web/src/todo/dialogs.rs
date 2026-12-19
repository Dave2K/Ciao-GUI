//! Dialoghi di conferma e avvisi del To Do Web.

use leptos::{html, prelude::*};

use super::{persist_todo_archive, todo_error_message, trigger_todo_duplicate_highlight, TodoState};

/// Gestisce Invio ed Esc per le finestre modali del To Do.
pub(crate) fn handle_todo_dialog_keydown(
    event: web_sys::KeyboardEvent,
    state: &TodoState,
) {
    let key = event.key();
    if key != "Enter" && key != "Escape" {
        return;
    }

    let delete_request = state.todo_delete_request.get();
    let delete_open = !delete_request.0.is_empty();
    let duplicate_open = state.todo_duplicate_alert_open.get();
    let import_open = state.todo_import_confirm_open.get();

    if !delete_open && !duplicate_open && !import_open {
        return;
    }

    event.prevent_default();
    event.stop_propagation();

    let confirm = key == "Enter";

    if delete_open {
        if confirm && !state.todo_archive_writable.get() {
            state.set_todo_status.set(
                "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo.".to_owned(),
            );
            return;
        }
        if confirm {
            let (group_id, task_id) = delete_request;
            let mut archive = state.todo_archive.get();
            let result = if task_id.is_empty() {
                archive.delete_group(&group_id)
            } else {
                archive.delete_task(&group_id, &task_id)
            };
            match result {
                Ok(()) => {
                    if task_id.is_empty() {
                        state.set_todo_selected_group_id.set(String::new());
                        state.set_todo_selected_task_id.set(String::new());
                        state.set_todo_expanded_group_id.set(String::new());
                    } else if state.todo_selected_group_id.get() == group_id
                        && state.todo_selected_task_id.get() == task_id {
                        state.set_todo_selected_task_id.set(String::new());
                    }
                    persist_todo_archive(
                        archive,
                        state.todo_archive_writable,
                        state.set_todo_archive,
                        state.set_todo_status,
                    );
                }
                Err(error) => state.set_todo_status.set(todo_error_message(&error)),
            }
        }
        state.set_todo_delete_request.set((String::new(), String::new()));
    } else if duplicate_open {
        let target = state.todo_duplicate_target.get();
        state.set_todo_duplicate_alert_open.set(false);
        state.set_todo_status.set(String::new());
        trigger_todo_duplicate_highlight(target, state.set_todo_duplicate_highlight);
    } else if import_open {
        state.set_todo_import_confirm_open.set(false);
        if confirm {
            if let Some(input) = state.todo_import_input.get() {
                input.click();
            }
        }
    }
}

#[component]
pub(crate) fn TodoDialogs(state: TodoState) -> impl IntoView {
    let delete_dialog_ref = NodeRef::<html::Section>::new();
    let duplicate_dialog_ref = NodeRef::<html::Section>::new();
    let import_dialog_ref = NodeRef::<html::Section>::new();

    // Ogni finestra riceve davvero il focus quando viene montata.
    let delete_focus_ref = delete_dialog_ref.clone();
    let delete_focus_request = state.todo_delete_request;
    Effect::new(move |_| {
        if !delete_focus_request.get().0.is_empty() {
            if let Some(dialog) = delete_focus_ref.get() {
                let _ = dialog.focus();
            }
        }
    });

    let duplicate_focus_ref = duplicate_dialog_ref.clone();
    let duplicate_focus_request = state.todo_duplicate_alert_open;
    Effect::new(move |_| {
        if duplicate_focus_request.get() {
            if let Some(dialog) = duplicate_focus_ref.get() {
                let _ = dialog.focus();
            }
        }
    });

    let import_focus_ref = import_dialog_ref.clone();
    let import_focus_request = state.todo_import_confirm_open;
    Effect::new(move |_| {
        if import_focus_request.get() {
            if let Some(dialog) = import_focus_ref.get() {
                let _ = dialog.focus();
            }
        }
    });

    let TodoState {
        todo_archive, set_todo_archive, todo_archive_writable,
        todo_selected_group_id, set_todo_selected_group_id,
        todo_selected_task_id, set_todo_selected_task_id,
        set_todo_expanded_group_id,
        todo_delete_request, set_todo_delete_request,
        todo_import_confirm_open, set_todo_import_confirm_open,
        todo_duplicate_alert_open, set_todo_duplicate_alert_open,
        todo_duplicate_target, set_todo_duplicate_highlight,
        todo_status, set_todo_status, todo_import_input,
        ..
    } = state;

    view! {
        <>
            <Show when=move || !todo_delete_request.get().0.is_empty() fallback=|| ()>
                <div class="todo-confirm-overlay">
                    <section
                        class="todo-confirm-dialog"
                        role="alertdialog"
                        aria-modal="true"
                        aria-labelledby="todo-confirm-title"
                        tabindex="-1"
                        node_ref=delete_dialog_ref
                    >
                        <h2 id="todo-confirm-title">"Conferma eliminazione"</h2>
                        <p>
                            {move || {
                                let (_, task_id) = todo_delete_request.get();
                                if task_id.is_empty() {
                                    "Eliminare il gruppo e tutte le attività?".to_owned()
                                } else {
                                    "Eliminare l'attività selezionata?".to_owned()
                                }
                            }}
                        </p>
                        <div class="todo-confirm-actions">
                            <button
                                class="todo-confirm-cancel"
                                type="button"
                                on:click=move |_| set_todo_delete_request.set((String::new(), String::new()))
                            >"Annulla"</button>
                            <button
                                class="todo-confirm-delete"
                                type="button"
                                on:click=move |_| {
                                    let (group_id, task_id) = todo_delete_request.get();
                                    if group_id.is_empty() { return; }
                                    if !todo_archive_writable.get() {
                                        set_todo_status.set(
                                            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo.".to_owned(),
                                        );
                                        set_todo_delete_request.set((String::new(), String::new()));
                                        return;
                                    }
                                    let mut archive = todo_archive.get();
                                    let result = if task_id.is_empty() {
                                        archive.delete_group(&group_id)
                                    } else {
                                        archive.delete_task(&group_id, &task_id)
                                    };
                                    match result {
                                        Ok(()) => {
                                            if task_id.is_empty() {
                                                set_todo_selected_group_id.set(String::new());
                                                set_todo_selected_task_id.set(String::new());
                                                set_todo_expanded_group_id.set(String::new());
                                            } else if todo_selected_group_id.get() == group_id
                                                && todo_selected_task_id.get() == task_id {
                                                set_todo_selected_task_id.set(String::new());
                                            }
                                            persist_todo_archive(archive, todo_archive_writable, set_todo_archive, set_todo_status);
                                        }
                                        Err(error) => set_todo_status.set(todo_error_message(&error)),
                                    }
                                    set_todo_delete_request.set((String::new(), String::new()));
                                }
                            >"Elimina"</button>
                        </div>
                    </section>
                </div>
            </Show>

            <Show when=move || todo_duplicate_alert_open.get() fallback=|| ()>
                <div class="todo-confirm-overlay">
                    <section
                        class="todo-confirm-dialog"
                        role="alertdialog"
                        aria-modal="true"
                        aria-labelledby="todo-duplicate-title"
                        tabindex="-1"
                        node_ref=duplicate_dialog_ref
                    >
                        <h2 id="todo-duplicate-title">"Elemento già presente"</h2>
                        <p>{move || todo_status.get()}</p>
                        <div class="todo-confirm-actions">
                            <button
                                class="todo-confirm-continue"
                                type="button"
                                on:click=move |_| {
                                    let target = todo_duplicate_target.get();
                                    set_todo_duplicate_alert_open.set(false);
                                    set_todo_status.set(String::new());
                                    trigger_todo_duplicate_highlight(target, set_todo_duplicate_highlight);
                                }
                            >"OK"</button>
                        </div>
                    </section>
                </div>
            </Show>

            <Show when=move || todo_import_confirm_open.get() fallback=|| ()>
                <div class="todo-confirm-overlay">
                    <section
                        class="todo-confirm-dialog"
                        role="alertdialog"
                        aria-modal="true"
                        aria-labelledby="todo-import-confirm-title"
                        tabindex="-1"
                        node_ref=import_dialog_ref
                    >
                        <h2 id="todo-import-confirm-title">"Conferma importazione"</h2>
                        <p>"L'importazione sostituirà l'archivio locale. Vuoi continuare?"</p>
                        <div class="todo-confirm-actions">
                            <button
                                class="todo-confirm-cancel"
                                type="button"
                                on:click=move |_| set_todo_import_confirm_open.set(false)
                            >"Annulla"</button>
                            <button
                                class="todo-confirm-continue"
                                type="button"
                                on:click=move |_| {
                                    set_todo_import_confirm_open.set(false);
                                    if let Some(input) = todo_import_input.get() { input.click(); }
                                }
                            >"Continua"</button>
                        </div>
                    </section>
                </div>
            </Show>
        </>
    }
}
