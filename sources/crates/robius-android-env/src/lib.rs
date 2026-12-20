//! Accesso JNI allo stato Android condiviso tra le librerie Rust.
//!
//! android-activity 0.6 inizializza ndk-context con un oggetto Application.
//! Il file picker Robius, invece, richiede una vera Activity per avviare
//! il selettore documenti. L'app imposta quindi il riferimento Activity
//! corrente all'ingresso di android_main.

mod inner;

pub use jni::{
    errors::{Error, JniError, Result},
    objects::JObject,
    JNIEnv, JavaVM,
};

pub mod sys {
    pub use jni::sys::{jobject, JNIEnv};
}

/// Esegue una closure con il JNI environment e la Activity Android corrente.
pub fn with_activity<F, R>(f: F) -> Result<R>
where
    F: for<'a, 'b, 'c, 'd> FnOnce(&'a mut JNIEnv<'b>, &'c JObject<'d>) -> R,
{
    inner::with_activity_inner(f)
}

/// Registra il riferimento JNI globale all'Activity restituito da AndroidApp.
///
/// # Safety
/// Il riferimento deve essere un JNI global reference valido e deve restare
/// valido finché non viene chiamato clear_activity_ptr.
pub unsafe fn set_activity_ptr(activity: *mut std::ffi::c_void) {
    inner::set_activity_ptr(activity);
}

/// Rimuove il riferimento precedentemente registrato, senza eliminare il
/// global reference che appartiene ad AndroidApp.
///
/// # Safety
/// Deve essere passato lo stesso riferimento fornito a set_activity_ptr.
pub unsafe fn clear_activity_ptr(activity: *mut std::ffi::c_void) {
    inner::clear_activity_ptr(activity);
}
