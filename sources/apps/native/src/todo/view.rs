//! Ordinamento, selezione e conversione dei dati To Do per i modelli Slint.

use ciao_core::{TodoArchive, TodoGroup, TodoTask};

use crate::{MainWindow, TodoRow};

/// Normalizza testo e nomi secondo la stessa regola usata da ciao-core.
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Restituisce i gruppi nell'ordine mostrato nell'interfaccia.
pub(super) fn sorted_todo_groups(archive: &TodoArchive) -> Vec<&TodoGroup> {
    let mut groups: Vec<_> = archive.groups.iter().collect();
    groups.sort_by_key(|group| group.name.to_lowercase());
    groups
}

/// Restituisce le attività nell'ordine mostrato nell'interfaccia.
pub(super) fn sorted_todo_tasks(group: &TodoGroup) -> Vec<&TodoTask> {
    let mut tasks: Vec<_> = group.tasks.iter().collect();
    tasks.sort_by_key(|task| task.text.to_lowercase());
    tasks
}

/// Indice della riga del gruppo nel modello piatto mostrato dalle ListView.
pub(super) fn todo_group_row_index(archive: &TodoArchive, group_id: &str) -> Option<i32> {
    let groups = sorted_todo_groups(archive);
    let mut index = 0_usize;
    for group in groups {
        if group.id == group_id {
            return i32::try_from(index).ok();
        }
        index += 1 + group.tasks.len();
    }
    None
}

/// Indice della riga dell'attività nel modello piatto mostrato dalle ListView.
pub(super) fn todo_task_row_index(
    archive: &TodoArchive,
    group_id: &str,
    task_id: &str,
) -> Option<i32> {
    let mut index = 0_usize;
    for group in sorted_todo_groups(archive) {
        index += 1;
        for task in sorted_todo_tasks(group) {
            if group.id == group_id && task.id == task_id {
                return i32::try_from(index).ok();
            }
            index += 1;
        }
    }
    None
}

/// Indice del gruppo nel modello desktop dedicato.
pub(super) fn todo_group_list_index(archive: &TodoArchive, group_id: &str) -> Option<i32> {
    let index = sorted_todo_groups(archive)
        .iter()
        .position(|group| group.id == group_id)?;
    i32::try_from(index).ok()
}

/// Indice dell'attività nel modello desktop del solo gruppo selezionato.
pub(super) fn todo_task_list_index(
    archive: &TodoArchive,
    group_id: &str,
    task_id: &str,
) -> Option<i32> {
    let group = sorted_todo_groups(archive)
        .into_iter()
        .find(|group| group.id == group_id)?;
    let index = sorted_todo_tasks(group)
        .iter()
        .position(|task| task.id == task_id)?;
    i32::try_from(index).ok()
}

/// Seleziona e prepara la visualizzazione del gruppo già presente.
pub(super) fn select_duplicate_group(
    window: &MainWindow,
    archive: &TodoArchive,
    name: &str,
) -> bool {
    let key = todo_duplicate_key(name);
    let Some(group) = archive
        .groups
        .iter()
        .find(|group| todo_duplicate_key(&group.name) == key)
    else {
        return false;
    };
    let Some(row_index) = todo_group_row_index(archive, &group.id) else {
        return false;
    };
    let Some(list_index) = todo_group_list_index(archive, &group.id) else {
        return false;
    };

    window.set_todo_selected_group_id(group.id.clone().into());
    window.set_todo_selected_task_id("".into());
    window.set_todo_expanded_group_id(group.id.clone().into());
    window.set_todo_duplicate_row_index(row_index);
    window.set_todo_group_list_row_index(list_index);
    window.set_todo_duplicate_is_group(true);
    window.set_todo_duplicate_scroll_token(window.get_todo_duplicate_scroll_token() + 1);
    true
}

/// Seleziona e prepara la visualizzazione dell'attività già presente.
pub(super) fn select_duplicate_task(
    window: &MainWindow,
    archive: &TodoArchive,
    group_id: &str,
    text: &str,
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
    let Some(flat_row_index) = todo_task_row_index(archive, group_id, &task.id) else {
        return false;
    };
    let Some(list_index) = todo_task_list_index(archive, group_id, &task.id) else {
        return false;
    };

    // La lista desktop contiene solo le attività del gruppo selezionato;
    // la lista mobile conserva invece il modello piatto completo.
    window.set_todo_selected_group_id(group_id.into());
    window.set_todo_selected_task_id(task.id.clone().into());
    window.set_todo_expanded_group_id(group_id.into());
    window.set_todo_task_list_row_index(list_index);
    window.set_todo_duplicate_row_index(flat_row_index);
    window.set_todo_duplicate_is_group(false);
    window.set_todo_duplicate_scroll_token(window.get_todo_duplicate_scroll_token() + 1);
    true
}

/// Converte il modello condiviso nel modello piatto mostrato dal ListView Slint.
pub(super) fn refresh_todo_window(window: &MainWindow, archive: &TodoArchive) {
    let mut rows = Vec::new();
    let mut group_rows = Vec::new();
    for group in sorted_todo_groups(archive) {
        let group_row = TodoRow {
            group_id: group.id.clone().into(),
            task_id: "".into(),
            label: group.name.clone().into(),
            task_count: i32::try_from(group.tasks.len()).unwrap_or(i32::MAX),
            is_group: true,
            completed: false,
        };
        rows.push(group_row.clone());
        group_rows.push(group_row);

        for task in sorted_todo_tasks(group) {
            rows.push(TodoRow {
                group_id: group.id.clone().into(),
                task_id: task.id.clone().into(),
                label: task.text.clone().into(),
                task_count: 0,
                is_group: false,
                completed: task.completed,
            });
        }
    }
    window.set_todo_rows(slint::ModelRc::new(slint::VecModel::from(rows)));
    window.set_todo_group_rows(slint::ModelRc::new(slint::VecModel::from(group_rows)));

    let selected_group_id = window.get_todo_selected_group_id().to_string();
    refresh_todo_task_rows(window, archive, &selected_group_id);
}

/// Aggiorna il modello desktop con le sole attività del gruppo selezionato.
/// Il modello piatto completo resta disponibile alla lista mobile.
pub(super) fn refresh_todo_task_rows(window: &MainWindow, archive: &TodoArchive, group_id: &str) {
    let task_rows: Vec<TodoRow> = sorted_todo_groups(archive)
        .into_iter()
        .find(|group| group.id == group_id)
        .map(|group| {
            sorted_todo_tasks(group)
                .into_iter()
                .map(|task| TodoRow {
                    group_id: group.id.clone().into(),
                    task_id: task.id.clone().into(),
                    label: task.text.clone().into(),
                    task_count: 0,
                    is_group: false,
                    completed: task.completed,
                })
                .collect()
        })
        .unwrap_or_default();
    window.set_todo_task_rows(slint::ModelRc::new(slint::VecModel::from(task_rows)));
}
