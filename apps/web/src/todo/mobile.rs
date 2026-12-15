//! Presentazione mobile del To Do Web.

use leptos::prelude::*;

use ciao_core::TodoError;

use super::{
    todo_error_message,
    persist_todo_archive, todo_list_rows, todo_select_duplicate_group, todo_select_duplicate_task,
    TodoMobileRow, TodoState,
};

#[component]
pub(super) fn MobileTodoWorkspace(state: TodoState) -> impl IntoView {
    let TodoState {
        todo_archive, set_todo_archive,
        todo_group_input, set_todo_group_input, todo_group_input_mobile_ref,
        todo_task_input, set_todo_task_input, set_todo_task_focus_request,
        todo_task_input_mobile_ref,
        todo_selected_group_id, set_todo_selected_group_id,
        todo_expanded_group_id, set_todo_expanded_group_id,
        todo_selected_task_id, set_todo_selected_task_id,
        set_todo_delete_request, todo_duplicate_highlight,
        set_todo_duplicate_alert_open, set_todo_duplicate_target, set_todo_status,
        ..
    } = state;

    view! {
        <div class="todo-mobile-workspace" aria-label="To Do mobile">
            <div class="todo-mobile-create">
                <div class="todo-create-row">
                    <input
                        class="todo-input"
                        type="text"
                        placeholder="Nuovo gruppo"
                        autocomplete="off"
                        node_ref=todo_group_input_mobile_ref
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
                                        if matches!(&error, TodoError::DuplicateGroupName) {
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
                                        set_todo_status.set(todo_error_message(&error));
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
                                    if matches!(&error, TodoError::DuplicateGroupName) {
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
                                    set_todo_status.set(todo_error_message(&error));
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
                                        if matches!(&error, TodoError::DuplicateTaskText) {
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
                                        set_todo_status.set(todo_error_message(&error));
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
                                    if matches!(&error, TodoError::DuplicateTaskText) {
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
                                    set_todo_status.set(todo_error_message(&error));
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
    }
}
