//! Coordinamento dell'archivio To Do e registrazione delle callback Slint.

mod actions;
mod navigation;
mod messages;
mod storage;
mod transfer;
mod view;

use slint::ComponentHandle;

use crate::MainWindow;
use self::storage::{load_todo_archive, todo_storage_path};
pub(super) use self::messages::todo_error_message;
use self::view::refresh_todo_window;

/// Richiede il focus dopo che l'aggiornamento dell'archivio e del layout è stato applicato.
pub(super) fn schedule_group_focus_if_empty(
    weak_window: slint::Weak<MainWindow>,
    archive_state: std::sync::Arc<std::sync::Mutex<ciao_core::TodoArchive>>,
) {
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
}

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
        let archive_is_empty = focus_group_state
            .lock()
            .map(|archive| archive.groups.is_empty())
            .unwrap_or(false);
        if !archive_is_empty {
            return;
        }

        // La pagina To Do viene creata in risposta al cambio di current_page.
        // Il ritardo lascia montare il campo su desktop e dispositivi mobili,
        // compreso iOS, prima di assegnargli il focus.
        schedule_group_focus_if_empty(
            focus_group_window.clone(),
            std::sync::Arc::clone(&focus_group_state),
        );
    });

    actions::connect(window, &todo_archive);
    navigation::connect(window, &todo_archive);
    transfer::connect(window, &todo_archive);
}
