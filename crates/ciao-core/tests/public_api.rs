//! Test d'integrazione del contratto pubblico di ciao-core.
//!
//! Questi test vengono compilati come crate esterno e verificano l'API esposta da Native e Web.

use ciao_core::{
    prepare_greeting, GreetingOutcome, GuessGame, GuessOutcome, TodoArchive, TodoError, TodoGroup, TodoTask,
    TODO_SCHEMA_VERSION,
};

#[test]
fn guess_valida_input_e_intervallo_senza_contare_tentativi_non_validi() {
    let mut game = GuessGame::new(50);
    assert_eq!(game.submit_guess("abc", || 25), GuessOutcome::InvalidInput);
    assert_eq!(game.submit_guess("0", || 25), GuessOutcome::OutOfRange);
    assert_eq!(game.submit_guess("101", || 25), GuessOutcome::OutOfRange);
    assert_eq!(game.attempts(), 0);
}

#[test]
fn guess_condivide_esiti_e_conteggio_dei_tentativi() {
    let mut game = GuessGame::new(50);
    let low = game.submit_guess("20", || 25);
    assert_eq!(low, GuessOutcome::TooLow { guess: 20 });
    assert!(low.should_clear_input());
    assert_eq!(game.attempts(), 1);

    let high = game.submit_guess("80", || 25);
    assert_eq!(high, GuessOutcome::TooHigh { guess: 80 });
    assert_eq!(game.attempts(), 2);
}

#[test]
fn guess_vinto_avvia_una_nuova_partita_e_azzera_i_tentativi() {
    let mut game = GuessGame::new(42);
    assert_eq!(
        game.submit_guess("40", || 17),
        GuessOutcome::TooLow { guess: 40 }
    );

    let won = game.submit_guess("42", || 17);
    assert_eq!(won, GuessOutcome::Correct { attempts: 2 });
    assert!(won.should_clear_input());
    assert_eq!(game.attempts(), 0);

    assert_eq!(
        game.submit_guess("17", || 88),
        GuessOutcome::Correct { attempts: 1 }
    );
    assert_eq!(game.attempts(), 0);
}

#[test]
fn prepara_il_saluto_con_il_nome_normalizzato() {
    assert_eq!(
        prepare_greeting("  Davide  "),
        GreetingOutcome::Named("Davide".to_owned())
    );
}

#[test]
fn segnala_un_nome_vuoto_senza_decidere_il_testo_ui() {
    assert_eq!(prepare_greeting("   "), GreetingOutcome::EmptyName);
}

#[test]
fn crea_gruppi_attivita_e_inverte_lo_stato() {
    let mut archive = TodoArchive::new();
    let group_id = archive.add_group(" Spesa ").unwrap();
    let task_id = archive.add_task(&group_id, " Latte ").unwrap();

    assert_eq!(archive.groups[0].name, "Spesa");
    assert_eq!(archive.groups[0].tasks[0].text, "Latte");
    assert!(archive.toggle_task(&group_id, &task_id).unwrap());
    assert!(!archive.toggle_task(&group_id, &task_id).unwrap());
}

#[test]
fn rifiuta_gruppi_duplicati_ignorando_spazi_e_maiuscole() {
    let mut archive = TodoArchive::new();
    archive.add_group(" Spesa ").unwrap();

    let error = archive.add_group("spesa").unwrap_err();

    assert_eq!(error, TodoError::DuplicateGroupName);
    assert_eq!(archive.groups.len(), 1);
    assert_eq!(archive.groups[0].name, "Spesa");
}

#[test]
fn rifiuta_attivita_duplicate_solo_nello_stesso_gruppo() {
    let mut archive = TodoArchive::new();
    let shopping = archive.add_group("Spesa").unwrap();
    let home = archive.add_group("Casa").unwrap();
    archive.add_task(&shopping, " Comprare il latte ").unwrap();

    let error = archive.add_task(&shopping, "comprare il latte").unwrap_err();
    assert_eq!(error, TodoError::DuplicateTaskText);
    assert_eq!(archive.groups[0].tasks.len(), 1);

    // Lo stesso testo è consentito in un gruppo diverso.
    archive.add_task(&home, "comprare il latte").unwrap();
    assert_eq!(archive.groups[1].tasks.len(), 1);
    assert_eq!(archive.groups[1].tasks[0].text, "comprare il latte");
}

#[test]
fn json_roundtrip_conserva_completate() {
    let mut archive = TodoArchive::new();
    let group_id = archive.add_group("Spesa").unwrap();
    let task_id = archive.add_task(&group_id, "Pane").unwrap();
    archive.toggle_task(&group_id, &task_id).unwrap();

    let restored = TodoArchive::from_json(&archive.to_json().unwrap()).unwrap();

    assert_eq!(archive, restored);
    assert!(restored.groups[0].tasks[0].completed);
}

#[test]
fn rifiuta_versioni_non_supportate() {
    let result = TodoArchive::from_json(r#"{"schema_version":99,"groups":[]}"#);
    assert_eq!(result.unwrap_err(), TodoError::UnsupportedSchemaVersion(99));
}

#[test]
fn todo_restituisce_errori_di_dominio_specifici() {
    let mut archive = TodoArchive::new();

    assert_eq!(
        archive.add_group(" "),
        Err(TodoError::EmptyGroupName)
    );

    let group_id = archive.add_group("Spesa").unwrap();
    assert_eq!(
        archive.add_group(" spesa "),
        Err(TodoError::DuplicateGroupName)
    );
    assert_eq!(
        archive.add_task(&group_id, " "),
        Err(TodoError::EmptyTaskText)
    );
    assert_eq!(
        archive.add_task("gruppo-inesistente", "Pane"),
        Err(TodoError::GroupNotFound)
    );

    let task_id = archive.add_task(&group_id, "Pane").unwrap();
    assert_eq!(
        archive.add_task(&group_id, " pane "),
        Err(TodoError::DuplicateTaskText)
    );
    assert_eq!(
        archive.toggle_task("gruppo-inesistente", &task_id),
        Err(TodoError::GroupNotFound)
    );
    assert_eq!(
        archive.toggle_task(&group_id, "attivita-inesistente"),
        Err(TodoError::TaskNotFound)
    );
    assert_eq!(
        archive.delete_task("gruppo-inesistente", &task_id),
        Err(TodoError::GroupNotFound)
    );
    assert_eq!(
        archive.delete_task(&group_id, "attivita-inesistente"),
        Err(TodoError::TaskNotFound)
    );
    assert_eq!(
        archive.delete_group("gruppo-inesistente"),
        Err(TodoError::GroupNotFound)
    );
}

#[test]
fn todo_validate_distingue_i_dati_non_validi() {
    let invalid_group = TodoArchive {
        schema_version: TODO_SCHEMA_VERSION,
        groups: vec![TodoGroup {
            id: "group-1".to_owned(),
            name: " ".to_owned(),
            tasks: Vec::new(),
        }],
    };
    assert_eq!(invalid_group.validate(), Err(TodoError::InvalidGroup));

    let invalid_task = TodoArchive {
        schema_version: TODO_SCHEMA_VERSION,
        groups: vec![TodoGroup {
            id: "group-1".to_owned(),
            name: "Spesa".to_owned(),
            tasks: vec![TodoTask {
                id: "task-1".to_owned(),
                text: " ".to_owned(),
                completed: false,
            }],
        }],
    };
    assert_eq!(invalid_task.validate(), Err(TodoError::InvalidTask));

    let duplicate_id = TodoArchive {
        schema_version: TODO_SCHEMA_VERSION,
        groups: vec![TodoGroup {
            id: "same-id".to_owned(),
            name: "Spesa".to_owned(),
            tasks: vec![TodoTask {
                id: "same-id".to_owned(),
                text: "Pane".to_owned(),
                completed: false,
            }],
        }],
    };
    assert_eq!(duplicate_id.validate(), Err(TodoError::DuplicateId));

    assert!(matches!(
        TodoArchive::from_json("{"),
        Err(TodoError::InvalidJson(_))
    ));
}

#[test]
fn todo_json_mantiene_lo_schema_esistente() {
    let mut archive = TodoArchive::new();
    let group_id = archive.add_group("Spesa").unwrap();
    archive.add_task(&group_id, "Pane").unwrap();

    let json = archive.to_json().unwrap();
    let value: serde_json::Value = serde_json::from_str(&json).unwrap();

    let root = value.as_object().unwrap();
    assert_eq!(root.len(), 2);
    assert!(root.contains_key("schema_version"));
    assert!(root.contains_key("groups"));
    assert_eq!(root["schema_version"], TODO_SCHEMA_VERSION);

    let groups = root["groups"].as_array().unwrap();
    assert_eq!(groups.len(), 1);
    let group = groups[0].as_object().unwrap();
    assert_eq!(group.len(), 3);
    assert!(group.contains_key("id"));
    assert!(group.contains_key("name"));
    assert!(group.contains_key("tasks"));

    let tasks = group["tasks"].as_array().unwrap();
    assert_eq!(tasks.len(), 1);
    let task = tasks[0].as_object().unwrap();
    assert_eq!(task.len(), 3);
    assert!(task.contains_key("id"));
    assert!(task.contains_key("text"));
    assert!(task.contains_key("completed"));
}

#[test]
fn rifiuta_testi_vuoti() {
    let mut archive = TodoArchive::new();
    assert!(archive.add_group(" ").is_err());

    let group_id = archive.add_group("Lavoro").unwrap();
    assert!(archive.add_task(&group_id, " ").is_err());
}
