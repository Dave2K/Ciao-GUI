//! Logica condivisa dalle interfacce native Slint e Web Leptos.

mod greeting;
mod guess;
mod todo;

pub use greeting::greeting;
pub use guess::{GuessGame, GuessOutcome};
pub use todo::{TODO_SCHEMA_VERSION, TodoArchive, TodoGroup, TodoTask};

#[cfg(test)]
mod tests {
    use super::{GuessGame, GuessOutcome, TodoArchive, greeting};
    #[test]
    fn guess_valida_input_e_intervallo_senza_contare_tentativi_non_validi() {
        let mut game = GuessGame::new(50);
        assert_eq!(game.submit_guess("abc", || 25), GuessOutcome::InvalidInput);
        assert_eq!(game.submit_guess("0", || 25), GuessOutcome::OutOfRange);
        assert_eq!(game.submit_guess("101", || 25), GuessOutcome::OutOfRange);
        assert_eq!(game.attempts(), 0);
    }

    #[test]
    fn guess_condivide_esiti_e_conteggio_dei_tentativi() {
        let mut game = GuessGame::new(50);
        let low = game.submit_guess("20", || 25);
        assert_eq!(low, GuessOutcome::TooLow { guess: 20 });
        assert_eq!(low.message(), "Il numero 20 è troppo basso. Prova con uno più alto.");
        assert!(low.should_clear_input());
        assert_eq!(game.attempts(), 1);

        let high = game.submit_guess("80", || 25);
        assert_eq!(high, GuessOutcome::TooHigh { guess: 80 });
        assert_eq!(high.message(), "Il numero 80 è troppo alto. Prova con uno più basso.");
        assert_eq!(game.attempts(), 2);
    }

    #[test]
    fn guess_vinto_avvia_una_nuova_partita_e_azzera_i_tentativi() {
        let mut game = GuessGame::new(42);
        assert_eq!(
            game.submit_guess("40", || 17),
            GuessOutcome::TooLow { guess: 40 }
        );

        let won = game.submit_guess("42", || 17);
        assert_eq!(won, GuessOutcome::Correct { attempts: 2 });
        assert_eq!(
            won.message(),
            "Hai indovinato in 2 tentativi! Nuova partita: ho scelto un altro numero."
        );
        assert!(won.should_clear_input());
        assert_eq!(game.attempts(), 0);

        assert_eq!(
            game.submit_guess("17", || 88),
            GuessOutcome::Correct { attempts: 1 }
        );
        assert_eq!(game.attempts(), 0);
    }

    #[test] fn saluta_con_il_nome_indicato() { assert_eq!(greeting("Davide"), "Ciao Davide!"); }
    #[test] fn rimuove_gli_spazi_intorno_al_nome() { assert_eq!(greeting("  Davide  "), "Ciao Davide!"); }
    #[test] fn chiede_il_nome_se_l_input_contiene_solo_spazi() { assert_eq!(greeting("   "), "Inserisci il tuo nome."); }
    #[test] fn crea_gruppi_attivita_e_inverte_lo_stato() {
        let mut a=TodoArchive::new(); let g=a.add_group(" Spesa ").unwrap(); let t=a.add_task(&g," Latte ").unwrap();
        assert_eq!(a.groups[0].name,"Spesa"); assert_eq!(a.groups[0].tasks[0].text,"Latte");
        assert!(a.toggle_task(&g,&t).unwrap()); assert!(!a.toggle_task(&g,&t).unwrap());
    }
    #[test]
    fn rifiuta_gruppi_duplicati_ignorando_spazi_e_maiuscole() {
        let mut archive = TodoArchive::new();
        archive.add_group(" Spesa ").unwrap();

        let error = archive.add_group("spesa").unwrap_err();

        assert!(error.contains("gruppo"));
        assert_eq!(archive.groups.len(), 1);
        assert_eq!(archive.groups[0].name, "Spesa");
    }

    #[test]
    fn rifiuta_attivita_duplicate_solo_nello_stesso_gruppo() {
        let mut archive = TodoArchive::new();
        let shopping = archive.add_group("Spesa").unwrap();
        let home = archive.add_group("Casa").unwrap();
        archive.add_task(&shopping, " Comprare il latte ").unwrap();

        let error = archive.add_task(&shopping, "comprare il latte").unwrap_err();
        assert!(error.contains("attività"));
        assert_eq!(archive.groups[0].tasks.len(), 1);

        // Lo stesso testo è consentito in un gruppo diverso.
        archive.add_task(&home, "comprare il latte").unwrap();
        assert_eq!(archive.groups[1].tasks.len(), 1);
        assert_eq!(archive.groups[1].tasks[0].text, "comprare il latte");
    }

    #[test] fn json_roundtrip_conserva_completate() {
        let mut a=TodoArchive::new(); let g=a.add_group("Spesa").unwrap(); let t=a.add_task(&g,"Pane").unwrap();
        a.toggle_task(&g,&t).unwrap(); let b=TodoArchive::from_json(&a.to_json().unwrap()).unwrap();
        assert_eq!(a,b); assert!(b.groups[0].tasks[0].completed);
    }
    #[test] fn rifiuta_versioni_non_supportate() {
        assert!(TodoArchive::from_json(r#"{"schema_version":99,"groups":[]}"#).unwrap_err().contains("non supportata"));
    }
    #[test] fn rifiuta_testi_vuoti() {
        let mut a=TodoArchive::new(); assert!(a.add_group(" ").is_err()); let g=a.add_group("Lavoro").unwrap();
        assert!(a.add_task(&g," ").is_err());
    }
}
