//! Logica condivisa dalle interfacce native Slint e Web Leptos.
use std::collections::HashSet;
use std::sync::atomic::{AtomicU32, Ordering};
#[cfg(not(target_arch = "wasm32"))]
use std::time::{SystemTime, UNIX_EPOCH};
use serde::{Deserialize, Serialize};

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

pub fn greeting(name: &str) -> String {
    let name = name.trim();
    if name.is_empty() { "Inserisci il tuo nome.".to_owned() } else { format!("Ciao {name}!") }
}

pub const TODO_SCHEMA_VERSION: u32 = 1;
static NEXT_ID: AtomicU32 = AtomicU32::new(1);

fn new_id() -> String {
    #[cfg(not(target_arch = "wasm32"))]
    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();

    // SystemTime::now non è implementato in wasm32-unknown-unknown.
    #[cfg(target_arch = "wasm32")]
    let timestamp = (js_sys::Date::now().max(0.0) as u128) * 1_000_000;

    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);
    #[cfg(target_arch = "wasm32")]
    let entropy = (js_sys::Math::random() * (u64::MAX as f64)) as u64;
    #[cfg(not(target_arch = "wasm32"))]
    let entropy = timestamp as u64;

    format!("{timestamp:032x}-{sequence:08x}-{entropy:016x}")
}

/// Normalizza il testo usato per confrontare nomi e attività senza distinguere
/// maiuscole/minuscole e ignorando gli spazi esterni. Il testo visualizzato
/// resta invece quello originale, già ripulito con trim().
fn todo_duplicate_key(value: &str) -> String {
    value.trim().to_lowercase()
}

/// Archivio completo delle attività locali di un dispositivo.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoArchive {
    pub schema_version: u32,
    pub groups: Vec<TodoGroup>,
}
impl Default for TodoArchive { fn default() -> Self { Self::new() } }
impl TodoArchive {
    pub fn new() -> Self { Self { schema_version: TODO_SCHEMA_VERSION, groups: Vec::new() } }
    pub fn add_group(&mut self, name: &str) -> Result<String, String> {
        let name = name.trim();
        if name.is_empty() { return Err("Inserisci il nome del gruppo.".into()); }
        let duplicate_key = todo_duplicate_key(name);
        if self.groups.iter().any(|group| todo_duplicate_key(&group.name) == duplicate_key) {
            return Err("Esiste già un gruppo con questo nome.".into());
        }
        let id = new_id();
        self.groups.push(TodoGroup { id: id.clone(), name: name.into(), tasks: Vec::new() });
        Ok(id)
    }
    pub fn add_task(&mut self, group_id: &str, text: &str) -> Result<String, String> {
        let text = text.trim();
        if text.is_empty() { return Err("Inserisci il testo dell'attività.".into()); }
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let duplicate_key = todo_duplicate_key(text);
        if group.tasks.iter().any(|task| todo_duplicate_key(&task.text) == duplicate_key) {
            return Err("Esiste già un'attività con questo testo in questo gruppo.".into());
        }
        let id = new_id();
        group.tasks.push(TodoTask { id: id.clone(), text: text.into(), completed: false });
        Ok(id)
    }
    pub fn toggle_task(&mut self, group_id: &str, task_id: &str) -> Result<bool, String> {
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let task = group.tasks.iter_mut().find(|t| t.id == task_id).ok_or("L'attività selezionata non esiste.")?;
        task.completed = !task.completed;
        Ok(task.completed)
    }
    pub fn delete_task(&mut self, group_id: &str, task_id: &str) -> Result<(), String> {
        let group = self.groups.iter_mut().find(|g| g.id == group_id).ok_or("Il gruppo selezionato non esiste.")?;
        let old_len = group.tasks.len();
        group.tasks.retain(|t| t.id != task_id);
        if group.tasks.len() == old_len { return Err("L'attività selezionata non esiste.".into()); }
        Ok(())
    }
    pub fn delete_group(&mut self, group_id: &str) -> Result<(), String> {
        let old_len = self.groups.len();
        self.groups.retain(|g| g.id != group_id);
        if self.groups.len() == old_len { return Err("Il gruppo selezionato non esiste.".into()); }
        Ok(())
    }
    pub fn to_json(&self) -> Result<String, String> {
        self.validate()?;
        serde_json::to_string_pretty(self).map_err(|e| format!("Impossibile creare il JSON: {e}"))
    }
    pub fn from_json(json: &str) -> Result<Self, String> {
        let archive: Self = serde_json::from_str(json).map_err(|e| format!("Il file JSON non è valido: {e}"))?;
        archive.validate()?;
        Ok(archive)
    }
    pub fn validate(&self) -> Result<(), String> {
        if self.schema_version != TODO_SCHEMA_VERSION {
            return Err(format!("Versione archivio non supportata: {}.", self.schema_version));
        }
        let mut ids = HashSet::new();
        for group in &self.groups {
            if group.id.trim().is_empty() || group.name.trim().is_empty() { return Err("Il file contiene un gruppo senza ID o nome.".into()); }
            if !ids.insert(group.id.as_str()) { return Err("Il file contiene identificativi duplicati.".into()); }
            for task in &group.tasks {
                if task.id.trim().is_empty() || task.text.trim().is_empty() { return Err("Il file contiene un'attività senza ID o testo.".into()); }
                if !ids.insert(task.id.as_str()) { return Err("Il file contiene identificativi duplicati.".into()); }
            }
        }
        Ok(())
    }
}
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoGroup { pub id: String, pub name: String, pub tasks: Vec<TodoTask> }
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct TodoTask { pub id: String, pub text: String, pub completed: bool }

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
