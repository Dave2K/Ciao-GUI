//! Coordinamento dell'archivio To Do e registrazione delle callback Slint.

mod actions;
mod navigation;
mod storage;
mod transfer;
mod view;

use slint::ComponentHandle;

use crate::MainWindow;
use self::storage::{load_todo_archive, todo_storage_path};
use self::view::refresh_todo_window;

pub(super) fn connect(window: &MainWindow) {
    // Archivio locale: una copia privata per ogni installazione del programma.
    let todo_archive = std::sync::Arc::new(std::sync::Mutex::new(load_todo_archive()));
    {
        let archive = todo_archive.lock().expect("lock archivio To Do");
        refresh_todo_window(window, &archive);
        if let Err(error) = todo_storage_path() {
            window.set_todo_status(format!("Archivio locale non disponibile: {error}").into());
        }
    }

    let focus_group_window = window.as_weak();
    let focus_group_state = std::sync::Arc::clone(&todo_archive);
    window.on_request_todo_group_focus(move || {
        // Su iOS non aprire automaticamente la tastiera; su Android il campo
        // “Nuovo gruppo” deve ricevere il focus e mostrare la tastiera di sistema.
        if cfg!(target_os = "ios") {
            return;
        }

        let archive_is_empty = focus_group_state
            .lock()
            .map(|archive| archive.groups.is_empty())
            .unwrap_or(false);

        if archive_is_empty {
            if let Some(window) = focus_group_window.upgrade() {
                window.set_todo_focus_group_token(
                    window.get_todo_focus_group_token() + 1
                );
            }
        }
    });

    actions::connect(window, &todo_archive);
    navigation::connect(window, &todo_archive);
    transfer::connect(window, &todo_archive);
}
