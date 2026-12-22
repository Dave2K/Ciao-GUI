# Orchestratore build e test Android

> **Contratto di configurazione aggiornato:** la precedente specifica CLI/interattiva è superata. L'orchestratore e i componenti secondari dovranno leggere i parametri esclusivamente da `params.json`; l'unico argomento ammesso sarà `-path`. I dettagli di invocazione CLI riportati nelle sezioni storiche descrivono i componenti esistenti prima della migrazione e non sono il contratto da implementare. Stato e passaggi sono registrati in [stato-strumenti.md](../../docs/comuni/stato-strumenti.md).

## Scopo e stato

Questa pagina conserva la specifica approvata per la pipeline Android. L'obiettivo è avere un unico orchestratore riutilizzabile che prepari l'ambiente, ottenga una nuova build, la installi, avvii l'applicazione, invochi un test specifico e infine esegua sempre la pulizia prevista.

**Stato:** architettura approvata; il builder è migrato al contratto JSON e ha superato una build Debug reale su AVD Phone in Kubuntu (ABI x86_64, Cargo e Gradle completati). La suite aggiornata di 28 test non è stata eseguita. La build produce l'APK ma non ne verifica installazione o avvio. Orchestratore e test d'integrazione restano da implementare. Le prove già completate con `emulator-lifecycle.py` restano una baseline separata e non dimostrano ancora il funzionamento della nuova pipeline.

## Decisioni approvate

1. Gli script della nuova pipeline Android sono scritti in Python. Non si aggiungono wrapper Python che si limitano a delegare la logica a Bash.
2. La logica utile dell'attuale `scripts/run/run-androidOS.sh` viene convertita direttamente in Python, preservando i passaggi necessari per toolchain, ABI, target Rust, Cargo, JNI, Gradle, APK, firma locale e log.
3. L'orchestratore è generico: non contiene verifiche funzionali specifiche di Ciao-GUI.
4. Ogni test funzionale è uno script Python indipendente, scelto tramite parametro e riceve almeno il seriale ADB selezionato e il contesto della build.
5. Le responsabilità restano separate: lifecycle Android, build/package, orchestrazione e test funzionali.
6. La procedura finale di pulizia viene eseguita sia dopo un test PASS sia dopo un test FAIL o un errore nelle fasi precedenti.
7. L'esito del test, quello della build/installazione e quello della pulizia sono registrati separatamente. Un cleanup riuscito non trasforma un test fallito in PASS.
8. Le prime prove d'integrazione usano un'app di sistema già presente nell'AVD (inizialmente Android Settings, package normalmente `com.android.settings`) per verificare l'orchestrazione senza modificare o reinstallare app di sistema.
9. La pipeline completa viene poi verificata con Ciao-GUI: build Debug, installazione dell'APK generato, avvio, test funzionale specifico e cleanup.
10. AVD Phone e Tablet sono provati separatamente. Un dispositivo fisico non disponibile viene indicato come non testato, non come test fallito.

## Architettura

### 1. Lifecycle Android

Fonte esistente: `tools/android/emulator-lifecycle.py`.

Responsabilità:
- individuare Android SDK e ADB;
- avviare o riutilizzare l'AVD selezionato;
- attendere il boot con timeout e diagnostica;
- verificare stato e seriale;
- avviare o chiudere l'app;
- spegnere l'AVD quando richiesto.

L'orchestratore riutilizza questo componente invece di duplicarne le interrogazioni ADB e le procedure di chiusura. Il componente ora carica tutti i parametri operativi da tools/android/params.json, con modello in params.example.json; l'unico argomento CLI ammesso è -path. La nuova suite contiene 19 test di configurazione e primitive, ma non è stata eseguita dopo la migrazione. Le prove runtime precedenti su Phone e Tablet sono baseline della versione precedente e devono essere ripetute.

### 2. Build Android in Python

Il primo componente è `tools/android/android-build.py`. È una build helper richiamabile direttamente o dall'orchestratore. Tutti i parametri operativi sono letti da `tools/android/params.json`; il modello versionabile è `tools/android/params.example.json`. L'unico argomento CLI ammesso è `-path FILE`, facoltativo, per selezionare un JSON alternativo. Non sono previsti prompt, override CLI o parametri operativi da variabili d'ambiente. Il JSON contiene profilo Debug/Release, seriale ADB, attivazione UI testing, timeout ADB/build, `dry_run` e `verbose`. Il chiamante prepara il file JSON e passa il relativo percorso con `-path`.

La procedura mantiene il flusso tecnico già adottato:
- verifica directory build e prerequisiti;
- rilevamento SDK, NDK r30 e JDK 17;
- verifica Gradle 9.3.1 predisposto dalla task UPDATE;
- lettura ABI del dispositivo e selezione del target Rust;
- build Cargo della libreria Native;
- staging della libreria JNI;
- strip della sola copia JNI Release, quando necessario;
- build Gradle dell'APK;
- produzione e conservazione dell'APK sotto `build/android/artifacts/apk/`;
- log separati per le fasi.

La build non deve scaricare o aggiornare la toolchain: la preparazione resta responsabilità della task UPDATE. `android-build.py` non avvia né spegne AVD, non installa APK e non avvia l'app: queste operazioni appartengono all'orchestratore e al componente lifecycle. Il launcher Bash resta il punto d'ingresso operativo finché la pipeline Python non avrà superato le verifiche di parità.

#### Stato del builder

File implementati: `tools/android/android-build.py`, `tools/android/test_android_build.py` e `tools/android/params.example.json`. Il builder individua SDK, NDK, JDK, ADB e Gradle, ricava l'ABI dal seriale configurato, verifica il target Rust, configura il linker NDK, gestisce la firma locale Release, compila Cargo, prepara JNI, applica lo strip Release e genera/conserva l'APK. Il builder carica e valida i sette parametri operativi dal JSON condiviso; non usa prompt né opzioni CLI operative. La suite contiene 28 test (20 test tecnici precedenti e 8 test di configurazione) e non è stata eseguita dopo la migrazione. La build Debug reale è stata verificata su Kubuntu con AVD Phone `Medium_Phone_API_37.0`, seriale `emulator-5554`, ABI `x86_64`, target Rust `x86_64-linux-android`, JDK 17.0.21.1, NDK 30.0.16248370 e Gradle 9.3.1. Cargo e Gradle hanno completato la build; l'APK è stato generato in `build/android/artifacts/apk/app-debug.apk`. Per questa prova è stato necessario impostare temporaneamente `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`, perché il `JAVA_HOME` preesistente puntava al JBR di Android Studio con Java 25. Questa prova non verifica installazione, avvio o comportamento dell'app. La suite si esegue con `python3 tools/android/test_android_build.py`; la verifica sintattica si esegue con `python3 -m py_compile tools/android/android-build.py tools/android/test_android_build.py`.

## 3. Orchestratore

Nuovo entry point previsto: `tools/android/app-test-runner.py`.

Sequenza ordinaria:
1. valida parametri e configurazione;
2. avvia ADB e seleziona l'AVD;
3. attende il boot completo;
4. chiude l'eventuale istanza precedente dell'app target;
5. compila l'app oppure usa un APK esplicitamente fornito;
6. installa la nuova build;
7. avvia l'app e ne verifica l'effettiva apertura;
8. avvia lo script di test funzionale selezionato;
9. registra il risultato del test;
10. in un blocco di cleanup garantito, chiude l'app e spegne l'AVD secondo i parametri;
11. produce un riepilogo strutturato e un codice di uscita coerente.

La pulizia è tentata anche se compilazione, installazione, avvio o test falliscono. Un errore di cleanup è segnalato separatamente dall'errore primario.

### 4. Test funzionali indipendenti

Gli script specifici:
- ricevono il seriale ADB tramite argomento esplicito;
- verificano soltanto il comportamento applicativo di propria competenza;
- non avviano né spengono emulatori;
- non compilano né installano APK;
- restituiscono un codice di uscita affidabile e un report leggibile;
- non duplicano la procedura di lifecycle.

Il primo test di integrazione sarà uno script Python che verifica la presenza del package Android Settings, lo avvia, controlla che la relativa Activity sia in primo piano e restituisce l'esito. La chiusura resta responsabilità dell'orchestratore.

## Modalità operative

Sono previste almeno queste modalità:
- **pipeline completa:** build, installazione, avvio, test specifico e cleanup;
- **APK esistente:** installazione e test di un APK indicato;
- **test su app già installata:** salta build e installazione, utile per collaudare l'orchestratore con app di sistema;
- **solo preparazione/lifecycle:** utile per verifiche tecniche senza test funzionali.

Le modalità che saltano build o installazione devono essere esplicite e visibili nel riepilogo, per evitare di scambiare una prova parziale per una pipeline completa.

## Parametri e help

Tutti i componenti seguono il contratto comune documentato in [config.md](../common/config.md): parametri operativi esclusivamente in JSON e unico argomento CLI facoltativo `-path`. Non sono ammessi prompt interattivi, opzioni CLI operative o override tramite variabili d'ambiente. Ogni strumento mantiene un `params.example.json`; il file effettivo `params.json` è locale e non viene versionato.

Lo schema JSON specifico dell'orchestratore dovrà documentare almeno:
- AVD e seriale selezionati;
- profilo Debug/Release;
- nome e package dell'app;
- test funzionale e relativi parametri;
- modalità build/installazione ed eventuale APK esistente;
- timeout distinti per ADB, boot, build, installazione, avvio app, test e cleanup;
- opzioni per lasciare aperta l'app e/o l'emulatore;
- dry-run e verbose.

L'unico argomento CLI dell'orchestratore sarà `-path`, come per ogni altro strumento.

La configurazione JSON è l'unica fonte dei parametri operativi. I dati tecnici ricavabili dall'ambiente (SDK, NDK, JDK, ADB e ABI) continuano a essere rilevati automaticamente.

## Gestione degli esiti

Il report distingue almeno:
- preparazione ADB/AVD;
- build;
- installazione;
- avvio app;
- test funzionale;
- chiusura app;
- spegnimento AVD;
- errore primario e possibili errori di cleanup.

Codici di uscita distinti devono permettere di riconoscere configurazione non valida, errore di preparazione/build/installazione/avvio, test fallito e cleanup fallito. Il report conserva i dettagli diagnostici senza rendere obbligatoria la stampa di tutto il log ADB in modalità normale.

## Piano di verifica

1. Test unitari Python con subprocess, ADB, clock e filesystem simulati: precedenza configurazione, parametri, sequenza, propagazione seriale, errori in ogni fase e cleanup garantito.
2. Prova AVD con app Settings già installata: presenza package, avvio e foreground, esecuzione test specifico, chiusura app e spegnimento AVD.
3. Ripetizione separata su Phone e Tablet.
4. Prova pipeline completa Ciao-GUI: build Debug, installazione APK, avvio, test specifico, cleanup.
5. Verifica help e documentazione; controllo dei riferimenti a launcher e task VS Code.
6. Registrazione distinta di test simulati, prove runtime AVD e prove non eseguibili.

## Limiti

- La prova con Settings verifica l'orchestrazione e l'integrazione ADB, non la build o l'installazione di Ciao-GUI.
- I test unitari simulati non sostituiscono le prove runtime su AVD.
- Un PASS su un AVD non certifica l'altro AVD o un dispositivo fisico.
- Nessuna prova su hardware fisico viene dichiarata se il dispositivo non è disponibile.
