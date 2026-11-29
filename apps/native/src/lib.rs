pub mod logging;

slint::include_modules!();

pub fn run() -> Result<(), slint::PlatformError> {
    logging::info(format_args!("Inizializzazione della finestra principale"));

    let window = MainWindow::new().map_err(|error| {
        logging::error(format_args!("Creazione della finestra Slint fallita: {error}"));
        error
    })?;

    logging::info(format_args!("Finestra Slint creata"));

    let window_weak = window.as_weak();

    window.on_greet(move |name, source| {
        logging::info(format_args!(
            "Evento GREET ricevuto | origine={source} | input_vuoto={} | caratteri={}",
            name.trim().is_empty(),
            name.trim().chars().count()
        ));

        if let Some(window) = window_weak.upgrade() {
            window.set_debug_status(format!("BREAKPOINT GREET: {source}").into());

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

    logging::info(format_args!("Avvio del ciclo eventi Slint"));

    let result = window.run();

    match &result {
        Ok(()) => logging::info(format_args!("Ciclo eventi Slint terminato regolarmente")),
        Err(error) => logging::error(format_args!("Ciclo eventi Slint terminato con errore: {error}")),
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
    let message = CString::new(message.replace('\0', "�"))
        .unwrap_or_else(|_| CString::new("Errore Android non rappresentabile").expect("static message"));

    // Android's native log is collected by logcat and survives stderr redirection.
    unsafe {
        __android_log_write(6, tag.as_ptr(), message.as_ptr());
    }
}

#[cfg(target_os = "android")]
#[unsafe(no_mangle)]
fn android_main(app: slint::android::AndroidApp) {
    std::panic::set_hook(Box::new(|panic_info| {
        let backtrace = std::backtrace::Backtrace::force_capture();
        log_android_error(&format!("PANIC Rust: {panic_info}\\n{backtrace}"));
    }));

    if let Err(error) = slint::android::init(app) {
        log_android_error(&format!("Inizializzazione Slint fallita: {error}"));
        return;
    }

    if let Err(error) = run() {
        log_android_error(&format!("Avvio Ciao-GUI fallito: {error}"));
    }
}
