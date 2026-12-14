//! Regole condivise per la schermata di saluto.

pub fn greeting(name: &str) -> String {
    let name = name.trim();
    if name.is_empty() { "Inserisci il tuo nome.".to_owned() } else { format!("Ciao {name}!") }
}
