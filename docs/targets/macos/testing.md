# Testing — macOS desktop

**Host:** VM macOS. **Target:** Native desktop.

## Comandi

La discovery dei test unitari Python è disponibile su macOS:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

La discovery è selezionata in base all'host. Su macOS esegue i test del launcher Native macOS, del runner Web condiviso, dei moduli di setup e supporto effettivamente usati su questo host, dei task/strumenti comuni, del configuratore Google Drive Desktop macOS e delle logiche condivise dei test UI E2E Native Desktop e Web browser. Esclude gli adattatori e le suite esclusivi di Linux, Windows, Android e iOS, che non fanno parte del target macOS desktop attivo. I test delle componenti Python provenienti dal flusso Linux restano inclusi quando verificano logica condivisa o necessaria al workspace macOS; i mock verificano i contratti isolati, ma non sostituiscono le verifiche d'integrazione con le API e gli strumenti nativi dell'host. Il comando non sostituisce build Xcode, firma/provisioning, Simulator, test su iPhone reale o prove runtime Native/Web.

Usare gli step `manifest`, `format`, `native-tests` e `native-check` soltanto quando pertinenti. La UI Native desktop, il launcher e il comportamento Web devono essere verificati anche su macOS; un PASS su Linux non certifica il runtime macOS.

Comando aggregato: `python3 scripts/test/test-suite.py --target macos-desktop`. Per una verifica circoscritta usare `--step <nome>`.

## Task e ambiente

Le task VS Code condivise mantengono le stesse etichette e gli stessi obiettivi di Windows; cambiano soltanto i comandi e i prerequisiti imposti dall'host. La task **30 UPDATE - Verifica e aggiorna ambiente** usa `scripts/setup/update-environment-macos.py` su macOS e `scripts/setup/update-environment.ps1` su Windows. Il file `update-environment-macos.sh` resta legacy e non è invocato dalla task. I controlli diagnostici iniziali e finali sono integrati nell'updater Python; non esistono script autonomi `check-environment`. Su macOS la procedura gestisce Xcode, Homebrew, i target Rust iOS, gli strumenti Apple e l'ambiente Playwright/Chromium per Web E2E, con Python 3.14 in un virtualenv separato dal Python generale.

Le conversioni Python degli script Bash macOS/iOS che eseguono test o verifiche automatiche devono adottare l'output essenziale/verboso comune. Gli script Bash legacy possono restare temporaneamente senza manutenzione evolutiva; la funzionalità va trasferita nelle implementazioni Python, non conservata tramite conversioni uno-a-uno dei vecchi file.

## Copertura da allineare

- **Python Linux utilizzato su macOS:** verificare i moduli condivisi, i runner, gli strumenti di setup e gli script effettivamente richiesti dai flussi macOS. Per ogni componente distinguere logica comune, adattatore host e dipendenza esclusiva Linux; allineare il comportamento comune e testare su macOS le parti che devono funzionare su questo host. Non portare su macOS strumenti legati esclusivamente a Linux.
- **Runner e suite Python:** la discovery host-aware `python-unit-tests` è verificata su macOS; i test E2E Native e Web comprendono anche la risoluzione del build layout e dell'ambiente isolato macOS. I test unitari non certificano da soli l'esecuzione nativa.
- **Native Desktop:** il target `macos-desktop` include lo step `native-ui-e2e`; la stessa verifica è eseguita da un job dedicato su runner GitHub-hosted macOS. Il job verifica navigazione, moduli, To Do, persistenza dopo riavvio e cancellazione tramite UI. I dati To Do e i log dell'app vengono collocati nella directory temporanea dell'esecuzione; le variabili XDG vengono impostate soltanto su Linux.
- **Web:** il launcher condiviso `run-webOS.py` è invocato dalle task VS Code 03/04 anche su macOS; il test Darwin verifica build layout, Trunk, log e assenza di avvio backend, mentre il validatore verifica i mapping Debug/Release. Nella [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`, il job `macOS Web browser E2E` è **success**: suite Python host-aware PASS, Playwright browser E2E con 15 verifiche PASS (UI, navigazione, To Do, persistenza IndexedDB, import/export JSON e assenza di errori JavaScript); riepilogo `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. La task VS Code è verificata staticamente, non tramite interazione manuale dell'editor.
- **Native iOS:** realizzare su Simulator e iPhone gli scenari applicativi condivisi con Android; la matrice e i criteri sono definiti in [Testing iOS](../ios/testing.md).
- La suite aggregata `macos-desktop` include Native Desktop UI E2E e Web browser E2E. Il virtualenv Playwright resta separato dall'interprete Python generale.

## Baseline registrate

- **28/12/2026:** `scripts/setup/setup-build.py` verificato OK su host macOS, come confermato dall'utente; numero dei test e dettagli runtime non riportati.
- **28/12/2026:** `scripts/setup/workspace-startup.py` e task VS Code 40 (`folderOpen`) verificati a runtime su macOS: test in VS Code dopo l'eliminazione della cartella `build`, con esito OK confermato dall'utente. Il numero dei test unitari macOS non è stato comunicato.
- **29/12/2026:** `scripts/setup/cleanup-macos-metadata.py`: suite dedicata `test_cleanup_macos_metadata.py` **9/9 PASS**, inclusa nella suite host-aware `python-unit-tests` (**11/11 gruppi, 239/239 test PASS**, nessuno skip). La prova verifica rimozione selettiva AppleDouble/`.DS_Store` e protezione di `.git` e link simbolici. Il runtime coordinato su macOS è compreso nella verifica a runtime della task 40 registrata sopra.
- **28/12/2026:** suite macOS `scripts/run/tests/test_run_macos.py`: **19/19 PASS**, dopo aver canonicalizzato la root temporanea della fixture con `Path.resolve()`. La prima esecuzione, precedente al pull della correzione, aveva 18/19 PASS. Problema chiuso: [MAC-002](problemi.md#mac-002).
- **28–29/12/2026:** launcher Native macOS `scripts/run/run-macOS.py` verificato a runtime in **Debug e Release**. Nella prima verifica (28/12) Cargo ha riutilizzato gli artefatti esistenti (`Finished` in 0,79 s Debug e 0,92 s Release), il bundle `.app` è stato generato, `Info.plist` validato e l'utente ha confermato l'apertura e l'utilizzabilità della finestra in entrambi i profili (launcher: 9,2 s Debug e 20,7 s Release). Ulteriore esecuzione (29/12): `Finished` in 2,16 s Debug e 1,65 s Release, senza righe `Compiling`; bundle generato e `Info.plist` valido, launcher concluso in 11,7 s Debug e 7,2 s Release.

- **21/12/2026:** CONTROL ambiente macOS superato.
- **21/12/2026:** Native Desktop Debug/Release eseguiti; il registro operativo non conserva l'esito dettagliato per ciascun profilo.
- **28/12/2026:** due esecuzioni iniziali consecutive di `python3 scripts/setup/tests/test_update_environment_macos.py -v` hanno eseguito 20 test con **19 PASS e 1 FAIL**; il solo fallimento era `test_repository_root_is_derived_from_script`, dovuto al confronto tra il path temporaneo non canonico `/var/...` e il path canonico `/private/var/...` passato a Git.
- **28/12/2026:** dopo la correzione della fixture con `Path(temporary).resolve()`, una nuova esecuzione della stessa suite, successiva al pull del commit `c8f7a261`, ha concluso **20 test, 20 PASS, 0 FAIL** (`Ran 20 tests in 0.015s`, `OK`). Problema chiuso: [MAC-001](problemi.md#mac-001).
- **29/12/2026:** task 30 macOS instradata a `update-environment-macos.py`; suite dedicata dell'updater **20/20 PASS** su host macOS e verifica runtime tramite task VS Code **PASS**. La diagnostica iniziale ha rilevato l'aggiornamento disponibile di Rust stable; la sequenza successiva ha aggiornato `rustup` e la toolchain, senza avvisi o errori residui nella verifica finale.
- **29/12/2026 — runtime task 30:** su host macOS, Homebrew ha aggiornato/installato le formule gestite (`bash`, `xcodegen`, `ios-deploy`, `python`, `openssl@3`); `rustup self update` e `rustup update stable` sono riusciti, portando `rustc` e Cargo a **1.101.0**. `rustfmt`, `clippy`, WebAssembly e i target Rust iOS erano già presenti; Trunk è stato aggiornato a **0.22.3** e le estensioni VS Code raccomandate sono state verificate/aggiornate. Verifica finale: **28 OK, 0 avvisi, 0 errori**. Il warning iniziale di `rustup check` descriveva la disponibilità dell'aggiornamento prima della correzione, non un problema residuo.
- **29/12/2026:** Native Desktop UI E2E integrato nel target `macos-desktop`, nella task VS Code 14 e nel job GitHub Actions `macos-native-ui-e2e` su `macos-15`. Verifica runtime locale su host macOS: **1/1 step PASS, 0 FAIL, 0 BLOCKED, 0 SKIP**; superati tutti e 7 gli scenari (Indovinello, navigazione/moduli, To Do, completamento/riapertura, persistenza dopo riavvio, eliminazione attività e gruppo con persistenza). Report: `build/macos/test-reports/test-suite-native-ui-e2e.json`. La prova è stata superata anche dal job `macOS Native desktop UI E2E` della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`: **success**, 7 scenari PASS, 0 FAIL/BLOCKED/SKIP.
- Non usare queste baseline come prova di iOS Simulator o iPhone reale.

- **29/12/2026 — CI host-aware:** il job `macOS Web browser E2E` della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), commit `12c05f0f`, ha completato **PASS** lo step `Run macOS host-aware Python unit test suites`. La suite comprende updater macOS, policy Homebrew/Rust/Xcode, test Playwright idempotenti, runner Web Darwin e validatore delle task VS Code. Questo risultato chiude le verifiche automatiche MAC-003/MAC-004 e la parte unit/task di MAC-005; non sostituisce il browser E2E Web, ancora separato.
- **29/12/2026:** configuratore Google Drive OAuth Desktop macOS `scripts/configure/google-drive/configure-google-drive-macos.py`: suite `test_configure_google_drive_macos.py` **15/15 PASS** su host macOS. Verificati mantenimento dei valori, preservazione di BOM/spazi e creazione anticipata della directory con permessi 700; i file credenziali sono protetti a 600. La prova riguarda i test unitari, non una verifica delle credenziali presso Google.

- **29/12/2026:** configuratore Google Drive OAuth iOS macOS `scripts/configure/google-drive/configure-google-drive-ios-macos.py`: suite `test_configure_google_drive_ios_macos.py` **14/14 PASS** su host macOS. Verificati validazione del suffisso Google, mantenimento del valore, scrittura staged e permessi directory 700/file 600 in directory temporanee. Nessuna autenticazione o verifica delle credenziali presso Google.


- **29/12/2026:** audit macOS del runner `scripts/test/test-suite.py`: suite `scripts/test/tests/test_test_suite_output.py` **41/41 PASS** su host macOS dopo il pull della correzione delle due fixture di percorso con `Path.resolve()`. La prima esecuzione aveva rilevato 39/41 PASS e 2 FAIL dovuti alle aspettative `/tmp` non canonicalizzate rispetto ai risultati `/private/tmp`; il codice di produzione del runner non è stato modificato.

- **29/12/2026:** lettore legacy `tools/common/config.py` per `params.json` verificato su host macOS: suite `python3 -m unittest discover -s tools/common -p "test_config.py" -v` **13/13 PASS**. Verificati risoluzione dei percorsi, parsing JSON/BOM, chiavi ammesse/obbligatorie, argomento `-path` e validatori di scelta, booleano e numero. La prova riguarda il contratto legacy isolato, non certifica i consumer né la migrazione a `project.json`.

- **29/12/2026:** modulo comune `tools/common/project_config.py` verificato su host macOS: suite `python3 -m unittest tools.common.test_project_config -v` **12/12 PASS**. Verificati caricamento `project.json` v2, risoluzione dei percorsi indipendente dal cwd, fixture canonica, chiavi duplicate e risoluzione/sicurezza del build layout.

- **29/12/2026:** wrapper `scripts/lib/with-modern-bash.py` verificato su host macOS: suite `test_with_modern_bash.py` **8/8 PASS**; prova d'integrazione tramite wrapper con Bash Homebrew reale **5.3.20(1)-release**, eseguibile `/usr/local/opt/bash/bin/bash`, e argomenti `-c` inoltrati correttamente.

- **29/12/2026:** suite aggregata `scripts/test/test-suite.py --target macos-desktop` eseguita su host macOS prima dell'integrazione Native UI E2E: **15/15 gruppi PASS, 0 FAIL, 0 BLOCKED, 0 SKIP**. Superati manifest Cargo, formattazione Rust, validazione task/workspace VS Code, runner e messaggistica, test default branch `check-pull`, test Rust Native e crate condivisi, controllo di compilazione Native Linux e sintassi shell di 8 script. Report aggregato: `build/macos/test-reports/test-suite-target-macos-desktop.json`. Il controllo di compilazione Native Linux verifica la compilazione del workspace configurato dal controllo, non un'esecuzione su host Linux. La suite non comprende gli E2E Native Desktop e Web, né certifica il runtime iOS Simulator/iPhone reale.

- **29/12/2026:** target `python-unit-tests` eseguito su host macOS con Python **3.9.6** dopo l'adozione della discovery host-aware: **11/11 gruppi PASS, 239/239 test PASS, 0 FAIL, 0 BLOCKED, 0 SKIP**. Suite incluse: configuratore Google Drive Desktop macOS (15), `scripts/lib` (8), launcher macOS (19), runner Web condiviso (18), layout VS Code (4), setup (59), `check-pull` (2), logging Native (7), output/discovery del test runner (42), validazione task VS Code (29) e `tools/common` (36). Report: `build/macos/test-reports/test-suite-python-unit-tests.json` e `test-suite-target-python-unit-tests.json`. Le suite esclusive Linux, Windows e Android e l'updater Linux non sono state eseguite da questo target.

## Diagnostica Google Drive Native — K02

Il probe Rust `macos_google_drive_keychain_roundtrip` resta esplicitamente `#[ignore]` e controlla su macOS 15 la lettura iniziale (`NoEntry`), la scrittura, la rilettura e la cancellazione di un valore sentinella fittizio. Rifiuta di sovrascrivere un elemento già presente. Non usa OAuth, credenziali Google o token reali e non avvia Ciao-GUI.

**Esecuzione rinviata all'ultimo passaggio K02.** Il job `macOS Google Drive Keychain diagnostic` è condizionato all'etichetta `run-k02-keychain` sulla PR #65. Le esecuzioni ordinarie di push/PR non eseguono il probe; l'evento che aggiunge l'etichetta avvia soltanto il job macOS diagnostico, saltando gli altri job CI. L'etichetta non va applicata durante le verifiche intermedie.

Evidenze precedenti:
- Run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952): nessun esito del probe; il controllo `rustfmt` Linux ha rilevato una differenza di formattazione e il job macOS è stato cancellato.
- La formattazione è stata corretta nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb). Nel run [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), `rustfmt` è PASS ma il job macOS è stato cancellato prima del probe a seguito dell'aggiornamento della head PR.
- Il run [#585](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416635273) aveva il job K02 in coda; la modifica della head lo ha cancellato prima dell'esecuzione del probe. Nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279), sulla head `5e541a65`, il job K02 risulta **SKIPPED**, mentre la CI ordinaria continua con gli altri job.

La VM GitHub-hosted è effimera e non contiene il Keychain personale dell'utente. Un eventuale PASS dimostrerà soltanto che il runner macOS riesce a effettuare il round-trip isolato con un elemento nuovo; non riproduce le autorizzazioni, gli elementi preesistenti, la sessione utente o il prompt K02 e non chiude da solo il problema.

## Distinzioni

macOS è l'host anche per build e test iOS, ma i risultati dei diversi target non sono intercambiabili. macOS desktop, iOS Simulator e iPhone reale sono ambienti distinti. Registrare separatamente build, avvio, interazione UI e versione del sistema.
