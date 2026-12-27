# Testing — Windows desktop

**Host:** VM Windows. **Target:** Native desktop e Web.

## Comandi

La discovery trasversale dei test unitari Python è disponibile anche su Windows:

```powershell
python scripts/test/test-suite.py --target python-unit-tests
```

Include i test dei moduli Windows con dipendenze simulate; non sostituisce le prove runtime Windows, le ACL NTFS reali, le build Native/Web o gli E2E del target `windows-desktop`.

Usare gli step `manifest`, `format`, `native-tests` e `native-check` quando pertinenti. La UI Native desktop, il launcher e il comportamento Web devono essere verificati anche su Windows: i PASS ottenuti su Kubuntu sono baseline di riferimento, non PASS Windows. Gli E2E Native Desktop Slint (`native-ui-e2e`) e Web Playwright (`web-e2e`) sono inclusi nella suite aggregata `windows-desktop` e sono esposti separatamente nelle task VS Code `14 TEST - Windows desktop` e `15 TEST - Web`. La task aggregata `10 TEST - Esegue tutti i test` esegue in sequenza le task 11–15. Entrambi gli E2E sono stati superati singolarmente e anche nella suite aggregata Windows del 2026-12-22; l'esito aggregato è registrato nelle baseline qui sotto.

L'E2E Native Desktop Slint è invocabile singolarmente su Windows con `python scripts/test/test-suite.py --step native-ui-e2e`; lo step accetta anche `-c FILE` per usare una configurazione alternativa, inoltrata allo script E2E. il runner compila in `build/windows/native/cargo` e conserva log e screenshot in `build/windows/test-reports`. La build usa la feature `ui-testing` e la variabile `CIAO_GUI_TEST_DATA_DIR`, disponibile soltanto con tale feature, per mantenere l'archivio To Do in una directory temporanea senza accedere ai dati dell'utente. Gli scenari funzionali restano quelli della baseline Linux. **Verifica runtime Windows: PASS**, eseguita il 2026-12-21 sul commit `cfecd4d` con Python 3.11, comando `python scripts/test/test-suite.py --step native-ui-e2e`; tutti i sette scenari UI sono riusciti (indovinello, navigazione, creazione, completamento/riapertura, persistenza dopo riavvio ed eliminazioni), durata 136,843 s, exit code 0. Report: `build/windows/test-reports/test-suite-native-ui-e2e.json`. La verifica runtime singola è stata superata; il test è incluso anche nella suite aggregata `windows-desktop` ed è esposto nelle task VS Code `14 TEST - Windows desktop` e `10 TEST - Esegue tutti i test`. La baseline aggregata del 2026-12-22 è registrata di seguito.

L'E2E Web Playwright è invocabile singolarmente su Windows con `python scripts/test/test-suite.py --step web-e2e`. **Verifica runtime Windows: PASS**, eseguita il 2026-12-21 sul commit `955ca07` con il comando `python scripts/test/test-suite.py --step web-e2e`: tutti i 15 controlli sono riusciti, durata 151,313 s, exit code 0. I controlli coprono apertura e navigazione dell'interfaccia, flussi Ciao/To Do, creazione di gruppi e attività, persistenza IndexedDB dopo reload, import JSON valido e rifiuto di quello malformato senza alterare i dati, export JSON, eliminazioni e assenza di errori JavaScript runtime. Report: `build/windows/test-reports/test-suite-web-e2e.json`; report specifico: `build/windows/test-reports/web-e2e-latest.json`; log Trunk: `build/windows/test-reports/web-e2e-trunk.log`. Il test è incluso anche nella suite aggregata `windows-desktop` ed è esposto nelle task VS Code `15 TEST - Web` e `10 TEST - Esegue tutti i test`; il report aggregato è `build/windows/test-reports/test-suite-target-windows-desktop.json`.

Comando aggregato della suite completa: `python scripts/test/test-suite.py --target windows-desktop`. La task VS Code `10 TEST - Esegue tutti i test` non richiama questo comando aggregato: esegue in sequenza i test distinti 11–15, evitando di ripetere gli stessi controlli. Le task `14 TEST - Windows desktop` e `15 TEST - Web` invocano rispettivamente `--step native-ui-e2e` e `--step web-e2e`. Per una verifica circoscritta usare `--step <nome>`.

### Test isolati configuratore OAuth Desktop Python

La suite `python scripts/configure/google-drive/tests/test_configure_google_drive_windows.py -v` verifica il configuratore Python in modo isolato. I test unitari coprono APPDATA, validazione e conservazione dei valori, scrittura/sostituzione staged, parsing del SID e costruzione/gestione errori del comando ACL. **14/14 PASS nel container Linux dell'assistente**; `whoami.exe` e `icacls.exe` sono simulati. Questo risultato non verifica le ACL NTFS reali: eseguire la stessa suite su Windows e confrontare il comportamento con il PowerShell prima di considerare la conversione equivalente.

### Test isolati configuratore OAuth Web Python

La suite `python scripts/configure/google-drive/tests/test_configure_google_drive_web_windows.py -v` contiene 13 test unitari predisposti per directory APPDATA, validazione Client ID/Secret, lettura valori esistenti, parsing SID, comandi ACL per directory/file, error handling, scrittura staged, cleanup, mantenimento dei valori e mancata esposizione del secret. **NON ESEGUITI**. Le chiamate a `whoami.exe` e `icacls.exe` sono simulate nei test; eseguire la suite su Windows e confrontare il comportamento con il PowerShell ripristinato prima di considerare la conversione equivalente.

### Collaudo ACL OAuth Google Drive

Il test Python `python scripts/test/test-google-drive-oauth-windows.py` è la conversione dell'helper di collaudo: usa credenziali fittizie e APPDATA temporanea, invoca il configuratore Python e controlla contenuti e ACL NTFS. Per la lettura delle ACL utilizza `Get-Acl` tramite PowerShell; non contatta Google. **NON ESEGUITO**: verificare su Windows con account normale. Il test PowerShell seguente resta il riferimento operativo fino alla verifica di parità.

Per verificare in modo isolato l'helper OAuth Native Windows, eseguire dalla root del repository in PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/test/test-google-drive-oauth-windows.ps1
```

Il test sostituisce temporaneamente `APPDATA` con una directory temporanea, fornisce un Client ID e un Client Secret fittizi tramite una funzione `Read-Host` simulata con contatore condiviso tra gli scope PowerShell e invoca l'helper reale `configure-google-drive-windows.ps1`. Controlla che entrambi i file siano creati, contengano i valori fittizi previsti e abbiano ACL protette con accesso completo soltanto all'utente corrente, a SYSTEM e al gruppo Administrators. La directory temporanea viene rimossa al termine. Non usa credenziali reali, non contatta Google e non modifica la configurazione dell'utente.

Il test va eseguito con l'account Windows normale, senza elevazione: usa una directory temporanea nel profilo dell'utente e verifica che l'helper applichi gli ACL previsti nel contesto ordinario. Un PASS dimostra soltanto il comportamento isolato dell'helper sul Windows in cui è stato eseguito; non certifica configurazioni preesistenti né altri sistemi operativi.

La verifica equivalente su Linux e macOS deve usare controlli specifici dei permessi POSIX e non riutilizzare le asserzioni NTFS/SID di Windows.

La preparazione Windows tramite task 30 installa e verifica Python, Playwright e Chromium. Il runner `web-e2e` e lo script `test-web-e2e.py` usano `build/windows`, individuano l'interprete Playwright del target e terminano l'albero dei processi Trunk tramite `taskkill`.

## Verifica updater ambiente su GitHub Actions

Il job `windows-setup-config` su `windows-latest` esegue `py_compile` del bridge `scripts/setup/read-environment-config.py`, la suite `scripts/setup/tests/test_windows_environment_config.py` e il parsing sintattico di `scripts/setup/update-environment.ps1` tramite il parser PowerShell. La copertura comprende lettura `project.json`, selezione delle sezioni Windows/shared, rifiuto di configurazioni incomplete, CLI `-c FILE` e contratto di integrazione PowerShell. Non esegue la task 30, non installa toolchain e non verifica il comportamento runtime di winget, Visual Studio Installer, Marketplace o Playwright. Esito PR #53: **14/14 test PASS**, `py_compile` PASS e parsing PowerShell PASS (GitHub Actions run `52165574611`).

## Baseline registrate

- **22/12/2026 — suite aggregata Windows desktop:** eseguito `python scripts/test/test-suite.py --target windows-desktop`. **Esito: PASS=6, FAIL=0, BLOCKED=0, SKIP=1.** Sono riusciti manifest Cargo, formattazione Rust, test Rust, Native check, UI E2E Native Desktop Slint e Web E2E Playwright. La fase di test Rust ha superato 52 test complessivi: 24 `ciao-core`, 24 Native e 4 i18n. L'E2E Native Desktop ha superato tutti i 7 scenari; Web Playwright ha superato tutti i 15 controlli. L'unico SKIP riguarda il controllo della sintassi shell, non eseguito perché Bash non è disponibile nell'ambiente Windows. Report aggregato: `build/windows/test-reports/test-suite-target-windows-desktop.json`. L'output non identifica lo SHA del commit testato: non viene quindi attribuito un commit a questa esecuzione.

- **21/12/2026:** task `22 CONTROL - Verifica test e check Rust`: 84/84 test superati su Windows (24 `ciao-core`, 24 `ciao-gui-native`, 36 `ciao-gui-web-server`); doc-test 0, nessun errore. `cargo check --locked -p ciao-gui-native` completato senza errori o avvisi riportati. Le fasi hanno riutilizzato gli artefatti già compilati.
- **21/12/2026:** task `20 CONTROL - Test ciao-core`: 24/24 test superati su Windows (`cargo test --locked -p ciao-core`); doc-test 0, nessun errore. Compilazione completata in 37,09 secondi.
- **21/12/2026:** task `24 CONTROL - Test Cloud Native`: 24/24 test superati su Windows (`cargo test --locked -p ciao-gui-native`); doc-test 0, nessun errore. Compilazione completata in 4m 05s.
- **21/12/2026:** task `25 CONTROL - Test Cloud Web`: 36/36 test superati su Windows (`cargo test --locked -p ciao-gui-web-server`); doc-test non riportati nell'output. Compilazione completata in 1m 16s; test eseguiti in 0,04s.
- **21/12/2026:** task `21 CONTROL - Check Native`: `cargo check --locked -p ciao-gui-native` completato senza errori o avvisi riportati; durata 2m 04s.
- **21/12/2026:** 38 test Rust superati e check Native riuscito (baseline riportata nel registro operativo).
- **21/12/2026:** task `30 UPDATE - Verifica e aggiorna ambiente`: verifica iniziale e finale con 21 OK, 0 avvisi e 0 errori; durata inferiore a un minuto.
- Il controllo ambiente non è un test funzionale UI né una verifica E2E.
- DISM `/ScanHealth` ha riportato «L'archivio dei componenti è ripristinabile» pur terminando con codice 0; non è stata eseguita una riparazione. SFC `/verifyonly` non ha rilevato violazioni.

Non interpretare il controllo ambiente o i test Rust come certificazione completa dell'applicazione. Gli E2E Native Desktop Slint e Web Playwright sono inclusi nella suite aggregata `windows-desktop` e nella task VS Code. La suite aggregata Windows del 2026-12-22 è stata effettivamente eseguita e ha restituito PASS=6, FAIL=0, BLOCKED=0, SKIP=1; il solo SKIP riguarda il controllo della sintassi shell, non disponibile nell'ambiente Windows.
