//! Coordinamento dell'archivio To Do e registrazione delle callback Slint.

mod actions;
mod messages;
mod navigation;
mod storage;
mod transfer;
mod view;

#[cfg(any(
    target_os = "linux",
    target_os = "windows",
    target_os = "macos",
    target_os = "ios",
    target_os = "android"
))]
mod cloud_transfer;

use slint::ComponentHandle;

use self::storage::load_todo_archive;
use self::view::refresh_todo_window;
use crate::MainWindow;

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
            if window.get_current_page().to_string() == "To Do"
                && !window.get_todo_storage_error_open()
            {
                window.set_todo_focus_group_token(window.get_todo_focus_group_token() + 1);
            }
        }
    });
}

pub(super) fn connect(window: &MainWindow) {
    // Un archivio non leggibile resta bloccato: non deve essere sostituito
    // accidentalmente da un archivio vuoto al primo salvataggio successivo.
    let loaded_archive = load_todo_archive();
    let storage_ready =
        std::sync::Arc::new(std::sync::atomic::AtomicBool::new(loaded_archive.is_ok()));
    let (initial_archive, load_error) = match loaded_archive {
        Ok(archive) => (archive, None),
        Err(error) => (ciao_core::TodoArchive::new(), Some(error)),
    };
    if let Some(error) = load_error {
        crate::logging::error(format_args!("Archivio To Do non disponibile: {error}"));
        window.set_todo_storage_error_message(
            format!("Caricamento archivio locale fallito: {error}").into(),
        );
    }

    let todo_archive = std::sync::Arc::new(std::sync::Mutex::new(initial_archive));
    {
        let archive = todo_archive.lock().expect("lock archivio To Do");
        refresh_todo_window(window, &archive);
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

    actions::connect(window, &todo_archive, &storage_ready);
    navigation::connect(window, &todo_archive);
    transfer::connect(window, &todo_archive, &storage_ready);
    #[cfg(any(
        target_os = "linux",
        target_os = "windows",
        target_os = "macos",
        target_os = "ios",
        target_os = "android"
    ))]
    cloud_transfer::connect(window, &todo_archive, &storage_ready);
}
