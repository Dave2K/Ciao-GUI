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
- **Stato:** IN SOSPESO — problema aperto, non risolto.
- **Fase:** parcheggiata il 2026-12-29 per passaggio operativo a Linux. Alla ripresa, completare l'ispezione dell'ACL dell'elemento Keychain personale e acquisire il testo del prompt/azione che lo provoca; non sono state applicate modifiche di sicurezza.
- **Target:** macOS / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** durante Google Drive Native compare una richiesta della password di sistema. Il testo completo del prompt e il processo/risorsa che lo provoca non sono ancora stati acquisiti.
- **Punto del codice da isolare:** `token_entry()` crea l'accesso Keychain per il servizio `com.dave2k.Ciao-GUI` e l'account `google-drive-refresh-token`. Le operazioni effettive sono `get_password()`, `set_password()` e `delete_credential()`; il codice distingue `KeyringError::NoEntry` dagli altri errori, ma non dimostra quale chiamata generi il prompt osservato.
- **Diagnostica automatizzata:** il test Rust `macos_google_drive_keychain_roundtrip` è esplicitamente `#[ignore]` e viene eseguito dal job GitHub Actions `macOS Google Drive Keychain diagnostic` soltanto con la label `run-k02-keychain` presente sulla PR #65. Il gate ammette l'evento `labeled` e l'evento `synchronize` soltanto quando la label è ancora presente. Dopo il completamento positivo del probe, la label è stata rimossa dalla PR per evitare riesecuzioni automatiche sui commit successivi.
- **Flusso chiamante verificato:** i callback UI `on_import_todo_cloud` e `on_export_todo_cloud` invocano `cloud::authorization_required()` prima di avviare il worker. Su macOS questa funzione esegue `token_entry()` e `get_password()` direttamente nel callback. Dopo la conferma dell'utente, il worker avvia `download_todo_json()`/`upload_todo_json()`, che passano da `with_drive_access_token()` e ripetono la lettura tramite `access_token()`. Il salvataggio OAuth usa `set_password()`; la risposta `invalid_grant` può portare a `delete_credential()`. Il codice individua quindi più punti candidati, ma non consente di attribuire il prompt a uno specifico senza osservazione sul Mac interessato.

- **Analisi statica del backend Keychain (2026-12-29):** il manifest Native dichiara `keyring = "=4.2.0"`; il lockfile risolve `apple-native-keyring-store 1.0.3`. La feature predefinita `v1` di keyring seleziona il backend Apple `keychain`; il suo `set_secret` delega a `SecKeychain::set_generic_password` e `get_secret` legge con `find_generic_password`. Il launcher `scripts/run/run-macOS.py` compila il binario Cargo e lo copia in `Ciao-GUI.app/Contents/MacOS/ciao-gui`, ma non esegue `codesign` né assegna un'identità di firma stabile. Apple documenta che gli elementi Keychain macOS hanno ACL con applicazioni attendibili; un'applicazione non inclusa nell'ACL può generare una richiesta di autorizzazione. La funzione `SecKeychainAddGenericPassword` crea per default un ACL che si fida soltanto dell'applicazione che ha creato l'elemento. Apple documenta inoltre che la designated requirement di codice non firmato manca e quella di codice ad-hoc è legata alla specifica versione del codice; quindi ricompilare un binario ad-hoc può cambiarne l'identità rilevante per le autorizzazioni. Questi elementi rendevano la causa **altamente plausibile**. La verifica locale del 29/12/2026 ha poi confermato che sia il bundle `Ciao-GUI.app` sia il binario `Contents/MacOS/ciao-gui` sono privi di firma; resta da verificare l'ACL dell'elemento personale per collegare con certezza l'assenza di identità di firma al prompt osservato.

  - Fonti Apple: [Access Control Lists](https://developer.apple.com/documentation/security/access-control-lists), [Keychain Services — default access list](https://leopard-adc.pepas.com/documentation/Security/Conceptual/keychainServConcepts/keychainServConcepts.pdf#page=25), [TN3127 — Designated requirement](https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements/), [SecKeychainItemCreateFromContent](https://developer.apple.com/documentation/security/seckeychainitemcreatefromcontent%28_%3A_%3A_%3A_%3A_%3A_%3A_%3A%29).

- **Dettaglio tecnico che condiziona la correzione:** Apple specifica che `SecACLSetContents(..., applicationList: nil, ...)` rende l'elemento accessibile a qualsiasi app, mentre un array vuoto non autorizza alcuna app. Questo è diverso da `SecAccessCreate(..., trustedlist: nil, ...)`, che per l'ACL sensibile predefinita si fida soltanto dell'app chiamante. L'opzione `security add-generic-password -A` è documentata da Apple come insicura e non raccomandata. Non basta quindi passare `nil` alla funzione sbagliata, né va introdotta un'ACL aperta senza una decisione esplicita sul rischio.

- **Alternativa di firma:** assegnare al bundle un'identità di firma Apple stabile (per esempio un'identità Apple Development/Developer ID disponibile all'ambiente) e verificare che la designated requirement mantenga lo stesso Team ID e identificatore tra build successive. Apple documenta che le designated requirement predefinite dipendono dall'identità usata per firmare. La firma stabile mantiene il vincolo di accesso all'app firmata; richiede però che il certificato sia disponibile e configurato sulla macchina/macOS CI. La firma ad-hoc non è un sostituto perché la sua requirement è legata alla versione specifica del codice.

- **Corroborazione esterna:** l'issue upstream [dmwyatt/granz #100](https://github.com/dmwyatt/granz/issues/100) descrive un prompt macOS ripetuto con `keyring 4.x` e un binario Rust ricostruito; le PR [#104](https://github.com/dmwyatt/granz/pull/104) e [#109](https://github.com/dmwyatt/granz/pull/109) applicano un ACL aperto e la migrazione automatica degli elementi esistenti. La dipendenza e la sintomatologia sono molto simili a Ciao-GUI, ma il caso upstream non prova da solo che l'elemento locale abbia la stessa ACL.

- **Perché il probe #660 non rileva il caso:** il test crea un elemento nuovo e svolge scrittura, lettura e cancellazione nello stesso processo/build. Non verifica la lettura dell'elemento da una build successiva né l'ACL di un elemento già presente nel Keychain personale.

- **Possibile correzione e impatto di sicurezza:** sono possibili due strade. (1) Firmare il bundle con un'identità Apple stabile e mantenere il vincolo di accesso all'app firmata; (2) creare il refresh token con ACL che autorizzi qualsiasi app e migrare gli elementi precedenti sostituendoli, senza modificare l'ACL esistente. La seconda strada elimina il vincolo di lettura alla sola app: qualsiasi app che gira nella sessione utente e può accedere al Keychain sbloccato può leggere il refresh token. Il dato resta cifrato a riposo, ma l'isolamento tra applicazioni viene ridotto. Apple contrassegna espressamente l'opzione equivalente `security ... -A` come insicura e non raccomandata. **Nessuna modifica applicativa è stata applicata:** la scelta richiede autorizzazione esplicita, in particolare per la variazione del profilo di sicurezza.

- **Esito verificato:** run [#660](https://github.com/Dave2K/Ciao-GUI/actions/runs/52501576698), head `eefdd74e2b73fd10186acc93f1873dc7c062a947`, runner `macos-15-arm64`: job **success**. Log: `KEYCHAIN_PROBE_READ_EMPTY=NoEntry`, `KEYCHAIN_PROBE_WRITE=OK`, `KEYCHAIN_PROBE_READ_BACK=OK`, `KEYCHAIN_PROBE_DELETE=OK`; test Rust **1 passed, 0 failed**. I tentativi precedenti (#582, #583, #585, #586 e #653) non avevano prodotto un esito del probe.
- **Limite della prova:** il test usa un elemento sentinella fittizio su una VM effimera e non avvia Ciao-GUI, non usa OAuth/credenziali Google e non riproduce il Keychain personale, le autorizzazioni o il prompt osservato. Il PASS convalida le operazioni isolate sul runner CI, ma non chiude K02.
- **Verifica runtime sul Mac (2026-12-29):** sul bundle `build/macos/native/artifacts/app/Ciao-GUI.app` e sull'eseguibile `Contents/MacOS/ciao-gui`, `codesign --verify` (con `--deep` per il bundle), `codesign -dv --verbose=4` e `codesign --display -r -` hanno tutti restituito `code object is not signed at all`, con exit code **1**. L'output identifica l'architettura `x86_64`. È quindi verificata l'assenza di firma sia sul bundle sia sul binario; non è disponibile una designated requirement del codice. Questo risultato non rivela il contenuto dell'ACL dell'elemento Keychain e non identifica da solo quale chiamata (`get_password`, `set_password` o `delete_credential`) mostri il prompt.
- **Prossimo passo:** in Accesso Portachiavi cercare l'elemento con servizio `com.dave2k.Ciao-GUI` e account `google-drive-refresh-token`, aprire le informazioni dell'elemento e controllare la scheda *Controllo accessi*. Riportare se l'accesso è consentito a tutte le applicazioni oppure se esiste un elenco di applicazioni attendibili, e se compare Ciao-GUI. Acquisire anche il testo del prompt e indicare durante quale azione appare (Importa o Esporta). Non modificare la scheda, non esportare né comunicare il valore del token o password. L'assenza di firma è confermata; il ruolo dell'ACL nel prompt resta da verificare.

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
