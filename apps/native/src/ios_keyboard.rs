//! Configurazione della tastiera UIKit per il campo Indovinello.
#![cfg(target_os = "ios")]

use objc2::{MainThreadMarker, msg_send};
use objc2_ui_kit::{UIKeyboardType, UIView};
use raw_window_handle::{HasWindowHandle, RawWindowHandle};

/// Imposta il tipo di tastiera sulla vista UIKit usata da Winit.
///
/// Winit 0.30 implementa UITextInputTraits sulla propria UIView, ma ignora
/// set_ime_purpose su iOS. Impostiamo quindi direttamente keyboardType sulla
/// vista nativa, prima che il TextInput Slint diventi first responder.
pub(crate) fn set_numeric_keyboard(window: &slint::Window, numeric: bool) {
    if MainThreadMarker::new().is_none() {
        crate::logging::error(format_args!(
            "Impossibile configurare la tastiera UIKit fuori dal main thread"
        ));
        return;
    }

    let keyboard_type = if numeric {
        UIKeyboardType::NumberPad
    } else {
        UIKeyboardType::Default
    };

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

    let RawWindowHandle::UiKit(handle) = raw_handle else {
        crate::logging::error(format_args!(
            "Il backend iOS non ha restituito un handle UIKit"
        ));
        return;
    };

    // Il backend Winit espone qui la UIView che implementa UIKeyInput e
    // UITextInputTraits. keyboardType è una proprietà del protocollo UIKit.
    let view = unsafe { &*handle.ui_view.cast::<UIView>().as_ptr() };
    unsafe {
        let _: () = msg_send![view, setKeyboardType: keyboard_type];
    }
}
