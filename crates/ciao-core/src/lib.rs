/// Builds the greeting shown by both the native and Web interfaces.
///
/// Empty or whitespace-only names produce an instruction instead.
pub fn greeting(name: &str) -> String {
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

    #[test]
    fn greets_the_supplied_name() {
        assert_eq!(greeting("Davide"), "Ciao Davide!");
    }

    #[test]
    fn trims_surrounding_whitespace() {
        assert_eq!(greeting("  Davide  "), "Ciao Davide!");
    }

    #[test]
    fn asks_for_a_name_when_input_is_empty() {
        assert_eq!(greeting("   "), "Inserisci il tuo nome.");
    }
}
