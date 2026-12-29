# Trace generale del progetto

**Ambito:** eventi consolidati che riguardano il progetto nel suo complesso e dispongono di un'evidenza verificabile. Non è un diario delle attività, né sostituisce le evidenze dei singoli target o gli inventari dedicati agli strumenti.

| Data | Evento | Correzione / stato | Evidenza |
|---|---|---|---|
| 14 dicembre 2026 | Consolidamento iniziale dell'app multipiattaforma e To Do | Prima integrazione Native/Web e funzionalità To Do | [PR #1](https://github.com/Dave2K/Ciao-GUI/pull/1) |
| 14 dicembre 2026 | Rifinitura del flusso To Do e multipiattaforma | Aggiornamenti To Do integrati in main | [PR #2](https://github.com/Dave2K/Ciao-GUI/pull/2) |
| 15 dicembre 2026 | Modularizzazione progressiva del progetto | Separazione graduale dei moduli applicativi | [PR #3](https://github.com/Dave2K/Ciao-GUI/pull/3) |
| 15 dicembre 2026 | Riorganizzazione di ciao-core | Rifattorizzazione del crate condiviso | [PR #4](https://github.com/Dave2K/Ciao-GUI/pull/4) |
| 16 dicembre 2026 | Autofocus e invio di Indovinello su iOS | Correzione gestione campo input iOS | [PR #6](https://github.com/Dave2K/Ciao-GUI/pull/6) |
| 17 dicembre 2026 | Protezione archivio To Do dopo errori di caricamento | Evita modifiche/salvataggi in stato non valido | [PR #7](https://github.com/Dave2K/Ciao-GUI/pull/7) |
| 17 dicembre 2026 | Dialogo Native riutilizzabile | Componente comune AppDialog | [PR #8](https://github.com/Dave2K/Ciao-GUI/pull/8) |
| 17 dicembre 2026 | Integrazione manuale Google Drive Native | OAuth e trasferimento esplicito su Drive | [PR #9](https://github.com/Dave2K/Ciao-GUI/pull/9) |
| 18 dicembre 2026 | Supporto mobile e Google Drive Web | Android/iOS e backend OAuth Web; verifiche residue separate | [PR #10](https://github.com/Dave2K/Ciao-GUI/pull/10) |
| 18 dicembre 2026 | Allineamento responsive UI Native al riferimento Web | Prima tranche integrata | [PR #11](https://github.com/Dave2K/Ciao-GUI/pull/11) |
| 18 dicembre 2026 | Icona applicazione desktop | Icona condivisa e packaging Linux/Windows/macOS | [PR #12](https://github.com/Dave2K/Ciao-GUI/pull/12) |
| 19 dicembre 2026 | Testi lunghi nei MessageBox Native | Misurazione testo, crescita dialogo e scrolling | [PR #13](https://github.com/Dave2K/Ciao-GUI/pull/13) |
| 26 dicembre 2026 | Ripristino di `main` come branch operativo | `main` è il branch ordinario; `da-sistemare` è riservato a richieste esplicite | [PR #24](https://github.com/Dave2K/Ciao-GUI/pull/24), direttive in [ruolo-e-procedure.md](../assistente/ruolo-e-procedure.md) |
| 26 dicembre 2026 | Standard comune di messaggistica test | Output essenziale predefinito e diagnostica completa con `--verbose`; esiti e report restano invariati | Commit [cc0f8d23](https://github.com/Dave2K/Ciao-GUI/commit/cc0f8d23f6a46a346f141e6313c7f59383b03df9) |
| 26 dicembre 2026 | Discovery trasversale test Python e policy conversione multipiattaforma | Target `python-unit-tests` per tutte le suite unitarie censite; conversioni future Windows/macOS/iOS adottano output essenziale/verboso; script legacy non convertiti singolarmente | Commit [2cb78867](https://github.com/Dave2K/Ciao-GUI/commit/2cb78867555200186cfc9b0540880badb8954f73) |
| 27 dicembre 2026 | Introduzione della CI GitHub Actions iniziale | Workflow `CI` attivo sulle PR verso `main` e sui push su `main`; validazione configurazione e suite Python superate prima dell'integrazione | [PR #26](https://github.com/Dave2K/Ciao-GUI/pull/26), [workflow CI](../../.github/workflows/ci.yml) |
| 28 dicembre 2026 | Centralizzazione layout Linux e toolchain Android latest-stable | Build layout Linux, updater desktop/Web, risoluzione Gradle stabile con SHA-256 e toolchain Android dinamica; CI main PASS | [PR #55](https://github.com/Dave2K/Ciao-GUI/pull/55), commit [a03dd5de](https://github.com/Dave2K/Ciao-GUI/commit/a03dd5decc9982e2011510a77d5723c43c98be9f) |
| 28 dicembre 2026 | Riparazione della SDK Platform Android incompleta | Verifica degli artefatti SDK e reinstallazione mirata quando manca `android.jar`; CI main PASS | [PR #59](https://github.com/Dave2K/Ciao-GUI/pull/59), commit [1d7805ec](https://github.com/Dave2K/Ciao-GUI/commit/1d7805ec39cdf786e404dfa7dac76f836ee3fd9e), [run main](https://github.com/Dave2K/Ciao-GUI/actions/runs/52245663425) |
| 29 dicembre 2026 | Centralizzazione delle raccomandazioni VS Code | Rimossa la lista duplicata da `project.json`; Linux e macOS caricano le stesse raccomandazioni da `.vscode/extensions.json` con il lettore comune e test dedicati. K17 in verifica CI. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi trasversali](../comuni/problemi-trasversali.md) |
| 29 dicembre 2026 | Verifica effettiva formule Homebrew macOS | I controlli di Python e OpenSSL risolvono i binari dalle formule Homebrew dichiarate, non dal `PATH` generico; test dedicato aggiunto a MAC-003. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi macOS](../targets/macos/problemi.md) |
| 29 dicembre 2026 | Completamento centralizzazione updater macOS | Canale Rust derivato dal comando `rustup update` dichiarato e riusato su tutte le operazioni; validazione Xcode comandata da `requirements.xcode.validation_command`. Aggiunti test dedicati; MAC-003 in verifica Actions. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi macOS](../targets/macos/problemi.md) |
| 29 dicembre 2026 | Centralizzazione requisito Python updater Linux | Il minimo Python 3.11 viene letto da `common.executables.python.minimum_version`; `tomllib` assente produce una diagnostica controllata. Test aggiornati; LIN-005 in verifica Actions. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi Linux](../targets/linux/problemi.md) |
| 29 dicembre 2026 | Diagnostica Rust su canale dichiarato | Linux e macOS eseguono verifiche di rustc/Cargo/MSRV e metadata Cargo sul canale dichiarato; target/component inventory esplicito. Test canale `beta` aggiornati; LIN-006 e MAC-003 in verifica Actions. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi Linux](../targets/linux/problemi.md), [Problemi macOS](../targets/macos/problemi.md) |
| 29 dicembre 2026 | Diagnostica Rust Linux allineata a project.json | Rimosso il canale `stable` e l'elenco fisso `rustfmt`/`clippy` dalla diagnostica; toolchain/componenti/target derivano dal modulo Rust comune e dai target selezionati. Test con canale `beta` aggiunti; LIN-006 in verifica Actions. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi Linux](../targets/linux/problemi.md) |
| 29 dicembre 2026 | Audit iniziale delle sovrapposizioni tra script | Esaminati 50 file di script/test: nessun basename duplicato; individuate primitive OAuth e orchestrazioni Native/Web condivisibili, mantenendo distinti storage, ACL, processi e toolchain per host. Nessun refactoring applicato. | [Audit duplicazioni](../comuni/audit-duplicazioni-script.md), [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65) |
| 29 dicembre 2026 | Correzione updater Linux e verifiche trasversali | LIN-001 aggiornato per consumare i comandi/configurazioni Rustup, Rust (`components`/`targets`), VS Code e Playwright dichiarati in `project.json`; inventario APT mantenuto. K15/K16, MAC-003/MAC-004 e LIN-001 restano in verifica GitHub Actions sul nuovo SHA. | [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65), [Problemi macOS](../targets/macos/problemi.md), [Problemi Linux](../targets/linux/problemi.md), [Problemi trasversali](../comuni/problemi-trasversali.md) |
| 29 dicembre 2026 | Audit centralizzazione updater e pacchetti | Centralizzazione confermata per gli updater Python Linux/macOS; definite le policy minime per Rust/MSRV, Python, Trunk, JDK, Bash e Playwright. K18 rileva che il task Windows usa PowerShell senza leggere `project.json` e non applica tutte le soglie dichiarate. Nessuna modifica applicativa; intervento rinviato alla fase Windows. | [Audit centralizzazione](../comuni/audit-centralizzazione-pacchetti.md), [K18](../comuni/problemi-trasversali.md), [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65) |
| 28 dicembre 2026 | Esclusione system image Android Preview/Canary | Selezione limitata a percorsi API numerici associati a SDK Platform stabili; PR CI 6/6 PASS, integrazione in `main`; CI post-merge in corso | [PR #60](https://github.com/Dave2K/Ciao-GUI/pull/60), commit [151d5afa](https://github.com/Dave2K/Ciao-GUI/commit/151d5afa31492c4226e574d8fa46636a095d3041), [run main](https://github.com/Dave2K/Ciao-GUI/actions/runs/52254171660) |

[PR #5](https://github.com/Dave2K/Ciao-GUI/pull/5), relativo alla centralizzazione delle azioni condivise To Do Web, è stato chiuso senza merge e non è indicato come modifica entrata in main.

## Regole

- Aggiungere soltanto eventi generali conclusi con timestamp e fonte verificabile.
- Separare sintomo, diagnosi dimostrata e ipotesi.
- Distinguere integrazione Git da verifica runtime.
- Non dedurre dai titoli dei commit che una piattaforma sia stata collaudata.
- Gli esiti di test per host/target restano nei rispettivi documenti `testing.md`.
- Gli stati e i trace dedicati agli strumenti restano nella loro documentazione canonica.

| 29 dicembre 2026 | MAC-005 risolto: task Web macOS e browser E2E | Task 03/04 su `run-webOS.py`; test Darwin e validatore mapping PASS; job macOS Web browser E2E della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860) success con 15 verifiche browser PASS sul commit `12c05f0f`. | [Problemi macOS](../targets/macos/problemi.md#mac-005), [Testing](../targets/macos/testing.md) |

| 29 dicembre 2026 | macOS: updater centralizzato e Native UI E2E verificati | MAC-003/004 risolti dalla suite host-aware PASS e Native Desktop UI E2E PASS (7 scenari) nella [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), commit `12c05f0f`. MAC-005 resta in verifica per il Web browser E2E. | [Testing macOS](../targets/macos/testing.md), [Problemi macOS](../targets/macos/problemi.md) |

**Ultimo aggiornamento:** 2026-12-29 — MAC-003/004/005 risolti con suite host-aware, Web browser E2E (15 verifiche) e Native Desktop UI E2E (7 scenari) PASS nella run #651.
