//! Modello, validazione e serializzazione dell'archivio To Do.
use std::collections::HashSet;
use std::sync::atomic::{AtomicU32, Ordering};
#[cfg(not(target_arch = "wasm32"))]
use std::time::{SystemTime, UNIX_EPOCH};
use serde::{Deserialize, Serialize};

pub const TODO_SCHEMA_VERSION: u32 = 1;
static NEXT_ID: AtomicU32 = AtomicU32::new(1);

fn new_id() -> String {
    #[cfg(not(target_arch = "wasm32"))]
    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();

    // SystemTime::now non è implementato in wasm32-unknown-unknown.
    #[cfg(target_arch = "wasm32")]
    let timestamp = (js_sys::Date::now().max(0.0) as u128) * 1_000_000;

    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    #[cfg(target_arch = "wasm32")]
    let entropy = (js_sys::Math::random() * (u64::MAX as f64)) as u64;
    #[cfg(not(target_arch = "wasm32"))]
    let entropy = timestamp as u64;

    format!("{timestamp:032x}-{sequence:08x}-{entropy:016x}")
}

/// Normalizza il testo usato per confrontare nomi e attività senza distinguere
/// maiuscole/minuscole e ignorando gli spazi esterni. Il testo visualizzato
/// resta invece quello originale, già ripulito con trim().
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Archivio completo delle attività locali di un dispositivo.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoArchive {
    pub schema_version: u32,
    pub groups: Vec<TodoGroup>,
}
impl Default for TodoArchive { fn default() -> Self { Self::new() } }
impl TodoArchive {
    pub fn new() -> Self { Self { schema_version: TODO_SCHEMA_VERSION, groups: Vec::new() } }
    pub fn add_group(&mut self, name: &str) -> Result<String, String> {
        let name = name.trim();
        if name.is_empty() { return Err("Inserisci il nome del gruppo.".into()); }
        let duplicate_key = todo_duplicate_key(name);
        if self.groups.iter().any(|group| todo_duplicate_key(&group.name) == duplicate_key) {
            return Err("Esiste già un gruppo con questo nome.".into());
        }
        let id = new_id();
        self.groups.push(TodoGroup { id: id.clone(), name: name.into(), tasks: Vec::new() });
        Ok(id)
    }
    pub fn add_task(&mut self, group_id: &str, text: &str) -> Result<String, String> {
        let text = text.trim();
        if text.is_empty() { return Err("Inserisci il testo dell'attività.".into()); }
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let duplicate_key = todo_duplicate_key(text);
        if group.tasks.iter().any(|task| todo_duplicate_key(&task.text) == duplicate_key) {
            return Err("Esiste già un'attività con questo testo in questo gruppo.".into());
        }
        let id = new_id();
        group.tasks.push(TodoTask { id: id.clone(), text: text.into(), completed: false });
        Ok(id)
    }
    pub fn toggle_task(&mut self, group_id: &str, task_id: &str) -> Result<bool, String> {
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let task = group.tasks.iter_mut().find(|t| t.id == task_id).ok_or("L'attività selezionata non esiste.")?;
        task.completed = !task.completed;
        Ok(task.completed)
    }
    pub fn delete_task(&mut self, group_id: &str, task_id: &str) -> Result<(), String> {
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let old_len = group.tasks.len();
        group.tasks.retain(|t| t.id != task_id);
        if group.tasks.len() == old_len { return Err("L'attività selezionata non esiste.".into()); }
        Ok(())
    }
    pub fn delete_group(&mut self, group_id: &str) -> Result<(), String> {
        let old_len = self.groups.len();
        self.groups.retain(|g| g.id != group_id);
        if self.groups.len() == old_len { return Err("Il gruppo selezionato non esiste.".into()); }
        Ok(())
    }
    pub fn to_json(&self) -> Result<String, String> {
        self.validate()?;
        serde_json::to_string_pretty(self).map_err(|e| format!("Impossibile creare il JSON: {e}"))
    }
    pub fn from_json(json: &str) -> Result<Self, String> {
        let archive: Self = serde_json::from_str(json).map_err(|e| format!("Il file JSON non è valido: {e}"))?;
        archive.validate()?;
        Ok(archive)
    }
    pub fn validate(&self) -> Result<(), String> {
        if self.schema_version != TODO_SCHEMA_VERSION {
            return Err(format!("Versione archivio non supportata: {}.", self.schema_version));
        }
        let mut ids = HashSet::new();
        for group in &self.groups {
            if group.id.trim().is_empty() || group.name.trim().is_empty() { return Err("Il file contiene un gruppo senza ID o nome.".into()); }
            if !ids.insert(group.id.as_str()) { return Err("Il file contiene identificativi duplicati.".into()); }
            for task in &group.tasks {
                if task.id.trim().is_empty() || task.text.trim().is_empty() { return Err("Il file contiene un'attività senza ID o testo.".into()); }
                if !ids.insert(task.id.as_str()) { return Err("Il file contiene identificativi duplicati.".into()); }
            }
        }
        Ok(())
    }
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoGroup { pub id: String, pub name: String, pub tasks: Vec<TodoTask> }
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoTask { pub id: String, pub text: String, pub completed: bool }
