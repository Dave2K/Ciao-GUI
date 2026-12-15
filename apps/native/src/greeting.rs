//! Collegamento tra gli eventi della schermata Ciao e la logica condivisa.

use slint::ComponentHandle;

use crate::{logging, MainWindow};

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
}
