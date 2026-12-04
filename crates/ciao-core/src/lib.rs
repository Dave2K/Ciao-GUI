//! Logica condivisa dalle interfacce native Slint e Web Leptos.
//!
//! Mantenere qui le regole comuni evita che le due interfacce si comportino in
//! modo diverso per la stessa operazione.

/// Costruisce il saluto mostrato dalle interfacce native e Web.
///
/// Gli spazi iniziali e finali vengono rimossi. Se il nome è vuoto o contiene
/// soltanto spazi, la funzione restituisce un'istruzione invece del saluto.
pub fn greeting(name: &str) -> String {
    // `trim` restituisce una vista ripulita senza modificare la stringa originale.
    let name = name.trim();

    if name.is_empty() {
        "Inserisci il tuo nome.".to_owned()
    } else {
        format!("Ciao {name}!")
    }
}

#[cfg(test)]
mod tests {
    use super::greeting;

    // I test documentano i casi d'uso della funzione senza richiedere una finestra.
    #[test]
    fn saluta_con_il_nome_indicato() {
        assert_eq!(greeting("Davide"), "Ciao Davide!");
    }

    #[test]
    fn rimuove_gli_spazi_intorno_al_nome() {
        assert_eq!(greeting("  Davide  "), "Ciao Davide!");
    }

    #[test]
    fn chiede_il_nome_se_l_input_contiene_solo_spazi() {
        assert_eq!(greeting("   "), "Inserisci il tuo nome.");
    }
}
