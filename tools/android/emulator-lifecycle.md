# Gestione ciclo di vita Android

> **Interfaccia legacy in migrazione:** gli esempi CLI, le variabili d'ambiente e la configurazione JSON opzionale descritti più avanti documentano il comportamento attuale dello script, non lo standard da usare nei nuovi strumenti. La conversione a `params.json` obbligatorio e all'unico argomento `-path` è pianificata e tracciata in [stato-strumenti.md](../../docs/comuni/stato-strumenti.md). Fino alla migrazione, non aggiungere nuove opzioni CLI.

Documentazione dello strumento generico multipiattaforma emulator-lifecycle.py.

## Scopo

Gestisce tramite Android SDK e ADB un dispositivo Android (AVD o dispositivo fisico) e il ciclo di vita di un'app configurabile. Può selezionare un AVD per nome oppure un dispositivo tramite seriale ADB. Il rilevamento dell'SDK supporta Linux, Windows e macOS.

Lo strumento è autonomo e riutilizzabile: Ciao-GUI è soltanto il valore predefinito di app e package.

## Uso

Esecuzione con i valori predefiniti dalla root della repository:

    python3 tools/android/emulator-lifecycle.py

Selezione esplicita di AVD, app e timeout:

    python3 tools/android/emulator-lifecycle.py --avd-name "Medium_Phone_API_37.0" --app-name "Nome app" --app-package "com.example.app" --adb-timeout 10 --boot-timeout 90 --app-timeout 25 --wait-time 3

Selezione di un dispositivo specifico:

    python3 tools/android/emulator-lifecycle.py --serial emulator-5554

    python3 tools/android/emulator-lifecycle.py --serial R58M123456A

Anteprima senza modifiche:

    python3 tools/android/emulator-lifecycle.py --dry-run --verbose

Uso di un file di configurazione:

    python3 tools/android/emulator-lifecycle.py --config tools/android/android-lifecycle.json

## Aiuto rapido

Il comando `--help` (alias `-h`) stampa direttamente dal programma la descrizione sintetica, tutte le opzioni, le cinque modalità operative, la precedenza della configurazione, gli esempi e i codici di uscita. Per consultarlo:

    python3 tools/android/emulator-lifecycle.py --help

Questa schermata è la guida rapida; questa pagina resta il riferimento completo.

## Parametri CLI

### Dispositivo e applicazione

- --avd-name NOME: AVD da riutilizzare o avviare. Default: AVD_NAME oppure Medium_Phone_API_37.0.
- --serial SERIAL: seleziona un dispositivo già collegato ad ADB, fisico o emulato. Se omesso, viene cercato l'AVD indicato da --avd-name.
- --app-name NOME: nome visuale dell'app, usato nei messaggi e per individuare la scheda Recenti. Default: APP_NAME oppure Ciao-GUI.
- --app-package PACKAGE: package Android da verificare, avviare e diagnosticare. Default: APP_PACKAGE oppure com.dave2k.ciaogui.

### Timeout

- --timeout SECONDI: timeout generale legacy. Quando specificato, imposta anche i timeout specifici non impostati.
- --adb-timeout SECONDI: timeout dei comandi e delle verifiche ADB.
- --boot-timeout SECONDI: timeout per collegamento del dispositivo, completamento del boot e arresto dell'AVD.
- --app-timeout SECONDI: timeout per avvio e verifica dell'app.
- --wait-time SECONDI: attesa programmata tra le operazioni. Può essere zero, ma non negativa.

Tutti i timeout devono essere maggiori di zero. I valori predefiniti sono 10 secondi per ADB, 60 per il boot, 20 per l'app e 5 per le attese programmate.

### Modalità applicazione

--app-mode accetta uno dei seguenti valori:

- restart: se l'app risulta presente, la chiude prima di avviarla nuovamente; al termine la lascia aperta.
- start: avvia l'app senza chiudere preventivamente un'eventuale istanza; al termine la lascia aperta.
- keep: conserva l'istanza già presente o in esecuzione; se non esiste, la avvia.
- stop: chiude l'app e verifica che non risulti più presente tra i Recenti né in esecuzione.
- none: non interroga e non modifica lo stato dell'app.

La modalità predefinita è restart. La diagnosi distingue quattro condizioni: scheda presente tra Recenti, Activity in primo piano, processo in esecuzione e PID rilevato. La presenza tra Recenti non viene considerata prova sufficiente che il processo sia attivo.

Le vecchie opzioni --leave-app-open e --keep-app-open-if-running restano disponibili per compatibilità: corrispondono rispettivamente alle modalità restart e keep. È preferibile usare --app-mode nei nuovi comandi.

### Altre opzioni

- --keep-emulator-open: non spegne l'AVD al termine. Non ha effetto sui dispositivi fisici.
- --close-emulator: forza lo spegnimento dell'AVD al termine e prevale sull'impostazione keep_emulator_open del file JSON.
- --dry-run: mostra configurazione e operazioni previste senza avviare ADB, emulatore o app e senza inviare input.
- --verbose: mostra i comandi e i dettagli diagnostici aggiuntivi.
- --config FILE: carica un file di configurazione JSON.

## File di configurazione

Il file è un oggetto JSON con chiavi facoltative. Esempio:

    {
      "app_name": "Nome app",
      "app_package": "com.example.app",
      "avd_name": "Medium_Phone_API_37.0",
      "serial": null,
      "adb_timeout": 10,
      "boot_timeout": 90,
      "app_timeout": 25,
      "wait_time": 3,
      "app_mode": "restart",
      "keep_emulator_open": true
    }

Chiavi ammesse: app_name, app_package, avd_name, serial, timeout, adb_timeout, boot_timeout, app_timeout, wait_time, app_mode e keep_emulator_open.

Precedenza dei valori: predefiniti, file JSON, variabili d'ambiente, parametri CLI. Le opzioni CLI prevalgono quindi su file e ambiente.

## Variabili d'ambiente

| Variabile | Default | Descrizione |
|---|---|---|
| APP_NAME | Ciao-GUI | Nome visuale dell'app |
| APP_PACKAGE | com.dave2k.ciaogui | Package Android |
| AVD_NAME | Medium_Phone_API_37.0 | Nome AVD |
| ANDROID_SERIAL | non impostato | Seriale del dispositivo ADB |
| APP_MODE | restart | Modalità applicazione |
| TIMEOUT | 10 | Timeout generale legacy |
| ADB_TIMEOUT | 10 | Timeout comandi ADB |
| BOOT_TIMEOUT | 60 | Timeout collegamento/boot |
| APP_TIMEOUT | 20 | Timeout avvio/verifica app |
| WAIT_TIME | 5 | Attese programmate |
| ANDROID_HOME / ANDROID_SDK_ROOT | rilevamento automatico | Directory Android SDK |
| ADB / EMULATOR | SDK o PATH | Percorsi alternativi degli eseguibili |

## Test automatici dello strumento

La suite autonoma `test_emulator_lifecycle.py` usa soltanto la libreria standard Python e simula ADB, l'avvio dell'emulatore e le risposte Android. Include 35 casi automatici per parsing CLI/help, configurazione e precedenze, rilevamento SDK/eseguibili, selezione AVD/dispositivo, modalità app, rilevamento Recenti e Activity, diagnostica, timeout, dry-run, avvio/arresto AVD ed errori. Esecuzione dalla root della repository:

    python3 tools/android/test_emulator_lifecycle.py

I test simulati non certificano il comportamento reale di ADB, Android, UIAutomator o delle gesture su un dispositivo: per quello serve anche una prova d'integrazione su AVD o dispositivo fisico.

## Diagnostica ed esiti

Ogni esecuzione stampa una riga DIAGNOSTICA_FINALE contenente JSON con risultato, dispositivo, modalità app, stato iniziale/finale e fase dell'errore. Con --verbose vengono mostrati anche i comandi ADB eseguiti.

Codici di uscita:

- 0: procedura completata oppure dry-run completato.
- 1: errore operativo.
- 2: argomenti non validi o errore di parsing CLI (gestito da argparse).

Un timeout è indicato esplicitamente nel messaggio e nella diagnostica finale, insieme all'ultima risposta disponibile. I dettagli diagnostici non devono contenere credenziali o token.

## Funzionamento

1. Carica configurazione, ambiente e parametri CLI.
2. Individua Android SDK, ADB ed Emulator.
3. Avvia e verifica il server ADB.
4. Seleziona il seriale indicato oppure riutilizza/avvia l'AVD richiesto.
5. Attende la connessione e il completamento del boot Android.
6. Verifica la disponibilità del dispositivo; il controllo QEMU viene eseguito soltanto per un AVD.
7. Applica la modalità applicazione selezionata e raccoglie la diagnostica dello stato.
8. Spegne l'AVD al termine, salvo --keep-emulator-open. I dispositivi fisici non vengono spenti.

Lo script usa la libreria standard di Python. Il rilevamento automatico dell'SDK considera i percorsi convenzionali di Linux, Windows e macOS.
