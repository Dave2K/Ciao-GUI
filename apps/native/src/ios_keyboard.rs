//! Configurazione della tastiera UIKit per il campo Indovinello.
#![cfg(target_os = "ios")]

use std::sync::atomic::{AtomicIsize, Ordering};

use objc2::{
    ffi,
    runtime::{AnyClass, AnyObject, Imp, Sel},
    sel,
    MainThreadMarker,
};
use objc2_ui_kit::UIKeyboardType;
use raw_window_handle::{HasWindowHandle, RawWindowHandle};

static KEYBOARD_TYPE: AtomicIsize = AtomicIsize::new(0);

/// UIKit interroga questo getter quando prepara la tastiera del responder Winit.
unsafe extern "C-unwind" fn keyboard_type(_: &AnyObject, _: Sel) -> isize {
    KEYBOARD_TYPE.load(Ordering::Relaxed)
}

/// Mantiene coerente il valore della proprietà opzionale UITextInputTraits.keyboardType.
unsafe extern "C-unwind" fn set_keyboard_type(_: &AnyObject, _: Sel, value: isize) {
    KEYBOARD_TYPE.store(value, Ordering::Relaxed);
}

/// Winit 0.30 adotta UITextInputTraits, ma lascia vuoti i suoi metodi opzionali.
/// Aggiungiamo getter e setter UIKit alla classe nativa WinitUIView una sola
/// volta a livello runtime: UIKit può così interrogare keyboardType in sicurezza.
fn install_keyboard_type_accessors() -> Result<(), &'static str> {
    let class = AnyClass::get(c"WinitUIView").ok_or("classe UIKit WinitUIView non trovata")?;
    let class_ptr = class as *const AnyClass as *mut AnyClass;

    if !class.responds_to(sel!(keyboardType)) {
        let added = unsafe {
            ffi::class_addMethod(
                class_ptr,
                sel!(keyboardType),
                keyboard_type as Imp,
                c"q@:".as_ptr(),
            )
        };
        if !added.as_bool() && !class.responds_to(sel!(keyboardType)) {
            return Err("impossibile registrare il getter keyboardType su WinitUIView");
        }
    }

    if !class.responds_to(sel!(setKeyboardType:)) {
        let added = unsafe {
            ffi::class_addMethod(
                class_ptr,
                sel!(setKeyboardType:),
                set_keyboard_type as Imp,
                c"v@:q".as_ptr(),
            )
        };
        if !added.as_bool() && !class.responds_to(sel!(setKeyboardType:)) {
            return Err("impossibile registrare il setter setKeyboardType: su WinitUIView");
        }
    }

    Ok(())
}

/// Imposta il tipo di tastiera sulla vista UIKit usata da Winit.
///
/// Il tipo viene cambiato prima che il TextInput Slint diventi first responder:
/// Indovinello usa NumberPad, mentre Ciao e To Do ripristinano la tastiera standard.
pub(crate) fn set_numeric_keyboard(window: &slint::Window, numeric: bool) {
    if MainThreadMarker::new().is_none() {
        crate::logging::error(format_args!(
            "Impossibile configurare la tastiera UIKit fuori dal main thread"
        ));
        return;
    }

    if let Err(error) = install_keyboard_type_accessors() {
        crate::logging::error(format_args!(
            "Configurazione della tastiera numerica iOS fallita: {error}"
        ));
        return;
    }

    let keyboard_type = if numeric {
        UIKeyboardType::NumberPad
    } else {
        UIKeyboardType::Default
    };
    KEYBOARD_TYPE.store(keyboard_type.0, Ordering::Relaxed);

    let handle_provider = window.window_handle();
    let raw_handle = match handle_provider.window_handle() {
        Ok(handle) => handle.as_raw(),
        Err(error) => {
            crate::logging::error(format_args!(
                "Impossibile ottenere il window handle UIKit: {error}"
            ));
            return;
        }
    };

    if !matches!(raw_handle, RawWindowHandle::UiKit(_)) {
        crate::logging::error(format_args!(
            "Il backend iOS non ha restituito un handle UIKit"
        ));
    }
}
