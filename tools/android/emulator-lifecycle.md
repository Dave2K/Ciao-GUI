# Gestione ciclo di vita Android

Documentazione dello strumento generico multipiattaforma emulator-lifecycle.py.

## Scopo

Gestisce tramite Android SDK e ADB un dispositivo Android (AVD o dispositivo fisico) e il ciclo di vita di un'app configurabile. Può selezionare un AVD per nome oppure un dispositivo tramite seriale ADB. Il rilevamento dell'SDK supporta Linux, Windows e macOS.

Lo strumento è autonomo e riutilizzabile: Ciao-GUI è soltanto il valore predefinito di app e package.

## Configurazione obbligatoria

Tutti i parametri operativi risiedono in tools/android/params.json. Il file deve contenere tutte le chiavi previste; non vengono applicati valori predefiniti a parametri mancanti. Il modello versionabile è tools/android/params.example.json.

Avvio dalla root della repository:

    python3 tools/android/emulator-lifecycle.py

Per usare un JSON alternativo:

    python3 tools/android/emulator-lifecycle.py -path /percorso/params.json

L'unico argomento CLI ammesso è -path FILE. Qualsiasi altra opzione, compreso --help, viene rifiutata. Questa pagina documenta parametri e comportamento.

### Schema

| Chiave | Tipo | Obbligatoria | Vincolo |
|---|---|---:|---|
| app_name | stringa | sì | Non vuota; nome visuale usato nei messaggi e in Recenti |
| app_package | stringa | sì | Non vuota; package Android da verificare e avviare |
| avd_name | stringa | sì | Non vuota; AVD da riutilizzare o avviare |
| serial | stringa o null | sì | null seleziona l'AVD per nome; una stringa seleziona un dispositivo ADB |
| timeout | numero | sì | Maggiore di zero; timeout generale per le verifiche non coperte da timeout specifici |
| adb_timeout | numero | sì | Maggiore di zero; timeout dei comandi ADB |
| boot_timeout | numero | sì | Maggiore di zero; collegamento, boot e arresto AVD |
| app_timeout | numero | sì | Maggiore di zero; avvio e verifica dell'app |
| wait_time | numero | sì | Maggiore o uguale a zero; attese programmate |
| app_mode | stringa | sì | restart, start, keep, stop oppure none |
| keep_emulator_open | booleano | sì | Mantiene acceso l'AVD al termine |
| dry_run | booleano | sì | Mostra il piano senza eseguire operazioni ADB o UI |
| verbose | booleano | sì | Mostra comandi e dettagli diagnostici |

Esempio completo:

    {
      "app_name": "Ciao-GUI",
      "app_package": "com.dave2k.ciaogui",
      "avd_name": "Medium_Phone_API_37.0",
      "serial": null,
      "timeout": 10,
      "adb_timeout": 10,
      "boot_timeout": 120,
      "app_timeout": 20,
      "wait_time": 5,
      "app_mode": "restart",
      "keep_emulator_open": false,
      "dry_run": false,
      "verbose": false
    }

La validazione rifiuta file mancanti o malformati, chiavi duplicate o sconosciute, parametri mancanti, tipi errati e valori fuori limite. La configurazione viene validata integralmente prima di individuare SDK o avviare processi.

## Variabili d'ambiente tecniche

Le variabili operative non vengono lette dall'ambiente. Restano ammesse soltanto le informazioni necessarie a individuare strumenti e SDK installati:

- ANDROID_HOME e ANDROID_SDK_ROOT: percorsi candidati per Android SDK;
- ADB ed EMULATOR: percorsi alternativi degli eseguibili.

Se non sono impostate, SDK, ADB ed Emulator vengono cercati nei percorsi convenzionali e nel PATH. Queste variabili non sostituiscono parametri di params.json.

## Modalità applicazione

- restart: chiude l'eventuale istanza presente e avvia nuovamente l'app; al termine la lascia aperta.
- start: avvia l'app senza chiudere preventivamente un'eventuale istanza.
- keep: conserva l'istanza già presente o in esecuzione; se non esiste, la avvia.
- stop: chiude l'app e verifica che non abbia più una scheda visibile tra i Recenti, non sia in primo piano e non abbia un processo attivo. Le task che Android conserva soltanto in `mHiddenTasks` non sono schede visibili e non impediscono il cleanup.
- none: non interroga e non modifica lo stato dell'app.

La diagnosi distingue scheda visibile tra Recenti, Activity in primo piano, processo in esecuzione e PID. Nel parsing di `dumpsys activity recents`, le righe `mHiddenTasks` vengono escluse: Android può conservarvi task già rimosse dalla schermata Recenti, senza che siano ancora schede visibili. La presenza tra Recenti non viene considerata prova sufficiente che il processo sia attivo. Per aprire Recenti usa un gesto di navigazione dal bordo inferiore con `motionevent DOWN/MOVE/UP`, dimensionato sulle coordinate effettive della gerarchia UIAutomator (che tengono conto della rotazione del display; `wm size` può esporre l'orientamento fisico naturale), e verifica la presenza del contenitore `overview_panel` prima di cercare la scheda. Il riconoscimento supporta le schede Pixel Launcher `task_view_single`: confronta il nome configurato con le etichette accessibili discendenti dello snapshot, ignorando maiuscole, accenti e il suffisso descrittivo `Android`. La chiusura resta uno swipe verso l'alto sulla scheda identificata; se Recenti non viene aperto o la scheda non corrisponde al nome richiesto, la procedura fallisce senza chiudere un'altra app.

## Diagnostica ed esiti

Ogni esecuzione stampa DIAGNOSTICA_FINALE con un riepilogo JSON contenente risultato, dispositivo, modalità app, stato iniziale/finale e fase dell'errore. Con verbose=true vengono mostrati anche i comandi ADB eseguiti. Il seriale e il tipo di dispositivo vengono registrati non appena ADB conferma il collegamento, prima dell'attesa del boot completo: in caso di timeout successivo l'orchestratore può tentare il cleanup sul dispositivo già individuato.

Codici di uscita:

- 0: procedura completata oppure dry-run completato;
- 1: errore operativo;
- 2: argomento CLI non valido o diverso da -path.

Un timeout è indicato esplicitamente nel messaggio e nella diagnostica finale, insieme all'ultima risposta disponibile. I dettagli diagnostici non devono contenere credenziali o token.

## Funzionamento

1. Carica e valida l'intero params.json.
2. Individua Android SDK, ADB ed Emulator.
3. Avvia e verifica il server ADB.
4. Seleziona il seriale indicato oppure riutilizza/avvia l'AVD richiesto.
5. Attende la connessione e il completamento del boot Android.
6. Verifica la disponibilità del dispositivo; il controllo QEMU viene eseguito soltanto per un AVD.
7. Applica la modalità applicazione selezionata e raccoglie la diagnostica dello stato.
8. Spegne l'AVD al termine, salvo keep_emulator_open=true. I dispositivi fisici non vengono spenti.

## Test automatici dello strumento

La suite test_emulator_lifecycle.py contiene 27 test di configurazione e primitive isolate. Verifica caricamento e validazione JSON, rifiuto delle opzioni CLI legacy, rilevamento SDK, costruzione dei comandi ADB, gestione timeout e dry-run, riconoscimento delle schede Pixel Launcher e apertura gestuale verificata di Recenti. Non avvia ADB o emulatori e non modifica dispositivi Android.

Esecuzione dalla root della repository:

    python3 tools/android/test_emulator_lifecycle.py

**Esiti 22/12/2026 — Kubuntu:** baseline suite PASS 25/25 (`Ran 25 tests` / `OK`); i due test di regressione per `mHiddenTasks` sono stati aggiunti alla suite aggiornata a 27 test e devono ancora essere eseguiti. La copertura precedente include il calcolo del gesto con UI ruotata. Runtime orchestratore `installed_app` su AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`): Android Settings avviato e verificato in primo piano; cleanup `stop` ha aperto Recenti tramite gesto, riconosciuto la scheda Impostazioni e completato lo swipe. Diagnostica finale `in_recents=false`, `foreground=false`, `process_running=false`; AVD spento e chiusura verificata. Orchestratore `SUCCESS`, report `build/android/test-reports/app-test-runner-20261222-215838.json`, durata 34,58 s. Runtime orchestratore `installed_app` su AVD Tablet `Small_Tablet` (seriale `emulator-5554`): preflight, avvio Android Settings, test funzionale, cleanup tramite Recenti e swipe, diagnostica finale (`in_recents=false`, `foreground=false`, `process_running=false`) e spegnimento AVD tutti PASS. Orchestratore `SUCCESS`, report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s. Il runtime Tablet conferma la correzione delle coordinate ricavate dai bounds UIAutomator della UI ruotata. I 35 test simulati e le prove runtime precedenti alla migrazione JSON non certificano la versione attuale.
