//! Pagina e interazioni principali del To Do Web.

use leptos::prelude::*;
use wasm_bindgen_futures::{spawn_local, JsFuture};

use ciao_core::TodoArchive;

use super::{
    cloud, save_todo_archive, todo_error_message, DesktopTodoWorkspace,
    MobileTodoWorkspace, TodoState,
};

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

    let (drive_client_id, set_drive_client_id) = signal(None::<String>);
    let (drive_configured, set_drive_configured) = signal(false);
    let (drive_connected, set_drive_connected) = signal(false);
    let (drive_busy, set_drive_busy) = signal(false);
    let (drive_status, set_drive_status) =
        signal("Verifica del servizio Google Drive locale…".to_owned());
    let (drive_import_confirm_open, set_drive_import_confirm_open) = signal(false);

    // Recupera dal backend soltanto il Client ID pubblico e lo stato della connessione.
    // Il Client Secret e i token restano sul server Kubuntu.
    {
        let set_client_id = set_drive_client_id;
        let set_configured = set_drive_configured;
        let set_connected = set_drive_connected;
        let set_status = set_drive_status;
        spawn_local(async move {
            match cloud::load_client_id().await {
                Ok(client_id) => set_client_id.set(client_id),
                Err(error) => {
                    set_status.set(format!(
                        "Backend Google Drive locale non disponibile: {error}"
                    ));
                    return;
                }
            }

            match cloud::status().await {
                Ok((configured, connected)) => {
                    set_configured.set(configured);
                    set_connected.set(connected);
                    set_status.set(if !configured {
                        "Credenziali OAuth Web incomplete. Esegui lo script configure-google-drive-web-linux.sh.".to_owned()
                    } else if connected {
                        "Google Drive collegato.".to_owned()
                    } else {
                        "Google Drive non collegato. Premi Collega Drive.".to_owned()
                    });
                }
                Err(error) => set_status.set(format!(
                    "Verifica Google Drive non riuscita: {error}"
                )),
            }
        });
    }

    let connect_drive = move |_| {
        if drive_busy.get() {
            return;
        }
        if !drive_configured.get() {
            set_drive_status.set(
                "Credenziali OAuth Web incomplete. Esegui configure-google-drive-web-linux.sh e riavvia il server Web."
                    .to_owned(),
            );
            return;
        }
        let Some(client_id) = drive_client_id.get() else {
            set_drive_status.set(
                "Client ID OAuth Web non disponibile dal backend locale.".to_owned(),
            );
            return;
        };

        // Chiamata sincrona: Google apre il popup all'interno del gesto dell'utente.
        let promise = cloud::begin_authorization(&client_id);
        set_drive_busy.set(true);
        set_drive_status.set("Autorizzazione Google in corso…".to_owned());

        let set_busy = set_drive_busy;
        let set_connected = set_drive_connected;
        let set_status = set_drive_status;
        spawn_local(async move {
            match cloud::authorize(promise).await {
                Ok(()) => match cloud::status().await {
                    Ok((configured, connected)) => {
                        set_connected.set(connected);
                        set_busy.set(false);
                        set_status.set(if configured && connected {
                            "Google Drive collegato correttamente.".to_owned()
                        } else {
                            "Autorizzazione terminata, ma Google Drive non risulta collegato.".to_owned()
                        });
                    }
                    Err(error) => {
                        set_busy.set(false);
                        set_status.set(format!(
                            "Autorizzazione completata, verifica connessione non riuscita: {error}"
                        ));
                    }
                },
                Err(error) => {
                    set_busy.set(false);
                    set_status.set(format!("Collegamento Google Drive non riuscito: {error}"));
                }
            }
        });
    };

    let export_drive = move |_| {
        if drive_busy.get() {
            return;
        }
        if !drive_connected.get() {
            set_drive_status.set("Collega prima Google Drive.".to_owned());
            return;
        }
        if !todo_archive_writable.get() {
            set_drive_status.set(
                "Archivio locale non pronto: attendi il caricamento prima di esportare."
                    .to_owned(),
            );
            return;
        }

        let archive = todo_archive.get();
        if archive.groups.is_empty() {
            set_drive_status.set(
                "Non ci sono gruppi da esportare. Crea almeno un gruppo To Do.".to_owned(),
            );
            return;
        }
        let json = match archive.to_json() {
            Ok(json) => json,
            Err(error) => {
                set_drive_status.set(todo_error_message(&error));
                return;
            }
        };

        set_drive_busy.set(true);
        set_drive_status.set("Esportazione su Google Drive in corso…".to_owned());
        let set_busy = set_drive_busy;
        let set_status = set_drive_status;
        let set_connected = set_drive_connected;
        spawn_local(async move {
            match cloud::export(&json).await {
                Ok(()) => set_status.set(
                    "Archivio To Do esportato su Google Drive.".to_owned(),
                ),
                Err(error) => {
                    if let Ok((_, connected)) = cloud::status().await {
                        set_connected.set(connected);
                    }
                    set_status.set(format!(
                        "Esportazione su Google Drive non riuscita: {error}"
                    ));
                }
            }
            set_busy.set(false);
        });
    };

    let request_drive_import = move |_| {
        if !drive_busy.get() && drive_connected.get() {
            set_drive_import_confirm_open.set(true);
        } else if !drive_connected.get() {
            set_drive_status.set("Collega prima Google Drive.".to_owned());
        }
    };

    let confirm_drive_import = move |_| {
        set_drive_import_confirm_open.set(false);
        if drive_busy.get() || !drive_connected.get() {
            return;
        }

        set_drive_busy.set(true);
        set_drive_status.set("Download del backup da Google Drive…".to_owned());

        let set_busy = set_drive_busy;
        let set_status = set_drive_status;
        let set_connected = set_drive_connected;
        spawn_local(async move {
            let result = match cloud::import().await {
                Ok(json) => TodoArchive::from_json(&json)
                    .map_err(|error| todo_error_message(&error)),
                Err(error) => {
                    if let Ok((_, connected)) = cloud::status().await {
                        set_connected.set(connected);
                    }
                    Err(error)
                }
            };

            match result {
                Ok(archive) => {
                    let group_count = archive.groups.len();
                    let task_count = archive.groups.iter()
                        .map(|group| group.tasks.len())
                        .sum::<usize>();

                    set_status.set("Salvataggio dell'archivio scaricato…".to_owned());
                    match save_todo_archive(&archive).await {
                        Ok(()) => {
                            // Sostituisce lo stato soltanto dopo validazione e salvataggio IndexedDB.
                            set_todo_expanded_group_id.set(String::new());
                            set_todo_selected_group_id.set(String::new());
                            set_todo_selected_task_id.set(String::new());
                            set_todo_archive.set(archive);
                            set_todo_archive_writable.set(true);
                            set_status.set(format!(
                                "Importazione da Google Drive completata: {group_count} gruppi e {task_count} attività."
                            ));
                        }
                        Err(error) => set_status.set(format!(
                            "Salvataggio dell'archivio importato non riuscito: {error}"
                        )),
                    }
                }
                Err(error) => set_status.set(format!(
                    "Importazione da Google Drive non riuscita: {error}"
                )),
            }

            set_busy.set(false);
        });
    };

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
                        <button
                            class="todo-button todo-drive-connect"
                            type="button"
                            disabled=move || !drive_configured.get() || drive_busy.get()
                            on:click=connect_drive
                            aria-label="Collega Google Drive"
                            title="Collega Google Drive"
                        >
                            <span>{move || if drive_connected.get() { "Ricollega Drive" } else { "Collega Drive" }}</span>
                        </button>
                        <button
                            class="todo-button"
                            type="button"
                            disabled=move || !drive_connected.get() || drive_busy.get()
                            on:click=request_drive_import
                            aria-label="Importa da Google Drive"
                            title="Importa da Google Drive"
                        >
                            <img class="todo-button-icon" src="assets/icons/cloud-download.svg" alt="" aria-hidden="true" />
                            <span>"Drive ↓"</span>
                        </button>
                        <button
                            class="todo-button"
                            type="button"
                            disabled=move || !drive_connected.get() || !todo_archive_writable.get() || todo_archive.get().groups.is_empty() || drive_busy.get()
                            on:click=export_drive
                            aria-label="Esporta su Google Drive"
                            title="Esporta su Google Drive"
                        >
                            <img class="todo-button-icon" src="assets/icons/cloud-upload.svg" alt="" aria-hidden="true" />
                            <span>"Drive ↑"</span>
                        </button>
                    </div>
                </header>

                <DesktopTodoWorkspace state=state.clone() />
                <MobileTodoWorkspace state=state.clone() />

                <p class="todo-status cloud-status" role="status" aria-live="polite">
                    {move || drive_status.get()}
                </p>
                <p class="todo-status" role="status" aria-live="polite">
                    {move || todo_status.get()}
                </p>

                <Show when=move || drive_busy.get() fallback=|| ()>
                    <div class="todo-confirm-overlay">
                        <section
                            class="todo-confirm-dialog todo-drive-progress"
                            role="status"
                            aria-live="polite"
                            aria-busy="true"
                        >
                            <div class="todo-drive-spinner" aria-hidden="true"></div>
                            <h2>"Google Drive"</h2>
                            <p>{move || drive_status.get()}</p>
                        </section>
                    </div>
                </Show>

                <Show when=move || drive_import_confirm_open.get() fallback=|| ()>
                    <div class="todo-confirm-overlay">
                        <section
                            class="todo-confirm-dialog"
                            role="alertdialog"
                            aria-modal="true"
                            aria-labelledby="todo-drive-import-title"
                        >
                            <h2 id="todo-drive-import-title">"Conferma importazione da Google Drive"</h2>
                            <p>"Il backup remoto sostituirà l'archivio To Do di questo browser. Vuoi continuare?"</p>
                            <div class="todo-confirm-actions">
                                <button
                                    class="todo-confirm-cancel"
                                    type="button"
                                    on:click=move |_| set_drive_import_confirm_open.set(false)
                                >"Annulla"</button>
                                <button
                                    class="todo-confirm-continue"
                                    type="button"
                                    on:click=confirm_drive_import
                                >"Importa"</button>
                            </div>
                        </section>
                    </div>
                </Show>
            </section>
        </Show>
    }
}
