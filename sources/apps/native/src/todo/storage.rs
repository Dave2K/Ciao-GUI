//! Persistenza locale dell'archivio To Do.

use std::{
    fs,
    path::PathBuf,
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
    },
};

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
    update_todo_archive_with_save(state, storage_ready, update, save_todo_archive)
}

fn update_todo_archive_with_save<T>(
    state: &Arc<Mutex<TodoArchive>>,
    storage_ready: &AtomicBool,
    update: impl FnOnce(&mut TodoArchive) -> Result<T, TodoError>,
    save: impl FnOnce(&TodoArchive) -> Result<(), String>,
) -> Result<(T, TodoArchive), TodoActionError> {
    if !storage_ready.load(Ordering::Acquire) {
        return Err(TodoActionError::Internal(
            "Archivio locale non caricato: importa un archivio JSON valido prima di modificarlo."
                .to_owned(),
        ));
    }

    let mut archive = state.lock().map_err(|_| {
        TodoActionError::Internal("Archivio To Do bloccato da un errore interno.".to_owned())
    })?;
    let previous = archive.clone();

    match update(&mut archive) {
        Ok(value) => match save(&archive) {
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
    // La build UI-testing può isolare l'archivio E2E senza accedere ai dati
    // dell'utente. La variabile non ha effetto nelle build normali.
    #[cfg(feature = "ui-testing")]
    if let Some(directory) = std::env::var_os("CIAO_GUI_TEST_DATA_DIR") {
        let directory = PathBuf::from(directory);
        fs::create_dir_all(&directory)
            .map_err(|error| format!("creazione cartella dati di test fallita: {error}"))?;
        return Ok(directory.join("todo.json"));
    }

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
    load_todo_archive_from_path(&path)
}

/// Legge un percorso già individuato; separata per verificare il recupero senza toccare
/// la directory dati reale dell'utente nei test.
fn load_todo_archive_from_path(path: &std::path::Path) -> Result<TodoArchive, String> {
    let json = match fs::read_to_string(path) {
        Ok(json) => json,
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
            return Ok(TodoArchive::new());
        }
        Err(error) => {
            return Err(format!("lettura archivio locale fallita: {error}"));
        }
    };

    TodoArchive::from_json(&json).map_err(|error| todo_error_message(&error))
}

/// Salva su file temporaneo prima di sostituire l'archivio precedente.
pub(super) fn save_todo_archive(archive: &TodoArchive) -> Result<(), String> {
    let path = todo_storage_path()?;
    save_todo_archive_to_path(archive, &path)
}

/// Salva su un percorso esplicito, così i test usano soltanto directory temporanee.
fn save_todo_archive_to_path(archive: &TodoArchive, path: &std::path::Path) -> Result<(), String> {
    let json = archive
        .to_json()
        .map_err(|error| todo_error_message(&error))?;
    let temporary = path.with_extension("json.tmp");
    fs::write(&temporary, json)
        .map_err(|error| format!("scrittura temporanea fallita: {error}"))?;
    match fs::rename(&temporary, path) {
        Ok(()) => Ok(()),
        Err(first_error) => {
            // Windows non sostituisce un file già esistente con rename.
            if path.exists() {
                fs::remove_file(path)
                    .map_err(|error| format!("sostituzione dell'archivio fallita: {error}"))?;
                fs::rename(&temporary, path)
                    .map_err(|error| format!("salvataggio dell'archivio fallito: {error}"))
            } else {
                Err(format!("salvataggio dell'archivio fallito: {first_error}"))
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temporary_archive_path() -> PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .expect("orologio di sistema valido")
            .as_nanos();
        std::env::temp_dir().join(format!(
            "ciao-gui-todo-storage-test-{}-{nonce}.json",
            std::process::id()
        ))
    }

    fn archive_with_group(name: &str) -> TodoArchive {
        let mut archive = TodoArchive::new();
        archive.add_group(name).expect("creazione gruppo di test");
        archive
    }

    #[test]
    fn archivio_non_valido_non_puo_essere_sostituito_da_una_modifica() {
        let path = temporary_archive_path();
        let original = br#"{"schema_version":99,"groups":[]}"#;
        fs::write(&path, original).expect("scrittura archivio di test");

        assert!(load_todo_archive_from_path(&path).is_err());

        let state = Arc::new(Mutex::new(TodoArchive::new()));
        let storage_ready = AtomicBool::new(false);
        let update =
            update_todo_archive(&state, &storage_ready, |archive| archive.add_group("Spesa"));

        assert!(matches!(update, Err(TodoActionError::Internal(_))));
        assert_eq!(
            fs::read(&path)
                .expect("lettura archivio di test")
                .as_slice(),
            original.as_slice(),
            "il file originale deve restare identico dopo un errore di caricamento"
        );

        fs::remove_file(path).expect("rimozione archivio di test");
    }

    #[test]
    fn json_malformato_viene_rifiutato_senza_modificare_il_file() {
        let path = temporary_archive_path();
        let original = br#"{"schema_version":1,"groups":[}"#;
        fs::write(&path, original).expect("scrittura JSON malformato");

        assert!(load_todo_archive_from_path(&path).is_err());
        assert_eq!(
            fs::read(&path)
                .expect("rilettura JSON malformato")
                .as_slice(),
            original.as_slice(),
            "il caricamento non deve correggere o sovrascrivere automaticamente un archivio corrotto"
        );

        fs::remove_file(path).expect("rimozione JSON malformato");
    }

    #[test]
    fn errore_di_lettura_filesystem_viene_segnalato() {
        let path = temporary_archive_path();
        fs::create_dir_all(&path).expect("creazione directory al posto del file");

        assert!(load_todo_archive_from_path(&path).is_err());

        fs::remove_dir(path).expect("rimozione directory test");
    }

    #[test]
    fn errore_scrittura_file_temporaneo_conserva_archivio_originale() {
        let directory = temporary_archive_path();
        fs::create_dir_all(&directory).expect("creazione directory test");
        let path = directory.join("todo.json");
        let original = archive_with_group("Originale");
        let replacement = archive_with_group("Nuovo");
        save_todo_archive_to_path(&original, &path).expect("salvataggio iniziale");

        // Un directory al posto del file temporaneo rende impossibile scriverlo,
        // in modo deterministico anche quando i test girano come root.
        fs::create_dir(path.with_extension("json.tmp"))
            .expect("blocco deterministico della scrittura temporanea");
        assert!(save_todo_archive_to_path(&replacement, &path).is_err());
        assert_eq!(
            load_todo_archive_from_path(&path).expect("rilettura archivio originale"),
            original
        );

        fs::remove_dir_all(directory).expect("rimozione directory test");
    }

    #[test]
    fn salvataggio_e_rilettura_round_trip() {
        let path = temporary_archive_path();
        let archive = archive_with_group("Spesa");

        save_todo_archive_to_path(&archive, &path).expect("salvataggio archivio");
        let loaded = load_todo_archive_from_path(&path).expect("rilettura archivio");

        assert_eq!(loaded, archive);
        fs::remove_file(path).expect("rimozione archivio di test");
    }

    #[test]
    fn salvataggio_sostituisce_un_archivio_esistente() {
        let path = temporary_archive_path();
        let original = archive_with_group("Vecchio");
        let replacement = archive_with_group("Nuovo");
        save_todo_archive_to_path(&original, &path).expect("salvataggio iniziale");

        save_todo_archive_to_path(&replacement, &path).expect("sostituzione archivio");

        assert_eq!(
            load_todo_archive_from_path(&path).expect("rilettura archivio sostituito"),
            replacement
        );
        fs::remove_file(path).expect("rimozione archivio di test");
    }

    #[test]
    fn errore_di_scrittura_ripristina_lo_stato_in_memoria() {
        let original = archive_with_group("Originale");
        let state = Arc::new(Mutex::new(original.clone()));
        let storage_ready = AtomicBool::new(true);

        let result = update_todo_archive_with_save(
            &state,
            &storage_ready,
            |archive| archive.add_group("Nuovo"),
            |_| Err("errore di scrittura simulato".to_owned()),
        );

        assert!(matches!(result, Err(TodoActionError::Storage(_))));
        assert_eq!(*state.lock().expect("lock stato test"), original);
    }

    #[test]
    fn errore_filesystem_reale_non_sostituisce_il_file_originale() {
        let directory = temporary_archive_path();
        fs::create_dir_all(&directory).expect("creazione directory test");
        let path = directory.join("todo.json");
        let original = archive_with_group("Originale");
        let replacement = archive_with_group("Nuovo");
        save_todo_archive_to_path(&original, &path).expect("salvataggio iniziale");

        let invalid_parent = directory.join("inesistente").join("todo.json");
        assert!(save_todo_archive_to_path(&replacement, &invalid_parent).is_err());
        assert_eq!(
            load_todo_archive_from_path(&path).expect("rilettura archivio originale"),
            original
        );

        fs::remove_dir_all(directory).expect("rimozione directory test");
    }

    #[test]
    fn archivio_assente_equivale_a_un_nuovo_archivio_vuoto() {
        let path = temporary_archive_path();
        assert_eq!(
            load_todo_archive_from_path(&path).expect("archivio assente"),
            TodoArchive::new()
        );
    }
}
