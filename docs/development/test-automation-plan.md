# Piano di automazione e copertura dei test

**Branch di lavoro:** `da-sistemare`  
**Scopo:** sostituire le ripetute verifiche manuali con test deterministici, ripetibili e automatici, mantenendo manuali soltanto le verifiche che dipendono davvero da dispositivi, account o servizi esterni.

Questo piano amplia la guida [Test e verifiche locali](testing.md). Non dichiara test eseguiti: definisce il lavoro necessario e i criteri per considerare affidabile la copertura.

## 1. Principi

1. **Test unitari:** verificano regole e funzioni isolate; restano la base per il dominio, le validazioni e i casi limite.
2. **Test di regressione guidati dai bug:** per ogni difetto riproducibile si crea prima un caso che fallisce per la causa attesa, poi si corregge il codice applicativo e si riesegue lo stesso caso fino al PASS.
3. **Test d'integrazione/contratto:** verificano i confini reali tra moduli, storage, filesystem, HTTP, OAuth, logger e adattatori di piattaforma; le dipendenze esterne sono controllate o simulate.
4. **Test funzionali end-to-end/smoke:** verificano flussi osservabili dell'applicazione nel browser, Native e dispositivi quando il livello inferiore non basta a dimostrare il comportamento.
5. **Nessun test per fare numero:** non si aggiungono casi duplicati o copertura teorica senza un difetto, un requisito funzionale concreto o un rischio d'integrazione motivato.
6. **Problemi intermittenti:** non si chiudono perché non si riproducono una volta. Si raccolgono condizioni, log e tracce; quando possibile si costruisce un test deterministico che controlli l'ordine degli eventi.
7. **Il livello del test segue il difetto:** scegliere il test più piccolo che riproduce davvero il problema; una verifica statica non sostituisce una prova runtime UI/dispositivo.
8. **Python orchestra, non riscrive il dominio.** Le regole Rust restano testate in Rust; Python coordina processi, browser e report.
9. Ogni test produce un esito leggibile, un codice di uscita affidabile e, quando utile, log e screenshot sanificati.


## 1.1 Categorie e ciclo bug-first

La classificazione è per finalità e non sostituisce la distinzione tecnica tra unitario, integrazione e UI: un test di regressione può appartenere a uno qualsiasi di questi livelli.

- **Unitario:** protegge una regola isolata; non pretende di dimostrare il comportamento dell'intera applicazione.
- **Regressione:** nasce da un difetto osservato o dimostrato nel codice. Deve riprodurre il risultato errato prima della correzione e passare dopo la modifica del prodotto.
- **Integrazione/contratto:** controlla la collaborazione tra moduli e adattatori, usando dipendenze simulate quando il servizio reale non è adatto alla suite ordinaria.
- **Funzionale end-to-end/smoke:** controlla il flusso percepibile dall'utente sul target effettivo, non soltanto la presenza di chiamate nel sorgente.

Per ogni bug si applica il ciclo **segnalazione → riproduzione minima → test fallito per la ragione attesa → correzione del codice applicativo → stesso test superato → documentazione**. Non si considera riprodotto un caso che fallisce per fixture, compilazione o asserzioni errate. Non si modifica il test per nascondere il difetto. Se la riproduzione automatica non è possibile (per esempio un comportamento dipendente da hardware o UI), si documentano i passaggi e si usa una verifica assistita sul target, mantenendo esplicito ciò che resta non verificato.

Dopo il completamento della fase Android, la priorità corrente è estendere e verificare i test automatici su Windows, macOS e iOS, senza trasferire automaticamente gli esiti di Kubuntu/Android agli altri target. Le anomalie Android non bloccanti, incluso il warning SDK XML, restano in backlog e non devono rallentare questa sequenza. Ogni nuovo test deve comunque avere una motivazione tracciabile e un criterio di successo osservabile. Non si avvia una campagna di ampliamento della copertura per sé stessa: ogni nuovo test deve avere una motivazione tracciabile e un criterio di successo osservabile.

## 2. Inventario iniziale rilevato

| Area | Presenza nel repository | Lacuna principale |
|---|---|---|
| `ciao-core` | Test unitari per saluto, gioco, To Do e JSON; aggiunti test di regressione per gruppi/attività duplicate negli archivi importati | Ampliare casi limite, proprietà e regressioni; eseguire i nuovi test su Kubuntu |
| `ciao-i18n` | Test dei messaggi principali | Verificare sistematicamente ogni variante/esito |
| Native storage | Test unitari per archivio assente/non valido, round-trip, sostituzione, rollback e percorso filesystem temporaneo; step locale `native-storage` | Ampliare corruzione/permessi e trasferimento end-to-end; eseguire i nuovi test su Kubuntu |
| Native logging | Test e script dedicato già presenti | Uniformità degli adattatori e catena completa errore → log → MessageBox per target |
| Backend Google Drive Web | Test unitari inline per PKCE, callback, query e selezione file | HTTP, CORS/CSRF, limiti richiesta, token e API Drive con server simulato |
| Helper Cargo Linux | Script di test locale dedicato | Estendere i controlli agli altri script e alla suite generale |
| Web UI | Playwright per navigazione, CRUD To Do, persistenza IndexedDB/reload e test import/export JSON locale aggiunti | Verificare su Kubuntu la nuova copertura JSON; ampliare tastiera, responsive, dialoghi e regressioni |
| Native UI | Server MCP integrato Slint 1.19.1, etichette accessibili e driver E2E condiviso per Desktop/Android | Implementazione pubblicata; prima compilazione/esecuzione Kubuntu e AVD ancora da raccogliere |
| Android/iOS | Android: build di test MCP e UI E2E su AVD; iOS: script di build | Verifica runtime Android ancora da raccogliere; UI iOS non coperta |

L'inventario è una ricognizione del branch, non una misura completa della copertura delle singole righe di codice. Prima di dichiarare una copertura percentuale occorre generare report dagli strumenti e verificare quali moduli siano effettivamente inclusi.

## 3. Architettura proposta

### Livello A — Rust

Usare `cargo test --workspace --locked` come base comune, con directory `CARGO_TARGET_DIR` separata per host e componente.

Ampliare i test in:
- dominio Ciao, Indovinello e To Do;
- validazione JSON, ID, schema e round-trip;
- storage Native e Web, incluse condizioni di errore e rollback;
- backend Google Drive Web, separando logica HTTP, configurazione, token e portachiavi;
- logging, panic hook e presentazione errori;
- callback OAuth desktop/iOS e gestione dei casi di errore.

Le dipendenze esterne devono essere sostituibili nei test. Per Google OAuth/Drive usare un server HTTP locale con risposte controllate; per portachiavi e filesystem usare adattatori temporanei/in memoria. Non inviare richieste ai servizi reali durante i test ordinari.

### Livello B — Python come orchestratore

Estendere l'orchestratore Python già presente in `scripts/test/test-suite.py`, mantenendo un entry point unico:

```bash
python scripts/test/test-suite.py
```

Il runner dovrà:
- individuare la root del repository e l'host;
- impostare le directory `build/<host>/...` senza usare `target/` nella root;
- eseguire test Rust, `cargo fmt --check`, Clippy, controlli script e build Web;
- avviare e fermare i processi necessari con timeout e cleanup garantito;
- raccogliere stdout/stderr, codici di uscita e log;
- produrre report JUnit XML e un riepilogo JSON/HTML;
- distinguere PASS, FAIL, SKIP e BLOCKED, indicando il motivo;
- non cancellare cache, credenziali, archivi o dati preesistenti.

Il runner non deve mascherare errori di compilazione né convertire un test saltato in un successo.

### Livello C — Browser Web

Usare Playwright con binding Python per test end-to-end su Chromium; aggiungere Firefox/WebKit quando la stabilità e i runner lo consentono.

Copertura iniziale:
- apertura e navigazione delle pagine Ciao, Indovinello e To Do;
- input validi/non validi e messaggi;
- creazione, completamento, eliminazione e duplicati To Do;
- import/export JSON, file malformati e versioni non supportate;
- persistenza IndexedDB dopo reload;
- tastiera, focus, dialoghi e gestione Esc/Invio/Spazio;
- layout desktop e viewport mobile;
- ripetizione dei casi noti intermittenti e raccolta screenshot/tracce al fallimento.

Usare profili browser temporanei e dati sintetici. Per i file usare fixture create durante il test, mai gli archivi personali.

### Livello D — Native e dispositivi

Prima scelta: test Rust d'integrazione sui confini tra callback, dominio, storage e servizi. Per la UI Slint 1.19.1 è stato scelto il server MCP integrato (`slint/mcp`), attivato dalla feature locale `ui-testing`: permette di interrogare l'albero UI, trovare controlli per ruolo/etichetta, cliccare, inserire testo, inviare tasti e acquisire screenshot senza coordinate arbitrarie. Le build di test impostano `SLINT_EMIT_DEBUG_INFO=1`; il listener è limitato a `127.0.0.1:8091` e non viene attivato nelle build normali.

Implementazione pubblicata:
- Linux Desktop: `scripts/test/test-native-ui-e2e.py --target desktop` compila e avvia l'app reale con profilo dati XDG temporaneo;
- Android: lo stesso driver controlla l'app reale sull'AVD; `CIAO_GUI_UI_TESTING=1 bash scripts/run/run-androidOS.sh` compila la variante MCP e avvia l'Activity con l'extra di test, quindi ADB inoltra la porta locale;
- `scripts/test/test-suite.py` espone gli step espliciti `native-ui-e2e` e `android-ui-e2e`, non inclusi in `--step all`.

Scenari condivisi: navigazione Ciao/Indovinello/To Do, invio di un saluto e di un'ipotesi, creazione gruppo/attività, completamento/riapertura, riavvio e verifica persistenza, eliminazione separata dell'attività e del gruppo e verifica di entrambe le eliminazioni dopo riavvio. La fase Android corrente dà priorità agli AVD per la ripetibilità; i dispositivi fisici non sono vietati e potranno essere aggiunti in seguito. iOS Simulator resta un'attività futura.

La prima esecuzione di compilazione/runtime Desktop e Android AVD è ancora da raccogliere: l'implementazione pubblicata non equivale a test superato. Import/export, selettore file, Google Drive, permessi di sistema, tastiere virtuali e comportamenti specifici del produttore restano fuori da questa prima tranche e potranno richiedere verifiche assistite.

## 4. Problemi intermittenti e non riproducibili

Per ogni segnalazione registrare:
- piattaforma, versione OS, build e profilo;
- schermata e sequenza minima di azioni;
- stato iniziale dei dati e dimensione/numero degli elementi;
- ordine temporale di input, callback, focus e aggiornamenti UI;
- primo errore utile e log correlati, senza segreti.

Classificazione:
- **Riproducibile:** test di regressione deterministico obbligatorio.
- **Intermittente:** stress test ripetuto, sincronizzazione esplicita e tracing; non usare `sleep` come unica soluzione.
- **Non riprodotto:** resta aperto con strumentazione diagnostica; non viene dichiarato risolto.
- **Dipendente da servizio esterno:** test simulato nella CI e smoke test live separato.
- **Dipendente da hardware/OS:** test automatico del codice comune più verifica assistita sul target reale.

Caso prioritario già descritto nel registro: primo avviso di gruppo duplicato in To Do, il cui testo può essere sostituito dal messaggio di attività vuota dopo Invio. Il test dovrà controllare focus, ordine degli eventi e stabilità del messaggio, senza affidarsi a pause arbitrarie.

## 5. Esecuzione esclusivamente locale

La suite viene eseguita localmente con strumenti gratuiti installabili sull'host di sviluppo.

1. **Baseline Rust:** formattazione, test dei package, controlli Native e WebAssembly e sintassi degli script.
2. **Analisi statica:** Clippy e controlli di configurazioni/script, quando gli strumenti sono disponibili.
3. **Web:** build Trunk e test Playwright headless con browser locale.
4. **Native:** test d'integrazione e, dove tecnicamente supportato, automazione UI sul desktop Linux.
5. **Dispositivi:** Android su emulatore/dispositivo disponibile; iOS resta legato a macOS/Xcode e non rientra nell'esecuzione Kubuntu.
6. **Stress e regressioni:** ripetizione controllata dei casi intermittenti, con timeout, log e report locali.

I report restano sotto `build/linux/test-reports`; nessuna credenziale, archivio personale o dato utente deve essere caricato su servizi esterni.

## 6. Ordine di implementazione

| Fase | Risultato richiesto | Criterio di completamento |
|---|---|---|
| 1. Baseline | Runner locale e inventario dei test esistenti | Un comando esegue i test già presenti e restituisce esiti corretti |
| 2. Correzione bug | Riproduzioni mirate dei problemi reali e correzioni applicative | Ogni bug riproducibile ha un test rosso prima della correzione e verde dopo |
| 3. Integrazioni a rischio | Test di contratto solo sui confini che hanno difetti o requisiti concreti | Il comportamento tra componenti è dimostrato senza duplicare test unitari |
| 4. Flussi funzionali | Verifiche end-to-end dei percorsi utente prioritari | I flussi principali funzionano sui target supportati; limiti hardware/OS sono espliciti |
| 5. Consolidamento locale | Un solo comando locale, report e ripetizione dei casi intermittenti | La suite gira su Kubuntu senza servizi cloud e distingue PASS, FAIL, SKIP e BLOCKED |

## 7. Regole per chiudere un problema

Un problema si chiude soltanto quando:
- esiste un test automatico che falliva prima e passa dopo la correzione, oppure una prova assistita motivata quando l'automazione è impossibile;
- il test è ripetibile e non dipende da dati o credenziali personali;
- il test viene eseguito nella suite locale e sul target pertinente;
- la documentazione collega problema, test, piattaforme coperte e commit.

Un test che non riesce a riprodurre un'anomalia intermittente non è una prova di correzione. Le attività non automatizzabili restano elencate separatamente, con motivazione e procedura minima.


## 8. Ciclo di segnalazione durante il test manuale

Il test manuale dell'utente deve alimentare direttamente la suite automatica: una segnalazione non resta una nota libera, ma diventa un caso riproducibile e, quando possibile, una regressione permanente.

### Raccolta immediata

Dopo aver incontrato un errore su Kubuntu, dalla root del repository eseguire:

```bash
python3 scripts/diagnostics/capture-test-incident.py
```

Lo script:
- raccoglie piattaforma, versioni Python/Rust/Cargo e commit locale quando disponibili;
- recupera il riepilogo dell'ultima esecuzione della suite;
- chiede schermata/funzione, passaggi, risultato atteso, risultato osservato e frequenza;
- crea un rapporto Markdown in `build/linux/test-reports/`;
- non invia dati in rete, non legge credenziali e non copia log grezzi o archivi applicativi.

Il rapporto va condiviso nella conversazione insieme, se necessario, al messaggio d'errore o a uno screenshot senza dati personali. Non inserire password, token, Client Secret o dati riservati.

### Gestione della segnalazione

Per ogni errore:
1. classificare piattaforma, componente e gravità;
2. verificare se esiste già una segnalazione o un test che copre lo stesso comportamento;
3. riprodurre il problema con fixture isolate e dati sintetici;
4. aggiungere prima la regressione automatica, quando tecnicamente possibile;
5. correggere il codice senza alterare dati reali dell'utente;
6. eseguire il test mirato e la suite completa pertinente;
7. aggiornare il registro problemi e la documentazione con diagnosi, commit ed evidenze.

Se il problema dipende da hardware, sistema operativo o servizio reale, automatizzare comunque i controlli del codice comune e la raccolta diagnostica; lasciare manuale soltanto il passaggio che richiede quel contesto.

### Stato dell'integrazione

La raccolta locale della segnalazione è implementata. È stato aggiunto un primo smoke test browser Playwright locale, richiamabile con `python3 scripts/test/test-suite.py --step web-e2e`: avvia Trunk, apre Chromium headless e verifica apertura, titolo, flusso Ciao e navigazione Indovinello/To Do. Playwright e Chromium sono predisposti da `scripts/setup/update-environment.sh` in un ambiente virtuale isolato sotto `build/linux/web-e2e-venv`; lo step non entra nella suite ordinaria e registra `BLOCKED` se l'aggiornamento non è stato eseguito.

Il primo avvio su Kubuntu il 2026-12-20 è risultato `BLOCKED` perché Playwright Python non era installato (`PASS=0 FAIL=0 BLOCKED=1`). Dopo l'aggiornamento dell'ambiente sono emersi e sono stati corretti due problemi del test: il pulsante hamburger era nascosto a viewport desktop 1280 px (la media query desktop parte da 860 px) e un commento Python con sequenze `\\n` letterali inglobava l'inizializzazione di `page`. Il test usa ora viewport 800×800. L'utente ha inoltre segnalato che prima di gestire l'SDK ha dovuto eseguire manualmente `android update`: `scripts/setup/update-environment.sh` ora aggiorna automaticamente Android CLI prima dei comandi SDK. L'automazione della riproduzione delle segnalazioni, la conversione assistita dei report in test di regressione e l'aggancio automatico dei log applicativi restano fasi successive.

Verifica runtime Kubuntu (2026-12-20): lo smoke test iniziale ha superato sei controlli: apertura UI, titolo Ciao-GUI, flusso Ciao, navigazione Indovinello, navigazione To Do e assenza di errori JavaScript runtime (`PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0, durata 2,011 s). Report `build/linux/test-reports/web-e2e-latest.json`; log Trunk `build/linux/test-reports/web-e2e-trunk.log`. Il test è stato poi esteso con dati sintetici in un contesto Chromium isolato: creazione gruppo/attività, completamento, lettura diretta IndexedDB, ripristino dopo reload, eliminazione attività/gruppo e verifica della persistenza delle eliminazioni. Questa nuova estensione è pubblicata ma non ancora eseguita su Kubuntu. Restano fuori copertura import/export JSON, casi di errore IndexedDB, responsive multi-viewport, tastiera/accessibilità, dialoghi e Google Drive.


Esito parziale Kubuntu 2026-12-20 della copertura To Do/IndexedDB: apertura UI, titolo, flusso Ciao, navigazione e creazione gruppo superati. Il test si è fermato alla creazione attività perché il selettore `.todo-task` corrispondeva contemporaneamente alle righe desktop e mobile presenti nel DOM. Il runner è stato corretto usando `.todo-task:visible`; l'intera estensione CRUD/IndexedDB resta da verificare nuovamente su Kubuntu.


Esito Kubuntu 2026-12-20 della seconda esecuzione CRUD/IndexedDB: superati apertura UI, titolo, flusso Ciao, navigazione Indovinello/To Do, creazione gruppo, creazione attività e lettura diretta di IndexedDB con attività completata persistita. Dopo il reload il test cercava subito `.todo-page` e scadeva: il reload riporta l'applicazione alla schermata iniziale. Corretto il runner per riaprire To Do tramite il menu prima di verificare il ripristino; la correzione resta da verificare su Kubuntu.

Esito Kubuntu 2026-12-20 dopo la correzione del flusso post-reload: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0, durata 2,74 s. Tutti i 12 controlli E2E superati: apertura UI, titolo, Ciao, navigazione, creazione gruppo/attività, persistenza IndexedDB dell'attività completata, ripristino di gruppo e attività dopo reload, eliminazione attività e gruppo con persistenza e assenza di errori JavaScript runtime. La copertura CRUD/IndexedDB essenziale è verificata su Kubuntu con dati sintetici e browser isolato. Import/export JSON locale è stato eseguito su Kubuntu: rifiuto del JSON malformato senza alterare IndexedDB, importazione valida persistita ed export verificato sono PASS. La stessa esecuzione è poi fallita nel cleanup per selettori desktop usati a viewport mobile; corretti i selettori del runner. Resta da ripetere il test completo; rimangono inoltre errori IndexedDB, responsive multi-viewport, tastiera/accessibilità, dialoghi e Google Drive.


Estensione E2E import/export JSON implementata nel runner Playwright: usa file JSON sintetici, verifica che un file malformato venga rifiutato senza modificare IndexedDB, importa un archivio valido derivato dai dati del test ed esporta il contenuto corrente verificando il download. Non usa Google Drive né archivi personali. La nuova copertura è stata eseguita su Kubuntu: i tre controlli di import/export sono PASS. La fase di pulizia successiva ha rilevato un selettore errato nel test, già corretto su `da-sistemare`; la suite completa resta da ripetere.


Esito Kubuntu 2026-12-20 della ripetizione E2E dopo la correzione dei selettori mobile: i 3 controlli JSON (rifiuto del file malformato, importazione valida e download export) sono PASS; il runner si interrompe poi attendendo il gruppo importato nella UI mobile. IndexedDB contiene già correttamente il gruppo e l'attività importati. Diagnosi: le righe della lista usavano come chiave soltanto l'ID, mentre `TodoMobileRow` conserva l'etichetta iniziale in `StoredValue`; importando dati con gli stessi ID ma nomi/testi diversi, Leptos riutilizzava la riga senza aggiornare l'etichetta. Corretto `todo_list_rows` includendo nome gruppo/testo attività nella chiave, così una modifica del contenuto ricrea la riga. Correzione pubblicata su `da-sistemare`; test runtime completo ancora da ripetere su Kubuntu.


Aggiornamento Kubuntu 2026-12-20: dopo il fix delle chiavi delle righe, l'utente ha verificato PASS per tutti i controlli fino a import/export JSON (12 PASS). Il cleanup fallisce perché il viewport Playwright 800×800 attiva il menu overlay ma non il layout To Do mobile: il CSS mostra `.todo-mobile-workspace` solo a larghezza massima 700 px. Il runner è stato corretto a 680×800; la nuova esecuzione completa è in attesa di verifica su Kubuntu. Non classificare ancora import/export e cleanup end-to-end come copertura completa verificata.

Aggiornamento Kubuntu 2026-12-20: il fallimento dopo i tre controlli JSON PASS è dovuto a una seconda soglia responsive, non ai dati importati. Il menu overlay richiede meno di 860 px, mentre il workspace To Do mobile richiede al massimo 700 px; a 800 px il workspace To Do è ancora desktop e `.todo-mobile-group` risulta correttamente nascosto. Il runner conserva quindi 800×800 per i flussi desktop e cambia a 680×800 soltanto per verificare ed eliminare le righe mobile. Correzione pubblicata su `da-sistemare`; resta da ripetere il test E2E completo su Kubuntu.


Il runner E2E è stato completato nell'allineamento al viewport mobile 680×800: oltre alla soglia CSS corretta (≤700 px), creazione gruppo/attività e ripristino dopo reload usano ora i controlli mobile visibili. Stato: correzione pubblicata su `da-sistemare`, in attesa di nuova esecuzione Kubuntu; nessun esito PASS attribuito a questa modifica finché il test non viene ripetuto.


Esito Kubuntu 2026-12-20 — ripetizione completa Playwright E2E dopo l'allineamento al layout mobile 680×800: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0, durata 2,918 s. Superati tutti i 15 controlli: apertura UI, titolo, flusso Ciao, navigazione Indovinello/To Do, creazione gruppo e attività, persistenza IndexedDB e ripristino dopo reload, rifiuto JSON malformato senza modifiche, import JSON valido persistito, export con download `todo.json`, eliminazione attività e gruppo con persistenza e assenza di errori JavaScript runtime. La copertura CRUD, IndexedDB e import/export JSON locale è quindi verificata su Kubuntu con dati sintetici e browser isolato; non vengono usati Google Drive, credenziali reali o archivi personali. Report: `build/linux/test-reports/web-e2e-latest.json` e `build/linux/test-reports/test-suite-web-e2e.json`; log Trunk: `build/linux/test-reports/web-e2e-trunk.log`. Restano fuori copertura errori IndexedDB, tastiera/accessibilità/dialoghi e verifica responsive su più viewport.

## 9. Incremento implementato — test Native Linux e Android

Sul branch `da-sistemare` sono stati aggiunti due step espliciti all'orchestratore locale:

- `native-logging`: richiama `scripts/test/test-native-logging.sh`. Copre test Rust, cablaggio MessageBox/logger, regressione Android (`android_main` inizializza il logger e il logger comune inoltra a Logcat con severità coerente), test unitario del dispatch/sanitizzazione NUL, casi write/flush simulati e prova runtime del logger su file temporanei. Non verifica da solo il Logcat reale del dispositivo e non viene incluso automaticamente in `--step all`, perché è un controllo mirato.
- `android-smoke`: usa `adb` su un solo dispositivo autorizzato, controlla l'installazione del package, esegue force-stop e avvio tramite launcher e verifica che il processo resti attivo. Non installa APK, non cancella i dati dell'app e non svuota Logcat. Un dispositivo assente, non autorizzato o ambiguo produce `BLOCKED`; un'app non installata o che termina subito produce `FAIL`.

Comandi:

~~~bash
python3 scripts/test/test-suite.py --step native-logging
python3 scripts/test/test-suite.py --step android-smoke
~~~

Per scegliere esplicitamente un dispositivo quando ce ne sono più di uno:

~~~bash
CIAO_GUI_ANDROID_SERIAL=emulator-5554 python3 scripts/test/test-suite.py --step android-smoke
~~~

**Stato:** implementazione pubblicata. Prima esecuzione Kubuntu 2026-12-21: `native-logging` ha rilevato un bug nel runner (`run_command()` chiamato senza `results`); corretto nel commit `6e0f8fd` per entrambi i nuovi step. `android-smoke` è risultato `BLOCKED` perché non erano presenti dispositivi ADB autorizzati. Il test Native deve essere ripetuto dopo il pull della correzione; lo smoke Android quando un dispositivo è autorizzato. Il report viene generato nella directory `build/linux/test-reports` dall'orchestratore.

### Incremento storage Native Linux

È stato aggiunto lo step locale `native-storage` in `scripts/test/test-suite.py`, separato dalla suite ordinaria:

~~~bash
python3 scripts/test/test-suite.py --step native-storage
~~~

Lo step esegue i test del modulo `todo::storage::tests` del crate Native. La copertura aggiunta usa esclusivamente percorsi temporanei e verifica:
- round-trip di salvataggio e rilettura JSON;
- sostituzione di un archivio già esistente;
- rollback dello stato in memoria quando il salvataggio restituisce errore;
- conservazione del file originale in presenza di un errore filesystem;
- regressioni già presenti per archivio assente e JSON non valido.

La logica di salvataggio è stata separata in una funzione interna che accetta il percorso esplicito; il flusso di produzione continua a usare la directory dati standard. Il test di rollback inietta un errore nel callback di salvataggio, mentre il test filesystem usa un percorso temporaneo non valido. Nessun test tocca l'archivio reale dell'utente.

**Stato:** implementazione pubblicata su `da-sistemare`; esecuzione su Kubuntu ancora da raccogliere. Non dichiarare la copertura verificata prima dell'esito runtime locale.

### Passi successivi

1. Eseguire su Kubuntu gli step `native-storage` e `android-smoke` quando ADB rileva un dispositivo autorizzato; correggere eventuali problemi.
2. Completato su Kubuntu il 2026-12-21: `python3 scripts/test/test-suite.py --step native-storage` PASS=1, FAIL=0, BLOCKED=0, SKIP=0; tutti i 9 test sono PASS, inclusi JSON corrotto, errore lettura e fallimento scrittura temporanea con archivio originale conservato. Resta da valutare una prova POSIX dei permessi con un utente non privilegiato, senza rendere i test dipendenti dall'utente root.
3. Backend Google Drive Web: prima tranche implementata su `da-sistemare` con sette test OAuth basati su server HTTP locale e token/callback sintetici (form authorization-code, scope, refresh token assente/presente, refresh riuscito, `invalid_grant` e errore temporaneo). Verifica Kubuntu completata il 21/12/2026: `python3 scripts/test/test-suite.py --step web-tests` PASS, 14 test Rust superati, 0 falliti; riepilogo suite `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. La tranche Drive Files API iniziale è stata verificata su Kubuntu il 21/12/2026: 21 test superati. Una revisione successiva ha corretto la paginazione della ricerca e aggiunto due test; i 23 test aggiornati sono in attesa di nuova esecuzione Kubuntu. I sette test HTTP simulati coprono ricerca, creazione multipart, aggiornamento, download, backup assente, duplicati e risposta HTTP 403. La ricerca paginata, la validazione JSON e la struttura multipart sono state aggiunte dopo la revisione; attendono verifica runtime Kubuntu. Popup GIS e OAuth live restano verifiche manuali separate. Per Android, dopo aver verificato lo smoke test, introdurre test strumentati solo dove l'interfaccia Slint espone controlli identificabili e accessibili: To Do locale/persistenza e poi import/export tramite selettore file.
4. Valutare l'automazione della UI Native Linux dopo aver verificato la possibilità di identificare i controlli Slint senza dipendere da coordinate e ritardi arbitrari.

Non considerare `native-logging` e `android-smoke` come test funzionali completi: sono rispettivamente un test del logging e uno smoke test del ciclo di vita. Gli step UI E2E Native Desktop e Android AVD sono separati e, allo stato attuale, implementati ma non ancora verificati runtime.


Esito Kubuntu 2026-12-21 — `python3 scripts/test/test-suite.py --step native-logging` ripetuto dopo il fix di `run_command`: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Superati 41 test Rust (24 ciao-core, 13 ciao-gui-native, 4 ciao-i18n), cablaggio statico MessageBox/logger, 3 test write/flush e prove runtime del logger su file e stderr con fallback. La parte Native logging automatizzata è quindi verificata su Kubuntu. Restano manuali il rendering grafico del MessageBox e la conferma pratica dei guasti filesystem; i test write/flush usano guasti simulati. Lo smoke Android rimane in attesa di un dispositivo ADB autorizzato.


Esito Kubuntu 2026-12-21 — `python3 scripts/test/test-suite.py --step native-storage`: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Tutti i 6 test `todo::storage::tests` sono PASS, inclusi round-trip, sostituzione archivio, rollback in memoria dopo errore di scrittura simulato e conservazione del file originale in caso di errore filesystem reale su percorso temporaneo. Nessun dato dell'applicazione è stato modificato. La copertura automatizzata storage To Do Native Linux è verificata su Kubuntu.


### Estensione regressioni storage Native Linux — implementata, in attesa di esecuzione

Aggiunti tre casi al modulo `todo::storage::tests`:
- JSON sintatticamente corrotto: il caricamento fallisce e i byte originali restano invariati;
- errore di lettura filesystem (percorso directory invece di file): viene restituito un errore;
- impossibilità deterministica di creare/scrivere il file temporaneo: il salvataggio fallisce e l'archivio precedente resta leggibile e invariato.

Il terzo caso simula un impedimento di scrittura tramite collisione directory/file, anziché modificare i permessi POSIX: in questo modo è deterministico anche quando il test viene eseguito come root. Non equivale a una prova del bit `chmod`/ACL sul filesystem reale. I test usano esclusivamente directory temporanee. Eseguire `python3 scripts/test/test-suite.py --step native-storage`; non attribuire PASS finché non arriva il risultato locale.


### Esito Kubuntu 2026-12-21 — regressioni storage Native Linux

Eseguito dall'utente `python3 scripts/test/test-suite.py --step native-storage` dopo il pull del commit `c4b2401`: PASS=1, FAIL=0, BLOCKED=0, SKIP=0, exit 0. Tutti i 9 test `todo::storage::tests` sono PASS (9 passed, 0 failed), inclusi i tre casi aggiunti: JSON malformato senza alterazione dei byte originali, errore di lettura filesystem segnalato e fallimento deterministico della scrittura temporanea con conservazione dell'archivio precedente. Verifica eseguita su Kubuntu; report locale: `build/linux/test-reports/test-suite-native-storage.json`.


### Backend Google Drive Web — test OAuth con HTTP simulato

Il package `ciao-gui-web-server` mantiene gli endpoint OAuth e il refresh token separati dal browser. Le funzioni di scambio del codice e rinnovo access token sono state estratte in helper con endpoint HTTP e operazioni sul token iniettabili, lasciando invariato il percorso di produzione. Questo permette test locali su loopback senza chiamare Google e senza accedere al portachiavi reale.

Aggiunti test con server HTTP temporaneo per:
- verifica dei parametri form dello scambio authorization-code (client ID/secret, code, grant type e redirect URI) e salvataggio del refresh token tramite callback simulata;
- rifiuto dello scope Drive mancante senza salvare il token;
- rifiuto della prima connessione se Google non restituisce un refresh token;
- accettazione di una nuova autorizzazione senza refresh token quando ne esiste già uno;
- rinnovo riuscito e restituzione dell'access token senza cancellare il refresh token;
- risposta `invalid_grant`: cancellazione del token tramite callback e richiesta di nuova autorizzazione;
- errore HTTP temporaneo: nessuna cancellazione del refresh token.

Esecuzione su Kubuntu: `python3 scripts/test/test-suite.py --step web-tests` (internamente `cargo test --locked -p ciao-gui-web-server`). I test usano solo un server HTTP locale effimero, token sintetici e callback in memoria; non usano credenziali, keyring o account Google reali. Implementazione pubblicata su `da-sistemare`; esito Kubuntu ancora da raccogliere. Questa tranche non copre ancora le chiamate Drive Files API (ricerca, creazione, aggiornamento e download) né il popup Google Identity Services nel browser.


### Backend Google Drive Web — Drive Files API con HTTP simulato

Le funzioni di ricerca, creazione, aggiornamento e download sono state separate in helper che accettano endpoint HTTP iniettabili. Il percorso di produzione continua a usare gli endpoint Google ufficiali; i test usano un server HTTP temporaneo su loopback, token sintetici e risposte controllate, senza account Google, credenziali o portachiavi.

Aggiunti sette test di integrazione HTTP:
- ricerca del backup con query `appProperties`, root, `trashed=false`, limite risultati e autorizzazione Bearer;
- prima esportazione: ricerca vuota seguita da creazione multipart con nome, MIME type, root e proprietà private del backup;
- esportazione successiva: PATCH del file già trovato, senza creare un duplicato;
- download del file identificato con `alt=media`;
- import da Drive senza backup: errore e nessuna seconda richiesta;
- più backup contrassegnati: errore senza modificare alcun file;
- errore HTTP 403 nella ricerca: propagazione del dettaglio e nessuna richiesta successiva.

I test sono inclusi nello step esistente `python3 scripts/test/test-suite.py --step web-tests` (package `ciao-gui-web-server`). Implementazione pubblicata su `da-sistemare`; esito Kubuntu ancora da raccogliere. I test verificano il protocollo HTTP e il comportamento del client contro risposte simulate, non la compatibilità live con Google Drive né l'interfaccia popup GIS. La validazione dell'archivio JSON importato e il flusso browser restano coperture separate.


### Revisione qualità test backend Google Drive — correzioni

Revisione critica dei test già presenti: la copertura era utile, ma la ricerca Drive non seguiva `nextPageToken` e poteva quindi non rilevare backup duplicati distribuiti su più pagine. Corretto `find_file_id_with` per seguire le pagine e interrompersi appena sono stati trovati almeno due backup; rileva anche token di pagina ripetuti. La query richiede ora `nextPageToken` nei campi restituiti.

Aggiunta regressione HTTP con un backup nella prima pagina e un secondo nella pagina successiva: l'esportazione/importazione deve rifiutare l'ambiguità. Aggiunta copertura diretta della validazione JSON nel percorso condiviso usato dall'import Drive, sia per archivio valido sia per struttura non valida. Il test multipart ora controlla i delimitatori MIME, le due intestazioni Content-Type e la chiusura del boundary, non soltanto la presenza di stringhe.

Questi test restano simulazioni HTTP su loopback: non dimostrano l'interoperabilità live con Google. Il retry completo dopo HTTP 401 e il flusso GIS nel browser restano fuori da questa tranche.


### Revisione qualità backend Drive — correzioni

La revisione ha individuato un difetto concreto: la ricerca dei backup non seguiva `nextPageToken` e poteva non rilevare duplicati oltre la prima pagina. Ora la ricerca richiede il campo `nextPageToken`, segue le pagine e interrompe la scansione appena individua due file; token ripetuti vengono rifiutati per evitare cicli. Il modello Rust associa esplicitamente il nome JSON camelCase `nextPageToken`.

Aggiunti test HTTP con due backup distribuiti su pagine diverse, test della validazione JSON nel percorso condiviso di importazione e controlli strutturali del multipart (due parti, Content-Type e delimitatore finale). Questi sono test simulati su loopback, non una verifica live di Google Drive. Il retry completo dopo HTTP 401 e il flusso GIS nel browser restano ancora da verificare.


Nota di accuratezza: il precedente PASS 21/21 si riferisce al codice precedente alla correzione della paginazione. Dopo la revisione non attribuire PASS ai 23 test aggiornati finché l'utente non ripete lo step su Kubuntu.


Aggiornamento revisione Drive 2026-12-21: la prima esecuzione Kubuntu dei 23 test aggiornati ha dato 21 PASS e 2 FAIL, entrambi dovuti ai test introdotti: fixture JSON senza `schema_version` e asserzioni multipart con capitalizzazione errata delle intestazioni. Corretti nel commit `05d72899b1525c4c8464c5ebac5a97a57b187c52`. La nuova esecuzione su Kubuntu è ancora necessaria; non considerare verificati i 23 test.


Aggiornamento Kubuntu 2026-12-21: seconda esecuzione dei 23 test backend Web conclusa con 22 PASS e 1 FAIL. È passato anche il test della paginazione multi-page e della validazione JSON; l'unico errore è rimasto nell'asserzione del boundary multipart, resa fragile dall'estrazione dalle intestazioni HTTP normalizzate. Correzione pubblicata nel commit `cb736b428fe3f9a69291825f6e6681056f508842`: il test estrae ora il boundary dal corpo MIME e ne verifica la corrispondenza con l'intestazione, oltre alle due parti JSON e al delimitatore finale. In attesa di nuova esecuzione Kubuntu; non classificare la tranche 23/23 come verificata.

Aggiornamento Kubuntu 2026-12-21: la terza esecuzione dei 23 test backend Web ha dato ancora 22 PASS e 1 FAIL. L'errore era nel server HTTP simulato del test: reqwest invia la richiesta multipart con Transfer-Encoding: chunked, mentre il mock leggeva soltanto Content-Length e quindi il corpo acquisito non iniziava dal boundary MIME. Corretto il mock per decodificare i chunk HTTP prima di verificare la struttura multipart; il codice di produzione dell'upload non è stato modificato. La correzione è pubblicata su da-sistemare e resta in attesa di una nuova esecuzione Kubuntu.


Aggiornamento Kubuntu 2026-12-21: quarta esecuzione dei 23 test backend Web ancora con 22 PASS e 1 FAIL. Il panic avviene nell'asserzione multipart che estraeva il boundary dal corpo ricostruito dal mock HTTP. La costruzione del corpo è stata estratta nella funzione condivisa multipart_body e coperta da un test unitario diretto sulle due parti JSON, intestazioni e boundary finale; il test HTTP non analizza più il corpo ricostruito dal mock e mantiene i controlli su endpoint, autorizzazione, metadati e intestazioni. Modifica pubblicata su da-sistemare, in attesa di nuova esecuzione Kubuntu.


### Esito Kubuntu 2026-12-21 — backend Google Drive Web, tranche corretta

Dopo il pull fino al commit `ddfec9c`, l'utente ha eseguito `python3 scripts/test/test-suite.py --step web-tests`: tutti i **24 test Rust** del package `ciao-gui-web-server` sono PASS (`24 passed; 0 failed; 0 ignored`); lo step termina con `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono quindi verificati su Kubuntu anche il test diretto di `multipart_body` (due parti JSON e boundary finale), il test HTTP di esportazione multipart, la ricerca paginata con rilevamento duplicati e la validazione JSON dell'import. Questo esito sostituisce gli stati precedenti «in attesa di nuova esecuzione» relativi alla tranche da 24 test. Restano fuori da questa verifica le chiamate live a Google Drive, il flusso GIS/OAuth nel browser e il retry completo dopo HTTP 401; i test usano server HTTP simulati su loopback e dati sintetici.


### Backend Google Drive Web — retry singolo dopo HTTP 401

Implementato su `da-sistemare` il retry dell'intera operazione Drive di import/export: dopo un solo `HTTP 401`, il backend rinnova l'access token usando il refresh token esistente e ripete la ricerca e l'operazione. Il secondo 401 viene restituito senza ulteriori tentativi; gli altri status, ad esempio 403, non attivano retry. Gli errori del rinnovo OAuth interrompono l'operazione.

Aggiunti test HTTP simulati per 401 nella ricerca prima della creazione, 401 durante l'aggiornamento di un backup esistente e 401 durante il download; test aggiuntivi verificano il mancato retry su 403 e il limite a due tentativi. I server sono locali su loopback e i token sono sintetici.

**Stato:** verificato su Kubuntu il 2026-12-21 dopo il pull fino a `5248284`: `python3 scripts/test/test-suite.py --step web-tests` ha restituito 29/29 test PASS, 0 failed, 0 ignored; step PASS, exit 0. Restano esclusi chiamate live a Google Drive e flusso GIS/OAuth nel browser.


### Backend Google Drive Web — errori durante il rinnovo del token nel retry

Aggiunti due test unitari per precisare i confini del retry: se il recupero iniziale dell'access token fallisce, l'operazione Drive non parte; se una richiesta Drive restituisce 401 ma il successivo rinnovo OAuth fallisce (es. HTTP 503), l'operazione non viene ripetuta e viene propagato l'errore di rinnovo. I test usano callback e token sintetici, senza rete Google né portachiavi reale.

**Stato:** test implementati su `da-sistemare`; esecuzione Kubuntu ancora da raccogliere. Non conteggiare i due casi come verificati finché non viene eseguito `python3 scripts/test/test-suite.py --step web-tests`.


Aggiornamento Kubuntu 2026-12-21: prima esecuzione dei 31 test dopo l'aggiunta dei due casi di errore refresh OAuth: 30 PASS e 1 FAIL. L'unico FAIL era un'asserzione del test `drive_auth_retry_does_not_repeat_operation_when_token_refresh_fails_after_401`: il messaggio restituito inizia con `Rinnovo` maiuscolo, mentre l'asserzione cercava `rinnovo` minuscolo (confronto case-sensitive). Il test ha comunque confermato un solo tentativo dell'operazione e il fallimento del refresh; la correzione limita l'intervento alla capitalizzazione attesa. Nuova esecuzione Kubuntu necessaria; non attribuire ancora PASS ai 31 test.


### Esito Kubuntu 2026-12-21 — backend Google Drive Web, retry e rinnovo OAuth

Dopo il pull fino al commit `688d85c`, l'utente ha rieseguito `python3 scripts/test/test-suite.py --step web-tests`: **31/31 test Rust PASS**, 0 failed, 0 ignored. Lo step riporta `[PASS] Test Rust backend Web`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono verificati anche i due casi aggiunti sui fallimenti del rinnovo OAuth: il fallimento del token iniziale impedisce l'avvio dell'operazione Drive; il fallimento del refresh dopo HTTP 401 impedisce il secondo tentativo e propaga l'errore OAuth. La precedente esecuzione 30/31 era dovuta soltanto a un'asserzione case-sensitive con iniziale minuscola; corretta l'asserzione, la nuova esecuzione è interamente superata. I test usano server HTTP loopback, callback e token sintetici: non verificano chiamate live a Google Drive, account reali, portachiavi reale o il flusso GIS/OAuth nel browser.

### Backend Web Linux — validazione intestazioni HTTP

Aggiunta copertura parser HTTP backend Linux: rifiuto Content-Length malformato/duplicato e Transfer-Encoding non supportato. Test implementati, esecuzione Kubuntu ancora da raccogliere.

### Backend Web Linux — esito verifica Kubuntu

Il test `python3 scripts/test/test-suite.py --step web-tests` è stato eseguito su Kubuntu dopo il pull del commit `3867e56`: **34 test Rust superati, 0 falliti, 0 ignorati** (`cargo test --locked -p ciao-gui-web-server`); step `[PASS] Test Rust backend Web`, riepilogo `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Confermati anche i tre nuovi test: `malformed_content_length_is_rejected`, `duplicate_content_length_is_rejected` e `transfer_encoding_is_rejected_explicitly`. Test locali su Kubuntu, senza chiamate Google live.

### Backend Web Linux — intestazioni HTTP ambigue

Estesa la validazione del parser: ora rifiuta qualsiasi intestazione duplicata (non soltanto `Content-Length`) e qualsiasi riga di intestazione priva di separatore `:`. Aggiunti i test `duplicate_origin_header_is_rejected` e `malformed_header_line_is_rejected`. **Stato: implementati, da eseguire su Kubuntu**; non conteggiare ancora questi due casi come verificati.

Nota diagnostica: la prima esecuzione dei tre casi di validazione header ha evidenziato due stringhe di test con `\\r\\n` letterali invece dei terminatori CRLF e un'asserzione rimasta sul vecchio testo di `Content-Length`. Corretti i test; la correzione è **in attesa di riesecuzione su Kubuntu**. Non considerare ancora i tre casi verificati.


Aggiornamento Kubuntu 2026-12-21: dopo la correzione dei terminatori CRLF, l'esecuzione dei 36 test backend Web ha dato 35 PASS e 1 FAIL (`malformed_header_line_is_rejected`). La causa era nel parser: `split_once(':')` intercettava i due punti di `http://` e accettava un nome intestazione contenente spazi. Corretto il parser validando i caratteri del nome secondo la sintassi token HTTP; la nuova validazione rifiuta nomi vuoti o contenenti caratteri non ammessi. La correzione è pubblicata su `da-sistemare`; esecuzione Kubuntu ancora da raccogliere.

Aggiornamento Kubuntu 2026-12-21: la seconda esecuzione dei 36 test backend Web ha dato 35 PASS e 1 FAIL (`malformed_header_line_is_rejected`). Diagnosi: il fixture usava `Origin http://...` senza separatore dopo il nome, ma conteneva comunque `:` nell'URL; `split_once(':')` lo interpretava come separatore e il test non raggiungeva il ramo che rifiuta una riga senza `:`. Il test è stato corretto usando `MalformedHeaderWithoutColon`, una riga priva di qualsiasi due punti. Il parser di produzione non è stato modificato in questa correzione. Nuova esecuzione Kubuntu necessaria; il caso non è ancora verificato.


### Esito Kubuntu 2026-12-21 — backend Web, validazione intestazioni HTTP

Dopo il pull fino al commit `13b287b`, l'utente ha eseguito `python3 scripts/test/test-suite.py --step web-tests`: **36/36 test Rust PASS**, 0 failed, 0 ignored. Lo step riporta `[PASS] Test Rust backend Web`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono verificati anche `duplicate_origin_header_is_rejected` e `malformed_header_line_is_rejected`; la fixture `MalformedHeaderWithoutColon` esercita correttamente il caso di riga priva di `:`. Questo esito risolve lo stato «in attesa di riesecuzione» registrato nelle note precedenti. I test backend Drive/OAuth continuano a usare server HTTP simulati su loopback e dati sintetici: non dimostrano chiamate live a Google Drive, account reali, portachiavi reale o il flusso GIS/OAuth nel browser.


### Regressione logging Native Android — 21 dicembre 2026

Il difetto individuato era duplice: `android_main` non passava da `main.rs` e quindi non inizializzava il logger/panic hook comuni; inoltre `logging.rs` scriveva su stderr senza un sink Logcat, mentre il bridge Android registrava soltanto alcuni eventi come ERROR. La correzione pubblicata su `da-sistemare` inizializza logger e panic hook all'avvio Android e instrada i livelli ERROR/WARN/INFO/DEBUG verso `__android_log_write`. Il test mirato è stato aggiunto a `scripts/test/test-native-logging.sh` e il test unitario verifica mapping delle priorità e sanitizzazione NUL. **Stato: codice e test pubblicati; test Kubuntu e prova Logcat su emulatore/dispositivo ancora da eseguire.**


### Esito Kubuntu 2026-12-21 — logging Android su emulatore

L'utente ha eseguito lo step `native-logging` dopo il pull del commit `78be7f6`: PASS, zero FAIL/BLOCKED/SKIP; 41 test Rust e controlli statici/unitari/runtime del logger superati. La build Android Debug per x86_64 è stata compilata, installata e avviata sull'AVD `Medium_Phone_API_37.0`. Logcat ha mostrato `INFO Avvio Ciao-GUI Native Android` e `INFO Inizializzazione della finestra principale`, confermando il percorso runtime verso Logcat. Il warning sul file locale è atteso per Android. **Stato: logger verificato su emulatore; test su dispositivo USB reale e verifica manuale della UI ancora pendenti.** Non confondere questo esito con un test E2E della UI.



### UI E2E Native — Desktop e Android

Il probe `android-ui-probe` resta una ricognizione non distruttiva: avvia l'app, acquisisce screenshot e gerarchia UIAutomator, ma non simula interazioni e non è un test funzionale.

Per i test funzionali è stato aggiunto un driver basato sul server MCP integrato in Slint 1.19.1. La feature `ui-testing` abilita `slint/mcp`; `SLINT_EMIT_DEBUG_INFO=1` include gli identificatori degli elementi. I controlli To Do, navigazione e campi testo espongono etichette accessibili. Il server ascolta su loopback, porta 8091, soltanto nella build di test.

Comandi Kubuntu:
```bash
python3 scripts/test/test-suite.py --step native-ui-e2e
```

Per Android, la fase corrente dà priorità agli AVD:
```bash
CIAO_GUI_UI_TESTING=1 bash scripts/run/run-androidOS.sh
```
Nel launcher selezionare Debug e un AVD: al termine dell'installazione il launcher avvia automaticamente lo step `android-ui-e2e` sullo stesso seriale. I dispositivi fisici non sono vietati: sono semplicemente fuori dal target prioritario di questa tranche.

Il driver verifica navigazione Ciao/Indovinello/To Do, invio di un saluto e di un'ipotesi, creazione gruppo/attività, completamento e riapertura, persistenza dopo riavvio, eliminazione separata dell'attività e del gruppo e persistenza di entrambe le eliminazioni. I dati Desktop sono isolati in XDG temporaneo; su Android usa nomi sintetici univoci e tenta la pulizia anche in caso di errore.

**Stato:** codice pubblicato su `da-sistemare`; prima compilazione e prima esecuzione runtime Kubuntu/AVD ancora da raccogliere. Non dichiarare PASS finché gli step non vengono eseguiti. Import/export, selettore file, Google Drive, permessi e dialoghi di sistema restano fuori da questa prima tranche.
