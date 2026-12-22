# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Prerequisiti

La task 30 UPDATE su Kubuntu prepara e verifica la toolchain Android completa, inclusi Emulator, System Image per l'AVD, ADB, NDK, JDK, Gradle e target Rust. UPDATE non esegue i test UI: prepara gli strumenti necessari; gli step qui sotto verificano l'applicazione.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry token; nessuna chiamata Google reale |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Flusso UI Native Slint su AVD |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Avvio e sopravvivenza del processo installato |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Diagnostica identificatori e controlli esposti |
| Logging | `python3 scripts/test/test-suite.py --step native-logging` | Logger Native e sink Logcat |

Lo smoke test non sostituisce l'E2E; la probe è diagnostica, non certificazione funzionale.

## Gestione del ciclo di vita Android

Lo strumento generico multipiattaforma è documentato in [tools/android/emulator-lifecycle.md](../../../tools/android/emulator-lifecycle.md). Gestisce AVD e dispositivi fisici tramite ADB, con selezione esplicita del dispositivo, timeout distinti, modalità applicazione e diagnostica strutturata.

Esecuzione predefinita:

    python3 tools/android/emulator-lifecycle.py

Selezione AVD e tempi:

    python3 tools/android/emulator-lifecycle.py --avd-name "Medium_Phone_API_37.0" --boot-timeout 90 --app-timeout 25

Selezione di un dispositivo ADB:

    python3 tools/android/emulator-lifecycle.py --serial emulator-5554

Modalità applicazione:

| Modalità | Comportamento |
|---|---|
| restart | Chiude l'eventuale istanza e avvia nuovamente l'app; la lascia aperta. |
| start | Avvia l'app senza chiusura preventiva; la lascia aperta. |
| keep | Conserva l'istanza esistente oppure avvia l'app se assente. |
| stop | Chiude l'app e verifica che non sia più presente/in esecuzione. |
| none | Non interroga né modifica lo stato dell'app. |

Esempio:

    python3 tools/android/emulator-lifecycle.py --app-name "Nome app" --app-package "com.example.app" --app-mode restart --keep-emulator-open

Altre opzioni:

- --avd-name NOME seleziona l'AVD.
- --serial SERIAL seleziona un dispositivo specifico, anche fisico.
- --adb-timeout, --boot-timeout e --app-timeout configurano separatamente i timeout.
- --wait-time configura le attese programmate.
- --config FILE carica una configurazione JSON.
- --dry-run mostra il piano senza eseguire operazioni.
- --verbose abilita i dettagli diagnostici.
- --keep-emulator-open evita lo spegnimento dell'AVD; --close-emulator forza lo spegnimento e prevale sulla configurazione JSON.

La configurazione segue la precedenza: valori predefiniti, file JSON, variabili d'ambiente e infine opzioni CLI. Le variabili disponibili comprendono APP_NAME, APP_PACKAGE, AVD_NAME, ANDROID_SERIAL, APP_MODE, TIMEOUT, ADB_TIMEOUT, BOOT_TIMEOUT, APP_TIMEOUT e WAIT_TIME.

La diagnostica distingue scheda tra Recenti, Activity in primo piano e processo effettivamente in esecuzione. Al termine viene stampato DIAGNOSTICA_FINALE in JSON, con dispositivo selezionato, modalità, stato app e fase dell'eventuale errore. I codici di uscita documentati sono 0 (successo/dry-run), 1 (errore operativo) e 2 (argomenti CLI non validi).

## Test dello strumento Android lifecycle

La suite dello strumento generico è separata dai test funzionali dell'app Ciao-GUI e non richiede un AVD:

    python3 tools/android/test_emulator_lifecycle.py

Usa la libreria standard Python e risposte ADB/Android simulate. Comprende 34 casi per help CLI, configurazione JSON/ambiente/CLI, rilevamento SDK e strumenti, selezione AVD e seriale fisico, modalità app, parsing Recenti/Activity, diagnostica, timeout, dry-run, avvio/arresto AVD e gestione degli errori. Non modifica dispositivi reali.

Questi test verificano la logica del programma, non certificano l'effettiva compatibilità con ADB, UIAutomator o le gesture Android. Per completare la verifica serve una prova d'integrazione su AVD; il dispositivo fisico può essere usato come controllo aggiuntivo. Il comando help è:

    python3 tools/android/emulator-lifecycle.py --help

## Esiti documentati

- **21/12/2026 — logging:** step `native-logging` superato su Kubuntu; build Android Debug x86_64 installata e avviata su AVD `Medium_Phone_API_37.0`. Logcat ha mostrato inizializzazione dell'app e della finestra principale. Non è un test UI E2E.
- **21/12/2026 — UI probe:** esito `BLOCKED`, nessun dispositivo ADB autorizzato; vedere [UI probe](ui-probe.md).
- **22/12/2026 — UI E2E Android:** build Debug e installazione APK riuscite su AVD `Medium_Phone_API_37.0` (x86_64); tutti gli scenari UI e la persistenza superati (`PASS=1`, `FAIL=0`, `BLOCKED=0`). Il flusso di test avvia l'istanza con MCP Slint e gestisce tutte le chiusure, inclusa quella iniziale, i riavvii interni e l'uscita finale, tramite la voce UI **Esci**. Il launcher non esegue un preflight sull'istanza preesistente: una build ordinaria non espone MCP, quindi il test non tenta di collegarsi a un'istanza precedente. I riavvii successivi sono gestiti dal runner E2E; il port forwarding viene rimosso al termine.

Preferire AVD; i dispositivi fisici non sono vietati ma non sostituiscono automaticamente il test prioritario su AVD. Gli scenari funzionali Native condivisi con Desktop (navigazione, Indovinello, To Do/CRUD e persistenza) sono il riferimento per allineare la copertura mobile; mantenere l'esecuzione Android distinta da Linux Desktop e pianificare analoghi adattamenti per iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — comandi e stato Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-22 — documentati i parametri CLI indipendenti per lasciare aperti l'emulatore e/o l'app al termine.
