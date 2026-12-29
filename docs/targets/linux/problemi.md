# Problemi Linux

## LIN-001 — Updater Linux ignora alcune operazioni dichiarate in project.json

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / aggiornamento ambiente.
- **Gravità/Priorità:** S2/P1.
- **Problema:** l'updater legge gli elenchi APT da `project.json`, ma `apt_install()` costruiva nel codice anche `sudo apt-get update`; il refresh degli indici non era configurabile. Alcuni altri comandi operativi dichiarati nel manifest non erano la fonte effettiva usata dal codice: `ensure_rustup()` non usava `executables.rust.update.command`; `update_rust()` ricostruiva il comando stable e i componenti; `update_vscode_package()` e `update_playwright()` ricostruivano parti delle sequenze dichiarate.
- **Distinzione importante:** `apt-get update` aggiorna soltanto gli indici. Non viene eseguito `apt-get upgrade` globale: i pacchetti APT provengono dai moduli selezionati di `project.json`; l'eventuale aggiornamento VS Code resta limitato a `code` tramite `apt-get install --only-upgrade`.
- **Correzione applicata:** `common.modules.apt.update_command` dichiara il refresh APT ed è consumato da `apt_install()`, dall'installazione eventuale di GPG e dall'aggiornamento del pacchetto VS Code. Gli elenchi `packages` continuano a provenire dai moduli APT selezionati. I comandi VS Code nel manifest contengono soltanto l'installazione del pacchetto o l'aggiornamento mirato `install --only-upgrade code`. Inoltre `ensure_rustup()` esegue `rust.update.command`; `update_rust()` usa `toolchain`, i comandi e gli elenchi `components`/`targets`; `update_playwright()` esegue `install_commands` dal manifest.
- **Distinzione preservata:** la lista APT `packages` era già letta da `project.json` e resta invariata; il comportamento latest-stable del package manager non viene trasformato in un pin di versione.
- **Verifica automatica:** suite estesa a **86 test**: verificano anche che il refresh APT provenga da `common.modules.apt.update_command`, che il comando sia limitato ad `apt-get update` e che la configurazione VS Code rifiuti un upgrade generale. Gli altri test coprono Rustup, Rust, VS Code e Playwright. La nuova CI sulla head corrente deve confermare suite e runtime updater. Nel run Actions `52459338165` la suite unitaria ha rilevato una sola aspettativa errata nel test `test_update_rust_accepts_component_and_target_lists_in_update_module`: `run_configured_commands()` usa `shlex.split`, quindi il comando configurato `rustup update stable` viene passato come tre argomenti distinti. Corretta l'aspettativa del test senza modificare il codice dell'updater; la conferma resta subordinata alla nuova CI.
- **Stato residuo:** IN VERIFICA CI; non dichiarato risolto prima del PASS sulla nuova head.
- **Cronologia:** 2026-12-29 — dispatch dell'updater e test aggiornati; correzioni dei mock Rust/VS Code dopo il log CI.

## LIN-006 — Diagnostica Rust Linux usa toolchain e componenti hardcoded

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / updater ambiente.
- **Gravità/Priorità:** S2/P2.
- **Problema:** `check_rust()` verificava sempre il canale `stable` e i componenti `rustfmt`/`clippy` scritti nel codice, mentre `update_rust()` usa correttamente la toolchain, i componenti e i target dichiarati in `project.json`. La diagnostica poteva quindi segnalare uno stato diverso da quello richiesto dalla configurazione o controllare la toolchain sbagliata.
- **Correzione applicata:** la diagnostica riceve `toolchain` e `items` da `common.components.rust`, usa il canale configurato per l'inventario dei componenti e dei target e confronta esattamente il canale attivo, evitando falsi positivi come `unstable` per `stable`. La toolchain comune resta disponibile come default anche quando l'aggiornamento dei componenti comuni è disabilitato ma un target dichiara target Rust. I controlli di `rustc`, Cargo e `cargo metadata` usano `+<toolchain>` in modo esplicito, così la diagnostica MSRV e workspace riguarda lo stesso canale usato per componenti e target.
- **Allineamento:** la selezione dei componenti segue lo stesso fallback `components` → `update.components` → `items` usato da `update_rust()`.
- **Verifica automatica:** test del confronto toolchain, del passaggio configurato da `check_environment()` e dei comandi `rustup component/target list` con canale `beta`. CI in attesa.
- **Stato residuo:** IN VERIFICA CI.
- **Cronologia:** 2026-12-29 — diagnostica Rust allineata alla configurazione e test aggiunti.

## LIN-005 — Versione minima Python dell'updater hardcoded

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / updater e script di supporto.
- **Gravità/Priorità:** S2/P2.
- **Problema:** `check_python()` imponeva Python >=3.11 direttamente nel codice, mentre l'updater importa `tomllib` a livello di modulo, causando un crash prima della diagnostica su interpreti privi del modulo.
- **Correzione applicata:** `common.executables.python.minimum_version` dichiara il requisito. L'updater legge il valore per la verifica; l'import di `tomllib` è gestito in modo controllato e l'assenza del modulo produce una diagnostica esplicita, senza traceback all'import.
- **Verifica automatica:** test del confronto con versioni configurate, rifiuto di valori non validi, passaggio del minimo dal modulo comune e diagnostica per assenza di `tomllib`. CI in attesa.
- **Stato residuo:** IN VERIFICA CI.
- **Cronologia:** 2026-12-29 — requisito Python centralizzato e test aggiunti.

## LIN-004 — Requisito minimo JDK Android hardcoded nell'updater

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / host Android.
- **Gravità/Priorità:** S2/P2.
- **Problema:** `check_linux()` imponeva JDK >=17 direttamente nel codice, senza una corrispondente dichiarazione in `project.json`. Il controllo della versione di Java e Javac risultava quindi una policy non centralizzata.
- **Correzione applicata:** il modulo `execution.environment.platform.linux.targets.android.modules.sdk.jdk.minimum_major_version` dichiara il requisito. L'updater valida il valore, lo passa alla diagnostica e verifica che Java e Javac siano entrambi almeno al minimo e abbiano la stessa versione major.
- **Verifica automatica:** test del confronto delle versioni, del passaggio del valore configurato e del rifiuto di valori mancanti/non validi. La CI include test Python e job Linux updater runtime; esito da confermare sulla head aggiornata.
- **Stato residuo:** IN VERIFICA CI.
- **Cronologia:** 2026-12-29 — requisito JDK centralizzato e test aggiunti.

## LIN-003 — Pacchetto GPG non dichiarato nella configurazione

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / configurazione repository APT di Visual Studio Code.
- **Gravità/Priorità:** S3/P2.
- **Problema:** `ensure_vscode_repository()` installava il pacchetto Debian con `apt_install(["gpg"])`, mantenendo nel codice un nome di pacchetto non dichiarato in `project.json`.
- **Correzione applicata:** `execution.environment.platform.linux.targets.common.modules.executables.vscode.repository.gpg_package` dichiara il pacchetto necessario. L'updater verifica il campo e lo passa ad `apt_install()` soltanto quando l'eseguibile `gpg` manca. Il nome dell'eseguibile resta distinto dal nome del pacchetto.
- **Verifica automatica:** aggiunti test che dimostrano l'uso del nome dichiarato e il rifiuto della configurazione priva di `gpg_package`. La conferma è subordinata al job CI sulla head aggiornata.
- **Stato residuo:** IN VERIFICA CI.
- **Cronologia:** 2026-12-29 — pacchetto GPG centralizzato e test aggiunti.
 
## LIN-002 — Aggiornamento Playwright Linux non idempotente

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** RISOLTO.
- **Target:** Linux / Web browser E2E.
- **Gravità/Priorità:** S2/P1.
- **Problema:** `update_playwright()` eseguiva l'intero elenco `install_commands` ad ogni invocazione: ricreava il virtualenv e aggiornava pip/Playwright anche se l'ambiente era già conforme.
- **Correzione applicata:** l'updater riutilizza il virtualenv conforme; lo crea o ricrea soltanto quando manca o non rispetta il minimo Python. Interroga gli inventari pip, aggiorna soltanto i pacchetti mancanti/obsoleti tramite i comandi configurati e installa le dipendenze/browser soltanto quando le revisioni non sono conformi. Il comando venv configurato usa `--clear` soltanto nel ramo di ricreazione.
- **Verifica automatica:** test aggiunti per ambiente conforme, pacchetto obsoleto, virtualenv/browser mancanti e separazione stdout/stderr dell'inventario pip.
- **Regressione CI rilevata:** nel run [#641](https://github.com/Dave2K/Ciao-GUI/actions/runs/52464804185), lo step Linux updater latest-stable è fallito perché `command()` univa stderr a stdout e una notifica/warning di pip contaminava l'array JSON (`Extra data: line 3 column 1`). La suite unitaria CI e i job Android Phone/Tablet, Linux host e macOS Native UI E2E risultavano PASS; il job macOS Web E2E è stato cancellato.
- **Correzione applicata:** `command()` supporta la cattura separata di stderr; `_playwright_pip_inventory()` usa stdout esclusivamente per il JSON e mantiene separati i messaggi diagnostici. Aggiunto test di regressione con warning/notifica su stderr.
- **Verifica conclusiva:** il job `Linux updater latest-stable runtime` della [run Actions #644](https://github.com/Dave2K/Ciao-GUI/actions/runs/52485686005) è terminato con **success** sul commit `51190b5b89dc73d20034c50eefe0c340881d61ac`. La suite dedicata ha eseguito **82/82 test PASS**, incluso `test_playwright_pip_inventory_separates_stderr_from_json`; il flusso runtime ha completato aggiornamento e verifica dell'ambiente Linux.
- **Stato residuo:** nessuno per LIN-002. La run #644 nel suo complesso è stata successivamente cancellata da un nuovo push, ma il job updater era già concluso con successo; non si estende il risultato agli altri job annullati.
- **Cronologia:** 2026-12-29 — correzione confermata da job runtime CI #644 e da 82/82 test updater.
