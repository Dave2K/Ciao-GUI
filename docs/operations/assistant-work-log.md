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
