//! Modello, validazione e serializzazione dell'archivio To Do.
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::sync::atomic::{AtomicU32, Ordering};
#[cfg(not(target_arch = "wasm32"))]
use std::time::{SystemTime, UNIX_EPOCH};

pub const TODO_SCHEMA_VERSION: u32 = 1;

/// Errori di dominio dell'archivio To Do, indipendenti dalla lingua dell'interfaccia.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum TodoError {
    EmptyGroupName,
    DuplicateGroupName,
    EmptyTaskText,
    DuplicateTaskText,
    GroupNotFound,
    TaskNotFound,
    UnsupportedSchemaVersion(u32),
    InvalidGroup,
    InvalidTask,
    DuplicateId,
    InvalidJson(String),
    JsonSerialization(String),
}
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
impl Default for TodoArchive {
    fn default() -> Self {
        Self::new()
    }
}
impl TodoArchive {
    pub fn new() -> Self {
        Self {
            schema_version: TODO_SCHEMA_VERSION,
            groups: Vec::new(),
        }
    }
    pub fn add_group(&mut self, name: &str) -> Result<String, TodoError> {
        let name = name.trim();
        if name.is_empty() {
            return Err(TodoError::EmptyGroupName);
        }
        let duplicate_key = todo_duplicate_key(name);
        if self
            .groups
            .iter()
            .any(|group| todo_duplicate_key(&group.name) == duplicate_key)
        {
            return Err(TodoError::DuplicateGroupName);
        }
        let id = new_id();
        self.groups.push(TodoGroup {
            id: id.clone(),
            name: name.into(),
            tasks: Vec::new(),
        });
        Ok(id)
    }
    pub fn add_task(&mut self, group_id: &str, text: &str) -> Result<String, TodoError> {
        let text = text.trim();
        if text.is_empty() {
            return Err(TodoError::EmptyTaskText);
        }
        let group = self
            .groups
            .iter_mut()
            .find(|g| g.id == group_id)
            .ok_or(TodoError::GroupNotFound)?;
        let duplicate_key = todo_duplicate_key(text);
        if group
            .tasks
            .iter()
            .any(|task| todo_duplicate_key(&task.text) == duplicate_key)
        {
            return Err(TodoError::DuplicateTaskText);
        }
        let id = new_id();
        group.tasks.push(TodoTask {
            id: id.clone(),
            text: text.into(),
            completed: false,
        });
        Ok(id)
    }
    pub fn toggle_task(&mut self, group_id: &str, task_id: &str) -> Result<bool, TodoError> {
        let group = self
            .groups
            .iter_mut()
            .find(|g| g.id == group_id)
            .ok_or(TodoError::GroupNotFound)?;
        let task = group
            .tasks
            .iter_mut()
            .find(|t| t.id == task_id)
            .ok_or(TodoError::TaskNotFound)?;
        task.completed = !task.completed;
        Ok(task.completed)
    }
    pub fn delete_task(&mut self, group_id: &str, task_id: &str) -> Result<(), TodoError> {
        let group = self
            .groups
            .iter_mut()
            .find(|g| g.id == group_id)
            .ok_or(TodoError::GroupNotFound)?;
        let old_len = group.tasks.len();
        group.tasks.retain(|t| t.id != task_id);
        if group.tasks.len() == old_len {
            return Err(TodoError::TaskNotFound);
        }
        Ok(())
    }
    pub fn delete_group(&mut self, group_id: &str) -> Result<(), TodoError> {
        let old_len = self.groups.len();
        self.groups.retain(|g| g.id != group_id);
        if self.groups.len() == old_len {
            return Err(TodoError::GroupNotFound);
        }
        Ok(())
    }
    pub fn to_json(&self) -> Result<String, TodoError> {
        self.validate()?;
        serde_json::to_string_pretty(self)
            .map_err(|error| TodoError::JsonSerialization(error.to_string()))
    }
    pub fn from_json(json: &str) -> Result<Self, TodoError> {
        let archive: Self = serde_json::from_str(json)
            .map_err(|error| TodoError::InvalidJson(error.to_string()))?;
        archive.validate()?;
        Ok(archive)
    }
    pub fn validate(&self) -> Result<(), TodoError> {
        if self.schema_version != TODO_SCHEMA_VERSION {
            return Err(TodoError::UnsupportedSchemaVersion(self.schema_version));
        }
        let mut ids = HashSet::new();
        let mut group_names = HashSet::new();
        for group in &self.groups {
            if group.id.trim().is_empty() || group.name.trim().is_empty() {
                return Err(TodoError::InvalidGroup);
            }
            if !ids.insert(group.id.as_str()) {
                return Err(TodoError::DuplicateId);
            }
            if !group_names.insert(todo_duplicate_key(&group.name)) {
                return Err(TodoError::DuplicateGroupName);
            }
            let mut task_texts = HashSet::new();
            for task in &group.tasks {
                if task.id.trim().is_empty() || task.text.trim().is_empty() {
                    return Err(TodoError::InvalidTask);
                }
                if !ids.insert(task.id.as_str()) {
                    return Err(TodoError::DuplicateId);
                }
                if !task_texts.insert(todo_duplicate_key(&task.text)) {
                    return Err(TodoError::DuplicateTaskText);
                }
            }
        }
        Ok(())
    }
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoGroup {
    pub id: String,
    pub name: String,
    pub tasks: Vec<TodoTask>,
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoTask {
    pub id: String,
    pub text: String,
    pub completed: bool,
}
#[cfg(test)]
mod tests {
    use super::{TODO_SCHEMA_VERSION, TodoArchive, TodoGroup, TodoTask};

    #[test]
    fn elimina_attivita_e_gruppi_esistenti() {
        let mut archive = TodoArchive::new();
        let group_id = archive.add_group("Spesa").unwrap();
        let task_id = archive.add_task(&group_id, "Pane").unwrap();

        archive.delete_task(&group_id, &task_id).unwrap();
        assert!(archive.groups[0].tasks.is_empty());

        archive.delete_group(&group_id).unwrap();
        assert!(archive.groups.is_empty());
    }

    #[test]
    fn segnala_riferimenti_inesistenti_senza_modificare_l_archivio() {
        let mut archive = TodoArchive::new();
        let group_id = archive.add_group("Spesa").unwrap();
        let task_id = archive.add_task(&group_id, "Pane").unwrap();

        assert!(archive.add_task("gruppo-inesistente", "Latte").is_err());
        assert!(archive.toggle_task("gruppo-inesistente", &task_id).is_err());
        assert!(
            archive
                .toggle_task(&group_id, "attivita-inesistente")
                .is_err()
        );
        assert!(
            archive
                .delete_task(&group_id, "attivita-inesistente")
                .is_err()
        );
        assert!(archive.delete_group("gruppo-inesistente").is_err());

        assert_eq!(archive.groups.len(), 1);
        assert_eq!(archive.groups[0].tasks.len(), 1);
        assert!(!archive.groups[0].tasks[0].completed);
    }

    #[test]
    fn validate_rifiuta_id_vuoti_e_duplicati() {
        let empty_group_id = TodoArchive {
            schema_version: TODO_SCHEMA_VERSION,
            groups: vec![TodoGroup {
                id: " ".into(),
                name: "Spesa".into(),
                tasks: Vec::new(),
            }],
        };
        assert!(empty_group_id.validate().is_err());

        let duplicate_ids = TodoArchive {
            schema_version: TODO_SCHEMA_VERSION,
            groups: vec![TodoGroup {
                id: "duplicato".into(),
                name: "Spesa".into(),
                tasks: vec![TodoTask {
                    id: "duplicato".into(),
                    text: "Pane".into(),
                    completed: false,
                }],
            }],
        };
        assert!(duplicate_ids.validate().is_err());
    }

    #[test]
    fn from_json_rifiuta_gruppi_duplicati_come_add_group() {
        let json = r#"{
            "schema_version": 1,
            "groups": [
                {"id":"g1","name":" Spesa ","tasks":[]},
                {"id":"g2","name":"spesa","tasks":[]}
            ]
        }"#;
        assert_eq!(
            TodoArchive::from_json(json).unwrap_err(),
            super::TodoError::DuplicateGroupName
        );
    }

    #[test]
    fn from_json_rifiuta_attivita_duplicate_nello_stesso_gruppo() {
        let json = r#"{
            "schema_version": 1,
            "groups": [{
                "id":"g1","name":"Spesa","tasks":[
                    {"id":"t1","text":"Pane","completed":false},
                    {"id":"t2","text":" pane ","completed":true}
                ]
            }]
        }"#;
        assert_eq!(
            TodoArchive::from_json(json).unwrap_err(),
            super::TodoError::DuplicateTaskText
        );
    }

    #[test]
    fn from_json_consente_la_stessa_attivita_in_gruppi_diversi() {
        let json = r#"{
            "schema_version": 1,
            "groups": [
                {"id":"g1","name":"Spesa","tasks":[{"id":"t1","text":"Pane","completed":false}]},
                {"id":"g2","name":"Casa","tasks":[{"id":"t2","text":"pane","completed":false}]}
            ]
        }"#;
        assert!(TodoArchive::from_json(json).is_ok());
    }

    #[test]
    fn from_json_rifiuta_json_malformato() {
        assert!(TodoArchive::from_json("{").is_err());
    }
}
