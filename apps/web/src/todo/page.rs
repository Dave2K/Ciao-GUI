//! Pagina e interazioni principali del To Do Web.

use leptos::prelude::*;
use wasm_bindgen_futures::{spawn_local, JsFuture};

use ciao_core::TodoArchive;

use super::{
    persist_todo_archive, save_todo_archive, todo_list_rows,
    todo_select_duplicate_group, todo_select_duplicate_task, TodoMobileRow, TodoState,
};

#[component]
pub(super) fn TodoPage(current_page: ReadSignal<String>, state: TodoState) -> impl IntoView {
    let TodoState {
        todo_archive, set_todo_archive,
        todo_group_input, set_todo_group_input,
        todo_task_input, set_todo_task_input,
        set_todo_task_focus_request,
        todo_task_input_ref, todo_task_input_mobile_ref,
        todo_selected_group_id, set_todo_selected_group_id,
        todo_expanded_group_id, set_todo_expanded_group_id,
        todo_selected_task_id, set_todo_selected_task_id,
        set_todo_delete_request, set_todo_import_confirm_open,
        set_todo_duplicate_alert_open, set_todo_duplicate_target,
        todo_duplicate_highlight, todo_status, set_todo_status,
        todo_import_input,
        ..
    } = state;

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
                                                        .and_then(|json| TodoArchive::from_json(&json)),
                                                    Err(error) => Err(format!("Lettura del file fallita: {error:?}")),
                                                };
                                                match result {
                                                    Ok(archive) => {
                                                        let selected_group_id = archive.groups
                                                            .first()
                                                            .map(|group| group.id.clone())
                                                            .unwrap_or_default();
                                                        let group_count = archive.groups.len();
                                                        let task_count = archive.groups.iter()
                                                            .map(|group| group.tasks.len())
                                                            .sum::<usize>();
                                                        set_todo_expanded_group_id.set(selected_group_id.clone());
                                                        set_todo_selected_group_id.set(selected_group_id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_archive.set(archive.clone());
                                                        set_todo_status.set("Salvataggio dell'archivio importato…".to_owned());
                                                        spawn_local(async move {
                                                            match save_todo_archive(&archive).await {
                                                                Ok(()) => set_todo_status.set(format!(
                                                                    "Archivio importato: {group_count} gruppi e {task_count} attività."
                                                                )),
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
                                            let json = todo_archive.get().to_json().unwrap_or_default();
                                            let encoded = js_sys::encode_uri_component(&json).as_string().unwrap_or_default();
                                            format!("data:application/json;charset=utf-8,{encoded}")
                                        }
                                        download="todo.json"
                                        aria-label="Esporta archivio"
                                        title="Esporta archivio"
                                    >
                                        <img class="todo-button-icon" src="assets/icons/export.svg" alt="" aria-hidden="true" />
                                        <span>"Esporta"</span>
                                    </a>
                                </div>
                            </header>

                            <div class="todo-workspace">
                                <section class="todo-panel todo-groups-panel" aria-label="Gruppi">
                                    <header class="todo-panel-heading">
                                        <h2>"Gruppi"</h2>
                                        <span class="todo-count">{move || todo_archive.get().groups.len().to_string()}</span>
                                    </header>
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuovo gruppo"
                                            autocomplete="off"
                                            bind:value=(todo_group_input, set_todo_group_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_group(&todo_group_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_expanded_group_id.set(id.clone());
                                                            set_todo_selected_group_id.set(id);
                                                            set_todo_selected_task_id.set(String::new());
                                                            set_todo_group_input.set(String::new());
                                                            set_todo_task_focus_request.update(|request| *request += 1);
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            on:click=move |_| {
                                                let mut archive = todo_archive.get();
                                                match archive.add_group(&todo_group_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_expanded_group_id.set(id.clone());
                                                        set_todo_selected_group_id.set(id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_group_input.set(String::new());
                                                        set_todo_task_focus_request.update(|request| *request += 1);
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Crea gruppo"
                                            title="Crea gruppo"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/folder-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                    <div class="todo-group-list">
                                        <For
                                            each=move || {
                                                let mut groups = todo_archive.get().groups;
                                                groups.sort_by(|left, right| left.name.to_lowercase().cmp(&right.name.to_lowercase()));
                                                groups
                                            }
                                            key=|group| group.id.clone()
                                            children=move |group| {
                                                let group_id = group.id.clone();
                                                let group_id_for_class = group.id.clone();
                                                let group_id_for_delete = group.id.clone();
                                                let group_id_for_count = group.id.clone();
                                                let group_id_for_duplicate_highlight = group.id.clone();
                                                let group_dom_id = format!("todo-group-desktop-{}", group.id);
                                                view! {
                                                    <div
                                                        id=group_dom_id
                                                        class="todo-group-item"
                                                        class:active=move || todo_selected_group_id.get() == group_id_for_class
                                                        class:duplicate-highlight=move || {
                                                            let target = todo_duplicate_highlight.get();
                                                            target.0 == group_id_for_duplicate_highlight && target.1.is_empty()
                                                        }
                                                    >
                                                        <button
                                                            class="todo-group-select"
                                                            type="button"
                                                            on:click=move |_| {
                                                                set_todo_selected_group_id.set(group_id.clone());
                                                                set_todo_selected_task_id.set(String::new());
                                                                set_todo_expanded_group_id.set(group_id.clone());
                                                                set_todo_expanded_group_id.set(group_id.clone());
                                                            }
                                                        >
                                                            <span class="todo-group-name">{group.name.clone()}</span>
                                                            <span class="todo-group-count">{move || {
                                                                todo_archive.get().groups.iter()
                                                                    .find(|item| item.id == group_id_for_count)
                                                                    .map(|item| item.tasks.len())
                                                                    .unwrap_or(0)
                                                                    .to_string()
                                                            }}</span>
                                                        </button>
                                                        <button
                                                            class="todo-icon-button todo-delete-button"
                                                            type="button"
                                                            aria-label="Elimina gruppo"
                                                            title="Elimina gruppo"
                                                            on:click=move |_| {
                                                                set_todo_delete_request.set((group_id_for_delete.clone(), String::new()));
                                                            }
                                                        >
                                                            <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                                                        </button>
                                                    </div>
                                                }
                                            }
                                        />
                                        <Show when=move || todo_archive.get().groups.is_empty() fallback=|| ()>
                                            <p class="todo-empty">"Non ci sono ancora gruppi. Creane uno, ad esempio Spesa."</p>
                                        </Show>
                                    </div>
                                </section>

                                <section class="todo-panel todo-tasks-panel" aria-label="Attività del gruppo selezionato">
                                    <Show
                                        when=move || !todo_selected_group_id.get().is_empty()
                                        fallback=|| view! {
                                            <div class="todo-no-group">
                                                <img src="assets/icons/list-checks.svg" alt="" aria-hidden="true" />
                                                <h2>"Le tue attività"</h2>
                                                <p>"Seleziona un gruppo per visualizzarne le attività."</p>
                                            </div>
                                        }
                                    >
                                        <For
                                            each=move || {
                                                todo_archive.get().groups
                                                    .into_iter()
                                                    .filter(|group| group.id == todo_selected_group_id.get())
                                                    .collect::<Vec<_>>()
                                            }
                                            key=|group| group.id.clone()
                                            children=move |group| {
                                                let group_id = group.id.clone();
                                                let group_id_for_count = group.id.clone();
                                                let group_id_for_input = group.id.clone();
                                                let group_id_for_task_list = group.id.clone();
                                                let group_id_for_task_actions = group.id.clone();
                                                let group_id_for_empty = group.id.clone();
                                                let group_name = group.name.clone();
                                                view! {
                                                    <header class="todo-panel-heading todo-task-heading">
                                                        <h2>{group_name}</h2>
                                                        <span class="todo-count">{move || {
                                                            todo_archive.get().groups.iter()
                                                                .find(|item| item.id == group_id_for_count)
                                                                .map(|item| item.tasks.len())
                                                                .unwrap_or(0)
                                                                .to_string()
                                                        }}</span>
                                                    </header>
                                                    <div class="todo-create-row">
                                                        <input
                                                            class="todo-input"
                                                            type="text"
                                                            placeholder="Nuova attività"
                                                            autocomplete="off"
                                                            node_ref=todo_task_input_ref
                                                            bind:value=(todo_task_input, set_todo_task_input)
                                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                                if event.key() == "Enter" {
                                                                    event.prevent_default();
                                                                    let mut archive = todo_archive.get();
                                                                    match archive.add_task(&group_id_for_input, &todo_task_input.get()) {
                                                                        Ok(id) => {
                                                                            set_todo_selected_task_id.set(id);
                                                                            set_todo_expanded_group_id.set(group_id_for_input.clone());
                                                                            set_todo_task_input.set(String::new());
                                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                        }
                                                                        Err(error) => {
                                                                            if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id_for_input,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                                            set_todo_status.set(error);
                                                                        },
                                                                    }
                                                                }
                                                            }
                                                        />
                                                        <button
                                                            class="todo-button todo-add-button"
                                                            type="button"
                                                            on:click=move |_| {
                                                                let mut archive = todo_archive.get();
                                                                match archive.add_task(&group_id, &todo_task_input.get()) {
                                                                    Ok(id) => {
                                                                        set_todo_selected_task_id.set(id);
                                                                        set_todo_expanded_group_id.set(group_id.clone());
                                                                        set_todo_task_input.set(String::new());
                                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                    }
                                                                    Err(error) => {
                                                                        if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                                        set_todo_status.set(error);
                                                                    },
                                                                }
                                                            }
                                                            aria-label="Aggiungi attività"
                                                            title="Aggiungi attività"
                                                        >
                                                            <img class="todo-button-icon" src="assets/icons/list-plus.svg" alt="" aria-hidden="true" />
                                                        </button>
                                                    </div>
                                                    <div class="todo-task-list">
                                                        <For
                                                            each=move || {
                                                                let mut tasks = todo_archive.get().groups.into_iter()
                                                                    .find(|item| item.id == group_id_for_task_list)
                                                                    .map(|item| item.tasks)
                                                                    .unwrap_or_default();
                                                                tasks.sort_by(|left, right| left.text.to_lowercase().cmp(&right.text.to_lowercase()));
                                                                tasks
                                                            }
                                                            key=|task| task.id.clone()
                                                            children=move |task| {
                                                                let task_id = task.id.clone();
                                                                let task_id_for_toggle = task.id.clone();
                                                                let task_id_for_select = task.id.clone();
                                                                let task_id_for_selection_class = task.id.clone();
                                                                let task_id_for_delete = task.id.clone();
                                                                let task_id_for_completed_class = task.id.clone();
                                                                let task_id_for_completed_aria = task.id.clone();
                                                                let task_id_for_completed_label = task.id.clone();
                                                                let task_id_for_completed_icon = task.id.clone();
                                                                let group_id_for_duplicate_highlight = group_id_for_task_actions.clone();
                                                                let task_id_for_duplicate_highlight = task.id.clone();
                                                                let task_dom_id = format!("todo-task-desktop-{}", task.id);
                                                                let group_id_for_toggle = group_id_for_task_actions.clone();
                                                                let group_id_for_select = group_id_for_task_actions.clone();
                                                                let group_id_for_selection_class = group_id_for_task_actions.clone();
                                                                let group_id_for_class = group_id_for_task_actions.clone();
                                                                let group_id_for_delete = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_class = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_aria = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_label = group_id_for_task_actions.clone();
                                                                let group_id_for_completed_icon = group_id_for_task_actions.clone();
                                                                view! {
                                                                    <div
                                                                        id=task_dom_id
                                                                        class="todo-task"
                                                                        class:duplicate-highlight=move || {
                                                                            let target = todo_duplicate_highlight.get();
                                                                            target.0 == group_id_for_duplicate_highlight
                                                                                && target.1 == task_id_for_duplicate_highlight
                                                                        }
                                                                    >
                                                                        <button
                                                                            class="todo-check"
                                                                            class:checked=move || todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_class)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_class))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false)
                                                                            type="button"
                                                                            aria-pressed=move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_aria)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_aria))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "true" } else { "false" }
                                                                            aria-label=move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_label)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_label))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "Riapri attività" } else { "Completa attività" }
                                                                            on:click=move |_| {
                                                                                let mut archive = todo_archive.get();
                                                                                match archive.toggle_task(&group_id_for_toggle, &task_id_for_toggle) {
                                                                                    Ok(_) => {
                                                                                        set_todo_selected_group_id.set(group_id_for_toggle.clone());
                                                                                        set_todo_selected_task_id.set(task_id_for_toggle.clone());
                                                                                        set_todo_expanded_group_id.set(group_id_for_toggle.clone());
                                                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                                                    }
                                                                                    Err(error) => set_todo_status.set(error),
                                                                                }
                                                                            }
                                                                        >
                                                                            {move || if todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_completed_icon)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id_for_completed_icon))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false) { "✓" } else { "" }}
                                                                        </button>
                                                                        <button
                                                                            class="todo-task-label"
                                                                            class:completed=move || todo_archive.get().groups.iter()
                                                                                .find(|item| item.id == group_id_for_class)
                                                                                .and_then(|item| item.tasks.iter().find(|item| item.id == task_id))
                                                                                .map(|item| item.completed)
                                                                                .unwrap_or(false)
                                                                            class:selected=move || todo_selected_group_id.get() == group_id_for_selection_class && todo_selected_task_id.get() == task_id_for_selection_class
                                                                            type="button"
                                                                            on:click=move |_| {
                                                                                set_todo_selected_group_id.set(group_id_for_select.clone());
                                                                                set_todo_selected_task_id.set(task_id_for_select.clone());
                                                                                set_todo_expanded_group_id.set(group_id_for_select.clone());
                                                                            }
                                                                        >
                                                                            {task.text.clone()}
                                                                        </button>
                                                                        <button
                                                                            class="todo-icon-button todo-delete-button"
                                                                            type="button"
                                                                            aria-label="Elimina attività"
                                                                            title="Elimina attività"
                                                                            on:click=move |_| {
                                                                                set_todo_delete_request.set((group_id_for_delete.clone(), task_id_for_delete.clone()));
                                                                            }
                                                                        >
                                                                            <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                                                                        </button>
                                                                    </div>
                                                                }
                                                            }
                                                        />
                                                        <Show when=move || todo_archive.get().groups.iter()
                                                            .find(|item| item.id == group_id_for_empty)
                                                            .map_or(true, |item| item.tasks.is_empty())
                                                            fallback=|| ()>
                                                            <p class="todo-empty">"Questo gruppo non contiene ancora attività."</p>
                                                        </Show>
                                                    </div>
                                                }
                                            }
                                        />
                                    </Show>
                                </section>
                            </div>

                            <div class="todo-mobile-workspace" aria-label="To Do mobile">
                                <div class="todo-mobile-create">
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuovo gruppo"
                                            autocomplete="off"
                                            bind:value=(todo_group_input, set_todo_group_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_group(&todo_group_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_expanded_group_id.set(id.clone());
                                                            set_todo_selected_group_id.set(id);
                                                            set_todo_selected_task_id.set(String::new());
                                                            set_todo_group_input.set(String::new());
                                                            set_todo_task_focus_request.update(|request| *request += 1);
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            on:click=move |_| {
                                                let mut archive = todo_archive.get();
                                                match archive.add_group(&todo_group_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_expanded_group_id.set(id.clone());
                                                        set_todo_selected_group_id.set(id);
                                                        set_todo_selected_task_id.set(String::new());
                                                        set_todo_group_input.set(String::new());
                                                        set_todo_task_focus_request.update(|request| *request += 1);
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                todo_select_duplicate_group(
                                                                    &archive,
                                                                    &todo_group_input.get(),
                                                                    set_todo_selected_group_id,
                                                                    set_todo_selected_task_id,
                                                                    set_todo_expanded_group_id,
                                                                    set_todo_duplicate_target,
                                                                );
                                                                set_todo_duplicate_alert_open.set(true);
                                                            }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Crea gruppo"
                                            title="Crea gruppo"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/folder-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                    <div class="todo-create-row">
                                        <input
                                            class="todo-input"
                                            type="text"
                                            placeholder="Nuova attività"
                                            autocomplete="off"
                                            node_ref=todo_task_input_mobile_ref
                                            bind:value=(todo_task_input, set_todo_task_input)
                                            on:keydown=move |event: web_sys::KeyboardEvent| {
                                                if event.key() == "Enter" {
                                                    event.prevent_default();
                                                    let group_id = todo_selected_group_id.get();
                                                    if group_id.is_empty() { return; }
                                                    let mut archive = todo_archive.get();
                                                    match archive.add_task(&group_id, &todo_task_input.get()) {
                                                        Ok(id) => {
                                                            set_todo_selected_task_id.set(id);
                                                            set_todo_expanded_group_id.set(group_id);
                                                            set_todo_task_input.set(String::new());
                                                            persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                        }
                                                        Err(error) => {
                                                            if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                            set_todo_status.set(error);
                                                        },
                                                    }
                                                }
                                            }
                                        />
                                        <button
                                            class="todo-button todo-add-button"
                                            type="button"
                                            disabled=move || todo_selected_group_id.get().is_empty()
                                            on:click=move |_| {
                                                let group_id = todo_selected_group_id.get();
                                                if group_id.is_empty() { return; }
                                                let mut archive = todo_archive.get();
                                                match archive.add_task(&group_id, &todo_task_input.get()) {
                                                    Ok(id) => {
                                                        set_todo_selected_task_id.set(id);
                                                        set_todo_expanded_group_id.set(group_id);
                                                        set_todo_task_input.set(String::new());
                                                        persist_todo_archive(archive, set_todo_archive, set_todo_status);
                                                    }
                                                    Err(error) => {
                                                        if error.starts_with("Esiste già ") {
                                                                            todo_select_duplicate_task(
                                                                                &archive,
                                                                                &group_id,
                                                                                &todo_task_input.get(),
                                                                                set_todo_selected_group_id,
                                                                                set_todo_selected_task_id,
                                                                                set_todo_expanded_group_id,
                                                                                set_todo_duplicate_target,
                                                                            );
                                                                            set_todo_duplicate_alert_open.set(true);
                                                                        }
                                                        set_todo_status.set(error);
                                                    },
                                                }
                                            }
                                            aria-label="Aggiungi attività"
                                            title="Aggiungi attività"
                                        >
                                            <img class="todo-button-icon" src="assets/icons/list-plus.svg" alt="" aria-hidden="true" />
                                        </button>
                                    </div>
                                </div>

                                <div class="todo-mobile-group-list">
                                    <For
                                        each=move || todo_list_rows(&todo_archive.get(), &todo_expanded_group_id.get())
                                        key=|row| row.key.clone()
                                        children=move |row| view! {
                                            <TodoMobileRow
                                                row=row
                                                archive=todo_archive
                                                set_archive=set_todo_archive
                                                set_status=set_todo_status
                                                expanded_group_id=todo_expanded_group_id
                                                set_expanded_group_id=set_todo_expanded_group_id
                                                selected_group_id=todo_selected_group_id
                                                selected_task_id=todo_selected_task_id
                                                set_selected_group_id=set_todo_selected_group_id
                                                set_selected_task_id=set_todo_selected_task_id
                                                set_delete_request=set_todo_delete_request
                                                duplicate_highlight=todo_duplicate_highlight
                                            />
                                        }
                                    />
                                    <Show when=move || todo_archive.get().groups.is_empty() fallback=|| ()>
                                        <p class="todo-empty">"Non ci sono ancora gruppi. Creane uno, ad esempio Spesa."</p>
                                    </Show>
                                </div>
                            </div>

                            <p class="todo-status" role="status" aria-live="polite">
                                {move || todo_status.get()}
                            </p>
                        </section>
                    </Show>
    }
}
