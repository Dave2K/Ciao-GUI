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

## Gestione del ciclo di vita AVD e app

Per avviare e chiudere in modo controllato l'AVD e l'app installata, usare lo script multipiattaforma:

```bash
python3 scripts/android/emulator-lifecycle.py
```

Lo script stampa a video, con numerazione da 01 a 19, ogni passaggio. Prima di interagire con l'interfaccia verifica tramite `dumpsys activity recents` se `APP_PACKAGE` è presente tra le attività recenti. Se non è presente, salta integralmente la procedura iniziale Home/Recenti/swipe/verifica, senza inviare tasti all'interfaccia, e prosegue direttamente con l'avvio previsto dal test. Se è presente, torna alla Home, individua la scheda in Recenti, la chiude tramite swipe e verifica la rimozione. Se il controllo ADB fallisce o non restituisce dati, interrompe la procedura con una diagnostica: non interpreta l'errore come app assente. Successivamente avvia l'app, verifica che sia in primo piano e, al termine dell'attesa, esegue la chiusura finale da Recenti con verifica della rimozione. Tutte le attese programmate usano `WAIT_TIME`; le verifiche usano `TIMEOUT` e, in caso di scadenza, mostrano l'ultima diagnostica disponibile. Non viene usato `force-stop`.

Variabili configurabili tramite ambiente:

| Variabile | Predefinito | Significato |
|---|---|---|
| `APP_NAME` | `Ciao-GUI` | Nome visuale usato nei messaggi e per individuare la scheda Recenti |
| `APP_PACKAGE` | `com.dave2k.ciaogui` | Package Android da verificare e avviare |
| `AVD_NAME` | `Medium_Phone_API_37.0` | AVD da riutilizzare o avviare |
| `TIMEOUT` | `10` | Timeout in secondi per ciascuna verifica |
| `WAIT_TIME` | `5` | Durata in secondi delle attese programmate |
| `ANDROID_HOME` / `ANDROID_SDK_ROOT` | rilevamento automatico | Directory dell'Android SDK |
| `ADB` / `EMULATOR` | SDK individuato o PATH | Percorsi alternativi degli eseguibili |

Lo script usa soltanto la libreria standard di Python. Il rilevamento automatico dell'SDK considera i percorsi convenzionali di Linux, Windows e macOS.

## Esiti documentati

- **21/12/2026 — logging:** step `native-logging` superato su Kubuntu; build Android Debug x86_64 installata e avviata su AVD `Medium_Phone_API_37.0`. Logcat ha mostrato inizializzazione dell'app e della finestra principale. Non è un test UI E2E.
- **21/12/2026 — UI probe:** esito `BLOCKED`, nessun dispositivo ADB autorizzato; vedere [UI probe](ui-probe.md).
- **22/12/2026 — UI E2E Android:** build Debug e installazione APK riuscite su AVD `Medium_Phone_API_37.0` (x86_64); tutti gli scenari UI e la persistenza superati (`PASS=1`, `FAIL=0`, `BLOCKED=0`). Il flusso di test avvia l'istanza con MCP Slint e gestisce tutte le chiusure, inclusa quella iniziale, i riavvii interni e l'uscita finale, tramite la voce UI **Esci**. Il launcher non esegue un preflight sull'istanza preesistente: una build ordinaria non espone MCP, quindi il test non tenta di collegarsi a un'istanza precedente. I riavvii successivi sono gestiti dal runner E2E; il port forwarding viene rimosso al termine.

Preferire AVD; i dispositivi fisici non sono vietati ma non sostituiscono automaticamente il test prioritario su AVD. Gli scenari funzionali Native condivisi con Desktop (navigazione, Indovinello, To Do/CRUD e persistenza) sono il riferimento per allineare la copertura mobile; mantenere l'esecuzione Android distinta da Linux Desktop e pianificare analoghi adattamenti per iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — comandi e stato Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-22 — registrato l'esito UI E2E Android su AVD e il cleanup automatico dell'app.
