//! Avvio dell'interfaccia nativa e collegamento tra eventi Slint e codice Rust.
//!
//! Slint genera `MainWindow` durante la build. Qui Rust crea la finestra,
//! registra le callback dichiarate nei file `.slint` e aggiorna le proprietà
//! che l'interfaccia visualizza.
pub mod logging;

use std::fs;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use rand::Rng;
use ciao_core::{GuessGame, TodoArchive, TodoGroup, TodoTask};
use robius_directories::ProjectDirs;
use robius_file_picker::FileDialog;

slint::include_modules!();

/// Crea la finestra, collega i flussi delle due schermate e avvia il ciclo eventi.
///
/// Il `Result` restituito da Slint consente al chiamante (`main.rs`) di distinguere
/// una chiusura regolare da un errore del sistema grafico.
pub fn run() -> Result<(), slint::PlatformError> {
    run_inner(
        #[cfg(target_os = "android")]
        None,
    )
}

#[cfg(target_os = "android")]
fn run_android(app: slint::android::AndroidApp) -> Result<(), slint::PlatformError> {
    run_inner(Some(app))
}

fn run_inner(
    #[cfg(target_os = "android")] android_app: Option<slint::android::AndroidApp>,
) -> Result<(), slint::PlatformError> {
    logging::info(format_args!("Inizializzazione della finestra principale"));

    let window = MainWindow::new().map_err(|error| {
        logging::error(format_args!(
            "Creazione della finestra Slint fallita: {error}"
        ));
        error
    })?;

    // Le dimensioni minime proteggono i controlli desktop, ma non devono
    // imporre una larghezza/altezza minima alla finestra Android o iOS.
    #[cfg(not(any(target_os = "android", target_os = "ios")))]
    {
        window.set_platform_min_width(700.0);
        window.set_platform_min_height(600.0);
    }

    logging::info(format_args!("Finestra Slint creata"));
    window.set_build_timestamp(env!("CIAO_GUI_BUILD_TIMESTAMP").into());
    let build_profile = if cfg!(debug_assertions) {
        "DEBUG"
    } else {
        "RELEASE"
    };
    window.set_build_profile(build_profile.into());
    logging::info(format_args!("Profilo compilazione: {build_profile}"));
    // iPhone e Android usano lo stesso tastierino integrato nella schermata
    // Indovinello; sui desktop resta disponibile la tastiera del sistema.
    window.set_use_custom_numeric_keypad(cfg!(any(target_os = "ios", target_os = "android")));
    // Ciao mette sempre il nome a fuoco quando la schermata diventa attiva.
    window.set_auto_focus_ciao_input(true);
    // L'autofocus dell'ipotesi resta limitato ai tre desktop richiesti.
    let desktop_auto_focus = cfg!(any(
        target_os = "linux",
        target_os = "macos",
        target_os = "windows"
    ));
    window.set_auto_focus_guess_input(desktop_auto_focus);

    window.on_quit_app(move || {
        // Ripristina la chiusura immediata che era presente prima
        // dell'introduzione del workaround UIKit.
        #[cfg(target_os = "ios")]
        std::process::exit(0);

        // Su Android la chiusura dell'Activity viene eseguita sul thread Java.
        // Il loop Slint viene fermato solo dopo aver richiesto la rimozione del task.
        #[cfg(target_os = "android")]
        if let Some(app) = android_app.clone() {
            finish_android_activity(app);
        } else {
            log_android_error("AndroidApp non disponibile durante la chiusura.");
            if let Err(error) = slint::quit_event_loop() {
                log_android_error(&format!("Chiusura del ciclo Slint fallita: {error}"));
            }
        }

        // Sugli altri sistemi (desktop) è sufficiente chiudere il loop Slint.
        #[cfg(not(any(target_os = "ios", target_os = "android")))]
        if let Err(error) = slint::quit_event_loop() {
            logging::error(format_args!("Chiusura dell'applicazione fallita: {error}"));
        }
    });

    // Le callback sono conservate dalla finestra stessa. Catturare un riferimento
    // debole evita che una callback mantenga viva la finestra creando un ciclo.
    let window_weak = window.as_weak();

    // La geometria viene scritta nel terminale Linux durante il ridimensionamento.
    // I valori sono in pixel logici e gli offset sono relativi all'area interna del layout.
    window.on_report_ciao_layout(
        move |window_width, window_height, area_width, area_height, panel_width, panel_height, panel_x, panel_y| {
            if cfg!(target_os = "linux") {
                let left = panel_x;
                let right = area_width - panel_x - panel_width;
                let top = panel_y;
                let bottom = area_height - panel_y - panel_height;

                logging::info(format_args!(
                    "LAYOUT CIAO | finestra={:.0}x{:.0} | area={:.0}x{:.0} | pannello={:.0}x{:.0} | offset=({:.0},{:.0}) | margini L/R={:.0}/{:.0} T/B={:.0}/{:.0}",
                    window_width,
                    window_height,
                    area_width,
                    area_height,
                    panel_width,
                    panel_height,
                    panel_x,
                    panel_y,
                    left,
                    right,
                    top,
                    bottom
                ));
            }
        },
    );

    // Questa callback corrisponde a `callback greet(...)` dichiarata in Slint.
    // È eseguita sia quando si preme Invio sia quando si preme Saluta.
    window.on_greet(move |name, source| {
        logging::info(format_args!(
            "Evento GREET ricevuto | origine={source} | input_vuoto={} | caratteri={}",
            name.trim().is_empty(),
            name.trim().chars().count()
        ));

        if let Some(window) = window_weak.upgrade() {
            // Il testo diagnostico è mostrato solo nella schermata Ciao.
            window.set_debug_status(format!("BREAKPOINT GREET: {source}").into());

            // La logica condivisa pulisce gli spazi e costruisce il saluto.
            let message = ciao_core::greeting(name.as_str());

            logging::debug(format_args!("Funzione ciao_core::greeting completata"));

            window.set_greeting(message.into());

            logging::debug(format_args!("Messaggio aggiornato nella finestra"));
        } else {
            logging::warn(format_args!(
                "Evento GREET ignorato: la finestra non è più disponibile"
            ));
        }
    });

    // Lo stato e le regole della partita sono condivisi con la Web UI.
    // La piattaforma nativa fornisce soltanto il generatore casuale.
    let guess_window_weak = window.as_weak();
    let mut guess_game = GuessGame::new(rand::thread_rng().gen_range(1..=100));

    let erase_guess_window_weak = window.as_weak();
    window.on_delete_guess_digit(move || {
        if let Some(window) = erase_guess_window_weak.upgrade() {
            let mut guess = window.get_guess_input().to_string();
            guess.pop();
            window.set_guess_input(guess.into());
        }
    });

    window.on_submit_guess(move |guess| {
        let outcome = guess_game.submit_guess(
            guess.as_str(),
            || rand::thread_rng().gen_range(1..=100),
        );
        let message = outcome.message();
        let clear_input = outcome.should_clear_input();

        if let Some(window) = guess_window_weak.upgrade() {
            window.set_game_message(message.into());
            if clear_input {
                window.set_guess_input("".into());
            }
        }
    });


    // Archivio locale: una copia privata per ogni installazione del programma.
    // Il percorso segue le directory dati standard di Linux, Windows, macOS,
    // Android e iOS; sul Web viene usato IndexedDB nell'app dedicata.
    let todo_archive = Arc::new(Mutex::new(load_todo_archive()));
    {
        let archive = todo_archive.lock().expect("lock archivio To Do");
        refresh_todo_window(&window, &archive);
        if let Err(error) = todo_storage_path() {
            window.set_todo_status(format!("Archivio locale non disponibile: {error}").into());
        }
    }

    let selection_state = Arc::clone(&todo_archive);
    let selection_window = window.as_weak();
    window.on_todo_group_selection_changed(move |group_id| {
        if let Some(window) = selection_window.upgrade() {
            if let Ok(archive) = selection_state.lock() {
                refresh_todo_task_rows(&window, &archive, group_id.as_str());
            }
        }
    });

    let add_group_state = Arc::clone(&todo_archive);
    let add_group_window = window.as_weak();
    window.on_add_todo_group(move |name| {
        let result = update_todo_archive(&add_group_state, |archive| {
            archive.add_group(name.as_str())
        });
        if let Some(window) = add_group_window.upgrade() {
            match result {
                Ok((id, archive)) => {
                    refresh_todo_window(&window, &archive);
                    window.set_todo_selected_group_id(id.clone().into());
                    window.set_todo_expanded_group_id(id.into());
                    window.set_todo_selected_task_id("".into());
                    window.set_todo_group_input("".into());
                    window.set_todo_focus_task_token(
                        window.get_todo_focus_task_token() + 1
                    );
                    window.set_todo_status("Gruppo creato e salvato.".into());
                }
                Err(error) => {
                    let is_duplicate = error.starts_with("Esiste già ");
                    window.set_todo_status(error.into());
                    if is_duplicate {
                        dismiss_todo_mobile_keyboard(&window);
                        if let Ok(archive) = add_group_state.lock() {
                            select_duplicate_group(&window, &archive, name.as_str());
                        }
                        window.set_todo_duplicate_alert_open(true);
                    }
                },
            }
        }
    });

    let add_task_state = Arc::clone(&todo_archive);
    let add_task_window = window.as_weak();
    window.on_add_todo_task(move |group_id, text| {
        let result = update_todo_archive(&add_task_state, |archive| {
            archive.add_task(group_id.as_str(), text.as_str())
        });
        if let Some(window) = add_task_window.upgrade() {
            match result {
                Ok((id, archive)) => {
                    refresh_todo_window(&window, &archive);
                    window.set_todo_selected_task_id(id.into());
                    window.set_todo_task_input("".into());
                    window.set_todo_status("Attività aggiunta e salvata.".into());
                }
                Err(error) => {
                    let is_duplicate = error.starts_with("Esiste già ");
                    window.set_todo_status(error.into());
                    if is_duplicate {
                        dismiss_todo_mobile_keyboard(&window);
                        if let Ok(archive) = add_task_state.lock() {
                            select_duplicate_task(&window, &archive, group_id.as_str(), text.as_str());
                        }
                        window.set_todo_duplicate_alert_open(true);
                    }
                },
            }
        }
    });

    let toggle_state = Arc::clone(&todo_archive);
    let toggle_window = window.as_weak();
    window.on_toggle_todo_task(move |group_id, task_id| {
        let result = update_todo_archive(&toggle_state, |archive| {
            archive.toggle_task(group_id.as_str(), task_id.as_str())
        });
        if let Some(window) = toggle_window.upgrade() {
            match result {
                Ok((completed, archive)) => {
                    refresh_todo_window(&window, &archive);
                    window.set_todo_selected_group_id(group_id);
                    window.set_todo_selected_task_id(task_id);
                    window.set_todo_status(
                        if completed { "Attività completata." } else { "Attività riaperta." }.into()
                    );
                }
                Err(error) => window.set_todo_status(error.into()),
            }
        }
    });

    // La navigazione da tastiera seleziona la voce precedente o successiva
    // nel gruppo attivo e riutilizza il token di scorrimento della ListView.
    let navigate_state = Arc::clone(&todo_archive);
    let navigate_window = window.as_weak();
    window.on_navigate_todo_task(move |direction| {
        let Some(window) = navigate_window.upgrade() else {
            return;
        };
        if direction == 0 {
            return;
        }

        let group_id = window.get_todo_selected_group_id().to_string();
        let selected_task_id = window.get_todo_selected_task_id().to_string();
        if group_id.is_empty() {
            return;
        }

        let selection = navigate_state.lock().ok().and_then(|archive| {
            let group = archive.groups.iter().find(|group| group.id == group_id)?;
            if group.tasks.is_empty() {
                return None;
            }

            let tasks = sorted_todo_tasks(group);
            let current_index = tasks.iter()
                .position(|task| task.id == selected_task_id);
            let next_index = match (current_index, direction > 0) {
                (Some(index), true) => (index + 1).min(tasks.len() - 1),
                (Some(index), false) => index.saturating_sub(1),
                (None, true) => 0,
                (None, false) => tasks.len() - 1,
            };

            let task_id = tasks[next_index].id.clone();
            let row_index = todo_task_row_index(&archive, &group_id, &task_id)?;
            let list_index = todo_task_list_index(&archive, &group_id, &task_id)?;
            Some((task_id, row_index, list_index))
        });

        if let Some((task_id, row_index, list_index)) = selection {
            window.set_todo_selected_task_id(task_id.into());
            window.set_todo_task_list_row_index(list_index);
            window.set_todo_duplicate_row_index(row_index);
            window.set_todo_duplicate_is_group(false);
            window.set_todo_duplicate_scroll_token(
                window.get_todo_duplicate_scroll_token() + 1
            );
        }
    });

    // La navigazione da tastiera seleziona il gruppo precedente o successivo
    // e chiede alla ListView di mantenerlo visibile.
    let navigate_group_state = Arc::clone(&todo_archive);
    let navigate_group_window = window.as_weak();
    window.on_navigate_todo_group(move |direction| {
        let Some(window) = navigate_group_window.upgrade() else {
            return;
        };
        if direction == 0 {
            return;
        }

        let selected_group_id = window.get_todo_selected_group_id().to_string();
        let selection = navigate_group_state.lock().ok().and_then(|archive| {
            let groups = sorted_todo_groups(&archive);
            if groups.is_empty() {
                return None;
            }

            let current_index = groups.iter()
                .position(|group| group.id == selected_group_id);
            let next_index = match (current_index, direction > 0) {
                (Some(index), true) => (index + 1).min(groups.len() - 1),
                (Some(index), false) => index.saturating_sub(1),
                (None, true) => 0,
                (None, false) => groups.len() - 1,
            };

            let group_id = groups[next_index].id.clone();
            let row_index = todo_group_row_index(&archive, &group_id)?;
            let list_index = todo_group_list_index(&archive, &group_id)?;
            Some((group_id, row_index, list_index))
        });

        if let Some((group_id, row_index, list_index)) = selection {
            window.set_todo_expanded_group_id(group_id.clone().into());
            window.set_todo_selected_group_id(group_id.into());
            window.set_todo_selected_task_id("".into());
            window.set_todo_duplicate_row_index(row_index);
            window.set_todo_group_list_row_index(list_index);
            window.set_todo_duplicate_is_group(true);
            window.set_todo_duplicate_scroll_token(
                window.get_todo_duplicate_scroll_token() + 1
            );
        }
    });

    let delete_state = Arc::clone(&todo_archive);
    let delete_window = window.as_weak();
    window.on_delete_todo_selection(move |group_id, task_id| {
        let result = update_todo_archive(&delete_state, |archive| {
            if task_id.is_empty() {
                archive.delete_group(group_id.as_str())
            } else {
                archive.delete_task(group_id.as_str(), task_id.as_str())
            }
        });
        if let Some(window) = delete_window.upgrade() {
            match result {
                Ok(((), archive)) => {
                    refresh_todo_window(&window, &archive);
                    if task_id.is_empty() {
                        window.set_todo_selected_group_id("".into());
                    } else {
                        // Mantiene selezionato il gruppo dopo l'eliminazione di una sola attività.
                        window.set_todo_selected_group_id(group_id);
                    }
                    window.set_todo_selected_task_id("".into());
                    window.set_todo_status("Elemento eliminato.".into());
                }
                Err(error) => window.set_todo_status(error.into()),
            }
        }
    });

    // Il selettore di sistema apre e salva JSON anche su Android e iOS.
    // Le callback del selettore arrivano da un thread secondario: gli aggiornamenti
    // della finestra vengono riportati al thread Slint tramite upgrade_in_event_loop.
    let import_state = Arc::clone(&todo_archive);
    let import_window = window.as_weak();
    window.on_import_todo(move || {
        let state = Arc::clone(&import_state);
        let weak = import_window.clone();
        let picker = FileDialog::new()
            .add_filter("Archivio To Do JSON", &["json"])
            .pick_file(move |result| {
                let imported = result
                    .map_err(|error| error.to_string())
                    .and_then(|file| file.ok_or_else(|| "Importazione annullata.".to_owned()))
                    .and_then(|file| {
                        let local = file.into_local_file().map_err(|error| error.to_string())?;
                        let json = fs::read_to_string(local.path())
                            .map_err(|error| format!("Lettura del file fallita: {error}"))?;
                        TodoArchive::from_json(&json)
                    });

                let _ = weak.upgrade_in_event_loop(move |window| {
                    match imported {
                        Ok(archive) => {
                            // Seleziona il primo gruppo importato: il pannello delle
                            // attività mostra subito i task senza richiedere un tocco.
                            let selected_group_id = sorted_todo_groups(&archive)
                                .first()
                                .map(|group| group.id.clone())
                                .unwrap_or_default();
                            let group_count = archive.groups.len();
                            let task_count = archive.groups.iter()
                                .map(|group| group.tasks.len())
                                .sum::<usize>();

                            // Persisti prima di sostituire lo stato in memoria:
                            // un errore di I/O non deve lasciare dati diversi tra UI e disco.
                            match save_todo_archive(&archive) {
                                Ok(()) => {
                                    *state.lock().expect("lock archivio To Do") = archive.clone();
                                    refresh_todo_window(&window, &archive);
                                    window.set_todo_selected_group_id(selected_group_id.into());
                                    window.set_todo_selected_task_id("".into());
                                    window.set_todo_status(
                                        format!("Importazione completata: {group_count} gruppi e {task_count} attività.").into()
                                    );
                                }
                                Err(error) => window.set_todo_status(error.into()),
                            }
                        }
                        Err(error) => window.set_todo_status(error.into()),
                    }
                });
            });
        if let Err(error) = picker {
            if let Some(window) = import_window.upgrade() {
                window.set_todo_status(format!("Apertura del selettore fallita: {error}").into());
            }
        }
    });

    let export_state = Arc::clone(&todo_archive);
    let export_window = window.as_weak();
    window.on_export_todo(move || {
        let json = {
            let archive = export_state.lock().expect("lock archivio To Do");
            archive.to_json()
        };
        let json = match json {
            Ok(json) => json,
            Err(error) => {
                if let Some(window) = export_window.upgrade() {
                    window.set_todo_status(error.into());
                }
                return;
            }
        };
        let weak = export_window.clone();
        let picker = FileDialog::new()
            .set_file_name("todo.json")
            .set_mime_type("application/json")
            .save_data(json.into_bytes(), move |result| {
                let message = match result {
                    Ok(Some(_)) => "Archivio esportato.".to_owned(),
                    Ok(None) => "Esportazione annullata.".to_owned(),
                    Err(error) => format!("Esportazione fallita: {error}"),
                };
                let _ = weak.upgrade_in_event_loop(move |window| {
                    window.set_todo_status(message.into());
                });
            });
        if let Err(error) = picker {
            if let Some(window) = export_window.upgrade() {
                window.set_todo_status(format!("Salvataggio del file fallito: {error}").into());
            }
        }
    });

    logging::info(format_args!("Avvio del ciclo eventi Slint"));

    let result = window.run();

    match &result {
        Ok(()) => logging::info(format_args!("Ciclo eventi Slint terminato regolarmente")),
        Err(error) => logging::error(format_args!(
            "Ciclo eventi Slint terminato con errore: {error}"
        )),
    }

    result
}



/// Chiude la tastiera virtuale quando un duplicato viene rilevato su mobile.
/// Su desktop non rimuove il focus: non c'è una tastiera virtuale da nascondere.
fn dismiss_todo_mobile_keyboard(window: &MainWindow) {
    #[cfg(any(target_os = "ios", target_os = "android"))]
    window.set_dismiss_keyboard_token(window.get_dismiss_keyboard_token() + 1);

    #[cfg(not(any(target_os = "ios", target_os = "android")))]
    let _ = window;
}

/// Applica una modifica all'archivio e la salva prima di confermarla alla UI.
/// Se la scrittura fallisce, ripristina la copia precedente in memoria.
fn update_todo_archive<T>(
    state: &Arc<Mutex<TodoArchive>>,
    update: impl FnOnce(&mut TodoArchive) -> Result<T, String>,
) -> Result<(T, TodoArchive), String> {
    let mut archive = state
        .lock()
        .map_err(|_| "Archivio To Do bloccato da un errore interno.".to_owned())?;
    let previous = archive.clone();

    match update(&mut archive) {
        Ok(value) => match save_todo_archive(&archive) {
            Ok(()) => Ok((value, archive.clone())),
            Err(error) => {
                *archive = previous;
                Err(error)
            }
        },
        Err(error) => Err(error),
    }
}

/// Individua il file dati privato dell'applicazione e crea la cartella se serve.
fn todo_storage_path() -> Result<PathBuf, String> {
    let project = ProjectDirs::from("com", "Dave2K", "Ciao-GUI")
        .ok_or_else(|| "directory dati dell'app non individuabile".to_owned())?;
    let directory = project.data_local_dir();
    fs::create_dir_all(directory)
        .map_err(|error| format!("creazione cartella dati fallita: {error}"))?;
    Ok(directory.join("todo.json"))
}

/// Carica l'archivio all'avvio; un file malformato non viene sovrascritto.
fn load_todo_archive() -> TodoArchive {
    let path = match todo_storage_path() {
        Ok(path) => path,
        Err(error) => {
            logging::error(format_args!("Percorso To Do non disponibile: {error}"));
            return TodoArchive::new();
        }
    };
    if !path.exists() {
        return TodoArchive::new();
    }
    match fs::read_to_string(&path)
        .map_err(|error| error.to_string())
        .and_then(|json| TodoArchive::from_json(&json))
    {
        Ok(archive) => archive,
        Err(error) => {
            logging::error(format_args!("Archivio To Do non leggibile ({}): {error}", path.display()));
            TodoArchive::new()
        }
    }
}

/// Salva su file temporaneo prima di sostituire l'archivio precedente.
fn save_todo_archive(archive: &TodoArchive) -> Result<(), String> {
    let path = todo_storage_path()?;
    let json = archive.to_json()?;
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


/// Normalizza testo e nomi secondo la stessa regola usata da ciao-core.
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Restituisce i gruppi nell'ordine mostrato nell'interfaccia.
fn sorted_todo_groups(archive: &TodoArchive) -> Vec<&TodoGroup> {
    let mut groups: Vec<_> = archive.groups.iter().collect();
    groups.sort_by_key(|group| group.name.to_lowercase());
    groups
}

/// Restituisce le attività nell'ordine mostrato nell'interfaccia.
fn sorted_todo_tasks(group: &TodoGroup) -> Vec<&TodoTask> {
    let mut tasks: Vec<_> = group.tasks.iter().collect();
    tasks.sort_by_key(|task| task.text.to_lowercase());
    tasks
}

/// Indice della riga del gruppo nel modello piatto mostrato dalle ListView.
fn todo_group_row_index(archive: &TodoArchive, group_id: &str) -> Option<i32> {
    let groups = sorted_todo_groups(archive);
    let mut index = 0_usize;
    for group in groups {
        if group.id == group_id {
            return i32::try_from(index).ok();
        }
        index += 1 + group.tasks.len();
    }
    None
}

/// Indice della riga dell'attività nel modello piatto mostrato dalle ListView.
fn todo_task_row_index(archive: &TodoArchive, group_id: &str, task_id: &str) -> Option<i32> {
    let mut index = 0_usize;
    for group in sorted_todo_groups(archive) {
        index += 1;
        for task in sorted_todo_tasks(group) {
            if group.id == group_id && task.id == task_id {
                return i32::try_from(index).ok();
            }
            index += 1;
        }
    }
    None
}

/// Indice del gruppo nel modello desktop dedicato.
fn todo_group_list_index(archive: &TodoArchive, group_id: &str) -> Option<i32> {
    let index = sorted_todo_groups(archive)
        .iter()
        .position(|group| group.id == group_id)?;
    i32::try_from(index).ok()
}

/// Indice dell'attività nel modello desktop del solo gruppo selezionato.
fn todo_task_list_index(archive: &TodoArchive, group_id: &str, task_id: &str) -> Option<i32> {
    let group = sorted_todo_groups(archive)
        .into_iter()
        .find(|group| group.id == group_id)?;
    let index = sorted_todo_tasks(group)
        .iter()
        .position(|task| task.id == task_id)?;
    i32::try_from(index).ok()
}

/// Seleziona e prepara la visualizzazione del gruppo già presente.
fn select_duplicate_group(window: &MainWindow, archive: &TodoArchive, name: &str) -> bool {
    let key = todo_duplicate_key(name);
    let Some(group) = archive.groups.iter().find(|group| todo_duplicate_key(&group.name) == key) else {
        return false;
    };
    let Some(row_index) = todo_group_row_index(archive, &group.id) else {
        return false;
    };
    let Some(list_index) = todo_group_list_index(archive, &group.id) else {
        return false;
    };

    window.set_todo_selected_group_id(group.id.clone().into());
    window.set_todo_selected_task_id("".into());
    window.set_todo_expanded_group_id(group.id.clone().into());
    window.set_todo_duplicate_row_index(row_index);
    window.set_todo_group_list_row_index(list_index);
    window.set_todo_duplicate_is_group(true);
    window.set_todo_duplicate_scroll_token(window.get_todo_duplicate_scroll_token() + 1);
    true
}

/// Seleziona e prepara la visualizzazione dell'attività già presente.
fn select_duplicate_task(
    window: &MainWindow,
    archive: &TodoArchive,
    group_id: &str,
    text: &str,
) -> bool {
    let key = todo_duplicate_key(text);
    let Some(group) = archive.groups.iter().find(|group| group.id == group_id) else {
        return false;
    };
    let Some(task) = group.tasks.iter().find(|task| todo_duplicate_key(&task.text) == key) else {
        return false;
    };
    let Some(flat_row_index) = todo_task_row_index(archive, group_id, &task.id) else {
        return false;
    };
    let Some(list_index) = todo_task_list_index(archive, group_id, &task.id) else {
        return false;
    };

    // La lista desktop contiene solo le attività del gruppo selezionato;
    // la lista mobile conserva invece il modello piatto completo.
    window.set_todo_selected_group_id(group_id.into());
    window.set_todo_selected_task_id(task.id.clone().into());
    window.set_todo_expanded_group_id(group_id.into());
    window.set_todo_task_list_row_index(list_index);
    window.set_todo_duplicate_row_index(flat_row_index);
    window.set_todo_duplicate_is_group(false);
    window.set_todo_duplicate_scroll_token(window.get_todo_duplicate_scroll_token() + 1);
    true
}

/// Converte il modello condiviso nel modello piatto mostrato dal ListView Slint.
fn refresh_todo_window(window: &MainWindow, archive: &TodoArchive) {
    let mut rows = Vec::new();
    let mut group_rows = Vec::new();
    for group in sorted_todo_groups(archive) {
        let group_row = TodoRow {
            group_id: group.id.clone().into(),
            task_id: "".into(),
            label: group.name.clone().into(),
            is_group: true,
            completed: false,
        };
        rows.push(group_row.clone());
        group_rows.push(group_row);

        for task in sorted_todo_tasks(group) {
            rows.push(TodoRow {
                group_id: group.id.clone().into(),
                task_id: task.id.clone().into(),
                label: task.text.clone().into(),
                is_group: false,
                completed: task.completed,
            });
        }
    }
    window.set_todo_rows(slint::ModelRc::new(slint::VecModel::from(rows)));
    window.set_todo_group_rows(slint::ModelRc::new(slint::VecModel::from(group_rows)));

    let selected_group_id = window.get_todo_selected_group_id().to_string();
    refresh_todo_task_rows(window, archive, &selected_group_id);
}

/// Aggiorna il modello desktop con le sole attività del gruppo selezionato.
/// Il modello piatto completo resta disponibile alla lista mobile.
fn refresh_todo_task_rows(window: &MainWindow, archive: &TodoArchive, group_id: &str) {
    let task_rows: Vec<TodoRow> = sorted_todo_groups(archive)
        .into_iter()
        .find(|group| group.id == group_id)
        .map(|group| {
            sorted_todo_tasks(group)
                .into_iter()
                .map(|task| TodoRow {
                    group_id: group.id.clone().into(),
                    task_id: task.id.clone().into(),
                    label: task.text.clone().into(),
                    is_group: false,
                    completed: task.completed,
                })
                .collect()
        })
        .unwrap_or_default();
    window.set_todo_task_rows(slint::ModelRc::new(slint::VecModel::from(task_rows)));
}

#[cfg(target_os = "android")]
#[link(name = "log")]
unsafe extern "C" {
    fn __android_log_write(
        priority: i32,
        tag: *const std::ffi::c_char,
        text: *const std::ffi::c_char,
    ) -> i32;
}

#[cfg(target_os = "android")]
fn log_android_error(message: &str) {
    use std::ffi::CString;

    let tag = CString::new("Ciao-GUI").expect("static log tag");
    let message = CString::new(message.replace('\0', "�")).unwrap_or_else(|_| {
        CString::new("Errore Android non rappresentabile").expect("static message")
    });

    // Il log nativo Android viene raccolto da logcat e resta disponibile anche
    // quando il sistema redirige stderr.
    unsafe {
        __android_log_write(6, tag.as_ptr(), message.as_ptr());
    }
}

#[cfg(target_os = "android")]
fn finish_android_activity(app: slint::android::AndroidApp) {
    use jni::{objects::JObject, refs::Global};

    // Mantiene valido il riferimento AndroidApp fino all'esecuzione sul thread Java.
    let app_for_java = app.clone();
    app.run_on_java_main_thread(Box::new(move || {
        let vm = unsafe { jni::JavaVM::from_raw(app_for_java.vm_as_ptr().cast()) };
        let result = vm.attach_current_thread(|env| -> jni::errors::Result<()> {
            let activity_ptr = app_for_java.activity_as_ptr() as jni::sys::jobject;
            // AndroidApp fornisce un riferimento globale non posseduto: non va eliminato.
            let activity = unsafe { env.as_cast_raw::<Global<JObject>>(&activity_ptr)? };
            env.call_method(
                activity.as_ref(),
                jni::jni_str!("finishAndRemoveTask"),
                jni::jni_sig!(() -> void),
                &[],
            )?;
            Ok(())
        });

        match result {
            Ok(()) => log_android_error("NativeActivity chiusa e task rimosso dai recenti."),
            Err(error) => log_android_error(&format!("Chiusura Activity Android fallita: {error}")),
        }

        // Eseguito dopo finishAndRemoveTask: evita che android_main termini prima
        // che la richiesta di rimozione del task sia stata eseguita.
        if let Err(error) = slint::quit_event_loop() {
            log_android_error(&format!("Chiusura del ciclo Slint fallita: {error}"));
        }
    }));
}

#[cfg(target_os = "android")]
struct AndroidActivityContextGuard {
    activity: *mut std::ffi::c_void,
}

#[cfg(target_os = "android")]
impl AndroidActivityContextGuard {
    fn new(activity: *mut std::ffi::c_void) -> Self {
        // android-activity 0.6 espone il riferimento alla vera Activity.
        // Il guard ne mantiene valido l'uso da parte di robius-file-picker.
        unsafe { robius_android_env::set_activity_ptr(activity) };
        Self { activity }
    }
}

#[cfg(target_os = "android")]
impl Drop for AndroidActivityContextGuard {
    fn drop(&mut self) {
        unsafe { robius_android_env::clear_activity_ptr(self.activity) };
    }
}

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    std::panic::set_hook(Box::new(|panic_info| {
        let backtrace = std::backtrace::Backtrace::force_capture();
        log_android_error(&format!("PANIC Rust: {panic_info}\n{backtrace}"));
    }));

    // android-activity 0.6 inizializza ndk-context con Application, mentre
    // robius-file-picker deve ricevere una Activity per mostrare il selettore.
    // Manteniamo AndroidApp vivo finché il riferimento Activity è registrato.
    let _app_keepalive = app.clone();
    let _activity_context = AndroidActivityContextGuard::new(app.activity_as_ptr());

    if let Err(error) = slint::android::init(app.clone()) {
        log_android_error(&format!("Inizializzazione Slint fallita: {error}"));
        return;
    }

    if let Err(error) = run_android(app) {
        log_android_error(&format!("Avvio Ciao-GUI fallito: {error}"));
    }
}
