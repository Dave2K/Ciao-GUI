# Registro operativo dell'assistente

Scopo: conservare nel repository risultati, verifiche e decisioni che l'assistente dovrà riutilizzare nelle sessioni successive, evitando di ripetere passaggi già conclusi.

## Regole

- Aggiornare questo file subito dopo ogni verifica o passaggio significativo.
- Registrare data, target, comando/procedura, esito osservato e attività residua.
- Distinguere sempre tra PASS osservato, TESTATO e conferma visiva dell'utente.
- Prima di ripetere un'attività, consultare questo registro e la documentazione ufficiale del problema.
- Non ripetere test E2E già superati, salvo regressione o richiesta esplicita.
- Non registrare come PASS un risultato non supportato da output concreto.
- Questo registro è un diario sintetico: lo stato ufficiale delle attività resta in `docs/operations/known-issues.md`.

## Baseline verificata — 21/12/2026

### Kubuntu/Linux
- Suite ambiente CONTROL: 30 OK, 0 avvisi, 0 errori.
- Desktop Native Debug/Release: build e avvio verificati.
- UI E2E Desktop: già superato; non ripetere senza motivo.
- UI E2E Web Playwright: già superato; non ripetere senza motivo.
- Nessuna attività Linux-specifica aperta risultava nella lista comunicata all'utente. Le attività della sezione "Tutte" non vanno riportate come attività Kubuntu.

### Android AVD
- AVD prioritario: `Medium_Phone_API_37.0`.
- UI E2E Android: TESTATO E VERIFICATO dall'utente; flussi To Do, gruppi, attività, persistenza ed eliminazioni già controllati. Non ripetere.
- To Do importazione senza conferma: VERIFICATO; commit `172f511a26d45b944ab6fc893f3ec7c61bbc8b68`. Non ripetere.
- Build/install APK Debug e Release: già completate; non ripetere solo per warning.
- Google Drive HTTP 401: test unitari host PASS (3 test); suite PASS=1, FAIL=0, BLOCKED=0, SKIP=0. Report: `build/linux/test-reports/test-suite-android-cloud-auth.json`. La prova reale del rinnovo token e retry singolo su AVD Release resta da verificare; non alterare credenziali reali per simulare la scadenza.
- Logging Android: cablaggio sorgente e prova Logcat AVD precedentemente registrata come TESTATO; commit documentale `c2ecd9e8be65bfdf3746551cd7003a06ecc64963`. Non ripetere la verifica logger.
- AVD attualmente avviato in sessione precedente come `emulator-5554`; non riavviarlo senza necessità.

### Altri target
- Non ampliare il lavoro a Windows/macOS/iOS o alle attività multipiattaforma senza richiesta esplicita.
- L'automatismo di preparazione workspace VS Code appartiene alla sezione "Tutte", non alla lista Kubuntu-specifica.

### 2026-12-21 — Attività automatiche VS Code abilitate su Windows
- Target: Windows, workspace `Ciao-GUI.Windows.code-workspace`.
- Procedura riferita dall'utente: **Attività: Gestisci attività automatiche** → **Consenti attività automatiche nella cartella**, quindi ricarica/riapertura del workspace.
- Esito riferito: autorizzazione concessa; nel terminale integrato è stato osservato prima l'avvio di Cargo e poi la sequenza `CIAO-GUI WORKSPACE STARTUP | STEP 1/2` e `STEP 2/2`.
- Non è stata dichiarata una build o una suite di test come parte di questa verifica.
- Stato per host: Kubuntu/Linux già autorizzato e provato; Windows autorizzato e startup osservato; macOS da autorizzare/verificare separatamente.
- Guida aggiornata: `docs/development/vscode.md`; stato operativo in `docs/operations/known-issues.md`.

## Registro sessioni

### 2026-12-21 — Creazione del registro
- Azione: creato questo file per rendere persistenti i risultati operativi tra le sessioni.
- Esito: file aggiunto al branch `da-sistemare`.


### 2026-12-21 — Diagnosi strip Android sospesa
- Decisione utente: sospendere la diagnosi della libreria nativa non strip-ata e riprenderla soltanto quando avrà tempo.
- Stato: **SOSPESO**, distinto da DA SISTEMARE/DA DIAGNOSTICARE; non inserirla nella sequenza operativa corrente e non riprenderla spontaneamente.
- Evidenze: `llvm-strip` NDK 30 funziona su copia temporanea; task Gradle `:app:stripReleaseDebugSymbols` diagnostico = `NO-SOURCE`, quindi causa non identificata.
- Prossimo problema Android: warning SDK XML versione 4, senza ripetere build/installazioni già completate.


### 2026-12-21 — Diagnosi warning SDK XML sospesa
- Decisione dell'utente: interrompere la diagnosi del warning SDK XML versione 4; non intende dedicare altro tempo alla raccolta e al trasferimento di report locali.
- Stato: **SOSPESO**. Non chiedere ulteriori file/report e non riprendere spontaneamente; riprendere soltanto su richiesta esplicita dell'utente.
- Le build Debug/Release e le installazioni APK erano già riuscite; non ripeterle per questo warning.
- Stato ufficiale aggiornato in `docs/operations/known-issues.md`.


### 2026-12-21 — Ripresa diagnosi warning Android su richiesta
- Decisione dell'utente: riprendere entrambe le voci Android precedentemente SOSPESE (warning SDK XML versione 4 e libreria nativa non strip-ata).
- Branch operativo: `da-sistemare`.
- Revisione statica: progetto Android usa AGP 9.1.1, Gradle 9.3.1, compileSdk/targetSdk 37, Build-Tools 37.0.0, NDK r30 (30.0.16248370) e JDK 17; la configurazione JNI Gradle importa `build/android/artifacts/jniLibs` e abilita `useLegacyPackaging = true`.
- Esito: le versioni dichiarate dal progetto risultano coerenti tra manifest, script e documentazione; ciò non identifica ancora la versione realmente installata dei Command-line Tools né la sorgente del warning XML v4. Il task `stripReleaseDebugSymbols` precedentemente osservato come `NO-SOURCE` non è spiegato dalla sola configurazione statica; non introdurre workaround di strip senza evidenza.
- Nessuna build/installazione ripetuta e nessun PASS dichiarato. Prossimo passo: acquisire una diagnostica locale mirata delle versioni SDK effettive e del task di packaging Release, senza chiedere file completi né modificare credenziali.


### 2026-12-21 — Inventario ambiente Android Kubuntu aggiornato dall'utente
- SDK root: `/home/davide/Android/Sdk`.
- Android SDK Command-line Tools: `cmdline-tools/latest`, `Pkg.Revision=24.0` (`Pkg.Path=cmdline-tools;24.0`). Questo è il numero di revisione dei Command-line Tools e non va confuso con la versione del wrapper Android CLI.
- Build-Tools installati: `36.0.0` e `37.0.0`; compare inoltre una riga commentata `36.0.0 rc5`, non da considerare installazione attiva.
- NDK installati: `27.2.12479018` e `30.0.16248370`. Il launcher Ciao-GUI seleziona r30 come default, salvo override esplicito di `ANDROID_NDK_ROOT`/`NDK_HOME`.
- Java: OpenJDK `17.0.21.1` (build Ubuntu 2026-11-17), coerente con il requisito JDK 17 del launcher.
- Gradle: `9.3.1`, coerente con il wrapper scaricato e verificato dal launcher.
- Il progetto documenta AGP `9.1.1`, compileSdk/targetSdk `37`, Build-Tools `37.0.0`, NDK r30 e Google Play Services Auth `22.0.0`.
- La revisione `cmdline-tools 24.0` e la presenza di Build-Tools 36/37 e NDK r27/r30 sono inventario osservato; da sole non dimostrano quale componente generi il warning SDK XML v4. Non è stato fornito in questo output il numero di versione Android Studio né l'identificazione del processo che emette il warning.
- Nessuna build, installazione o test E2E ripetuto. Prossimo passo: identificare il componente che stampa il warning e, separatamente, acquisire la diagnostica Gradle mirata per il packaging/strip senza rieseguire l'intera procedura Android.


### 2026-12-21 — Test backend Web server su Kubuntu
- Target: Kubuntu/Linux, crate `ciao-gui-web-server`.
- Dopo `git pull --ff-only origin da-sistemare`, eseguito `cargo test --locked -p ciao-gui-web-server`.
- Esito osservato: **36 passed, 0 failed, 0 ignored**; exit code 0.
- I tre casi precedentemente falliti (`duplicate_content_length_is_rejected`, `duplicate_origin_header_is_rejected`, `malformed_header_line_is_rejected`) ora passano insieme agli altri 33 test.
- Nessuna ulteriore modifica al codice richiesta da questa verifica. Non ripetere questa suite in assenza di modifiche o regressioni.


### 2026-12-21 — Riorganizzazione del registro DA SISTEMARE

- Branch GitHub usato: da-sistemare.
- Ricevuto output Kubuntu dopo il pull del commit 7b17434.
- Inventario confermato: Android CLI 1.1.17205650; Android Studio build AI-262.10968.63.2623.17261753; ricerca SDK XML nei package senza risultati; warning SDK XML v4 presente nei log Gradle Debug e Release.
- La libreria Release non era presente negli artefatti esistenti: nessuna verifica strip dell'APK è stata dichiarata.
- Riorganizzato docs/operations/known-issues.md: separate gravità S1–S4 e priorità P1–P4; distinta la coda Kubuntu dalle attività trasversali “Tutte” e dagli altri host; assegnate classificazioni alle quattro attività correnti Kubuntu/Android.
- Allineati docs/project-status.md e docs/roadmap.md alla coda operativa Kubuntu. Le verifiche già superate (Web server 36/36, UI E2E, logging Logcat e test host HTTP 401) sono indicate come non ripetibili in assenza di modifiche/regressioni.
- Nessun test/build è stato eseguito dall'assistente; la modifica documentale non dichiara verifiche runtime aggiuntive.


### 2026-12-21 — Allineamento dettagli Android e stato progetto

- Aggiornata la scheda Android in known-issues.md con l'inventario Android CLI/Studio/SDK comunicato dall'utente, distinguendo il warning sdkmanager deprecato dal warning SDK XML v4.
- Registrato che la ricerca package.xml non ha trovato schemaVersion e che il componente che emette il warning XML resta non identificato.
- Registrata la correzione strip Release già pubblicata nel commit 7b174346711ea268761ca004f07c0553dd95f62b: strip della sola copia di staging, senza modificare l'artefatto Cargo originale. Nessuna verifica APK dichiarata perché la libreria Release non era presente negli artefatti esistenti.
- Aggiornato project-status.md per allineare stato Google Drive Web Kubuntu, test Android HTTP 401, logging e packaging Android.


### 2026-12-21 — Test aggiornato Native logging su Kubuntu

- Branch: `da-sistemare`; `git pull --ff-only origin da-sistemare` ha restituito "Già aggiornato".
- Comando eseguito dall'utente: `bash scripts/test/test-native-logging.sh` (invocato dalla suite come test logging Native Linux).
- Esito: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit=0, durata 7.562 s; report `build/linux/test-reports/test-suite-native-logging.json`.
- Test Rust: workspace 24 + 24 test PASS; ulteriori 4 test package PASS; nessun fallimento.
- Controlli statici MessageBox → callback Rust → logger PASS; evento `presented`, inizializzazione `android_main`, livelli Logcat e assenza di doppia registrazione Google Drive confermati dal controllo sorgente.
- Write/flush: 4 test PASS, inclusi write failure, flush failure e sink funzionante.
- Logger runtime: INFO/ERROR una sola volta su file e stderr nell'ordine corretto; fallback stderr quando il file non è apribile.
- Limiti dichiarati dallo script: nessun test UI end-to-end; resta la verifica visiva del MessageBox e la conferma pratica dei guasti write/flush sul filesystem. Non ripetere i test già superati in assenza di modifiche o regressioni.
- Aggiornato lo stato Native logging in `known-issues.md`, `project-status.md` e `roadmap.md`: test automatizzati/runtime Kubuntu TESTATO, due verifiche manuali residue.


### 2026-12-21 — Verifica strip Android Release su Kubuntu
- Target: Android AVD `Medium_Phone_API_37.0`, ABI `x86_64`; branch operativo `da-sistemare`.
- Comando eseguito dall'utente: `bash scripts/run/run-androidOS.sh`, profilo Release, destinazione emulatore.
- Esito build: compilazione Rust Release completata; Gradle `assembleRelease` = BUILD SUCCESSFUL; APK `build/android/artifacts/apk/app-release.apk` installato con esito Success; processo app avviato.
- Il launcher ha eseguito `llvm-strip --strip-unneeded` sulla copia di staging `build/android/artifacts/jniLibs/x86_64/libciao_gui_native.so`.
- Verifica APK comunicata dall'utente: `lib/x86_64/libciao_gui_native.so` estratta dall'APK, 28.023.408 byte; stessa dimensione e SHA-256 `30309fef4f5ba77e449ac306d9732362925eaddb5ece4619072ed80b668067dd` della libreria di staging.
- Identificazione ELF: x86-64 Android, NDK r30, `stripped`; nessuna sezione `.symtab` o `.debug_*` rilevata.
- Gradle continua a segnalare che il proprio task `stripReleaseDebugSymbols` non riesce a strip-pare la libreria e la impacchetta così com'è; la verifica dimostra che la copia era già stata strip-pata dal launcher prima del packaging. La libreria nell'APK coincide byte per byte con la copia di staging.
- Stato: strip Release **TESTATO E VERIFICATO** per ABI x86_64 su AVD. Non estendere l'evidenza ad altre ABI e non ripetere la build senza modifiche/regressioni.


### 2026-12-21 — Prova Google Drive Android Release su AVD (flusso normale)
- Target: AVD `Medium_Phone_API_37.0`, processo `com.dave2k.ciaogui`, profilo Release già installato; nessuna build o reinstallazione ripetuta.
- Procedura: avvio app e acquisizione Logcat filtrato sul tag `Ciao-GUI` durante i tentativi dell'utente di esportazione/importazione Google Drive.
- Evidenza positiva: Logcat registra `MessageBox [Esportazione completata]` e conferma che `Ciao-GUI-ToDo.json` è stato caricato correttamente su Google Drive.
- Evidenza non ottenuta: nessun HTTP 401, invalidazione del token, pulizia cache Play Services, richiesta di nuovo token o retry compare nell'output. Il caso di rinnovo dopo 401 resta quindi **DA VERIFICARE**; non dichiarare superato il relativo test AVD.
- Osservazione accessoria: Google Play Services non ha esposto l'account selezionato e la selezione è stata segnalata come riproponibile in due occasioni; nonostante ciò l'esportazione è riuscita. Non classificare da questo solo messaggio un malfunzionamento del caricamento.
- Nessuna credenziale, autorizzazione o token reale è stato alterato. Prossimo passo: predisporre un test deterministico del bridge Android/AuthorizationClient, con provider/mock controllato, per simulare 401 e secondo 401 senza intervenire sull'account reale.


### 2026-12-21 — Ulteriore errore Google Drive su AVD Release
- Nuovo output Logcat fornito dall'utente per `com.dave2k.ciaogui`.
- Evidenze: dopo l'esportazione completata di `Ciao-GUI-ToDo.json`, Google Play Services ha nuovamente segnalato che l'account selezionato non era esposto; in seguito l'app ha mostrato `Errore Google Drive` durante la ricerca del backup su `drive/v3/files`.
- Dettaglio riportato: `error sending request for url (.../drive/v3/files?q=...)`. In seguito l'utente ha chiarito che Internet era stato disattivato intenzionalmente per provocare l'errore.
- Valutazione corretta: comportamento offline atteso, non difetto di trasporto da diagnosticare e non HTTP 401. La prova è stata registrata separatamente come TESTATO nella sezione dedicata.
- Nessuna modifica a credenziali o autorizzazioni reali. Restano separati il warning account non esposto e il test deterministico 401/refresh/retry.


### 2026-12-21 — Prova Google Drive Android senza connessione Internet

- Target: Android AVD `Medium_Phone_API_37.0`, build Release.
- Chiarimento dell'utente: la connessione Internet era stata disattivata intenzionalmente per provocare l'errore.
- Evidenza: dopo una precedente esportazione Drive riuscita, la ricerca del backup ha restituito `error sending request` perché la richiesta non poteva essere inviata senza rete.
- Esito: **TESTATO** — comportamento di errore in assenza di connessione confermato e atteso; non è un HTTP 401 né un errore di autenticazione. Non aprire un difetto per questo evento.
- Restano da verificare separatamente il rinnovo token/retry dopo HTTP 401 e i warning di Google Play Services sull'account selezionato non esposto.
- Aggiornato `docs/operations/known-issues.md` per conservare l'evidenza e non classificare l'errore di rete come problema aperto.


### 2026-12-21 — Audit statico bridge Android AuthorizationClient

- Branch: `da-sistemare`. Esaminati `CiaoActivity.java`, `android.rs`, `cloud/mod.rs`, configurazione Gradle e runner `scripts/test/test-suite.py`.
- Il bridge Java usa direttamente `Identity.getAuthorizationClient(this)`; non è presente un gateway/provider iniettabile. Rust chiama i metodi Java tramite JNI.
- I tre test `android_401_...` già PASS coprono la logica Rust di invalidazione, refresh e retry con closure simulate, ma non eseguono JNI né il bridge Java/AuthorizationClient.
- La persistenza account usa `AuthorizationResult.toGoogleSignInAccount()`, API deprecata. La documentazione Google specifica che restituisce null se il risultato contiene un PendingIntent; nel sorgente viene chiamata nel ramo senza risoluzione e dopo il risultato dell'Intent. Il warning ricorrente non è spiegato con certezza dal solo codice.
- L'API documentata espone authorize/clearToken/getAuthorizationResultFromIntent ma non un getter diretto dell'account in AuthorizationResult. Non assumere un metodo alternativo non documentato.
- L'errore `error sending request` del test precedente è stato provocato intenzionalmente disattivando Internet: non va diagnosticato come bug di rete o autenticazione.
- Prossimo intervento: introdurre un gateway Java iniettabile e test deterministici con fake per authorize, PendingIntent, annullamento, failure Task, clearToken e timeout/interruzione; token sintetici, nessun account reale. Integrare lo step nel runner Kubuntu. Stato: audit statico completato; test Java bridge non implementati/eseguiti.


### 2026-12-21 — Prima tranche gateway Java Google Authorization
- Branch: `da-sistemare`; nessun account Google o token reale utilizzato.
- Introdotta l'interfaccia `GoogleAuthorizationGateway` e l'adapter `PlayServicesGoogleAuthorizationGateway`; `CiaoActivity` usa il gateway e consente la sostituzione tramite `createGoogleAuthorizationGateway()`.
- Aggiunti test JVM JUnit/Mockito per delega authorize, clearToken (Task fallito incluso) e lettura del risultato Intent; aggiunte le dipendenze di test Gradle.
- Aggiunto lo step `android-auth-bridge` a `scripts/test/test-suite.py`, incluso nel target Android. Output e cache Gradle restano sotto `build/android`.
- Limite attuale: i test coprono l'adapter, non ancora il coordinamento completo dell'Activity (PendingIntent, annullamento, failure Task, timeout/interruzione). Non dichiarare PASS finché lo step Gradle non è eseguito.
- Commit principali: `6fd4691`, `69c272a`, `243aaa8`, `e83abc2`, `65062f5`, `6f64c25`, `bfed779`, `d3aaaf8`.

- Aggiunta anche la workflow GitHub Actions `.github/workflows/android-auth-unit-tests.yml`: su push/PR del branch `da-sistemare` prepara JDK 17, Android SDK 37 e Gradle 9.3.1, quindi esegue `:app:testDebugUnitTest`. Workflow verificata come attiva su GitHub; al controllo del 21/12 non risultava ancora associata una run al commit di creazione, quindi nessun PASS CI è dichiarato.
