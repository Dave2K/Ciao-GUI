//! Collegamento tra l'interfaccia Slint e il gioco condiviso "Indovina un numero".

use ciao_core::{GuessGame, GuessOutcome};
use rand::Rng;
use slint::ComponentHandle;

use crate::MainWindow;

fn outcome_message(outcome: GuessOutcome) -> String {
    match outcome {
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
    }
}

pub(super) fn connect(window: &MainWindow) {
    // Lo stato e le regole della partita sono condivisi con la Web UI.
    // La piattaforma nativa fornisce soltanto il generatore casuale.
    let guess_window_weak = window.as_weak();
    let mut guess_game = GuessGame::new(rand::thread_rng().gen_range(1..=100));

    let erase_guess_window_weak = window.as_weak();
    window.on_delete_guess_digit(move || {
        if let Some(window) = erase_guess_window_weak.upgrade() {
            let mut guess = window.get_guess_input().to_string();
            guess.pop();
            window.set_guess_input(guess.into());
        }
    });

    window.on_submit_guess(move |guess| {
        let outcome = guess_game.submit_guess(
            guess.as_str(),
            || rand::thread_rng().gen_range(1..=100),
        );
        let message = outcome_message(outcome);
        let clear_input = outcome.should_clear_input();

        if let Some(window) = guess_window_weak.upgrade() {
            window.set_game_message(message.into());
            if clear_input {
                window.set_guess_input("".into());
            }
        }
    });
}
