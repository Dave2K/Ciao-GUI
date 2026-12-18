//! Pagina e interazioni principali del To Do Web.

use leptos::prelude::*;
use wasm_bindgen_futures::{spawn_local, JsFuture};

use ciao_core::TodoArchive;

use super::{save_todo_archive, todo_error_message, DesktopTodoWorkspace, MobileTodoWorkspace, TodoState};

#[component]
pub(crate) fn TodoPage(current_page: ReadSignal<String>, state: TodoState) -> impl IntoView {
    let TodoState {
        todo_archive, set_todo_archive,
        todo_archive_writable, set_todo_archive_writable,
        set_todo_expanded_group_id,
        set_todo_selected_group_id, set_todo_selected_task_id,
        set_todo_import_confirm_open,
        todo_status, set_todo_status,
        todo_import_input,
        ..
    } = state.clone();

    view! {
                    <Show when=move || current_page.get() == "To Do" fallback=|| ()>
                        <section class="page todo-page" aria-labelledby="todo-title">
                            <header class="todo-header">
                                <div class="todo-title-block">
                                    <h1 id="todo-title">"To Do"</h1>
                                    <p class="instruction">"Organizza le tue attività per gruppi."</p>
                                </div>
                                <div class="todo-actions">
                                    <input
                                        node_ref=todo_import_input
                                        class="todo-file-input"
                                        type="file"
                                        accept=".json,application/json"
                                        on:change=move |_| {
                                            let selected_file = todo_import_input.get()
                                                .and_then(|input| input.files())
                                                .and_then(|files| files.get(0));
                                            let Some(file) = selected_file else { return; };
                                            let promise = file.text();
                                            spawn_local(async move {
                                                let result = match JsFuture::from(promise).await {
                                                    Ok(value) => value.as_string()
                                                        .ok_or_else(|| "Il file non contiene testo.".to_owned())
                                                        .and_then(|json| TodoArchive::from_json(&json).map_err(|error| todo_error_message(&error))),
                                                    Err(error) => Err(format!("Lettura del file fallita: {error:?}")),
                                                };
                                                match result {
                                                    Ok(archive) => {
                                                        let group_count = archive.groups.len();
                                                        let task_count = archive.groups.iter()
                                                            .map(|group| group.tasks.len())
                                                            .sum::<usize>();
                                                        set_todo_status.set("Salvataggio dell'archivio importato…".to_owned());
                                                        spawn_local(async move {
                                                            match save_todo_archive(&archive).await {
                                                                Ok(()) => {
                                                                    // Aggiorna la UI soltanto dopo aver persistito l'archivio.
                                                                    // L'importazione sostituisce l'archivio: chiude ogni gruppo
                                                                    // eventualmente aperto e azzera la selezione precedente.
                                                                    set_todo_expanded_group_id.set(String::new());
                                                                    set_todo_selected_group_id.set(String::new());
                                                                    set_todo_selected_task_id.set(String::new());
                                                                    set_todo_archive.set(archive);
                                                                    set_todo_archive_writable.set(true);
                                                                    set_todo_status.set(format!(
                                                                        "Archivio importato: {group_count} gruppi e {task_count} attività."
                                                                    ));
                                                                }
                                                                Err(error) => set_todo_status.set(format!(
                                                                    "Salvataggio non riuscito: {error}"
                                                                )),
                                                            }
                                                        });
                                                    }
                                                    Err(error) => set_todo_status.set(error),
                                                }
                                            });
                                            if let Some(input) = todo_import_input.get() {
                                                input.set_value("");
                                            }
                                        }
                                    />
                                    <button
                                        class="todo-button"
                                        type="button"
                                        on:click=move |_| set_todo_import_confirm_open.set(true)
                                        aria-label="Importa archivio"
                                        title="Importa archivio"
                                    >
                                        <img class="todo-button-icon" src="assets/icons/import.svg" alt="" aria-hidden="true" />
                                        <span>"Importa"</span>
                                    </button>
                                    <a
                                        class="todo-button"
                                        href=move || {
                                            if !todo_archive_writable.get() || todo_archive.get().groups.is_empty() {
                                                return "#".to_owned();
                                            }
                                            match todo_archive.get().to_json() {
                                                Ok(json) => match js_sys::encode_uri_component(&json).as_string() {
                                                    Some(encoded) => format!(
                                                        "data:application/json;charset=utf-8,{encoded}"
                                                    ),
                                                    None => {
                                                        set_todo_status.set(
                                                            "Impossibile preparare il file JSON da esportare.".to_owned()
                                                        );
                                                        "#".to_owned()
                                                    }
                                                },
                                                Err(error) => {
                                                    set_todo_status.set(todo_error_message(&error));
                                                    "#".to_owned()
                                                }
                                            }
                                        }
                                        download="todo.json"
                                        aria-label="Esporta archivio"
                                        title="Esporta archivio"
                                        aria-disabled=move || {
                                            (!todo_archive_writable.get() || todo_archive.get().groups.is_empty()).to_string()
                                        }
                                        tabindex=move || {
                                            if todo_archive_writable.get() && !todo_archive.get().groups.is_empty() {
                                                "0"
                                            } else {
                                                "-1"
                                            }
                                        }
                                        on:click=move |event| {
                                            if !todo_archive_writable.get() || todo_archive.get().groups.is_empty() {
                                                event.prevent_default();
                                            }
                                        }
                                    >
                                        <img class="todo-button-icon" src="assets/icons/export.svg" alt="" aria-hidden="true" />
                                        <span>"Esporta"</span>
                                    </a>
                                </div>
                            </header>

                            <DesktopTodoWorkspace state=state.clone() />

                            <MobileTodoWorkspace state=state.clone() />

                            <p class="todo-status" role="status" aria-live="polite">
                                {move || todo_status.get()}
                            </p>
                        </section>
                    </Show>
    }
}
