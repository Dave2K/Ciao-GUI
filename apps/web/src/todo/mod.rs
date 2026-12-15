//! Stato e coordinamento del flusso To Do Web.

mod commands;
mod desktop;
mod dialogs;
mod mobile;
mod page;
mod storage;
mod view;

use leptos::{html, prelude::*};
use wasm_bindgen_futures::spawn_local;

use ciao_core::{TodoArchive, TodoError};

use commands::{add_group, add_task};
use desktop::DesktopTodoWorkspace;
pub(super) use dialogs::TodoDialogs;
use mobile::MobileTodoWorkspace;
pub(super) use page::TodoPage;
use storage::{load_todo_archive, persist_todo_archive, save_todo_archive};

/// Converte gli errori di dominio nei messaggi mostrati dall'interfaccia Web.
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

use view::{
    todo_list_rows, todo_select_duplicate_group, todo_select_duplicate_task,
    trigger_todo_duplicate_highlight, TodoMobileRow,
};

#[derive(Clone)]
pub(super) struct TodoState {
    todo_archive: ReadSignal<TodoArchive>,
    set_todo_archive: WriteSignal<TodoArchive>,
    todo_group_input: ReadSignal<String>,
    set_todo_group_input: WriteSignal<String>,
    todo_group_focus_request: ReadSignal<u32>,
    set_todo_group_focus_request: WriteSignal<u32>,
    todo_group_input_ref: NodeRef<html::Input>,
    todo_group_input_mobile_ref: NodeRef<html::Input>,
    todo_archive_ready: ReadSignal<bool>,
    todo_task_input: ReadSignal<String>,
    set_todo_task_input: WriteSignal<String>,
    todo_task_focus_request: ReadSignal<u32>,
    set_todo_task_focus_request: WriteSignal<u32>,
    todo_task_input_ref: NodeRef<html::Input>,
    todo_task_input_mobile_ref: NodeRef<html::Input>,
    todo_selected_group_id: ReadSignal<String>,
    set_todo_selected_group_id: WriteSignal<String>,
    todo_expanded_group_id: ReadSignal<String>,
    set_todo_expanded_group_id: WriteSignal<String>,
    todo_selected_task_id: ReadSignal<String>,
    set_todo_selected_task_id: WriteSignal<String>,
    todo_delete_request: ReadSignal<(String,String)>,
    set_todo_delete_request: WriteSignal<(String,String)>,
    todo_import_confirm_open: ReadSignal<bool>,
    set_todo_import_confirm_open: WriteSignal<bool>,
    todo_duplicate_alert_open: ReadSignal<bool>,
    set_todo_duplicate_alert_open: WriteSignal<bool>,
    todo_duplicate_target: ReadSignal<(String,String)>,
    set_todo_duplicate_target: WriteSignal<(String,String)>,
    todo_duplicate_highlight: ReadSignal<(String,String)>,
    set_todo_duplicate_highlight: WriteSignal<(String,String)>,
    todo_status: ReadSignal<String>,
    set_todo_status: WriteSignal<String>,
    todo_import_input: NodeRef<html::Input>,
}

impl TodoState {
    pub(super) fn new() -> Self {
        // Ogni browser mantiene un archivio IndexedDB indipendente dall'installazione nativa.
        let (todo_archive, set_todo_archive) = signal(TodoArchive::new());
        let (todo_group_input, set_todo_group_input) = signal(String::new());
        let (todo_group_focus_request, set_todo_group_focus_request) = signal(0_u32);
        let todo_group_input_ref = NodeRef::<html::Input>::new();
        let todo_group_input_mobile_ref = NodeRef::<html::Input>::new();
        let (todo_archive_ready, set_todo_archive_ready) = signal(false);
        let (todo_task_input, set_todo_task_input) = signal(String::new());
        let (todo_task_focus_request, set_todo_task_focus_request) = signal(0_u32);
        let todo_task_input_ref = NodeRef::<html::Input>::new();
        let todo_task_input_mobile_ref = NodeRef::<html::Input>::new();
        let (todo_selected_group_id, set_todo_selected_group_id) = signal(String::new());
        let (todo_expanded_group_id, set_todo_expanded_group_id) = signal(String::new());
        let (todo_selected_task_id, set_todo_selected_task_id) = signal(String::new());
        // Coppia (gruppo, attività): attività vuota significa eliminazione del gruppo.
        let (todo_delete_request, set_todo_delete_request) = signal((String::new(), String::new()));
        let (todo_import_confirm_open, set_todo_import_confirm_open) = signal(false);
        let (todo_duplicate_alert_open, set_todo_duplicate_alert_open) = signal(false);
        let (todo_duplicate_target, set_todo_duplicate_target) = signal((String::new(), String::new()));
        let (todo_duplicate_highlight, set_todo_duplicate_highlight) = signal((String::new(), String::new()));
        let (todo_status, set_todo_status) = signal("Apertura archivio locale…".to_owned());
        let todo_import_input = NodeRef::<html::Input>::new();

        // Carica i dati locali all'avvio senza attendere il caricamento della UI.
        spawn_local(async move {
            match load_todo_archive().await {
                Ok(archive) => {
                    set_todo_archive.set(archive);
                    set_todo_archive_ready.set(true);
                    set_todo_status.set("Archivio locale pronto.".to_owned());
                }
                Err(error) => {
                    set_todo_archive_ready.set(true);
                    set_todo_status.set(format!(
                        "Archivio locale non disponibile: {error}"
                    ));
                }
            }
        });

        Self {
            todo_archive,
            set_todo_archive,
            todo_group_input,
            set_todo_group_input,
            todo_group_focus_request,
            set_todo_group_focus_request,
            todo_group_input_ref,
            todo_group_input_mobile_ref,
            todo_archive_ready,
            todo_task_input,
            set_todo_task_input,
            todo_task_focus_request,
            set_todo_task_focus_request,
            todo_task_input_ref,
            todo_task_input_mobile_ref,
            todo_selected_group_id,
            set_todo_selected_group_id,
            todo_expanded_group_id,
            set_todo_expanded_group_id,
            todo_selected_task_id,
            set_todo_selected_task_id,
            todo_delete_request,
            set_todo_delete_request,
            todo_import_confirm_open,
            set_todo_import_confirm_open,
            todo_duplicate_alert_open,
            set_todo_duplicate_alert_open,
            todo_duplicate_target,
            set_todo_duplicate_target,
            todo_duplicate_highlight,
            set_todo_duplicate_highlight,
            todo_status,
            set_todo_status,
            todo_import_input,
        }
    }

    pub(super) fn request_group_focus(&self) {
        self.set_todo_group_focus_request
            .update(|request| *request += 1);
    }

    pub(super) fn install_focus_effect(&self, current_page: ReadSignal<String>) {
        let todo_group_focus_request = self.todo_group_focus_request;
        let todo_group_input_mobile_ref = self.todo_group_input_mobile_ref;
        let todo_group_input_ref = self.todo_group_input_ref;
        let todo_archive = self.todo_archive;
        let todo_archive_ready = self.todo_archive_ready;

        // Solo una volta terminato il caricamento, porta il cursore su Nuovo gruppo
        // quando si entra in To Do e l'archivio non contiene ancora gruppi.
        Effect::new(move |_| {
            let _focus_request = todo_group_focus_request.get();
            let is_todo_page = current_page.get() == "To Do";
            let is_archive_ready = todo_archive_ready.get();
            let has_groups = !todo_archive.get().groups.is_empty();

            if is_todo_page && is_archive_ready && !has_groups {
                // Desktop e mobile hanno input distinti; il browser non mette a fuoco
                // quello che il layout responsive mantiene nascosto.
                if let Some(input) = todo_group_input_mobile_ref.get() {
                    let _ = input.focus();
                }
                if let Some(input) = todo_group_input_ref.get() {
                    let _ = input.focus();
                }
            }
        });

        let todo_task_focus_request = self.todo_task_focus_request;
        let todo_task_input_mobile_ref = self.todo_task_input_mobile_ref;
        let todo_task_input_ref = self.todo_task_input_ref;

        // Dopo la creazione di un gruppo, il campo attività viene montato
        // dalla vista selezionata e riceve il focus tramite questo effetto.
        Effect::new(move |_| {
            let _focus_request = todo_task_focus_request.get();
            // I due campi esistono entrambi nel DOM, ma uno è nascosto dal layout responsive.
            // Il browser ignora focus() sul campo non visibile.
            if let Some(input) = todo_task_input_mobile_ref.get() {
                let _ = input.focus();
            }
            if let Some(input) = todo_task_input_ref.get() {
                let _ = input.focus();
            }
        });
    }
}
