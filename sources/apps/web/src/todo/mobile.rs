//! Presentazione mobile del To Do Web.

use leptos::prelude::*;

use super::{TodoMobileRow, TodoState, add_group, add_task, todo_list_rows};

#[component]
pub(super) fn MobileTodoWorkspace(state: TodoState) -> impl IntoView {
    let add_group_enter_state = state.clone();
    let add_group_click_state = state.clone();
    let add_task_enter_state = state.clone();
    let add_task_click_state = state.clone();

    let TodoState {
        todo_archive,
        set_todo_archive,
        todo_archive_writable,
        todo_group_input,
        set_todo_group_input,
        todo_group_input_mobile_ref,
        todo_task_input,
        set_todo_task_input,
        todo_task_input_mobile_ref,
        todo_selected_group_id,
        set_todo_selected_group_id,
        todo_expanded_group_id,
        set_todo_expanded_group_id,
        todo_selected_task_id,
        set_todo_selected_task_id,
        set_todo_delete_request,
        todo_duplicate_highlight,
        set_todo_status,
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
                                add_group(&add_group_enter_state);
                            }
                        }
                    />
                    <button
                        class="todo-button todo-add-button"
                        type="button"
                        on:click=move |_| {
                            add_group(&add_group_click_state);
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
                                add_task(&add_task_enter_state, &group_id);
                            }
                        }
                    />
                    <button
                        class="todo-button todo-add-button"
                        type="button"
                        disabled=move || todo_selected_group_id.get().is_empty()
                        on:click=move |_| {
                            let group_id = todo_selected_group_id.get();
                            add_task(&add_task_click_state, &group_id);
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
                            archive_writable=todo_archive_writable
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
