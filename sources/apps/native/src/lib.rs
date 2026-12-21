//! Avvio dell'interfaccia nativa e collegamento tra eventi Slint e codice Rust.
//!
//! Slint genera `MainWindow` durante la build. Qui Rust crea la finestra,
//! registra le callback dichiarate nei file `.slint` e aggiorna le proprietà
//! che l'interfaccia visualizza.
pub mod logging;

mod greeting;
mod guess;
mod layout_diagnostics;
mod todo;

#[cfg(any(
    target_os = "linux",
    target_os = "windows",
    target_os = "macos",
    target_os = "ios",
    target_os = "android"
))]
mod cloud;

#[cfg(target_os = "android")]
mod android;

#[cfg(target_os = "ios")]
mod ios_keyboard;

#[cfg(target_os = "ios")]
use slint::ComponentHandle;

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

    // Su Wayland l'icona non viene impostata tramite Window.icon:
    // il compositor la ricava dalla desktop entry con lo stesso app_id.
    // linuxOS-run.sh installa ciao-gui.desktop prima di avviare il binario.
    // La finestra è già stata creata, quindi Slint ha inizializzato il contesto
    // della piattaforma; l'ID viene comunque impostato prima di window.run().
    #[cfg(target_os = "linux")]
    {
        match slint::set_xdg_app_id("ciao-gui") {
            Ok(()) => logging::info(format_args!(
                "Wayland/XDG application ID impostato: ciao-gui"
            )),
            Err(error) => logging::warn(format_args!(
                "Impostazione dell'XDG application ID fallita: {error}"
            )),
        }
    }

    // La UI applicativa usa il tema chiaro: allinea anche la palette interna
    // dei widget Slint, in particolare TextEdit usato nei MessageBox di errore.
    window.invoke_set_widget_color_scheme_light();

    // La lingua dell'applicazione è italiana. La traduzione viene selezionata
    // dopo la creazione del primo componente, come richiesto dall'API Slint.
    match slint::select_bundled_translation("it") {
        Ok(()) => logging::info(format_args!("Traduzioni dei widget Slint selezionate: it")),
        Err(error) => logging::error(format_args!(
            "Selezione delle traduzioni italiane Slint fallita: {error}"
        )),
    }

    // Le dimensioni minime proteggono i controlli desktop, ma non devono
    // imporre una larghezza/altezza minima alla finestra Android o iOS.
    #[cfg(not(any(target_os = "android", target_os = "ios")))]
    {
        window.set_platform_min_width(700.0);
        window.set_platform_min_height(600.0);
    }

    logging::info(format_args!("Finestra Slint creata"));
    window.on_log_message_dialog(|heading, message, detail, is_error| {
        let detail = detail.to_string();
        let full_message = if detail.is_empty() {
            format!("MessageBox [{}]: {}", heading, message)
        } else {
            format!(
                "MessageBox [{}]: {} | Dettaglio: {}",
                heading, message, detail
            )
        };
        if is_error {
            logging::error(format_args!("{full_message}"));
        } else {
            logging::info(format_args!("{full_message}"));
        }
    });
    window.set_todo_cloud_actions_visible(cfg!(any(
        target_os = "linux",
        target_os = "windows",
        target_os = "macos",
        target_os = "ios",
        target_os = "android"
    )));
    window.set_todo_icon_only_actions(cfg!(any(target_os = "android", target_os = "ios")));
    window.set_build_timestamp(env!("CIAO_GUI_BUILD_TIMESTAMP").into());
    let build_profile = if cfg!(debug_assertions) {
        "DEBUG"
    } else {
        "RELEASE"
    };
    window.set_build_profile(build_profile.into());
    logging::info(format_args!("Profilo compilazione: {build_profile}"));
    // Il tastierino numerico è disponibile su tutte le piattaforme native.
    // Android usa il controllo integrato come input; le altre mantengono il TextInput.
    window.set_use_custom_numeric_keypad(cfg!(target_os = "android"));
    window.set_show_numeric_keypad_buttons(true);
    window.set_show_keyboard_submit_button(cfg!(target_os = "ios"));
    // Ciao mette sempre il nome a fuoco quando la schermata diventa attiva.
    window.set_auto_focus_ciao_input(true);
    // Indovinello riceve il focus automatico su desktop e Android,
    // ma non su iOS: su iPhone la tastiera si apre solo toccando il campo.
    let auto_focus_guess_input = cfg!(any(
        target_os = "linux",
        target_os = "macos",
        target_os = "windows",
        target_os = "android"
    ));
    window.set_auto_focus_guess_input(auto_focus_guess_input);

    #[cfg(target_os = "ios")]
    {
        // La modalità numerica viene selezionata entrando in Indovinello e
        // ripristinata per Ciao e To Do tramite la callback da main.slint.
        window.on_set_numeric_keyboard(ios_keyboard::set_numeric_keyboard);
    }

    window.on_quit_app(move || {
        // Ripristina la chiusura immediata che era presente prima
        // dell'introduzione del workaround UIKit.
        #[cfg(target_os = "ios")]
        std::process::exit(0);

        // Su Android la chiusura dell'Activity viene eseguita sul thread Java.
        // Il loop Slint viene fermato solo dopo aver richiesto la rimozione del task.
        #[cfg(target_os = "android")]
        if let Some(app) = android_app.clone() {
            android::finish_android_activity(app);
        } else {
            android::log_android_error("AndroidApp non disponibile durante la chiusura.");
            if let Err(error) = slint::quit_event_loop() {
                android::log_android_error(&format!("Chiusura del ciclo Slint fallita: {error}"));
            }
        }

        // Sugli altri sistemi (desktop) è sufficiente chiudere il loop Slint.
        #[cfg(not(any(target_os = "ios", target_os = "android")))]
        if let Err(error) = slint::quit_event_loop() {
            logging::error(format_args!("Chiusura dell'applicazione fallita: {error}"));
        }
    });

    layout_diagnostics::connect(&window);
    greeting::connect(&window);
    guess::connect(&window);

    todo::connect(&window);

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
