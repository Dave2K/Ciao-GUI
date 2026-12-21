# Testing — Windows desktop

**Host:** VM Windows. **Target:** Native desktop.

## Comandi

Usare gli step `manifest`, `format`, `native-tests` e `native-check` quando pertinenti. La UI Native desktop, il launcher e il comportamento Web devono essere verificati anche su Windows: i PASS ottenuti su Kubuntu sono baseline di riferimento, non PASS Windows. È aperta l'attività di allineamento della copertura UI Linux su Windows: portare/eseguire l'E2E Native Desktop Slint (`native-ui-e2e`) e l'E2E Web Playwright (`web-e2e`), adattando harness e prerequisiti al sistema Windows. Integrare entrambi gli scenari nella suite `windows-desktop` e nella relativa task VS Code, quando l'automazione sarà compatibile. Fino ad allora non considerarli coperti.

Comando aggregato: `python scripts/test/test-suite.py --target windows-desktop`. Per una verifica circoscritta usare `--step <nome>`; il comando aggregato può ripetere test già superati.

La preparazione Windows tramite task 30 installa e verifica Python, Playwright e Chromium per predisporre l'ambiente browser. I controlli di questi prerequisiti sono integrati nello script PowerShell di aggiornamento e vengono eseguiti all'inizio e al termine. Questo non abilita ancora `web-e2e` su Windows: lo script e la suite attualmente lo limitano a Linux. L'adattamento del processo di avvio/arresto del server e l'integrazione nello scenario `windows-desktop` restano necessari. L'E2E Native Slint usa a sua volta un harness attualmente limitato a Linux/Android e non diventa eseguibile su Windows per effetto dell'installazione di Playwright.

## Baseline registrate

- **21/12/2026:** task `22 CONTROL - Verifica test e check Rust`: 84/84 test superati su Windows (24 `ciao-core`, 24 `ciao-gui-native`, 36 `ciao-gui-web-server`); doc-test 0, nessun errore. `cargo check --locked -p ciao-gui-native` completato senza errori o avvisi riportati. Le fasi hanno riutilizzato gli artefatti già compilati.
- **21/12/2026:** task `20 CONTROL - Test ciao-core`: 24/24 test superati su Windows (`cargo test --locked -p ciao-core`); doc-test 0, nessun errore. Compilazione completata in 37,09 secondi.
- **21/12/2026:** task `24 CONTROL - Test Cloud Native`: 24/24 test superati su Windows (`cargo test --locked -p ciao-gui-native`); doc-test 0, nessun errore. Compilazione completata in 4m 05s.
- **21/12/2026:** task `25 CONTROL - Test Cloud Web`: 36/36 test superati su Windows (`cargo test --locked -p ciao-gui-web-server`); doc-test non riportati nell'output. Compilazione completata in 1m 16s; test eseguiti in 0,04s.
- **21/12/2026:** task `21 CONTROL - Check Native`: `cargo check --locked -p ciao-gui-native` completato senza errori o avvisi riportati; durata 2m 04s.
- **21/12/2026:** 38 test Rust superati e check Native riuscito (baseline riportata nel registro operativo).
- **21/12/2026:** task `30 UPDATE - Verifica e aggiorna ambiente`: verifica iniziale e finale con 21 OK, 0 avvisi e 0 errori; durata inferiore a un minuto.
- Il controllo ambiente non è un test funzionale UI né una verifica E2E.
- DISM `/ScanHealth` ha riportato «L'archivio dei componenti è ripristinabile» pur terminando con codice 0; non è stata eseguita una riparazione. SFC `/verifyonly` non ha rilevato violazioni.

Non interpretare il controllo ambiente o i test Rust come certificazione completa dell'applicazione. La copertura UI Native e Web su Windows resta da allineare e verificare.
