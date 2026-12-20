//! Punto d'ingresso dell'applicazione nativa.
//!
//! Qui vengono preparati i log e installato il gestore dei panic; la finestra e
//! i collegamenti tra UI e logica sono poi avviati dalla libreria `ciao_gui_native`.
fn main() {
    // Inizializza il log prima di qualsiasi altra operazione, così anche gli
    // errori avvenuti durante l'avvio vengono registrati.
    ciao_gui_native::logging::init();
    ciao_gui_native::logging::install_panic_hook();

    ciao_gui_native::logging::info(format_args!(
        "Avvio Ciao-GUI v{} | sistema={} | architettura={}",
        env!("CARGO_PKG_VERSION"),
        std::env::consts::OS,
        std::env::consts::ARCH
    ));

    // `run` restituisce un Result: Ok indica la chiusura regolare della finestra,
    // Err contiene l'errore prodotto dal backend grafico Slint.
    match ciao_gui_native::run() {
        Ok(()) => {
            ciao_gui_native::logging::info(format_args!("Applicazione terminata regolarmente"));
        }
        Err(error) => {
            ciao_gui_native::logging::error(format_args!(
                "Errore durante l'esecuzione di Ciao-GUI: {error}"
            ));
            std::process::exit(1);
        }
    }
}
