//! Integrazione con il ciclo di vita della NativeActivity Android e bridge OAuth.

use std::ffi::c_void;
use std::sync::atomic::{AtomicPtr, Ordering};

static ANDROID_VM_PTR: AtomicPtr<c_void> = AtomicPtr::new(std::ptr::null_mut());
static ANDROID_ACTIVITY_PTR: AtomicPtr<c_void> = AtomicPtr::new(std::ptr::null_mut());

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
pub(super) fn log_android_error(message: &str) {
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
pub(super) fn finish_android_activity(app: slint::android::AndroidApp) {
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
    fn new(app: &slint::android::AndroidApp) -> Self {
        // AndroidApp mantiene vivi il riferimento alla vera Activity e la JVM.
        let activity = app.activity_as_ptr();
        let vm = app.vm_as_ptr().cast();
        unsafe { robius_android_env::set_activity_ptr(activity) };
        ANDROID_VM_PTR.store(vm, Ordering::Release);
        ANDROID_ACTIVITY_PTR.store(activity, Ordering::Release);
        Self { activity }
    }
}

#[cfg(target_os = "android")]
impl Drop for AndroidActivityContextGuard {
    fn drop(&mut self) {
        ANDROID_ACTIVITY_PTR.store(std::ptr::null_mut(), Ordering::Release);
        ANDROID_VM_PTR.store(std::ptr::null_mut(), Ordering::Release);
        unsafe { robius_android_env::clear_activity_ptr(self.activity) };
    }
}

/// Richiede a Google Play Services un access token per lo scope Drive file.
/// Chiamata dal thread di lavoro: la UI Slint resta libera durante il consenso.
#[cfg(target_os = "android")]
pub(super) fn request_google_drive_access_token() -> Result<String, String> {
    use jni::{
        objects::{JObject, JString},
        refs::Global,
    };

    let vm_ptr = ANDROID_VM_PTR.load(Ordering::Acquire);
    let activity_ptr = ANDROID_ACTIVITY_PTR.load(Ordering::Acquire);
    if vm_ptr.is_null() || activity_ptr.is_null() {
        return Err("Activity Android non disponibile per l'autorizzazione Google.".to_owned());
    }

    let vm = unsafe { jni::JavaVM::from_raw(vm_ptr.cast()) };
    let response = vm
        .attach_current_thread(|env| -> jni::errors::Result<String> {
            let activity_ref = activity_ptr as jni::sys::jobject;
            // Riferimento globale non posseduto, mantenuto da AndroidApp.
            let activity = unsafe { env.as_cast_raw::<Global<JObject>>(&activity_ref)? };
            let value = env.call_method(
                activity.as_ref(),
                jni::jni_str!("requestGoogleDriveAccessToken"),
                jni::jni_sig!(() -> java.lang.String),
                &[],
            )?;
            let value = JString::cast_local(env, value.l()?)?;
            value.try_to_string(env)
        })
        .map_err(|error| format!("Chiamata al bridge OAuth Android fallita: {error}"))?;

    if let Some(message) = response.strip_prefix("ERROR:") {
        return Err(message.trim().to_owned());
    }
    if response.trim().is_empty() {
        return Err("Google Play Services non ha restituito un access token.".to_owned());
    }
    Ok(response)
}

/// Elimina dalla cache Google Play Services un access token rifiutato da Drive.
/// Va invocata dal worker cloud, mai dal thread UI.
#[cfg(target_os = "android")]
pub(super) fn clear_google_drive_access_token(access_token: &str) -> Result<(), String> {
    use jni::{
        objects::{JObject, JString},
        refs::Global,
    };

    let vm_ptr = ANDROID_VM_PTR.load(Ordering::Acquire);
    let activity_ptr = ANDROID_ACTIVITY_PTR.load(Ordering::Acquire);
    if vm_ptr.is_null() || activity_ptr.is_null() {
        return Err("Activity Android non disponibile per il rinnovo del token Google.".to_owned());
    }

    let vm = unsafe { jni::JavaVM::from_raw(vm_ptr.cast()) };
    let response = vm
        .attach_current_thread(|env| -> jni::errors::Result<String> {
            let activity_ref = activity_ptr as jni::sys::jobject;
            // Riferimento globale non posseduto, mantenuto da AndroidApp.
            let activity = unsafe { env.as_cast_raw::<Global<JObject>>(&activity_ref)? };
            let token = env.new_string(access_token)?;
            let token_object = JObject::from(token);
            let value = env.call_method(
                activity.as_ref(),
                jni::jni_str!("clearGoogleDriveAccessToken"),
                jni::jni_sig!((java.lang.String) -> java.lang.String),
                &[(&token_object).into()],
            )?;
            let value = JString::cast_local(env, value.l()?)?;
            value.try_to_string(env)
        })
        .map_err(|error| format!("Chiamata al bridge per eliminare il token Google fallita: {error}"))?;

    if let Some(message) = response.strip_prefix("ERROR:") {
        return Err(message.trim().to_owned());
    }
    if response != "OK" {
        return Err("Il bridge Android non ha confermato la rimozione del token Google.".to_owned());
    }
    Ok(())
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
    let _activity_context = AndroidActivityContextGuard::new(&app);

    if let Err(error) = slint::android::init(app.clone()) {
        log_android_error(&format!("Inizializzazione Slint fallita: {error}"));
        return;
    }

    if let Err(error) = crate::run_android(app) {
        log_android_error(&format!("Avvio Ciao-GUI fallito: {error}"));
    }
}
