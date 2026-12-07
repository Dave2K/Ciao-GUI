//! Avvio dell'interfaccia nativa e collegamento tra eventi Slint e codice Rust.
//!
//! Slint genera `MainWindow` durante la build. Qui Rust crea la finestra,
//! registra le callback dichiarate nei file `.slint` e aggiorna le proprietà
//! che l'interfaccia visualizza.
pub mod logging;

use std::cmp::Ordering;

use rand::Rng;

slint::include_modules!();

/// Crea la finestra, collega i flussi delle due schermate e avvia il ciclo eventi.
///
/// Il `Result` restituito da Slint consente al chiamante (`main.rs`) di distinguere
/// una chiusura regolare da un errore del sistema grafico.
pub fn run() -> Result<(), slint::PlatformError> {
    logging::info(format_args!("Inizializzazione della finestra principale"));

    let window = MainWindow::new().map_err(|error| {
        logging::error(format_args!(
            "Creazione della finestra Slint fallita: {error}"
        ));
        error
    })?;

    logging::info(format_args!("Finestra Slint creata"));
    window.set_build_timestamp(env!("CIAO_GUI_BUILD_TIMESTAMP").into());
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

    window.on_quit_app(|| {
        // iOS mantiene attivo il processo host anche dopo l'uscita dal loop Slint.
        // Per la voce esplicita "Esci" termina quindi il processo su questo target.
        #[cfg(target_os = "ios")]
        std::process::exit(0);

        #[cfg(not(target_os = "ios"))]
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
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    std::panic::set_hook(Box::new(|panic_info| {
        let backtrace = std::backtrace::Backtrace::force_capture();
        log_android_error(&format!("PANIC Rust: {panic_info}\n{backtrace}"));
    }));

    if let Err(error) = slint::android::init(app) {
        log_android_error(&format!("Inizializzazione Slint fallita: {error}"));
        return;
    }

    if let Err(error) = run() {
        log_android_error(&format!("Avvio Ciao-GUI fallito: {error}"));
    }
}
