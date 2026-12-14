//! Coordinamento dell'archivio To Do e registrazione delle callback Slint.

mod actions;
mod navigation;
mod storage;
mod transfer;
mod view;

use std::sync::{Arc, Mutex};

use ciao_core::TodoArchive;

use crate::MainWindow;
use self::storage::{load_todo_archive, todo_storage_path};
use self::view::refresh_todo_window;

pub(super) fn connect(window: &MainWindow) {
    // Archivio locale: una copia privata per ogni installazione del programma.
    let todo_archive = Arc::new(Mutex::new(load_todo_archive()));
    {
        let archive = todo_archive.lock().expect("lock archivio To Do");
        refresh_todo_window(window, &archive);
        if let Err(error) = todo_storage_path() {
            window.set_todo_status(format!("Archivio locale non disponibile: {error}").into());
        }
    }

    actions::connect(window, &todo_archive);
    navigation::connect(window, &todo_archive);
    transfer::connect(window, &todo_archive);
}
