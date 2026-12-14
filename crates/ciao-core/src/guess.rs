//! Modello e regole condivise del gioco "Indovina un numero".

/// Risultato normalizzato di un tentativo nel gioco "Indovina un numero".
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GuessOutcome {
    InvalidInput,
    OutOfRange,
    TooLow { guess: u32 },
    TooHigh { guess: u32 },
    Correct { attempts: u32 },
}

impl GuessOutcome {
    /// Messaggio mostrato dalle interfacce Web e Native.
    pub fn message(self) -> String {
        match self {
            Self::InvalidInput => "Inserisci un numero valido.".to_owned(),
            Self::OutOfRange => "Inserisci un numero compreso tra 1 e 100.".to_owned(),
            Self::TooLow { guess } => {
                format!("Il numero {guess} è troppo basso. Prova con uno più alto.")
            }
            Self::TooHigh { guess } => {
                format!("Il numero {guess} è troppo alto. Prova con uno più basso.")
            }
            Self::Correct { attempts } => format!(
                "Hai indovinato in {attempts} tentativi! Nuova partita: ho scelto un altro numero."
            ),
        }
    }

    /// Indica se l'interfaccia deve svuotare il campo dopo il tentativo.
    pub const fn should_clear_input(self) -> bool {
        matches!(self, Self::TooLow { .. } | Self::TooHigh { .. } | Self::Correct { .. })
    }
}

/// Stato e regole condivise del gioco "Indovina un numero".
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GuessGame {
    secret_number: u32,
    attempts: u32,
}

impl GuessGame {
    /// Crea una partita usando un numero segreto compreso tra 1 e 100.
    pub fn new(secret_number: u32) -> Self {
        debug_assert!((1..=100).contains(&secret_number));
        Self { secret_number, attempts: 0 }
    }

    /// Valuta un tentativo e sceglie un nuovo segreto solo quando la partita è vinta.
    ///
    /// La funzione fornita genera il numero della partita successiva; viene invocata
    /// soltanto in caso di risposta corretta, così ogni piattaforma può usare il
    /// proprio generatore casuale senza duplicare le regole del gioco.
    pub fn submit_guess(
        &mut self,
        input: &str,
        next_secret_number: impl FnOnce() -> u32,
    ) -> GuessOutcome {
        let guess = match input.trim().parse::<u32>() {
            Ok(number) if (1..=100).contains(&number) => number,
            Ok(_) => return GuessOutcome::OutOfRange,
            Err(_) => return GuessOutcome::InvalidInput,
        };

        self.attempts += 1;

        if guess < self.secret_number {
            GuessOutcome::TooLow { guess }
        } else if guess > self.secret_number {
            GuessOutcome::TooHigh { guess }
        } else {
            let completed_attempts = self.attempts;
            let next_secret = next_secret_number();
            debug_assert!((1..=100).contains(&next_secret));
            self.secret_number = next_secret;
            self.attempts = 0;
            GuessOutcome::Correct { attempts: completed_attempts }
        }
    }

    /// Numero di tentativi validi effettuati nella partita corrente.
    pub const fn attempts(&self) -> u32 {
        self.attempts
    }
}
