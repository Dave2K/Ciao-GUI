//! Configurazione della tastiera UIKit per il campo Indovinello.
#![cfg(target_os = "ios")]

use std::{
    ffi::CString,
    sync::atomic::{AtomicIsize, Ordering},
};

use objc2::{
    encode::Encode,
    ffi,
    runtime::{AnyClass, AnyObject, Imp, Sel},
    sel,
    MainThreadMarker,
};
use objc2_ui_kit::UIKeyboardType;

static KEYBOARD_TYPE: AtomicIsize = AtomicIsize::new(0);

/// UIKit interroga questo getter quando prepara la tastiera del responder Winit.
unsafe extern "C-unwind" fn keyboard_type(_: &AnyObject, _: Sel) -> UIKeyboardType {
    UIKeyboardType(KEYBOARD_TYPE.load(Ordering::Relaxed))
}

/// Mantiene coerente il valore della proprietà opzionale UITextInputTraits.keyboardType.
unsafe extern "C-unwind" fn set_keyboard_type(_: &AnyObject, _: Sel, value: UIKeyboardType) {
    KEYBOARD_TYPE.store(value.0, Ordering::Relaxed);
}

/// Winit 0.30 adotta UITextInputTraits, ma lascia vuoti i suoi metodi opzionali.
/// Aggiungiamo getter e setter UIKit alla classe nativa WinitUIView a livello runtime,
/// in modo che UIKit possa interrogare keyboardType prima di mostrare la tastiera.
fn install_keyboard_type_accessors() -> Result<(), &'static str> {
    let class = AnyClass::get(c"WinitUIView").ok_or("classe UIKit WinitUIView non trovata")?;
    let class_ptr = class as *const AnyClass as *mut AnyClass;
    // Usa l'encoding fornito dal binding UIKit invece di assumere una larghezza
    // specifica per NSInteger, che rappresenta il valore di UIKeyboardType.
    let value_encoding = UIKeyboardType::ENCODING.to_string();
    let getter_encoding = CString::new(format!("{value_encoding}@:"))
        .expect("encoding UIKit del getter valido");
    let setter_encoding = CString::new(format!("v@:{value_encoding}"))
        .expect("encoding UIKit del setter valido");

    // Imp è il tipo generico del runtime Objective-C: convertiamo i puntatori
    // mantenendo esplicite e verificate le firme effettive dei due metodi.
    let getter: unsafe extern "C-unwind" fn(&AnyObject, Sel) -> UIKeyboardType = keyboard_type;
    // SAFETY: Imp e il puntatore a funzione concreto hanno la stessa ABI C-unwind;
    // il runtime invoca il metodo usando la signature Objective-C qui fornita.
    let getter_imp: Imp = unsafe { std::mem::transmute(getter) };

    let setter: unsafe extern "C-unwind" fn(&AnyObject, Sel, UIKeyboardType) = set_keyboard_type;
    // SAFETY: come sopra; la signature Objective-C include il parametro UIKeyboardType.
    let setter_imp: Imp = unsafe { std::mem::transmute(setter) };

    if !class.responds_to(sel!(keyboardType)) {
        let added = unsafe {
            ffi::class_addMethod(
                class_ptr,
                sel!(keyboardType),
                getter_imp,
                getter_encoding.as_ptr(),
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
                setter_imp,
                setter_encoding.as_ptr(),
            )
        };
        if !added.as_bool() && !class.responds_to(sel!(setKeyboardType:)) {
            return Err("impossibile registrare il setter setKeyboardType: su WinitUIView");
        }
    }

    Ok(())
}

/// Seleziona NumberPad in Indovinello e ripristina la tastiera standard altrove.
/// È richiamata dal cambio pagina Slint, sul thread principale UIKit.
pub(crate) fn set_numeric_keyboard(numeric: bool) {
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
}
