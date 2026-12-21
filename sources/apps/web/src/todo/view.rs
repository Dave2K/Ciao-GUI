//! Modello della lista e componenti/interazioni della vista To Do Web.

use leptos::prelude::*;

use super::commands::toggle_todo_task;
use wasm_bindgen::{JsCast, closure::Closure};

use ciao_core::TodoArchive;

/// Riga della lista compatta, allineata al modello piatto usato dalla UI nativa.
#[derive(Clone)]
pub(super) struct TodoListRow {
    pub(super) key: String,
    pub(super) group_id: String,
    pub(super) task_id: String,
    pub(super) label: String,
    pub(super) is_group: bool,
    pub(super) is_empty: bool,
}

pub(super) fn todo_list_rows(archive: &TodoArchive, expanded_group_id: &str) -> Vec<TodoListRow> {
    let mut rows = Vec::new();

    let mut groups = archive.groups.clone();
    groups.sort_by(|left, right| left.name.to_lowercase().cmp(&right.name.to_lowercase()));

    for group in &groups {
        rows.push(TodoListRow {
            key: format!("group:{}:{}", group.id, group.name),
            group_id: group.id.clone(),
            task_id: String::new(),
            label: group.name.clone(),
            is_group: true,
            is_empty: false,
        });

        if group.id != expanded_group_id {
            continue;
        }

        if group.tasks.is_empty() {
            rows.push(TodoListRow {
                key: format!("empty:{}", group.id),
                group_id: group.id.clone(),
                task_id: String::new(),
                label: String::new(),
                is_group: false,
                is_empty: true,
            });
        } else {
            let mut tasks = group.tasks.clone();
            tasks.sort_by(|left, right| left.text.to_lowercase().cmp(&right.text.to_lowercase()));
            for task in &tasks {
                rows.push(TodoListRow {
                    key: format!("task:{}:{}", task.id, task.text),
                    group_id: group.id.clone(),
                    task_id: task.id.clone(),
                    label: task.text.clone(),
                    is_group: false,
                    is_empty: false,
                });
            }
        }
    }

    rows
}

fn todo_task_completed(archive: &TodoArchive, group_id: &str, task_id: &str) -> bool {
    archive
        .groups
        .iter()
        .find(|group| group.id == group_id)
        .and_then(|group| group.tasks.iter().find(|task| task.id == task_id))
        .map(|task| task.completed)
        .unwrap_or(false)
}

/// Normalizza i nomi con le stesse regole dei controlli duplicati di ciao-core.
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Seleziona il gruppo già esistente quando si tenta di crearne un duplicato.
pub(super) fn todo_select_duplicate_group(
    archive: &TodoArchive,
    name: &str,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    set_duplicate_target: WriteSignal<(String, String)>,
) -> bool {
    let key = todo_duplicate_key(name);
    let Some(group) = archive
        .groups
        .iter()
        .find(|group| todo_duplicate_key(&group.name) == key)
    else {
        return false;
    };
    let group_id = group.id.clone();
    set_selected_group_id.set(group_id.clone());
    set_selected_task_id.set(String::new());
    set_expanded_group_id.set(group_id.clone());
    set_duplicate_target.set((group_id, String::new()));
    true
}

/// Seleziona l'attività già esistente nel gruppo quando si tenta di duplicarla.
pub(super) fn todo_select_duplicate_task(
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
    let Some(task) = group
        .tasks
        .iter()
        .find(|task| todo_duplicate_key(&task.text) == key)
    else {
        return false;
    };
    let task_id = task.id.clone();
    set_selected_group_id.set(group_id.to_owned());
    set_selected_task_id.set(task_id.clone());
    set_expanded_group_id.set(group_id.to_owned());
    set_duplicate_target.set((group_id.to_owned(), task_id));
    true
}

/// Scorre la vista visibile fino al gruppo o all'attività individuata.
fn scroll_to_todo_duplicate(group_id: &str, task_id: &str) {
    let Some(document) = web_sys::window().and_then(|window| window.document()) else {
        return;
    };
    for layout in ["desktop", "mobile"] {
        let element_id = if task_id.is_empty() {
            format!("todo-group-{layout}-{group_id}")
        } else {
            format!("todo-task-{layout}-{task_id}")
        };
        if let Some(element) = document.get_element_by_id(&element_id) {
            element.scroll_into_view();
        }
    }
}

/// Avvia l'evidenziazione dopo la chiusura dell'avviso e porta la voce al centro.
pub(super) fn trigger_todo_duplicate_highlight(
    target: (String, String),
    set_highlight: WriteSignal<(String, String)>,
) {
    if target.0.is_empty() {
        return;
    }
    set_highlight.set((String::new(), String::new()));
    let fallback_target = target.clone();
    if let Some(window) = web_sys::window() {
        let callback = Closure::<dyn FnMut(f64)>::new(move |_| {
            set_highlight.set(target.clone());
            scroll_to_todo_duplicate(&target.0, &target.1);
        });
        if window
            .request_animation_frame(callback.as_ref().unchecked_ref())
            .is_ok()
        {
            callback.forget();
        } else {
            drop(callback);
            set_highlight.set(fallback_target.clone());
            scroll_to_todo_duplicate(&fallback_target.0, &fallback_target.1);
        }
    } else {
        set_highlight.set(fallback_target.clone());
        scroll_to_todo_duplicate(&fallback_target.0, &fallback_target.1);
    }
}

#[component]
pub(super) fn TodoMobileRow(
    row: TodoListRow,
    archive: ReadSignal<TodoArchive>,
    archive_writable: ReadSignal<bool>,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
    expanded_group_id: ReadSignal<String>,
    set_expanded_group_id: WriteSignal<String>,
    selected_group_id: ReadSignal<String>,
    selected_task_id: ReadSignal<String>,
    set_selected_group_id: WriteSignal<String>,
    set_selected_task_id: WriteSignal<String>,
    set_delete_request: WriteSignal<(String, String)>,
    duplicate_highlight: ReadSignal<(String, String)>,
) -> impl IntoView {
    let group_id = StoredValue::new(row.group_id.clone());
    let group_id_for_expand = StoredValue::new(row.group_id.clone());
    let group_id_for_aria = StoredValue::new(row.group_id.clone());
    let group_id_for_chevron = StoredValue::new(row.group_id.clone());
    let group_id_for_count = StoredValue::new(row.group_id.clone());
    let group_id_for_delete = StoredValue::new(row.group_id.clone());
    let group_id_for_check = StoredValue::new(row.group_id.clone());
    let group_id_for_pressed = StoredValue::new(row.group_id.clone());
    let group_id_for_check_label = StoredValue::new(row.group_id.clone());
    let group_id_for_toggle = StoredValue::new(row.group_id.clone());
    let group_id_for_label_toggle = StoredValue::new(row.group_id.clone());
    let task_id_for_label_toggle = StoredValue::new(row.task_id.clone());
    let group_id_for_icon = StoredValue::new(row.group_id.clone());
    let group_id_for_completed_class = StoredValue::new(row.group_id.clone());
    let group_id_for_selected_class = StoredValue::new(row.group_id.clone());
    let group_id_for_select = StoredValue::new(row.group_id.clone());
    let group_id_for_task_delete = StoredValue::new(row.group_id.clone());
    let group_id_for_duplicate_highlight = StoredValue::new(row.group_id.clone());

    let task_id_for_duplicate_highlight = StoredValue::new(row.task_id.clone());
    let task_id_for_check = StoredValue::new(row.task_id.clone());
    let task_id_for_pressed = StoredValue::new(row.task_id.clone());
    let task_id_for_check_label = StoredValue::new(row.task_id.clone());
    let task_id_for_toggle = StoredValue::new(row.task_id.clone());
    let task_id_for_icon = StoredValue::new(row.task_id.clone());
    let task_id_for_completed_class = StoredValue::new(row.task_id.clone());
    let task_id_for_selected_class = StoredValue::new(row.task_id.clone());
    let task_id_for_select = StoredValue::new(row.task_id.clone());
    let task_id_for_delete = StoredValue::new(row.task_id.clone());

    let group_label = StoredValue::new(row.label.clone());
    let task_label = StoredValue::new(row.label.clone());
    let is_group = row.is_group;
    let is_empty = row.is_empty;
    let row_dom_id = if is_group {
        format!("todo-group-mobile-{}", row.group_id)
    } else if is_empty {
        String::new()
    } else {
        format!("todo-task-mobile-{}", row.task_id)
    };
    let is_duplicate_highlight = move || {
        let target = duplicate_highlight.get();
        !is_empty
            && target.0 == group_id_for_duplicate_highlight.get_value()
            && (if is_group {
                target.1.is_empty()
            } else {
                target.1 == task_id_for_duplicate_highlight.get_value()
            })
    };

    let group_count = {
        let archive = archive;
        move || {
            archive
                .get()
                .groups
                .iter()
                .find(|item| item.id == group_id_for_count.get_value())
                .map(|item| item.tasks.len())
                .unwrap_or(0)
                .to_string()
        }
    };
    let is_checked = {
        let archive = archive;
        move || {
            todo_task_completed(
                &archive.get(),
                &group_id_for_check.get_value(),
                &task_id_for_check.get_value(),
            )
        }
    };
    let is_pressed = {
        let archive = archive;
        move || {
            if todo_task_completed(
                &archive.get(),
                &group_id_for_pressed.get_value(),
                &task_id_for_pressed.get_value(),
            ) {
                "true"
            } else {
                "false"
            }
        }
    };
    let check_label = {
        let archive = archive;
        move || {
            if todo_task_completed(
                &archive.get(),
                &group_id_for_check_label.get_value(),
                &task_id_for_check_label.get_value(),
            ) {
                "Riapri attività"
            } else {
                "Completa attività"
            }
        }
    };
    let is_completed = {
        let archive = archive;
        move || {
            todo_task_completed(
                &archive.get(),
                &group_id_for_completed_class.get_value(),
                &task_id_for_completed_class.get_value(),
            )
        }
    };
    let is_selected = move || {
        selected_group_id.get() == group_id_for_selected_class.get_value()
            && selected_task_id.get() == task_id_for_selected_class.get_value()
    };

    view! {
        <div
            id=row_dom_id
            class:duplicate-highlight=is_duplicate_highlight
            class=move || {
            if is_group {
                "todo-mobile-group"
            } else if is_empty {
                "todo-mobile-empty"
            } else {
                "todo-task todo-mobile-task-row"
            }
        }>
            <Show when=move || is_group fallback=|| ()>
                <div class="todo-mobile-group-heading">
                    <button
                        class="todo-mobile-group-select"
                        type="button"
                        aria-expanded=move || if expanded_group_id.get() == group_id_for_aria.get_value() { "true" } else { "false" }
                        on:click=move |_| {
                            set_selected_group_id.set(group_id.get_value());
                            set_selected_task_id.set(String::new());
                            if expanded_group_id.get() == group_id_for_expand.get_value() {
                                set_expanded_group_id.set(String::new());
                            } else {
                                set_expanded_group_id.set(group_id_for_expand.get_value());
                            }
                        }
                    >
                        <span class="todo-mobile-chevron">{move || if expanded_group_id.get() == group_id_for_chevron.get_value() { "⌄" } else { "›" }}</span>
                        <span class="todo-mobile-group-name">{group_label.get_value()}</span>
                        <span class="todo-group-count">{group_count}</span>
                    </button>
                    <button
                        class="todo-icon-button todo-delete-button"
                        type="button"
                        aria-label="Elimina gruppo"
                        title="Elimina gruppo"
                        on:click=move |_| set_delete_request.set((group_id_for_delete.get_value(), String::new()))
                    >
                        <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                    </button>
                </div>
            </Show>
            <Show when=move || !is_group && !is_empty fallback=|| ()>
                <button
                    class="todo-check"
                    class:checked=is_checked
                    type="button"
                    aria-pressed=is_pressed
                    aria-label=check_label
                    on:click=move |_| {
                        let group_id = group_id_for_toggle.get_value();
                        let task_id = task_id_for_toggle.get_value();
                        toggle_todo_task(
                            archive,
                            archive_writable,
                            set_archive,
                            set_status,
                            set_selected_group_id,
                            set_selected_task_id,
                            set_expanded_group_id,
                            &group_id,
                            &task_id,
                        );
                    }
                >
                    {move || if todo_task_completed(&archive.get(), &group_id_for_icon.get_value(), &task_id_for_icon.get_value()) { "✓" } else { "" }}
                </button>
                <button
                    class="todo-task-label"
                    class:completed=is_completed
                    class:selected=is_selected
                    type="button"
                    on:click=move |_| {
                        set_selected_group_id.set(group_id_for_select.get_value());
                        set_selected_task_id.set(task_id_for_select.get_value());
                        set_expanded_group_id.set(group_id_for_select.get_value());
                    }
                    on:keydown=move |event: web_sys::KeyboardEvent| {
                        if event.key() == "Enter" || event.key() == " " {
                            event.prevent_default();
                            event.stop_propagation();
                            let group_id = group_id_for_label_toggle.get_value();
                            let task_id = task_id_for_label_toggle.get_value();
                            toggle_todo_task(
                                archive,
                                archive_writable,
                                set_archive,
                                set_status,
                                set_selected_group_id,
                                set_selected_task_id,
                                set_expanded_group_id,
                                &group_id,
                                &task_id,
                            );
                        }
                    }
                >
                    {task_label.get_value()}
                </button>
                <button
                    class="todo-icon-button todo-delete-button"
                    type="button"
                    aria-label="Elimina attività"
                    title="Elimina attività"
                    on:click=move |_| set_delete_request.set((group_id_for_task_delete.get_value(), task_id_for_delete.get_value()))
                >
                    <img class="todo-action-icon" src="assets/icons/trash-2.svg" alt="" aria-hidden="true" />
                </button>
            </Show>
            <Show when=move || is_empty fallback=|| ()>
                <p class="todo-empty">"Questo gruppo non contiene ancora attività."</p>
            </Show>
        </div>
    }
}
