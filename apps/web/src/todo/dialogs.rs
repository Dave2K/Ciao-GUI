//! Dialoghi di conferma e avvisi del To Do Web.

use leptos::prelude::*;
use wasm_bindgen::{closure::Closure, JsCast};

use super::{persist_todo_archive, todo_error_message, trigger_todo_duplicate_highlight, TodoState};

#[component]
pub(crate) fn TodoDialogs(state: TodoState) -> impl IntoView {
    let TodoState {
        todo_archive, set_todo_archive,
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

    // La cattura sul documento intercetta Invio prima che raggiunga i campi
    // sottostanti, indipendentemente da dove si trovi il focus.
    if let Some(document) = web_sys::window().and_then(|window| window.document()) {
        let keydown_handler =
            Closure::<dyn FnMut(web_sys::KeyboardEvent)>::new(move |event| {
                if event.key() != "Enter" {
                    return;
                }

                let delete_request = todo_delete_request.get();
                let delete_open = !delete_request.0.is_empty();
                let duplicate_open = todo_duplicate_alert_open.get();
                let import_open = todo_import_confirm_open.get();

                if !delete_open && !duplicate_open && !import_open {
                    return;
                }

                event.prevent_default();
                event.stop_propagation();

                if delete_open {
                    let (group_id, task_id) = delete_request;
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
                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                        }
                        Err(error) => set_todo_status.set(todo_error_message(&error)),
                    }
                    set_todo_delete_request.set((String::new(), String::new()));
                } else if duplicate_open {
                    let target = todo_duplicate_target.get();
                    set_todo_duplicate_alert_open.set(false);
                    set_todo_status.set(String::new());
                    trigger_todo_duplicate_highlight(target, set_todo_duplicate_highlight);
                } else if import_open {
                    set_todo_import_confirm_open.set(false);
                    if let Some(input) = todo_import_input.get() {
                        input.click();
                    }
                }
            });

        if document
            .add_event_listener_with_callback_and_bool(
                "keydown",
                keydown_handler.as_ref().unchecked_ref(),
                true,
            )
            .is_ok()
        {
            on_cleanup(move || {
                let _ = document.remove_event_listener_with_callback_and_bool(
                    "keydown",
                    keydown_handler.as_ref().unchecked_ref(),
                    true,
                );
                drop(keydown_handler);
            });
        }
    }

    view! {
        <>
            <Show when=move || !todo_delete_request.get().0.is_empty() fallback=|| ()>
                <div class="todo-confirm-overlay">
                    <section
                        class="todo-confirm-dialog"
                        role="alertdialog"
                        aria-modal="true"
                        aria-labelledby="todo-confirm-title"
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
                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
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
