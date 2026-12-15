//! Presentazione degli errori del dominio To Do per l'interfaccia nativa.

use ciao_core::TodoError;

pub(super) fn todo_error_message(error: &TodoError) -> String {
    match error {
        TodoError::EmptyGroupName => "Inserisci il nome del gruppo.".to_owned(),
        TodoError::DuplicateGroupName => "Esiste già un gruppo con questo nome.".to_owned(),
        TodoError::EmptyTaskText => "Inserisci il testo dell'attività.".to_owned(),
        TodoError::DuplicateTaskText => "Esiste già un'attività con questo testo in questo gruppo.".to_owned(),
        TodoError::GroupNotFound => "Il gruppo selezionato non esiste.".to_owned(),
        TodoError::TaskNotFound => "L'attività selezionata non esiste.".to_owned(),
        TodoError::UnsupportedSchemaVersion(version) => format!("Versione archivio non supportata: {version}."),
        TodoError::InvalidGroup => "Il file contiene un gruppo senza ID o nome.".to_owned(),
        TodoError::InvalidTask => "Il file contiene un'attività senza ID o testo.".to_owned(),
        TodoError::DuplicateId => "Il file contiene identificativi duplicati.".to_owned(),
        TodoError::InvalidJson(detail) => format!("Il file JSON non è valido: {detail}"),
        TodoError::JsonSerialization(detail) => format!("Impossibile creare il JSON: {detail}"),
    }
}
