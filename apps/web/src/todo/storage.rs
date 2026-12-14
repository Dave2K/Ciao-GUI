//! Persistenza dell'archivio To Do in IndexedDB.

use leptos::prelude::WriteSignal;
use rexie::{ObjectStore, Rexie, TransactionMode};
use wasm_bindgen_futures::spawn_local;

use ciao_core::TodoArchive;

/// Apre il database IndexedDB privato di questa origine browser.
async fn open_todo_database() -> Result<Rexie, String> {
    Rexie::builder("ciao-gui-local")
        .version(1)
        .add_object_store(ObjectStore::new("todo"))
        .build()
        .await
        .map_err(|error| format!("apertura IndexedDB fallita: {error}"))
}

/// Legge l'archivio corrente dal database del browser.
async pub(super) fn load_todo_archive() -> Result<TodoArchive, String> {
    let database = open_todo_database().await?;
    let transaction = database
        .transaction(&["todo"], TransactionMode::ReadOnly)
        .map_err(|error| format!("transazione IndexedDB fallita: {error}"))?;
    let store = transaction
        .store("todo")
        .map_err(|error| format!("archivio IndexedDB non disponibile: {error}"))?;
    let value = store
        .get(wasm_bindgen::JsValue::from_str("current"))
        .await
        .map_err(|error| format!("lettura IndexedDB fallita: {error}"))?;
    transaction
        .done()
        .await
        .map_err(|error| format!("chiusura lettura IndexedDB fallita: {error}"))?;
    database.close();

    match value {
        Some(value) => serde_wasm_bindgen::from_value(value)
            .map_err(|error| format!("archivio IndexedDB non valido: {error}")),
        None => Ok(TodoArchive::new()),
    }
}

/// Salva l'intero archivio dopo ogni modifica.
async pub(super) fn save_todo_archive(archive: &TodoArchive) -> Result<(), String> {
    let database = open_todo_database().await?;
    let transaction = database
        .transaction(&["todo"], TransactionMode::ReadWrite)
        .map_err(|error| format!("transazione IndexedDB fallita: {error}"))?;
    let store = transaction
        .store("todo")
        .map_err(|error| format!("archivio IndexedDB non disponibile: {error}"))?;
    let value = serde_wasm_bindgen::to_value(archive)
        .map_err(|error| format!("conversione archivio fallita: {error}"))?;
    store
        .put(&value, Some(&wasm_bindgen::JsValue::from_str("current")))
        .await
        .map_err(|error| format!("scrittura IndexedDB fallita: {error}"))?;
    transaction
        .done()
        .await
        .map_err(|error| format!("salvataggio IndexedDB fallito: {error}"))?;
    database.close();
    Ok(())
}

/// Aggiorna subito la UI e persiste in modo asincrono.
pub(super) fn persist_todo_archive(
    archive: TodoArchive,
    set_archive: WriteSignal<TodoArchive>,
    set_status: WriteSignal<String>,
) {
    set_archive.set(archive.clone());
    set_status.set("Salvataggio locale…".to_owned());
    spawn_local(async move {
        match save_todo_archive(&archive).await {
            Ok(()) => set_status.set("Modifiche salvate in questo browser.".to_owned()),
            Err(error) => set_status.set(format!("Salvataggio non riuscito: {error}")),
        }
    });
}
