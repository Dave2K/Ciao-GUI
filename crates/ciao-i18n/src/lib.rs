//! Catalogo condiviso dei messaggi mostrati dalle interfacce Ciao-GUI.
//!
//! Il dominio resta indipendente dalla lingua: questo crate converte gli esiti
//! e gli errori strutturati nei testi dell'interfaccia. Al momento è disponibile
//! soltanto il catalogo italiano; nuove lingue si aggiungono qui senza modificare
//! le regole di dominio o duplicare i messaggi tra Native e Web.
//!
//! # Esempio
//!
//! ```
//! use ciao_core::GreetingOutcome;
//! use ciao_i18n::{greeting_message, Locale};
//!
//! assert_eq!(
//!     greeting_message(Locale::default(), &GreetingOutcome::Named("Ada".to_owned())),
//!     "Ciao Ada!",
//! );
//! ```
//!

use ciao_core::{GuessOutcome, GreetingOutcome, TodoError};

/// Lingua usata per i messaggi dell'interfaccia.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum Locale {
    /// Catalogo italiano, lingua predefinita dell'applicazione.
    #[default]
    Italian,
}

impl Locale {
    /// Identificatore BCP 47 della lingua.
    pub const fn language_tag(self) -> &'static str {
        match self {
            Self::Italian => "it-IT",
        }
    }
}


/// Restituisce il testo localizzato da mostrare per la schermata Ciao.
pub fn greeting_message(locale: Locale, outcome: &GreetingOutcome) -> String {
    match locale {
        Locale::Italian => match outcome {
            GreetingOutcome::EmptyName => "Inserisci il tuo nome.".to_owned(),
            GreetingOutcome::Named(name) => format!("Ciao {name}!"),
        },
    }
}

/// Restituisce il testo da mostrare per un esito del gioco.
pub fn guess_outcome_message(locale: Locale, outcome: GuessOutcome) -> String {
    match locale {
        Locale::Italian => match outcome {
            GuessOutcome::InvalidInput => "Inserisci un numero valido.".to_owned(),
            GuessOutcome::OutOfRange => "Inserisci un numero compreso tra 1 e 100.".to_owned(),
            GuessOutcome::TooLow { guess } => {
                format!("Il numero {guess} è troppo basso. Prova con uno più alto.")
            }
            GuessOutcome::TooHigh { guess } => {
                format!("Il numero {guess} è troppo alto. Prova con uno più basso.")
            }
            GuessOutcome::Correct { attempts } => format!(
                "Hai indovinato in {attempts} tentativi! Nuova partita: ho scelto un altro numero."
            ),
        },
    }
}

/// Restituisce il testo da mostrare per un errore del dominio To Do.
pub fn todo_error_message(locale: Locale, error: &TodoError) -> String {
    match locale {
        Locale::Italian => match error {
            TodoError::EmptyGroupName => "Inserisci il nome del gruppo.".to_owned(),
            TodoError::DuplicateGroupName => "Esiste già un gruppo con questo nome.".to_owned(),
            TodoError::EmptyTaskText => "Inserisci il testo dell'attività.".to_owned(),
            TodoError::DuplicateTaskText => "Esiste già un'attività con questo testo in questo gruppo.".to_owned(),
            TodoError::GroupNotFound => "Il gruppo selezionato non esiste.".to_owned(),
            TodoError::TaskNotFound => "L'attività selezionata non esiste.".to_owned(),
            TodoError::UnsupportedSchemaVersion(version) => {
                format!("Versione archivio non supportata: {version}.")
            }
            TodoError::InvalidGroup => "Il file contiene un gruppo senza ID o nome.".to_owned(),
            TodoError::InvalidTask => "Il file contiene un'attività senza ID o testo.".to_owned(),
            TodoError::DuplicateId => "Il file contiene identificativi duplicati.".to_owned(),
            TodoError::InvalidJson(detail) => format!("Il file JSON non è valido: {detail}"),
            TodoError::JsonSerialization(detail) => format!("Impossibile creare il JSON: {detail}"),
        },
    }
}

#[cfg(test)]
mod tests {
    use ciao_core::{GuessOutcome, GreetingOutcome, TodoError};

    use super::{greeting_message, guess_outcome_message, todo_error_message, Locale};

    #[test]
    fn usa_italiano_come_lingua_predefinita() {
        assert_eq!(Locale::default(), Locale::Italian);
        assert_eq!(Locale::default().language_tag(), "it-IT");
    }


    #[test]
    fn traduce_il_saluto() {
        assert_eq!(
            greeting_message(Locale::Italian, &GreetingOutcome::EmptyName),
            "Inserisci il tuo nome."
        );
        assert_eq!(
            greeting_message(Locale::Italian, &GreetingOutcome::Named("Davide".to_owned())),
            "Ciao Davide!"
        );
    }

    #[test]
    fn traduce_tutti_gli_esiti_del_gioco() {
        assert_eq!(
            guess_outcome_message(Locale::Italian, GuessOutcome::InvalidInput),
            "Inserisci un numero valido."
        );
        assert_eq!(
            guess_outcome_message(Locale::Italian, GuessOutcome::OutOfRange),
            "Inserisci un numero compreso tra 1 e 100."
        );
        assert!(guess_outcome_message(
            Locale::Italian,
            GuessOutcome::TooLow { guess: 20 }
        ).contains("20"));
        assert!(guess_outcome_message(
            Locale::Italian,
            GuessOutcome::TooHigh { guess: 80 }
        ).contains("80"));
        assert!(guess_outcome_message(
            Locale::Italian,
            GuessOutcome::Correct { attempts: 2 }
        ).contains("2 tentativi"));
    }

    #[test]
    fn traduce_gli_errori_del_todo() {
        assert_eq!(
            todo_error_message(Locale::Italian, &TodoError::DuplicateGroupName),
            "Esiste già un gruppo con questo nome."
        );
        assert_eq!(
            todo_error_message(Locale::Italian, &TodoError::UnsupportedSchemaVersion(99)),
            "Versione archivio non supportata: 99."
        );
        assert_eq!(
            todo_error_message(Locale::Italian, &TodoError::InvalidJson("EOF".to_owned())),
            "Il file JSON non è valido: EOF"
        );
    }
}
