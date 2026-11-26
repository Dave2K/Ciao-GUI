fn main() {
    if let Err(error) = ciao_gui_native::run() {
        eprintln!("Impossibile avviare Ciao-GUI: {error}");
        std::process::exit(1);
    }
}
