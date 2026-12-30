# Gestione ciclo di vita Android

Documentazione dell'utility Android configurabile emulator-lifecycle.py. Il rilevamento dei percorsi SDK include convenzioni Linux, Windows e macOS; la compatibilità runtime va certificata separatamente per host.

## Scopo

Gestisce tramite Android SDK e ADB un dispositivo Android (AVD o dispositivo fisico) e il ciclo di vita di un'app configurabile. Il chiamante può indicare il dispositivo del singolo run con `--avd-name NOME` oppure `--serial SERIALE`; in assenza di entrambi, il selettore riusa automaticamente l'unico AVD già pronto. Se sono pronti più AVD, mostra nel terminale la scelta limitata a quelli attivi. Se non ne è pronto nessuno, seleziona automaticamente l'unico profilo installato oppure, se i profili sono più di uno, chiede quale avviare. Il lifecycle avvia l'AVD selezionato e ne attende il boot. Un seriale esplicito può identificare un AVD oppure un dispositivo fisico; gli AVD vengono convalidati rispetto ai profili installati. Il rilevamento SDK considera i percorsi convenzionali per Linux, Windows e macOS, ma la compatibilità runtime va verificata separatamente su ciascun host.

Il lifecycle è configurabile e riutilizzabile, ma il repository fornisce valori di esempio Ciao-GUI per nome e package. Un altro progetto deve fornire i propri valori nella sezione `execution.tools.android.lifecycle`; non deve fare affidamento sui fallback presenti nel codice.

## Configurazione obbligatoria

I parametri persistenti risiedono in `project.json` → `execution.tools.android.lifecycle` e vengono validati prima di qualsiasi operazione esterna. Il dispositivo della singola esecuzione non è configurazione di progetto: si passa tramite `--serial SERIALE` oppure `--avd-name NOME`, mutuamente esclusivi. I test possono fornire un `project-test.json` completo tramite `-c FILE`.

Avvio dalla root della repository:

    python3 tools/android/emulator-lifecycle.py

Per usare un JSON alternativo:

    python3 tools/android/emulator-lifecycle.py -c /percorso/project-test.json

L'opzione comune `-c FILE` seleziona un `project.json` alternativo; `--help` è gestito da argparse. `--avd-name NOME` seleziona un AVD per questa esecuzione; `--serial SERIALE` seleziona un dispositivo ADB già identificato (AVD o fisico). I due argomenti sono mutuamente esclusivi. Se entrambi sono omessi, la selezione segue la regola condivisa: unico AVD attivo → riuso automatico; più AVD attivi → scelta tra quelli attivi; nessun AVD attivo → unico profilo installato selezionato automaticamente oppure scelta tra più profili installati.

### Schema

| Chiave | Tipo | Obbligatoria | Vincolo |
|---|---|---:|---|
| app_name | stringa | sì | Non vuota; nome visuale usato nei messaggi e in Recenti |
| app_package | stringa | sì | Non vuota; package Android da verificare e avviare |
| app_mode | stringa | sì | restart, start, keep, stop oppure none |
| emulator_policy | stringa | sì | `keep_open`: lascia acceso l'AVD; `close_after`: spegne l'AVD anche se era già acceso all'ingresso. La policy runner `restore_initial` non è ammessa qui: viene risolta dall'orchestratore |
| dry_run | booleano | sì | Mostra il piano senza eseguire operazioni ADB o UI |
| verbose | booleano | sì | Mostra comandi e dettagli diagnostici |

Esempio completo:

    {
      "app_name": "Ciao-GUI",
      "app_package": "com.dave2k.ciaogui",
      "app_mode": "restart",
      "emulator_policy": "keep_open",
      "dry_run": false,
      "verbose": false
    }

La validazione rifiuta file mancanti o malformati, chiavi duplicate o sconosciute, parametri mancanti e tipi errati. La configurazione viene validata integralmente prima di individuare SDK o avviare processi.

**Semantica delle attese:** il lifecycle non applica timeout automatici ai comandi ADB o alle verifiche di stato. Le attese di connessione, boot, foreground, scomparsa PID, scheda Recenti e shutdown continuano fino alla condizione richiesta. Ogni comando controlla l'exit code e le postcondizioni disponibili vengono verificate leggendo lo stato Android. Gli intervalli di polling sono soltanto cadenze di ricontrollo, non durate massime. `Ctrl+C` interrompe manualmente il comando ADB attivo e attiva il cleanup di emergenza previsto dalla policy AVD; il processo termina con codice 130.

## Variabili d'ambiente tecniche

Le variabili operative non vengono lette dall'ambiente. Restano ammesse soltanto le informazioni necessarie a individuare strumenti e SDK installati:

- ANDROID_HOME e ANDROID_SDK_ROOT: percorsi candidati per Android SDK;
- ADB ed EMULATOR: percorsi alternativi degli eseguibili.

Se non sono impostate, SDK, ADB ed Emulator vengono cercati nei percorsi convenzionali e nel PATH. Queste variabili non sostituiscono i parametri in `project.json`.

## Modalità applicazione

- restart: chiude l'eventuale istanza presente e avvia nuovamente l'app; al termine la lascia aperta.
- start: avvia l'app senza chiudere preventivamente un'eventuale istanza.
- keep: conserva l'istanza già presente o in esecuzione; se non esiste, la avvia.
- stop: esegue sempre `am force-stop` sul package, rimuove poi la scheda dell'app dai Recenti quando presente e verifica che non abbia più una scheda visibile, non sia in primo piano e non abbia un processo attivo. La rimozione della scheda non è considerata sufficiente a terminare il processo. La primitive ADB condivisa `tools/android/app_process.py` consente anche a runner, smoke e probe di arrestare il package e verificare la scomparsa del PID prima di un nuovo avvio. Le task che Android conserva soltanto in `mHiddenTasks` non sono schede visibili e non impediscono il cleanup.
- none: non interroga e non modifica lo stato dell'app.

La diagnosi distingue scheda visibile tra Recenti, Activity in primo piano, processo in esecuzione e PID. Nel parsing di `dumpsys activity recents`, le righe `mHiddenTasks` vengono escluse: Android può conservarvi task già rimosse dalla schermata Recenti, senza che siano ancora schede visibili. La presenza tra Recenti non viene considerata prova sufficiente che il processo sia attivo. Per aprire Recenti usa un gesto di navigazione dal bordo inferiore con `motionevent DOWN/MOVE/UP`, dimensionato sulle coordinate effettive della gerarchia UIAutomator (che tengono conto della rotazione del display; `wm size` può esporre l'orientamento fisico naturale), e verifica la presenza del contenitore `overview_panel` prima di cercare la scheda. Il riconoscimento supporta le schede Pixel Launcher `task_view_single`: confronta il nome configurato con le etichette accessibili discendenti dello snapshot, ignorando maiuscole, accenti e il suffisso descrittivo `Android`. La chiusura resta uno swipe verso l'alto sulla scheda identificata; se Recenti non viene aperto o la scheda non corrisponde al nome richiesto, la procedura fallisce senza chiudere un'altra app.

## Segnale di conferma della rimozione in Launcher3

Launcher3 non invia una notifica Android di sistema né un callback ADB quando l'utente scarta una scheda. Nel percorso di dismiss riuscito, `RecentsView.onEnd(success)` esegue due operazioni distinte:

1. avvia la rimozione del task tramite `removeTaskInternal()`;
2. chiama `announceForAccessibility(getResources().getString(R.string.task_view_closed))`.

La seconda operazione genera un evento di accessibilità `TYPE_ANNOUNCEMENT`. Il testo è localizzato: nella risorsa inglese è **"Task Closed"**, in quella italiana **"Attività chiusa"**. Questo è il messaggio standard di conferma della chiusura della scheda cercato per il cleanup. Non contiene il package né il task ID: il chiamante deve già sapere quale scheda sta rimuovendo e correlare l'annuncio alla propria azione.

**Come intercettarlo:** il comando UiAutomator `uiautomator events` apre una sessione `UiAutomation` e stampa gli eventi di accessibilità ricevuti. È quindi il percorso tecnico da verificare per acquisire `TYPE_ANNOUNCEMENT` e il testo `Task Closed` / `Attività chiusa` dal dispositivo AVD. La documentazione AOSP del comando conferma che resta in ascolto degli eventi fino all'interruzione. Non è ancora stata eseguita una prova sul profilo AVD API 37 usato da Ciao-GUI; la disponibilità effettiva e l'interazione con gli altri comandi UiAutomator restano da verificare su quell'ambiente.

**Evento diverso, non sostitutivo:** `TAPL_DISMISS_ANIMATION_ENDS` è un evento custom del protocollo Launcher3 per UI Automation, inviato al termine dell'animazione. È condizionato al test harness e all'AccessibilityManager abilitato; non è il messaggio standard di conferma della rimozione e non va usato al posto di `task_view_closed`.

**Stato dell'implementazione Ciao-GUI:** `emulator-lifecycle.py` non acquisisce attualmente l'annuncio `task_view_closed`. Dopo lo swipe, controlla la gerarchia UIAutomator fino a rilevare la scheda assente. Il blocco osservato nel cleanup è coerente con l'assenza di un consumatore dell'annuncio: lo script resta nel controllo dello stato invece di ricevere il segnale di conferma richiesto. Non sono stati introdotti timeout.

Riferimenti AOSP:
- [RecentsView — rimozione del task e annuncio task_view_closed](https://android.googlesource.com/platform/packages/apps/Launcher3/+/refs/heads/master/quickstep/src/com/android/quickstep/views/RecentsView.java)
- [Stringa inglese task_view_closed](https://android.googlesource.com/platform/packages/apps/Launcher3/+/refs/heads/master/quickstep/res/values/strings.xml)
- [Stringa italiana task_view_closed](https://android.googlesource.com/platform/packages/apps/Launcher3/+/refs/heads/master/quickstep/res/values-it/strings.xml)
- [UiAutomator EventsCommand — ascolto e stampa degli eventi di accessibilità](https://android.googlesource.com/platform/frameworks/testing/+/jb-mr2-release/uiautomator/cmds/uiautomator/src/com/android/commands/uiautomator/EventsCommand.java)
- [TestProtocol — evento distinto TAPL_DISMISS_ANIMATION_ENDS](https://android.googlesource.com/platform/packages/apps/Launcher3/+/refs/heads/master/tests/shared/com/android/launcher3/testing/shared/TestProtocol.java)
## Diagnostica ed esiti

Ogni esecuzione stampa DIAGNOSTICA_FINALE con un riepilogo JSON contenente risultato, dispositivo, modalità app, stato iniziale/finale e fase dell'errore. Con verbose=true vengono mostrati anche i comandi ADB eseguiti. Il seriale e il tipo di dispositivo vengono registrati non appena ADB conferma il collegamento, prima dell'attesa del boot completo: se il boot non si completa, l'orchestratore può comunque tentare il cleanup sul dispositivo già individuato.

Codici di uscita:

- 0: procedura completata oppure dry-run completato;
- 1: errore operativo;
- 2: argomento CLI non valido.

Gli errori ADB e le condizioni non confermate sono indicati esplicitamente nel messaggio e nella diagnostica finale, insieme all'ultima risposta disponibile. I dettagli diagnostici non devono contenere credenziali o token.

## Funzionamento

1. Carica `project.json` e valida la sezione `execution.tools.android.lifecycle`.
2. Individua Android SDK, ADB ed Emulator.
3. Avvia e verifica il server ADB.
4. Se il chiamante passa `--serial`, verifica il dispositivo indicato; con `--avd-name`, riutilizza l'AVD indicato se già acceso oppure lo avvia. Se entrambi sono omessi, riusa l'unico AVD attivo; con più AVD attivi chiede quale usare; senza AVD attivi seleziona automaticamente l'unico profilo installato oppure mostra la scelta tra più profili installati. L'avvio e il boot restano responsabilità del lifecycle.
5. Attende la connessione e il completamento del boot Android.
6. Verifica la disponibilità del dispositivo; il controllo QEMU viene eseguito soltanto per un AVD.
7. Applica la modalità applicazione selezionata e raccoglie la diagnostica dello stato. Il ritorno alla Home attende la perdita del foreground; la chiusura del processo attende la scomparsa del PID; dopo lo swipe attende la scomparsa della scheda Recenti. Ogni attesa continua fino alla conferma della condizione richiesta; `Ctrl+C` resta l'interruzione manuale.
8. Applica `emulator_policy` allo stato finale: `keep_open` lascia acceso l'AVD; `close_after` lo spegne anche se era già acceso prima dello script. La stessa policy viene applicata in caso di errore. I dispositivi fisici non vengono mai spenti. L'orchestratore mantiene l'AVD acceso durante preflight, build e test e applica la policy selezionata soltanto nel cleanup finale. La policy runner `restore_initial` non appartiene alla configurazione del lifecycle: l'orchestratore la risolve prima di invocarlo, usando `avd_started_by_runner` per passare `close_after` se ha avviato l'AVD oppure `keep_open` se lo ha trovato già attivo.

## Evidenza runtime storica della policy di ownership AVD — 24/12/2026

Su Linux, AVD `Medium_Phone_API_37.0`, l'utente ha eseguito due scenari tramite `app-test-runner.py` in modalità `lifecycle_only` con `APP_MODE=none`:

- **AVD già acceso all'ingresso:** runner `SUCCESS`, `avd_started_by_runner=false`; cleanup ha saltato lo shutdown e la verifica ADB ha confermato che l'AVD è rimasto acceso.
- **AVD spento all'ingresso:** runner `SUCCESS`, `avd_started_by_runner=true`; il runner ha avviato l'AVD e lo ha arrestato nel cleanup. La verifica ADB ha confermato la disconnessione.

**Esito: 2/2 scenari runtime PASS.** Commit del codice testato: `615b9db` (branch `da-sistemare`). Procedura: `app-test-runner.py`, modalità `lifecycle_only`, `APP_MODE=none`; evidenza: output di esecuzione Linux riportato dall'utente. La prova dimostra la conservazione dell'AVD preesistente e lo spegnimento dell'AVD avviato dal runner. È una verifica del solo lifecycle: non sono state eseguite build, installazione APK, avvio dell'app o prove funzionali/UI. La pipeline applicativa e il runtime UI E2E restano da verificare separatamente.

## Test automatici dello strumento

La suite `test_android_app_process.py` copre arresto forzato condiviso, attesa della scomparsa PID ed errori ADB; la suite `test_avd_selection.py` copre elenco, scelta interattiva, seriali e profili AVD installati; la suite `test_emulator_lifecycle.py` copre configurazione, primitive isolate e policy di stato finale AVD (`keep_open`, `close_after`, cleanup in caso di errore e divieto di spegnere dispositivi fisici). Verifica inoltre rilevamento SDK, comandi ADB, dry-run, schede Pixel Launcher e apertura verificata di Recenti. I test automatici non avviano ADB o emulatori e non modificano dispositivi Android. Su Linux, il 24/12/2026, la suite aggiornata ha superato **33/33 test**.

Esecuzione dalla root della repository:

    python3 tools/android/test_android_app_process.py
    python3 tools/android/test_avd_selection.py
    python3 tools/android/test_emulator_lifecycle.py

**Baseline 22/12/2026 — Linux:** la suite aveva superato **27/27 test** (`Ran 27 tests` / `OK`). **Verifica aggiornata 24/12/2026 — Linux:** dopo le modifiche alla precedente policy di ownership e al cleanup, la suite ha superato **33/33 test** (`Ran 33 tests` / `OK`). I test `test_hidden_task_is_not_reported_as_visible_in_recents` e `test_visible_task_is_reported_as_present_in_recents` verificano rispettivamente l'esclusione delle task nascoste e il riconoscimento di una task visibile usando il package configurato dal test. La suite è stata successivamente migrata al contratto `project.json` v2 e al selettore comune `-c`; i risultati storici citati qui si riferiscono alla versione precedente. La pipeline completa Ciao-GUI su AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`) ha restituito `SUCCESS`: preflight, build Cargo/Gradle Debug (ABI x86_64), installazione APK, avvio, smoke test, cleanup dell'app e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica cleanup: `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s.
