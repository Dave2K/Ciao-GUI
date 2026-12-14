//! Collegamento tra l'interfaccia Slint e il gioco condiviso "Indovina un numero".

use ciao_core::GuessGame;
use rand::Rng;

use crate::MainWindow;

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
            let message = outcome.message();
            let clear_input = outcome.should_clear_input();
    
            if let Some(window) = guess_window_weak.upgrade() {
                window.set_game_message(message.into());
                if clear_input {
                    window.set_guess_input("".into());
                }
            }
        });
}
