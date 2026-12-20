//! Regole condivise per la preparazione del saluto, indipendenti dalla lingua.

/// Esito strutturato della preparazione del saluto.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GreetingOutcome {
    /// Il nome, dopo la rimozione degli spazi esterni, è vuoto.
    EmptyName,
    /// Nome normalizzato da presentare nell'interfaccia.
    Named(String),
}

/// Normalizza il nome e restituisce un esito di dominio senza testo localizzato.
pub fn prepare_greeting(name: &str) -> GreetingOutcome {
    let name = name.trim();

    if name.is_empty() {
        GreetingOutcome::EmptyName
    } else {
        GreetingOutcome::Named(name.to_owned())
    }
}
