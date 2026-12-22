# Orchestratore build e test Android

## Scopo e stato

La pipeline Python coordina lifecycle Android, build, installazione, avvio, test funzionale e cleanup. È generica: non contiene verifiche funzionali specifiche di Ciao-GUI.

**Stato corrente:** implementati l'orchestratore, il test d'integrazione Android Settings e la separazione dei tre file di configurazione. Il runtime `installed_app` con Android Settings è stato verificato con esito PASS completo su AVD Phone in Kubuntu. Su AVD Tablet preflight, avvio e test funzionale sono PASS, ma il cleanup è fallito perché il gesto Recenti non teneva conto della rotazione del display; è stata applicata una correzione basata sui bounds UIAutomator, ancora da verificare a runtime. La suite automatica dell'orchestratore e la pipeline completa Ciao-GUI restano NON ESEGUITE. Il launcher Bash resta disponibile fino alla verifica di parità della pipeline Python.

## Componenti e responsabilità

| Componente | Responsabilità | Configurazione |
|---|---|---|
| `tools/android/emulator-lifecycle.py` | SDK/ADB, selezione e avvio AVD, boot, stato app, chiusura app e spegnimento AVD | `tools/android/params.json` |
| `tools/android/android-build.py` | ABI, toolchain, Cargo, JNI, Gradle e produzione APK | `tools/android/build/params.json` |
| `tools/android/app-test-runner/app-test-runner.py` | Coordinamento delle fasi, report e cleanup garantito | `tools/android/app-test-runner/params.json` |
| Test funzionali | Verifica del comportamento specifico dell'app; non gestiscono AVD, build o installazione | Ricevono `--serial` e il contesto tramite ambiente |

Ogni componente ha un proprio `params.example.json`. La separazione delle cartelle di configurazione è necessaria perché i tre strumenti hanno schemi diversi e non devono condividere lo stesso `params.json`.

### Lifecycle

Il lifecycle è riutilizzato dall'orchestratore tramite `-path`, con JSON temporanei specifici per preparazione, avvio e cleanup. Il seriale selezionato viene incluso nella diagnostica già prima dell'attesa del boot, così l'orchestratore può tentare il cleanup anche se il completamento del boot va in timeout.

Documentazione: [emulator-lifecycle.md](emulator-lifecycle.md).

### Builder

Il builder riceve un seriale ADB già pronto e non avvia né spegne AVD, non installa APK e non avvia app. Il suo JSON predefinito è separato in `tools/android/build/params.json`; il modello è `tools/android/build/params.example.json`. La build non scarica o aggiorna la toolchain: la preparazione resta responsabilità della task UPDATE.

La build Debug reale già eseguita su Kubuntu ha prodotto `build/android/artifacts/apk/app-debug.apk` con AVD Phone, ABI x86_64, JDK 17, NDK 30.0.16248370 e Gradle 9.3.1. Questa evidenza certifica la build del builder in quella configurazione, non l'orchestratore.

## Configurazione dell'orchestratore

Percorso modello: `tools/android/app-test-runner/params.example.json`.

Avvio dalla root della repository:

    python3 tools/android/app-test-runner/app-test-runner.py

Configurazione alternativa:

    python3 tools/android/app-test-runner/app-test-runner.py -path /percorso/params.json

L'unico argomento CLI ammesso è `-path FILE`. Tutti i parametri operativi sono obbligatori nel JSON. Non sono ammessi prompt, override CLI o parametri operativi da variabili d'ambiente. Le variabili d'ambiente tecniche possono essere usate per individuare SDK e ADB.

| Chiave | Tipo | Significato |
|---|---|---|
| `mode` | stringa | `pipeline`, `existing_apk`, `installed_app`, `lifecycle_only` |
| `app_name`, `app_package` | stringhe | Nome e package Android |
| `avd_name` | stringa | AVD da avviare se non è indicato un seriale |
| `serial` | stringa/null | Dispositivo esplicito; null seleziona l'AVD per nome |
| `profile` | stringa | `Debug` o `Release` |
| `apk_path` | stringa/null | APK esistente, obbligatorio solo per `existing_apk` |
| `test_script` | stringa/null | Script funzionale relativo alla root; obbligatorio salvo `lifecycle_only` |
| `test_args` | array di stringhe | Argomenti specifici del test funzionale |
| `adb_timeout` | numero | Timeout dei comandi ADB |
| `boot_timeout` | numero | Timeout collegamento e avvio Android |
| `build_timeout` | numero | Timeout build Cargo/Gradle |
| `install_timeout` | numero | Timeout installazione APK |
| `app_timeout` | numero | Timeout avvio e verifica app |
| `test_timeout` | numero | Timeout test funzionale |
| `cleanup_timeout` | numero | Timeout cleanup |
| `wait_time` | numero | Attesa programmata dopo l'avvio |
| `keep_app_open` | booleano | Mantiene aperta l'app; richiede anche keep_emulator_open |
| `keep_emulator_open` | booleano | Non spegne l'AVD al cleanup |
| `dry_run`, `verbose` | booleani | Anteprima senza operazioni e diagnostica dettagliata |

Tutti i timeout devono essere positivi; `wait_time` può essere zero. Il seriale può essere null o una stringa non vuota. I tipi booleani sono rigorosi.

## Modalità operative

- **pipeline:** lifecycle, build APK, installazione, avvio, test funzionale e cleanup.
- **existing_apk:** lifecycle, installazione dell'APK indicato, avvio, test e cleanup.
- **installed_app:** usa un'app già installata, la avvia, esegue il test e applica il cleanup. È la modalità della prima prova d'integrazione con Android Settings.
- **lifecycle_only:** verifica preparazione e disponibilità del dispositivo senza avviare l'app o un test funzionale.

Le fasi saltate vengono riportate esplicitamente come `SKIP`. La modalità `dry_run` mostra il piano e produce un report senza eseguire operazioni ADB.

## Test funzionali

Gli script funzionali:
- ricevono il seriale selezionato tramite `--serial`;
- ricevono `ADB`, package, nome app, APK e profilo tramite variabili d'ambiente dedicate;
- verificano soltanto il comportamento applicativo di propria competenza;
- non avviano né spengono emulatori;
- non compilano né installano APK;
- restituiscono un codice di uscita affidabile.

Il primo test è `tools/android/app-test-runner/test_android_settings.py`: verifica che il package Android Settings sia installato e che la sua Activity sia in primo piano. Non modifica né reinstalla l'app di sistema.

Per la pipeline Ciao-GUI è disponibile `scripts/test/test-android-smoke.py`, che accetta `--serial` e usa il package ricevuto dall'orchestratore.

## Sequenza e cleanup

1. Carica e valida integralmente il JSON prima di avviare processi.
2. Invoca il lifecycle in modalità `none` per selezionare/avviare l'AVD e attenderne il boot.
3. Per `pipeline`, invoca il builder con il seriale selezionato e il JSON specifico del builder.
4. Per `existing_apk`, verifica il file APK configurato.
5. Installa l'APK quando previsto.
6. Invoca il lifecycle per avviare l'app e verificarne l'apertura.
7. Esegue lo script funzionale selezionato.
8. Nel blocco `finally`, invoca il lifecycle per chiudere l'app e spegnere l'AVD secondo i parametri.

Il cleanup viene tentato dopo ogni errore successivo alla selezione del seriale, inclusi errori di build, installazione, avvio e test. Se il boot va in timeout dopo che il seriale è stato rilevato, viene tentato ugualmente. Un errore di cleanup resta distinto dall'errore primario e non trasforma un test fallito in PASS. Se il dispositivo non è mai comparso su ADB, non esiste ancora un seriale su cui effettuare il cleanup.

## Report ed esiti

Il report JSON viene salvato in `build/android/test-reports/` e distingue:
- lifecycle/preparazione ADB e AVD;
- build;
- installazione;
- avvio app;
- test funzionale;
- cleanup;
- errore primario e errore cleanup;
- durata, host, seriale, modalità e profilo.

Codice di uscita 0 indica pipeline completata; 1 indica errore operativo o cleanup fallito. `DRY_RUN` è un esito distinto dalla pipeline reale.

## Test automatici e piano di verifica

Le suite non richiedono un AVD:

    python3 tools/android/test_emulator_lifecycle.py
    python3 tools/android/test_android_build.py
    python3 tools/android/app-test-runner/test_app_test_runner.py

Le suite del lifecycle e dell'orchestratore verificano configurazione e primitive isolate; non sostituiscono le prove runtime.

Sequenza di verifica:
1. eseguire le suite aggiornate lifecycle, builder e orchestratore su Kubuntu;
2. ripetere `installed_app` con Android Settings su AVD Tablet dopo la correzione delle coordinate Recenti;
3. provare `pipeline` con Ciao-GUI: build Debug, installazione, avvio, smoke test e cleanup;
4. registrare separatamente eventuali prove su dispositivo fisico;
5. solo dopo la parità funzionale, aggiornare task e launcher per usare la pipeline Python al posto del launcher Bash.

**Esiti runtime 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0`:** modalità `installed_app`, seriale `emulator-5554`; preflight PASS, launch PASS, test `test_android_settings.py` PASS, cleanup PASS. La chiusura app ha riconosciuto la scheda Recenti e verificato `in_recents=false`, `foreground=false`, `process_running=false`; l'AVD è stato spento e la chiusura confermata. Report `build/android/test-reports/app-test-runner-20261222-215838.json`, durata 34,58 s, risultato `SUCCESS`.

**Esiti runtime 22/12/2026 — Kubuntu, AVD Tablet `Small_Tablet`:** preflight ADB/AVD PASS; avvio `com.android.settings` PASS; test `test_android_settings.py` PASS; cleanup FAIL. Il gesto Recenti non ha aperto la schermata. Diagnostica: `wm size=Physical size: 1920x1200`, `mRotation=3`, snapshot/task in coordinate 1200x1920. Report `build/android/test-reports/app-test-runner-20261222-221322.json`, durata 14,01 s, risultato `FAIL`. L'AVD non risulta spento dal report perché il cleanup si è interrotto prima dello spegnimento. La correzione del lifecycle usa ora i bounds UIAutomator della UI ruotata per calcolare il gesto; runtime Tablet da ripetere.

**Stato test orchestratore:** suite automatica di 14 test NON ESEGUITA; runtime `installed_app` Settings su Phone PASS; runtime Settings su Tablet FAIL al cleanup, correzione applicata ma non verificata; pipeline completa Ciao-GUI NON ESEGUITA.
