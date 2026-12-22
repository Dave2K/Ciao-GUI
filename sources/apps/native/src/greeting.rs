//! Collegamento tra gli eventi della schermata Ciao e la logica condivisa.

use ciao_i18n::{Locale, greeting_message};
use slint::ComponentHandle;

use crate::{MainWindow, logging};

pub(super) fn connect(window: &MainWindow) {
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

            // Il dominio normalizza il nome; il catalogo locale costruisce il testo UI.
            let outcome = ciao_core::prepare_greeting(name.as_str());
            let message = greeting_message(Locale::default(), &outcome);

            logging::debug(format_args!("Preparazione del saluto completata"));

            window.set_greeting(message.into());

            logging::debug(format_args!("Messaggio aggiornato nella finestra"));
        } else {
            logging::warn(format_args!(
                "Evento GREET ignorato: la finestra non è più disponibile"
            ));
        }
    });
}
