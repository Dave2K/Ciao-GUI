fn main() {
    ciao_gui_native::logging::init();
    ciao_gui_native::logging::install_panic_hook();

    ciao_gui_native::logging::info(format_args!(
        "Avvio Ciao-GUI v{} | sistema={} | architettura={}",
        env!("CARGO_PKG_VERSION"),
        std::env::consts::OS,
        std::env::consts::ARCH
    ));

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
