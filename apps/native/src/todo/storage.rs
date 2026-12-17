//! Persistenza locale dell'archivio To Do.

use std::{fs, path::PathBuf, sync::{atomic::{AtomicBool, Ordering}, Arc, Mutex}};

use ciao_core::{TodoArchive, TodoError};

use super::messages::todo_error_message;

#[derive(Debug)]
pub(super) enum TodoActionError {
    Domain(TodoError),
    Storage(String),
    Internal(String),
}

impl TodoActionError {
    pub(super) fn message(&self) -> String {
        match self {
            Self::Domain(error) => todo_error_message(error),
            Self::Storage(message) | Self::Internal(message) => message.clone(),
        }
    }
}
use robius_directories::ProjectDirs;

/// Applica una modifica all'archivio e la salva prima di confermarla alla UI.
/// Se la scrittura fallisce, ripristina la copia precedente in memoria.
pub(super) fn update_todo_archive<T>(
    state: &Arc<Mutex<TodoArchive>>,
    storage_ready: &AtomicBool,
    update: impl FnOnce(&mut TodoArchive) -> Result<T, TodoError>,
) -> Result<(T, TodoArchive), TodoActionError> {
    if !storage_ready.load(Ordering::Acquire) {
        return Err(TodoActionError::Internal(
            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo.".to_owned(),
        ));
    }

    let mut archive = state
        .lock()
        .map_err(|_| TodoActionError::Internal("Archivio To Do bloccato da un errore interno.".to_owned()))?;
    let previous = archive.clone();

    match update(&mut archive) {
        Ok(value) => match save_todo_archive(&archive) {
            Ok(()) => Ok((value, archive.clone())),
            Err(error) => {
                *archive = previous;
                Err(TodoActionError::Storage(error))
            }
        },
        Err(error) => Err(TodoActionError::Domain(error)),
    }
}

/// Individua il file dati privato dell'applicazione e crea la cartella se serve.
pub(super) fn todo_storage_path() -> Result<PathBuf, String> {
    let project = ProjectDirs::from("com", "Dave2K", "Ciao-GUI")
        .ok_or_else(|| "directory dati dell'app non individuabile".to_owned())?;
    let directory = project.data_local_dir();
    fs::create_dir_all(directory)
        .map_err(|error| format!("creazione cartella dati fallita: {error}"))?;
    Ok(directory.join("todo.json"))
}

/// Carica l'archivio all'avvio senza sostituire i dati in caso di errore.
pub(super) fn load_todo_archive() -> Result<TodoArchive, String> {
    let path = todo_storage_path()?;
    if !path.exists() {
        return Ok(TodoArchive::new());
    }

    let json = fs::read_to_string(&path)
        .map_err(|error| format!("lettura archivio locale fallita: {error}"))?;
    TodoArchive::from_json(&json).map_err(|error| todo_error_message(&error))
}

/// Salva su file temporaneo prima di sostituire l'archivio precedente.
pub(super) fn save_todo_archive(archive: &TodoArchive) -> Result<(), String> {
    let path = todo_storage_path()?;
    let json = archive.to_json().map_err(|error| todo_error_message(&error))?;
    let temporary = path.with_extension("json.tmp");
    fs::write(&temporary, json)
        .map_err(|error| format!("scrittura temporanea fallita: {error}"))?;
    match fs::rename(&temporary, &path) {
        Ok(()) => Ok(()),
        Err(first_error) => {
            // Windows non sostituisce un file già esistente con rename.
            if path.exists() {
                fs::remove_file(&path)
                    .map_err(|error| format!("sostituzione dell'archivio fallita: {error}"))?;
                fs::rename(&temporary, &path)
                    .map_err(|error| format!("salvataggio dell'archivio fallito: {error}"))
            } else {
                Err(format!("salvataggio dell'archivio fallito: {first_error}"))
            }
        }
    }
}
