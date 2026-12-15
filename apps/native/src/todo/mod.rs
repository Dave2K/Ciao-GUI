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
        if !archive_is_empty {
            return;
        }

        // La pagina To Do viene creata in risposta al cambio di current_page.
        // Rimandiamo il token al giro successivo dell'event loop, quando il
        // DarkTextField è già montato e può acquisire il focus realmente.
        let weak_window = focus_group_window.clone();
        let archive_state = std::sync::Arc::clone(&focus_group_state);
        slint::Timer::single_shot(std::time::Duration::from_millis(80), move || {
            let still_empty = archive_state
                .lock()
                .map(|archive| archive.groups.is_empty())
                .unwrap_or(false);
            if !still_empty {
                return;
            }

            if let Some(window) = weak_window.upgrade() {
                if window.get_current_page().to_string() == "To Do" {
                    window.set_todo_focus_group_token(
                        window.get_todo_focus_group_token() + 1
                    );
                }
            }
        });
    });

    actions::connect(window, &todo_archive);
    navigation::connect(window, &todo_archive);
    transfer::connect(window, &todo_archive);
}
