# Architettura

## Workspace

| Percorso | Crate | Responsabilità |
|---|---|---|
| `crates/ciao-core` | `ciao-core` | Modelli, regole, validazione, risultati ed errori del dominio. |
| `crates/ciao-i18n` | `ciao-i18n` | Catalogo e traduzione dei messaggi. |
| `apps/native` | `ciao-gui-native` | UI Slint e integrazione desktop/Android/iOS. |
| `apps/web` | `ciao-gui-web` | UI Leptos compilata in WebAssembly. |

Workspace Cargo: resolver 2, Rust edition 2024, `rust-version = "1.95"`. Le versioni effettivamente installate vanno rilevate nell'ambiente prima di aggiornare toolchain o documentazione.

## Dipendenze e direzione

- `ciao-core` non deve dipendere da Slint, Leptos, browser o API di sistema.
- Le interfacce invocano il dominio e presentano risultati strutturati.
- `ciao-i18n` traduce risultati/errori; il dominio non contiene testi UI.
- Le funzionalità comuni devono avere un'unica implementazione.
- Le differenze intenzionali di UX restano nelle viste specifiche.

## Flusso tipico

1. La UI riceve un'azione dell'utente.
2. La UI invoca una funzione o un comando condiviso.
3. Il dominio valida e restituisce un esito strutturato.
4. La localizzazione converte l'esito in un messaggio.
5. La UI aggiorna lo stato e visualizza il risultato.

## Percorso di lettura

Per il flusso Native: `apps/native/ui/main.slint`, pagine e componenti in `apps/native/ui/`, integrazione in `apps/native/src/lib.rs`, dominio in `crates/ciao-core/src/lib.rs`, messaggi in `crates/ciao-i18n/src/lib.rs`.

Per il flusso Web: `apps/web/src/`, con particolare attenzione a `apps/web/src/todo/commands.rs` e alle viste desktop/mobile.

## Stato funzionale

Le schermate attuali sono Ciao, Indovinello e To Do. Il dominio del gioco e i modelli/regole To Do sono condivisi. Il To Do supporta gruppi e attività, completamento/riapertura, selezione, eliminazione con conferma, controllo duplicati e import/export JSON versionato. I dati sono locali al dispositivo; non esiste sincronizzazione cloud.

La lingua disponibile è italiano (`it-IT`). Non esiste ancora un selettore lingua.

## Test e contratti

La suite Rust del workspace si esegue con:

```sh
cargo test --locked --workspace
```

I test unitari verificano il comportamento interno; i test d'integrazione in `crates/ciao-core/tests/` verificano il contratto pubblico. Questa suite non sostituisce test UI browser o interazioni Native: la copertura effettiva va controllata nel repository prima di ogni audit.
