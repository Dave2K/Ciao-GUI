//! Avvio dell'interfaccia nativa e collegamento tra eventi Slint e codice Rust.
//!
//! Slint genera `MainWindow` durante la build. Qui Rust crea la finestra,
//! registra le callback dichiarate nei file `.slint` e aggiorna le proprietà
//! che l'interfaccia visualizza.
pub mod logging;

use std::cmp::Ordering;
use std::fs;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};

use rand::Rng;
use ciao_core::TodoArchive;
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
        // Su iOS chiediamo a UIKit di distruggere la sessione scena corrente.
        // La scheda viene così rimossa dal selettore app senza terminare il processo a mano.
        #[cfg(target_os = "ios")]
        {
            // Prima chiediamo a UIKit di dismissare la scena corrente e
            // rimuoverla dal selettore app.
            if let Err(error) = remove_ios_scene_from_app_switcher() {
                logging::error(format_args!(
                    "Rimozione della scena iOS dai recenti fallita: {error}"
                ));
            }

            // Chiude sempre il loop Slint, anche se UIKit non ha potuto
            // rimuovere la sessione. In precedenza questo passaggio mancava.
            if let Err(error) = slint::quit_event_loop() {
                logging::error(format_args!(
                    "Chiusura del ciclo Slint su iOS fallita: {error}"
                ));
            }
        }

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

    // Lo stato della partita vive nella closure Rust: il numero segreto non viene
    // esposto alla UI e il contatore sopravvive tra un tentativo e il successivo.
    let guess_window_weak = window.as_weak();
    let mut secret_number = rand::thread_rng().gen_range(1..=100);
    let mut attempts = 0_u32;

    let erase_guess_window_weak = window.as_weak();
    window.on_delete_guess_digit(move || {
        if let Some(window) = erase_guess_window_weak.upgrade() {
            let mut guess = window.get_guess_input().to_string();
            guess.pop();
            window.set_guess_input(guess.into());
        }
    });

    // Riceve il testo dalla schermata, lo valida e aggiorna il messaggio visibile.
    window.on_submit_guess(move |guess| {
        // Il campo è una stringa perché arriva dalla tastiera. Prima la convertiamo
        // in u32, poi controlliamo che appartenga all'intervallo ammesso.
        let parsed_guess = match guess.trim().parse::<u32>() {
            Ok(number) if (1..=100).contains(&number) => number,
            Ok(_) => {
                if let Some(window) = guess_window_weak.upgrade() {
                    window.set_game_message("Inserisci un numero compreso tra 1 e 100.".into());
                }
                return;
            }
            Err(_) => {
                if let Some(window) = guess_window_weak.upgrade() {
                    window.set_game_message("Inserisci un numero valido.".into());
                }
                return;
            }
        };

        // I tentativi aumentano solo per numeri validi compresi tra 1 e 100.
        attempts += 1;

        // Ordering distingue i tre possibili risultati del confronto: minore,
        // maggiore o uguale al numero segreto.
        let message = match parsed_guess.cmp(&secret_number) {
            Ordering::Less => {
                format!("Il numero {parsed_guess} è troppo basso. Prova con uno più alto.")
            }
            Ordering::Greater => {
                format!("Il numero {parsed_guess} è troppo alto. Prova con uno più basso.")
            }
            Ordering::Equal => {
                // Salva il conteggio prima di azzerarlo e inizia subito una nuova
                // partita con un numero casuale diverso dalla precedente, se capita.
                let completed_attempts = attempts;
                secret_number = rand::thread_rng().gen_range(1..=100);
                attempts = 0;
                format!(
                    "Hai indovinato in {completed_attempts} tentativi! Nuova partita: ho scelto un altro numero."
                )
            }
        };

        // Aggiorna la UI soltanto se la finestra esiste ancora. Il collegamento
        // `game_message: root.game_message` in GuessPage mostra il nuovo testo.
        if let Some(window) = guess_window_weak.upgrade() {
            window.set_game_message(message.into());
            window.set_guess_input("".into());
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
                    window.set_todo_selected_group_id(id.into());
                    window.set_todo_selected_task_id("".into());
                    window.set_todo_group_input("".into());
                    window.set_todo_status("Gruppo creato e salvato.".into());
                }
                Err(error) => window.set_todo_status(error.into()),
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
                Err(error) => window.set_todo_status(error.into()),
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
                            // Persisti prima di sostituire lo stato in memoria:
                            // un errore di I/O non deve lasciare dati diversi tra UI e disco.
                            match save_todo_archive(&archive) {
                                Ok(()) => {
                                    *state.lock().expect("lock archivio To Do") = archive.clone();
                                    refresh_todo_window(&window, &archive);
                                    window.set_todo_selected_group_id("".into());
                                    window.set_todo_selected_task_id("".into());
                                    window.set_todo_status("Archivio importato e salvato.".into());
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

/// Converte il modello condiviso nel modello piatto mostrato dal ListView Slint.
fn refresh_todo_window(window: &MainWindow, archive: &TodoArchive) {
    let mut rows = Vec::new();
    for group in &archive.groups {
        rows.push(TodoRow {
            group_id: group.id.clone().into(),
            task_id: "".into(),
            label: format!("▾  {}", group.name).into(),
            is_group: true,
            completed: false,
        });
        for task in &group.tasks {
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

#[cfg(target_os = "ios")]
fn remove_ios_scene_from_app_switcher() -> Result<(), String> {
    let main_thread = objc2::MainThreadMarker::new()
        .ok_or_else(|| "il comando Esci non è sul thread principale UIKit".to_owned())?;
    let application = objc2_ui_kit::UIApplication::sharedApplication(main_thread);

    // openSessions comprende anche sessioni archiviate; connectedScenes contiene
    // solo scene attualmente collegate. La nostra app supporta una sola scena.
    let connected_scenes = application.connectedScenes();
    let scene = connected_scenes
        .anyObject()
        .ok_or_else(|| "UIKit non ha restituito una scena attualmente collegata".to_owned())?;
    let session = scene.session();

    // UIKit chiude la scena attiva e rimuove la relativa scheda dal selettore app.
    // Non fermiamo subito il loop Slint: UIKit deve completare la disconnessione.
    application.requestSceneSessionDestruction_options_errorHandler(&session, None, None);
    logging::info(format_args!(
        "Richiesta a UIKit di distruggere la scena Ciao-GUI e rimuoverla dai recenti."
    ));
    Ok(())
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
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    std::panic::set_hook(Box::new(|panic_info| {
        let backtrace = std::backtrace::Backtrace::force_capture();
        log_android_error(&format!("PANIC Rust: {panic_info}\n{backtrace}"));
    }));

    if let Err(error) = slint::android::init(app.clone()) {
        log_android_error(&format!("Inizializzazione Slint fallita: {error}"));
        return;
    }

    if let Err(error) = run_android(app) {
        log_android_error(&format!("Avvio Ciao-GUI fallito: {error}"));
    }
}
