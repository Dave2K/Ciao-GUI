//! Navigazione da tastiera tra gruppi e attività To Do.

use std::sync::{Arc, Mutex};

use ciao_core::TodoArchive;

use crate::MainWindow;
use super::view::{
    sorted_todo_groups, sorted_todo_tasks, todo_group_list_index, todo_group_row_index,
    todo_task_list_index, todo_task_row_index,
};

pub(super) fn connect(window: &MainWindow, todo_archive: &Arc<Mutex<TodoArchive>>) {
        // La navigazione da tastiera seleziona la voce precedente o successiva
        // nel gruppo attivo e riutilizza il token di scorrimento della ListView.
        let navigate_state = Arc::clone(todo_archive);
        let navigate_window = window.as_weak();
        window.on_navigate_todo_task(move |direction| {
            let Some(window) = navigate_window.upgrade() else {
                return;
            };
            if direction == 0 {
                return;
            }

            let group_id = window.get_todo_selected_group_id().to_string();
            let selected_task_id = window.get_todo_selected_task_id().to_string();
            if group_id.is_empty() {
                return;
            }

            let selection = navigate_state.lock().ok().and_then(|archive| {
                let group = archive.groups.iter().find(|group| group.id == group_id)?;
                if group.tasks.is_empty() {
                    return None;
                }

                let tasks = sorted_todo_tasks(group);
                let current_index = tasks.iter()
                    .position(|task| task.id == selected_task_id);
                let next_index = match (current_index, direction > 0) {
                    (Some(index), true) => (index + 1).min(tasks.len() - 1),
                    (Some(index), false) => index.saturating_sub(1),
                    (None, true) => 0,
                    (None, false) => tasks.len() - 1,
                };

                let task_id = tasks[next_index].id.clone();
                let row_index = todo_task_row_index(&archive, &group_id, &task_id)?;
                let list_index = todo_task_list_index(&archive, &group_id, &task_id)?;
                Some((task_id, row_index, list_index))
            });

            if let Some((task_id, row_index, list_index)) = selection {
                window.set_todo_selected_task_id(task_id.into());
                window.set_todo_task_list_row_index(list_index);
                window.set_todo_duplicate_row_index(row_index);
                window.set_todo_duplicate_is_group(false);
                window.set_todo_duplicate_scroll_token(
                    window.get_todo_duplicate_scroll_token() + 1
                );
            }
        });

        // La navigazione da tastiera seleziona il gruppo precedente o successivo
        // e chiede alla ListView di mantenerlo visibile.
        let navigate_group_state = Arc::clone(todo_archive);
        let navigate_group_window = window.as_weak();
        window.on_navigate_todo_group(move |direction| {
            let Some(window) = navigate_group_window.upgrade() else {
                return;
            };
            if direction == 0 {
                return;
            }

            let selected_group_id = window.get_todo_selected_group_id().to_string();
            let selection = navigate_group_state.lock().ok().and_then(|archive| {
                let groups = sorted_todo_groups(&archive);
                if groups.is_empty() {
                    return None;
                }

                let current_index = groups.iter()
                    .position(|group| group.id == selected_group_id);
                let next_index = match (current_index, direction > 0) {
                    (Some(index), true) => (index + 1).min(groups.len() - 1),
                    (Some(index), false) => index.saturating_sub(1),
                    (None, true) => 0,
                    (None, false) => groups.len() - 1,
                };

                let group_id = groups[next_index].id.clone();
                let row_index = todo_group_row_index(&archive, &group_id)?;
                let list_index = todo_group_list_index(&archive, &group_id)?;
                Some((group_id, row_index, list_index))
            });

            if let Some((group_id, row_index, list_index)) = selection {
                window.set_todo_expanded_group_id(group_id.clone().into());
                window.set_todo_selected_group_id(group_id.into());
                window.set_todo_selected_task_id("".into());
                window.set_todo_duplicate_row_index(row_index);
                window.set_todo_group_list_row_index(list_index);
                window.set_todo_duplicate_is_group(true);
                window.set_todo_duplicate_scroll_token(
                    window.get_todo_duplicate_scroll_token() + 1
                );
            }
        });
}
