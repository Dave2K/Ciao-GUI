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

Lo script multipiattaforma gestisce il ciclo di vita dell'AVD e di un'app Android configurabile: verifica o avvia l'emulatore, controlla se l'app è già presente tra le attività recenti e, per impostazione predefinita, la chiude; quindi avvia l'app e ne verifica l'apertura. Per impostazione predefinita chiude anche l'app da Recenti e verifica la rimozione. I parametri `--leave-app-open`, `--keep-app-open-if-running` e `--keep-emulator-open` controllano separatamente il ciclo dell'app e dell'emulatore. La guida completa è in [tools/android/emulator-lifecycle.md](../../../tools/android/emulator-lifecycle.md).

Uso predefinito (chiude anche l'emulatore al termine):

```bash
python3 tools/android/emulator-lifecycle.py
```

Per lasciare l'emulatore acceso al termine, chiudendo comunque l'app:

```bash
python3 tools/android/emulator-lifecycle.py --keep-emulator-open
```

Per lasciare aperta l'app al termine, chiudendo comunque l'emulatore:

```bash
python3 tools/android/emulator-lifecycle.py --leave-app-open
```

Per lasciare aperti sia l'app sia l'emulatore:

```bash
python3 tools/android/emulator-lifecycle.py --keep-emulator-open --leave-app-open
```

Per conservare l'app senza chiuderla o riavviarla quando è già aperta:

```bash
python3 tools/android/emulator-lifecycle.py --keep-app-open-if-running
```

Parametri CLI:

| Parametro | Comportamento |
|---|---|
| `--app-name NOME` | Nome visuale dell'app, usato nei messaggi e per individuare la scheda Recenti. |
| `--app-package PACKAGE` | Package Android dell'app da identificare, verificare e avviare. |
| `--timeout SECONDI` | Timeout in secondi per ciascuna verifica (default 10). Deve essere maggiore di zero. |
| `--wait-time SECONDI` | Durata in secondi delle attese programmate (default 5). Può essere zero, ma non negativa. |
|---|---|
| `--keep-emulator-open` | Salta la chiusura e la verifica di chiusura dell'AVD. |
| `--keep-app-open-if-running` | Se l'app è già presente tra le attività recenti, la conserva senza chiuderla né riavviarla; se non è presente, esegue il ciclo ordinario. |
| `--leave-app-open` | Chiude un'eventuale istanza già aperta, avvia nuovamente l'app e la lascia in primo piano, saltando la chiusura finale. |

Lo script stampa a video, con numerazione da 01 a 19, ogni passaggio. Prima di interagire con l'interfaccia verifica tramite `dumpsys activity recents` se `APP_PACKAGE` è presente tra le attività recenti. Se `--keep-app-open-if-running` è attivo e l'app è già presente, la conserva senza chiuderla o riavviarla. Altrimenti, se non è presente, salta integralmente la procedura iniziale Home/Recenti/swipe/verifica, senza inviare tasti all'interfaccia; se è presente, torna alla Home, individua la scheda in Recenti, la chiude tramite swipe e verifica la rimozione. Se il controllo ADB fallisce o non restituisce dati, interrompe la procedura con una diagnostica: non interpreta l'errore come app assente. Successivamente avvia l'app e verifica che sia in primo piano. Con `--leave-app-open`, dopo l'eventuale chiusura iniziale e il nuovo avvio salta la chiusura finale e lascia l'app in primo piano. Con `--keep-app-open-if-running`, se l'app era già presente, evita anche il nuovo avvio e la lascia nello stato corrente. Tutte le attese programmate usano `WAIT_TIME`; le verifiche usano `TIMEOUT` e, in caso di scadenza, mostrano l'ultima diagnostica disponibile. Non viene usato `force-stop`.

Le opzioni CLI prevalgono sulle variabili d'ambiente omonime. Esempio per un'app diversa:

```bash
python3 tools/android/emulator-lifecycle.py \
  --app-name "Nome app" \
  --app-package "com.example.app" \
  --timeout 15 \
  --wait-time 3
```

Variabili configurabili tramite ambiente:

| Variabile | Predefinito | Significato |
|---|---|---|
| `APP_NAME` | `Ciao-GUI` | Nome visuale usato nei messaggi e per individuare la scheda Recenti; CLI `--app-name` |
| `APP_PACKAGE` | `com.dave2k.ciaogui` | Package Android da verificare e avviare; CLI `--app-package` |
| `AVD_NAME` | `Medium_Phone_API_37.0` | AVD da riutilizzare o avviare |
| `TIMEOUT` | `10` | Timeout in secondi per ciascuna verifica; CLI `--timeout` |
| `WAIT_TIME` | `5` | Durata in secondi delle attese programmate; CLI `--wait-time` |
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
- **Ultimo aggiornamento:** 2026-12-22 — documentati i parametri CLI indipendenti per lasciare aperti l'emulatore e/o l'app al termine.
