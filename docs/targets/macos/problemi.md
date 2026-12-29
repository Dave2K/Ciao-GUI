# Problemi macOS

## MAC-001 — Test repository root: fixture temporanea non canonica

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28.
- **Stato:** RISOLTO.
- **Target:** macOS / test unitario dello script di aggiornamento ambiente.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test `test_repository_root_is_derived_from_script` confrontava il percorso canonico passato a Git (`/private/var/folders/...`) con il percorso non risolto della fixture (`/var/folders/...`).
- **Diagnosi:** `repository_root()` canonicalizza correttamente il percorso dello script con `Path.resolve()`; il difetto era nell'aspettativa testuale della fixture, non nel controllo della root Git.
- **Correzione:** la root temporanea della fixture viene costruita con `Path(temporary).resolve()`. Le asserzioni del test restano invariate; l'implementazione Python non è stata modificata.
- **Verifica:** il 28/12/2026, dopo il pull del commit `c8f7a261`, la suite `python3 scripts/setup/tests/test_update_environment_macos.py -v` ha eseguito 20 test con **20 PASS e 0 FAIL** (`Ran 20 tests in 0.015s`, `OK`).
- **Cronologia:**
  - 2026-12-28 — due esecuzioni iniziali: 19/20 PASS; falliva esclusivamente `test_repository_root_is_derived_from_script` per la differenza tra `/var/...` e `/private/var/...`.
  - 2026-12-28 — fixture corretta; esecuzione successiva al pull: 20/20 PASS. Problema chiuso.

## MAC-002 — Test repository root: fixture temporanea non canonica

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28.
- **Stato:** RISOLTO.
- **Target:** macOS / test unitario del launcher Native desktop.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test `test_repository_root` confrontava il percorso temporaneo non canonico `/var/folders/...` con il percorso canonico `/private/var/folders/...` restituito da `repository_root()`.
- **Diagnosi:** l'implementazione usa correttamente `Path.resolve()`; la divergenza era nel fixture del test, che non canonicalizzava la directory temporanea.
- **Correzione:** il fixture costruisce la root con `Path(self.temp.name).resolve()`. L'implementazione `scripts/run/run-macOS.py` non è stata modificata.
- **Verifica:** dopo il pull del commit `8af75de4`, il 28/12/2026 la suite `python3 scripts/run/tests/test_run_macos.py -v` ha concluso **19/19 PASS, 0 FAIL** (`Ran 19 tests in 0.056s`, `OK`).
- **Cronologia:** la prima esecuzione, precedente al pull della correzione, aveva 18/19 PASS; la riesecuzione sul codice aggiornato ha superato tutti i test.

## K02 — Google Drive Native macOS richiede la password di sistema

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-29.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** macOS / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** durante Google Drive Native compare una richiesta della password di sistema. Il testo completo del prompt e il processo/risorsa che lo provoca non sono ancora stati acquisiti.
- **Punto del codice da isolare:** il flusso desktop crea l'elemento tramite `token_entry()` (`keyring::Entry::new`) e usa `get_password()`, `set_password()` e `delete_credential()` sul servizio `com.dave2k.Ciao-GUI` e account `google-drive-refresh-token`. Il codice distingue l'assenza dell'elemento (`KeyringError::NoEntry`) dagli altri errori del portachiavi. Questo individua il confine Keychain da diagnosticare, ma non dimostra ancora quale chiamata generi il prompt osservato.
- **Diagnostica automatizzata:** il test Rust `macos_google_drive_keychain_roundtrip` è esplicitamente `#[ignore]` e viene eseguito dal job GitHub Actions `macOS Google Drive Keychain diagnostic` soltanto con la label `run-k02-keychain` presente sulla PR #65. Il gate ammette l'evento `labeled` e l'evento `synchronize` soltanto quando la label è ancora presente. Dopo il completamento positivo del probe, la label è stata rimossa dalla PR per evitare riesecuzioni automatiche sui commit successivi.
- **Esito verificato:** run [#660](https://github.com/Dave2K/Ciao-GUI/actions/runs/52501576698), head `eefdd74e2b73fd10186acc93f1873dc7c062a947), runner `macos-15-arm64`: job **success**. Log: `KEYCHAIN_PROBE_READ_EMPTY=NoEntry`, `KEYCHAIN_PROBE_WRITE=OK`, `KEYCHAIN_PROBE_READ_BACK=OK`, `KEYCHAIN_PROBE_DELETE=OK`; test Rust **1 passed, 0 failed**. I tentativi precedenti (#582, #583, #585, #586 e #653) non avevano prodotto un esito del probe.
- **Limite della prova:** il test usa un elemento sentinella fittizio su una VM effimera e non avvia Ciao-GUI, non usa OAuth/credenziali Google e non riproduce il Keychain personale, le autorizzazioni o il prompt osservato. Il PASS convalida le operazioni isolate sul runner CI, ma non chiude K02.
- **Prossimo passo:** isolare il prompt sulla macchina macOS usata per Ciao-GUI, acquisendo il testo completo e l'operazione/processo che lo genera; correlare l'evidenza al confine `token_entry()`/Keychain già individuato. Non considerare il probe CI una prova del comportamento del Keychain personale.
- **Esito della CI:** il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha eseguito il probe: il controllo Linux `rustfmt` ha rilevato una differenza di formattazione nel test; il job macOS è stato cancellato prima dell'esecuzione. La formattazione è stata corretta nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb). Nel run successivo [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), lo step `rustfmt` è PASS, ma il job macOS è stato cancellato in seguito all'aggiornamento della head PR prima di eseguire il probe. Nessun risultato Keychain è ancora disponibile; la CI è stata riavviata sulla head aggiornata. Nel run [#653](https://github.com/Dave2K/Ciao-GUI/actions/runs/52492593377), la label è stata aggiunta tramite integrazione ma l'evento prodotto è stato `synchronize`, quindi il job è rimasto **SKIPPED** perché il gate accettava soltanto `labeled`; anche il tentativo di riesecuzione del job skipped non ha eseguito il probe. Il gate è stato esteso a `synchronize` con la condizione esplicita che la label sia ancora presente. Nel run [#585](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416635273) il job Keychain è stato cancellato prima del probe in seguito al successivo aggiornamento della head. La modifica di gating è verificata nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279): sulla head `5e541a65`, il job Keychain risulta **SKIPPED** nella CI ordinaria; gli altri job continuano. Il probe non è stato eseguito.
- **Limite della prova:** anche un round-trip PASS dimostrerebbe soltanto che il runner macOS effimero riesce a effettuare quelle operazioni Keychain con un elemento nuovo. Non riproduce le autorizzazioni, gli elementi preesistenti, la sessione utente o il prompt della macchina macOS usata per Ciao-GUI; non chiude K02.
- **Prossimo passo:** con la label `run-k02-keychain` già presente sulla PR #65, il commit che contiene il nuovo gate deve avviare il job sul successivo evento `synchronize`. Acquisire risultato e log; poi rimuovere la label. Mantenere separata la verifica Keychain dalla verifica OAuth e dall'identificazione del prompt reale. Non salvare token in chiaro.
- **Cronologia:**
  - 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
  - 2026-12-29 01:24 — aggiunto un probe Keychain isolato su GitHub Actions macOS; il primo tentativo si è fermato su `rustfmt`; la correzione ha superato lo step di formattazione nel run #583, ma il job macOS è stato cancellato prima del probe. Esito Keychain ancora non disponibile.
- 2026-12-29 — il run #653 ha marcato il job skipped perché l'aggiunta API della label non ha prodotto un evento `labeled`; gate ampliato per riconoscere anche `synchronize` con label presente, mantenendo l'opt-in.

## MAC-003 — Updater macOS con dichiarazioni duplicate e non guidate dalla configurazione

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** RISOLTO.
- **Target:** macOS / aggiornamento ambiente.
- **Gravità/Priorità:** S2/P1.
- **Problema:** l'updater mantiene `REQUIRED_FORMULAS`, `RECOMMENDED_EXTENSIONS` e `MINIMUM_RUST_VERSION` nel codice. `brew_formula_command()` aggiunge `--build-from-source` a `python@3.14` su Intel benché `project.json` dichiari tale policy soltanto per Bash; il test `test_python_314_formula_uses_source_on_intel` codifica la regola non dichiarata. La procedura Rust ripete comandi, componenti e target già configurati; Trunk usa un comando fisso invece di `web.cargo.trunk.install.command`. La lettura Playwright usa `json.loads` direttamente invece del loader comune e l'updater non accetta `-c FILE`. Dopo la prima centralizzazione restavano ancora il canale Rust `stable` e il comando di verifica Xcode (`xcode-select -p`) hardcoded nel codice: le dichiarazioni esistenti in `rust.update.commands` e `requirements.xcode.validation_command` non erano consumate.
- **Correzione applicata:** l'inventario Homebrew, le policy di compilazione da sorgente, le estensioni VS Code, i comandi e componenti Rust, i target Web/iOS e il comando Trunk vengono derivati dalle sezioni abilitate di `project.json`. Il requisito Rust viene letto da `[workspace.package].rust-version` in `Cargo.toml`. L'updater usa `load_project_config()` e accetta `-c FILE`. Rimossa la regola Intel non dichiarata per `python@3.14`; il test corrispondente ora richiede il bottle quando non è configurata una policy. Il canale Rust viene derivato dal solo comando configurato `rustup update <toolchain>` e riusato per verifica, inventario e installazione di componenti/target; il confronto del canale non accetta più falsi positivi come `unstable` per `stable`. La validazione Xcode esegue il `requirements.xcode.validation_command` dichiarato e rispetta `required`. Le verifiche Python e OpenSSL risolvono inoltre gli eseguibili dai rispettivi `brew --prefix`, evitando di certificare un Python/LibreSSL di sistema presente in `PATH` al posto delle formule Homebrew gestite. Anche i controlli `rustc`, Cargo, `cargo metadata` e l'inventario dei target eseguono ora esplicitamente il canale configurato, senza dipendere dalla toolchain predefinita dell'utente.
- **Verifica automatica:** aggiornati i test delle policy Bash/Python e della mappa target iOS, del canale Rust configurabile e del comando Xcode configurabile/abilitabile; della risoluzione dei binari Python/OpenSSL dalle formule Homebrew; la CI macOS esegue l'intera suite host-aware e l'updater nei test unitari. Aggiunta la possibilità di passare un manifest alternativo.
- **Verifica CI:** nella run [#651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`, il job `macOS Web browser E2E` ha completato con **success** lo step `Run macOS host-aware Python unit test suites`. La suite `python-unit-tests` su macOS include `scripts/setup/tests/test_update_environment_macos.py`; lo step è **PASS**.
- **Cronologia:** 2026-12-29 — centralizzazione applicata a codice e test; in attesa di Actions.

## MAC-004 — Preparazione Playwright macOS distruttiva a ogni aggiornamento

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** RISOLTO.
- **Target:** macOS / Web browser E2E.
- **Gravità/Priorità:** S2/P1.
- **Problema:** `update_playwright()` ricrea sempre il virtualenv con `venv --clear` e invoca sempre l'installazione dei browser, anche quando il controllo iniziale può dimostrare che l'ambiente è già coerente. Questo elimina e ricostruisce un ambiente valido a ogni esecuzione.
- **Correzione applicata:** il virtualenv viene mantenuto quando è basato sull'interprete Homebrew configurato e soddisfa il minimo Python. Viene ricreato soltanto se assente, incompatibile o non valido. `pip list --outdated --format=json` e l'inventario installato selezionano soltanto i pacchetti mancanti/obsoleti; `pip` viene aggiornato soltanto quando risulta obsoleto. Le revisioni browser vengono confrontate con il `--dry-run` Playwright e installate soltanto se mancanti o discordanti.
- **Verifica automatica:** aggiunti test per la creazione di un virtualenv mancante, il riuso dell'ambiente già conforme, l'aggiornamento selettivo dei pacchetti e l'installazione delle revisioni browser mancanti. Il job macOS Web E2E esegue la suite e il runner Web con il virtualenv dedicato.
- **Verifica CI:** nella run [#651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`, lo step `Run macOS host-aware Python unit test suites` del job `macOS Web browser E2E` è **PASS**. La suite comprende i test di `update_playwright()` per riuso del virtualenv e installazione selettiva dei pacchetti/browser. La verifica del browser E2E applicativo resta distinta ed è tracciata in MAC-005.
- **Cronologia:** 2026-12-29 — corretti i test sulla base del log Actions; nuova verifica avviata.

## MAC-005 — Task Web macOS ancora instradate al launcher Bash

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** RISOLTO.
- **Target:** macOS / Web Debug e Release.
- **Gravità/Priorità:** S2/P2.
- **Problema:** le task VS Code condivise `03 RUN - Web Debug` e `04 RUN - Web Release` usano su macOS `with-modern-bash.sh` e `run-webOS-macos.sh`. Il launcher Python condiviso `run-webOS.py` rileva già Darwin, legge il build layout host macOS e il requisito minimo Trunk da `project.json`, applica la configurazione dei log e disabilita l'avvio automatico del backend locale su macOS; la suite contiene già un test che verifica quest'ultimo comportamento. La variante Bash mantiene quindi una seconda implementazione del flusso Web macOS e lascia inutilizzata la capacità Python esistente.
- **Conseguenza:** la divergenza tra task macOS e launcher Python è rimossa; il mapping VS Code, il ramo Darwin e il flusso browser Web risultano coperti da verifiche automatiche CI.
- **Correzione applicata:** gli override `osx` delle task 03/04 invocano `python3 scripts/run/run-webOS.py --debug|--release`; gli override Linux e Windows restano invariati. Rafforzato `test_main_macos_skips_local_backend` per verificare Trunk, build layout macOS, `CIAO_GUI_LOG_DIR` e mancato avvio backend; aggiunto test statico delle due task VS Code.
- **Verifica CI:** nella [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`, il job `macOS Web browser E2E` è **success**. Lo step `Run macOS host-aware Python unit test suites` ha superato i test Darwin del launcher e il test statico dei mapping delle task VS Code; lo step `Run Web browser E2E on macOS` ha completato **15 verifiche browser PASS**, con riepilogo `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. La CI non ha eseguito un'interazione manuale del menu task di VS Code: il mapping è verificato dal test automatico dedicato. Il file Bash resta come riferimento legacy non invocato.
- **Cronologia:** 2026-12-29 — task migrate, test di regressione aggiunti e CI macOS Web completata con successo nella run #651.
