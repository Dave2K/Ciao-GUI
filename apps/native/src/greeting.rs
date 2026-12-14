//! Collegamento tra gli eventi della schermata Ciao e la logica condivisa.

use crate::{logging, MainWindow};

pub(super) fn connect(window: &MainWindow) {
        // Le callback sono conservate dalla finestra stessa. Catturare un riferimento
        // debole evita che una callback mantenga viva la finestra creando un ciclo.
        let window_weak = window.as_weak();
    
        // La geometria viene scritta nel terminale Linux durante il ridimensionamento.
        // I valori sono in pixel logici e gli offset sono relativi all'area interna del layout.
        window.on_report_ciao_layout(
            move |window_width, window_height, area_width, area_height, panel_width, panel_height, panel_x, panel_y| {
                if cfg!(target_os = "linux") {
                    let left = panel_x;
                    let right = area_width - panel_x - panel_width;
                    let top = panel_y;
                    let bottom = area_height - panel_y - panel_height;
    
                    logging::info(format_args!(
                        "LAYOUT CIAO | finestra={:.0}x{:.0} | area={:.0}x{:.0} | pannello={:.0}x{:.0} | offset=({:.0},{:.0}) | margini L/R={:.0}/{:.0} T/B={:.0}/{:.0}",
                        window_width,
                        window_height,
                        area_width,
                        area_height,
                        panel_width,
                        panel_height,
                        panel_x,
                        panel_y,
                        left,
                        right,
                        top,
                        bottom
                    ));
                }
            },
        );
    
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
