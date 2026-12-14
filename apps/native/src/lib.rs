//! Avvio dell'interfaccia nativa e collegamento tra eventi Slint e codice Rust.
//!
//! Slint genera `MainWindow` durante la build. Qui Rust crea la finestra,
//! registra le callback dichiarate nei file `.slint` e aggiorna le proprietà
//! che l'interfaccia visualizza.
pub mod logging;

mod greeting;
mod layout_diagnostics;
mod guess;
mod todo;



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
