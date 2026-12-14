//! Funzionalità To Do della versione Web.

mod storage;
mod view;

pub(super) use storage::{load_todo_archive, persist_todo_archive, save_todo_archive};
pub(super) use view::{
    todo_list_rows, todo_select_duplicate_group, todo_select_duplicate_task,
    trigger_todo_duplicate_highlight, TodoMobileRow,
};
