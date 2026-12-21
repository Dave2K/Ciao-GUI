# Test e verifiche locali

> **Indice per target:** per trovare i test da eseguire su Linux desktop, Web, Android AVD, Windows, macOS e iOS, consultare la nuova guida [Test organizzati per target](testing-by-target.md). Questa guida mantiene i criteri generali e i dettagli dei livelli di test; la guida per target indica quali controlli appartengono a ciascuna destinazione e quali esiti non vanno ripetuti.

**Ambito:** test automatizzati presenti nel repository, controlli Cargo e verifiche manuali per piattaforma.  
**Stato:** descrizione ricavata dai moduli di test, dai manifest e dalle configurazioni versionate; non è un rapporto di esecuzione dei test.

## Metodo di progettazione e categorie dei test

I test del progetto sono classificati per **finalità**. Le categorie sono complementari: un test di regressione, per esempio, può essere realizzato come test unitario, d'integrazione o end-to-end. Non si aggiungono test soltanto per aumentare il numero dei casi o la percentuale di copertura.

| Categoria | Scopo | Quando usarla |
|---|---|---|
| **Unitari** | Verificare una funzione o una regola isolata, con dipendenze controllate | Regole di dominio, validazioni, serializzazione, mapping e casi limite di una funzione |
| **Regressione di bug** | Riprodurre un difetto concreto e impedire che ricompaia | Ogni problema segnalato o individuato nel codice che sia riproducibile; è la categoria prioritaria quando si corregge un bug |
| **Integrazione / contratto** | Verificare che componenti o adattatori collaborino correttamente ai loro confini | Storage, filesystem, HTTP, OAuth/Drive simulati, logger, callback e servizi di piattaforma |
| **Funzionali end-to-end / smoke** | Verificare un flusso osservabile dell'applicazione nel suo ambiente | Navigazione e CRUD Web, avvio Native/Android, interazione UI e servizi reali quando necessario |

### Procedura obbligatoria per un bug riproducibile

1. **Individuare e descrivere il difetto:** piattaforma, versione/build, condizioni iniziali, sequenza minima per riprodurlo e risultato atteso/ottenuto. Non trasformare un'ipotesi in un bug confermato.
2. **Creare il test prima della correzione:** scegliere il livello più basso che riproduce davvero il problema. Il test deve fallire per la ragione attesa; un errore di compilazione o una fixture errata non costituiscono una riproduzione valida.
3. **Verificare il fallimento:** eseguire il test e conservare l'esito/log essenziale. Se il problema dipende da UI, OS, dispositivo o servizio non simulabile, predisporre una prova assistita ripetibile e dichiarare il limite.
4. **Correggere il codice dell'applicazione:** intervenire sul comportamento difettoso. Non indebolire le asserzioni, cambiare il risultato atteso o rimuovere il caso per ottenere un PASS.
5. **Rieseguire lo stesso test:** deve passare dopo la correzione; eseguire inoltre i controlli pertinenti per verificare che la modifica non rompa il comportamento vicino.
6. **Documentare il ciclo:** problema, riproduzione, causa, file corretti, test aggiunto, esito prima/dopo e verifiche ancora da fare. Non dichiarare verificato un test che non è stato eseguito sul target richiesto.

### Stati di avanzamento e conferma manuale

La presenza di test e la conferma dell'utente sono due evidenze distinte:

- **TESTATO**: i test pertinenti sono stati eseguiti e superati; la conferma visiva/manuale dell'utente resta eventualmente da raccogliere.
- **TESTATO E VERIFICATO**: oltre ai test superati, l'utente ha ripreso il target e ha confermato visivamente/manualmente il comportamento corretto.
- **VERIFICATO**: il primo controllo non ha rilevato il problema e non è stato necessario correggere il codice né creare un test correttivo.
- **DA SISTEMARE**: il difetto è presente o la correzione non è ancora completata.

Un'attività TESTATO può essere parcheggiata quando si passa a un altro target: i test già superati restano documentati e la conferma manuale viene raccolta al ritorno su quel target. Registrare gli stati per piattaforma, senza estendere automaticamente un risultato da un target agli altri. Il registro canonico e la guida per target applicano la stessa classificazione.

### Regole per evitare test senza valore

- Prima si cerca nel registro problemi, nelle segnalazioni e nel codice un comportamento difettoso concreto; poi si decide se serve un test.
- Un test nuovo è giustificato da un bug, da un confine tra componenti con rischio concreto o da un requisito funzionale non verificato. Non si aggiungono casi duplicati per gonfiare la suite.
- Preferire un test deterministico, isolato e mirato. Riutilizzare runner e helper già presenti; evitare script separati quando il test può essere integrato nel workflow esistente.
- Se il difetto non è riproducibile, raccogliere diagnostica e lasciare lo stato aperto: non inventare un test che simuli un problema diverso.
- Tenere distinti gli esiti **test automatico**, **verifica assistita su dispositivo** e **verifica manuale UI**. Un controllo statico del sorgente non dimostra da solo il comportamento runtime.
- La copertura e il numero di test sono indicatori secondari; il criterio principale è la correzione verificata di problemi reali e la protezione dei flussi usati dall'utente.


## 1.1 Suite automatizzata unificata

È disponibile il primo orchestratore Python, senza dipendenze Python aggiuntive:

```bash
python scripts/test/test-suite.py
```

Il comando individua autonomamente la root del repository e l'host, quindi esegue:
- validazione dei manifest Cargo;
- controllo della formattazione Rust;
- test Rust Native e crate condivisi;
- controllo di compilazione Native Linux con la directory Cargo isolata;
- test del backend Google Drive Web;
- controllo di compilazione WebAssembly;
- controllo sintattico degli script Bash disponibili.

Gli output Cargo sono separati in `build/<host>/native/cargo` e `build/<host>/web/cargo`. Il riepilogo JSON è scritto in `build/<host>/test-reports/test-suite-latest.json`. Un test fallito o un prerequisito obbligatorio mancante restituisce un codice di uscita diverso da zero; le verifiche non disponibili sono distinte dai test superati.

Questa è la **baseline automatizzata locale**. Il browser Playwright copre navigazione, CRUD To Do, persistenza IndexedDB dopo reload e import/export JSON locali. Sono disponibili step UI E2E Native Desktop e Android AVD basati sul server MCP integrato in Slint 1.19.1. I flussi UI E2E Desktop e Android AVD sono stati eseguiti e superati su Kubuntu il 21 dicembre 2026; non vanno ripetuti senza modifiche pertinenti. I test OAuth live restano separati e non sono certificati da questi E2E. Le lacune residue sono elencate nel [Piano di automazione e copertura](test-automation-plan.md).

### Smoke test browser Web (facoltativo, Kubuntu)

È disponibile uno step separato che avvia Trunk su una porta locale temporanea e usa Chromium headless tramite Playwright. Verifica apertura dell'applicazione, titolo, flusso di saluto e navigazione tra Indovinello e To Do. In un contesto Chromium isolato crea un gruppo e un'attività sintetici, completa l'attività, controlla IndexedDB, ricarica la pagina e verifica il ripristino. Prova inoltre a importare un JSON malformato verificando che l'archivio resti invariato, importa un archivio valido sintetico, esporta il contenuto corrente e controlla il file scaricato; infine elimina attività e gruppo e verifica la persistenza delle eliminazioni. Il backend Google Drive non viene avviato e non vengono usate credenziali reali.

Prerequisiti installati/aggiornati automaticamente da `scripts/setup/update-environment.sh` in un ambiente isolato `build/linux/web-e2e-venv`, senza installare pacchetti Python nel sistema. Lo script installa anche Chromium e le sue dipendenze di sistema. Quando viene rilevata la nuova Android CLI (`android`), lo script esegue prima `android update` e poi gestisce i pacchetti SDK: non è necessario aggiornare manualmente la CLI.

Esecuzione:

~~~bash
python3 scripts/test/test-suite.py --step web-e2e
~~~

La suite riconosce automaticamente l'ambiente virtuale anche quando viene avviata con `python3`. Lo step resta esplicito e non viene eseguito dalla suite ordinaria `--step all`. Se l'ambiente non è stato predisposto, il report indica `BLOCKED` e rimanda allo script di aggiornamento. Risultati e log Trunk sono salvati in `build/linux/test-reports/web-e2e-latest.json` e `web-e2e-trunk.log`.

La copertura IndexedDB verifica il ciclo CRUD essenziale e il ripristino dopo reload con dati sintetici. Import/export JSON locale verifica file malformati, mancata modifica dell'archivio in caso di errore, importazione valida e contenuto del download. Restano fuori casi IndexedDB corrotti o non disponibili, responsive su più viewport, tastiera, accessibilità/dialoghi e Google Drive.

### Test Native logging Linux (Kubuntu)

Lo step dedicato esegue `scripts/test/test-native-logging.sh`, che combina test Rust, controllo statico del collegamento MessageBox/logger e del percorso Android `android_main` → logger comune → Logcat, test unitari di severità/sanitizzazione e write/flush, oltre a una prova runtime del logger su file temporanei. Non sostituisce la verifica grafica del MessageBox né il controllo runtime Logcat su dispositivo. È separato dalla suite ordinaria:

~~~bash
python3 scripts/test/test-suite.py --step native-logging
~~~

### Test storage To Do Native Linux (Kubuntu)

Lo step dedicato esegue i test unitari del modulo storage Native con percorsi temporanei. Copre archivio assente/non valido, round-trip salvataggio/rilettura, sostituzione di un archivio esistente, rollback dello stato in memoria dopo un errore di scrittura simulato e conservazione del file originale in caso di errore filesystem. Nessun test legge o modifica la directory dati reale dell'applicazione.

Esecuzione:

~~~bash
python3 scripts/test/test-suite.py --step native-storage
~~~

Lo step richiede Kubuntu/Linux e Cargo. L'implementazione è pubblicata su `da-sistemare`; l'esito runtime deve essere registrato soltanto dopo l'esecuzione locale dell'utente. Il caso di errore di scrittura del callback è simulato; il test filesystem usa un percorso temporaneo non valido.

### Smoke test Android via ADB

Lo step `android-smoke` verifica un'app Ciao-GUI già installata su un solo emulatore o dispositivo autorizzato: controlla il package, arresta l'eventuale processo, invia l'intent launcher e verifica che il processo resti attivo. Non compila, non installa APK, non cancella dati applicativi e non svuota Logcat. Se sono collegati più dispositivi, selezionare quello desiderato tramite `CIAO_GUI_ANDROID_SERIAL`.

~~~bash
python3 scripts/test/test-suite.py --step android-smoke
~~~

Il test richiede Kubuntu/Linux, `adb`, un dispositivo autorizzato e l'app installata (`com.dave2k.ciaogui`). Se manca un prerequisito ambientale, il runner registra `BLOCKED`; se l'app non è installata o non resta attiva dopo l'avvio, registra `FAIL`. Per più dispositivi:

~~~bash
CIAO_GUI_ANDROID_SERIAL=emulator-5554 python3 scripts/test/test-suite.py --step android-smoke
~~~

Questo è uno smoke test di ciclo di vita, non un test funzionale della UI. I flussi UI To Do sono ora coperti da uno step E2E Slint separato; selettori file e Google Drive restano fuori da questa tranche.

## 1. Livelli di verifica

Le verifiche vanno interpretate come livelli diversi:

| Livello | Cosa dimostra | Cosa non dimostra |
|---|---|---|
| Test unitari dei crate condivisi | Regole di dominio e messaggi localizzati | Rendering e interazione delle UI |
| cargo check Native | Compilabilità del package Native per l'host corrente | Avvio, grafica, input, packaging mobile |
| cargo check WebAssembly | Compilazione del crate Web per wasm32 | Distribuzione Trunk o comportamento reale nel browser |
| Build e avvio con gli script | Compilazione e, dove previsto, installazione/avvio | Copertura completa di ogni schermata e dispositivo |
| Test manuale UI | Comportamento osservato sul dispositivo/browser testato | Compatibilità universale con tutte le versioni e hardware |

Una build riuscita non sostituisce i test funzionali.

## 2. Test automatizzati presenti

Nel codice sono presenti test Rust in più package e moduli. L'inventario seguente distingue i test effettivamente individuati dalla copertura ancora mancante:

### ciao-core

I test verificano:
- normalizzazione del nome e nome vuoto;
- validazione degli input e intervallo del gioco;
- esiti TooLow, TooHigh e Correct;
- conteggio dei tentativi e avvio della partita successiva;
- creazione, modifica, completamento ed eliminazione di gruppi e attività;
- rifiuto dei nomi e delle attività duplicate;
- errori specifici per riferimenti mancanti;
- validazione degli ID e dei dati;
- serializzazione JSON, round-trip e versione dello schema;
- rifiuto in importazione di gruppi duplicati e attività duplicate nello stesso gruppo, con la stessa normalizzazione usata dalle operazioni di inserimento; la stessa attività resta consentita in gruppi diversi.

### ciao-i18n

I test verificano:
- lingua predefinita e tag it-IT;
- messaggi della schermata Ciao;
- messaggi per gli esiti di Indovinello;
- messaggi per alcuni errori To Do.

### ciao-gui-native

Nel package Native sono presenti test unitari in `sources/apps/native/src/todo/storage.rs`:
- un archivio non valido non può essere sovrascritto da una modifica;
- un archivio assente viene interpretato come un nuovo archivio vuoto.

Questi test verificano il modulo di persistenza isolando le funzioni di storage; non sono test d'integrazione del flusso UI, logging e MessageBox.

### Comando raccomandato

Per eseguire i test unitari dei tre package che contengono test:

~~~bash
cargo test --locked -p ciao-core -p ciao-i18n -p ciao-gui-native
~~~

La task VS Code Ciao-GUI: test ciao-core esegue soltanto il crate ciao-core. Per eseguire l'inventario completo dei test unitari usare il comando sopra, con `CARGO_TARGET_DIR` impostato alla directory esterna dell'host.

### Backend Google Drive Web

In `sources/apps/web-server/src/main.rs` sono presenti test unitari per selezione del backup, escaping della query Drive, vettore PKCE, messaggi OAuth e callback desktop. Non coprono ancora l'intero protocollo HTTP né i flussi Drive tramite un server simulato.

### Helper e logging

È presente `scripts/test/test-native-logging.sh`, helper per la verifica del logging Native. I workflow GitHub Actions sono stati rimossi: le verifiche della suite sono esclusivamente locali.

È presente il test browser end-to-end Playwright, verificato su Kubuntu il 21 dicembre 2026. Sono presenti anche test UI E2E Native Desktop e Android AVD, entrambi superati nella stessa data su Kubuntu. Questi esiti non certificano Windows, macOS o iOS; le verifiche di installazione e runtime per tali target restano distinte.

## 3. Directory di output dei test

Anche i test Cargo devono scrivere nella directory esterna dell'host. Eseguire i comandi dalla root del repository; negli esempi seguenti il comando include tutti e tre i package.

Kubuntu:

~~~bash
CARGO_TARGET_DIR="build/linux/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n -p ciao-gui-native
~~~

Windows PowerShell:

~~~powershell
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI\build\windows\native\cargo'
cargo test --locked -p ciao-core -p ciao-i18n -p ciao-gui-native
~~~

macOS:

~~~bash
CARGO_TARGET_DIR="build/macos/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n -p ciao-gui-native
~~~

Non eseguire Cargo senza impostare una directory target esterna, perché la cartella predefinita target finirebbe nel repository condiviso.

## 4. Controlli di compilazione

### Native sull'host corrente

Kubuntu:

~~~bash
CARGO_TARGET_DIR="build/linux/native/cargo" cargo check --locked -p ciao-gui-native
~~~

Windows:

~~~powershell
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI\build\windows\native\cargo'
cargo check --locked -p ciao-gui-native
~~~

macOS:

~~~bash
CARGO_TARGET_DIR="build/macos/native/cargo" cargo check --locked -p ciao-gui-native
~~~

La task VS Code Ciao-GUI: check Native esegue questo controllo con la directory dell'host. cargo check verifica la compilazione senza avviare l'applicazione.

### WebAssembly

Kubuntu:

~~~bash
CARGO_TARGET_DIR="build/linux/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Windows PowerShell:

~~~powershell
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI\build\windows\web\cargo'
cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

macOS:

~~~bash
CARGO_TARGET_DIR="build/macos/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Questo controllo usa il target WebAssembly, ma non esegue Trunk né avvia un browser. Per una build completa della distribuzione e una verifica runtime usare lo script Web descritto in [Build e avvio](build-and-run.md).

### Formattazione

Controllo non modificativo dei file Rust:

~~~bash
cargo fmt --all -- --check
~~~

La formattazione va eseguita sul working tree prima del commit. Il comando sopra controlla il formato e non riscrive i file.

Clippy è installato dalla toolchain consigliata, ma nel repository non è presente una task dedicata. Può essere usato come analisi supplementare; non va confuso con un test funzionale né con una matrice di build.

## 5. Task di verifica VS Code

| Task | Operazione effettiva |
|---|---|
| Ciao-GUI: test ciao-core | cargo test --locked -p ciao-core |
| Ciao-GUI: check Native | cargo check --locked -p ciao-gui-native |
| Ciao-GUI: verifica modularizzazione | Esegue in sequenza le due task precedenti |

La task verifica modularizzazione non esegue i test ciao-i18n, la build Web, l'avvio GUI, né build Android/iOS. Le task Web Debug e Web Release sono indipendenti e avviano il server.

La task iOS Debug apre Xcode; la task Android compila, installa e avvia sul dispositivo scelto. Queste attività non sono incluse nella task verifica modularizzazione.

## 6. Verifiche manuali funzionali

Eseguire queste prove dopo una build e annotare host, profilo, dispositivo/browser e risultato.

### Ciao

- Avviare l'applicazione e verificare che il campo nome riceva il focus previsto.
- Inviare un nome con spazi iniziali/finali e verificare che il saluto mostri il nome normalizzato.
- Inviare un valore vuoto o composto da spazi e verificare il messaggio di validazione.
- Su mobile controllare apertura/chiusura tastiera, Invio e visibilità dei controlli.

### Indovinello

- Provare input non numerico e valori fuori dall'intervallo 1–100.
- Provare un numero più basso e uno più alto del valore segreto.
- Verificare che gli input non validi non aumentino il conteggio dei tentativi.
- Completare una partita e verificare il conteggio e l'avvio della nuova partita.
- Verificare focus, tastiera numerica, cancellazione e invio su ogni piattaforma mobile testata.

### To Do

- Creare gruppi e attività, rinominarli solo se la UI prevede l'operazione, completare e riaprire attività.
- Provare gruppi e attività duplicate, inclusi casi con maiuscole/minuscole e spazi esterni.
- Eliminare un'attività e un gruppo dopo la conferma; controllare selezione, conteggio e aggiornamento della vista.
- Esportare un archivio JSON e reimportarlo.
- Provare un JSON malformato, ID duplicati e versione schema non supportata.
- Chiudere e riaprire l'applicazione o ricaricare il browser e verificare la persistenza locale.

La persistenza Native è un file JSON nella directory dati dell'applicazione; la persistenza Web è IndexedDB dell'origine browser. I dati non si sincronizzano automaticamente tra piattaforme. Eseguire prove separate e non assumere che gli archivi siano condivisi.

## 7. Matrice per piattaforma

| Piattaforma | Verifica automatizzata/compilazione | Verifica runtime |
|---|---|---|
| Kubuntu desktop | Test crate condivisi + check Native | Avvio Native Debug/Release e prove Ciao/Indovinello/To Do |
| Windows desktop | Test crate condivisi + check Native con MSVC | Avvio Native e prove UI nella VM |
| macOS desktop | Test crate condivisi + check Native | Avvio Native e prove UI nella VM |
| Web su ciascun host | cargo check wasm32 + build Trunk | Browser all'URL locale; test layout, input e IndexedDB |
| Android | Step `android-ui-e2e` su AVD con MCP; lo script `run-androidOS.sh` compila, installa e avvia | Priorità AVD nella fase corrente; dispositivi fisici possibili in seguito; verificare anche logcat |
| iOS | Lo script Xcode compila il target selezionato | Debug via Xcode/LLDB; Release installa ma non avvia automaticamente |

La matrice è una traccia di copertura, non una certificazione che tutti i casi siano stati già eseguiti. Per dichiarare una piattaforma verificata registrare dispositivo, versione OS, profilo, data e risultato.

## 8. Diagnostica e log

- Native desktop: log su stderr e file sotto `build/{host}/native/logs/{debug,release}`; le task e gli script impostano CIAO_GUI_LOG_DIR. Web: log backend in `build/{host}/web/logs/{debug,release}`.
- Android: controllare ADB/logcat. Lo script mostra una selezione dei log pertinenti se l'app termina subito.
- iOS: usare la console Xcode e LLDB durante Debug; controllare Devices and Simulators per i log del dispositivo.
- Web: usare Console e Network degli strumenti sviluppatore del browser; controllare anche il terminale Trunk per gli errori di build.

Prima di segnalare un problema conservare il primo errore utile, non soltanto le righe finali. Indicare il comando esatto, il profilo, il target, la piattaforma e i passaggi per riprodurlo. Rimuovere password, token e dati personali dai log prima di condividerli.

## 9. Limiti della verifica automatica

I workflow GitHub Actions sono stati rimossi. La suite viene eseguita localmente; non è prevista una pipeline cloud.

È presente uno smoke test browser end-to-end Playwright facoltativo per Web, inclusi CRUD To Do, IndexedDB, import/export JSON locali. Non copre ancora tutti i layout responsive, tastiera/accessibilità, ogni dialogo, casi IndexedDB corrotti o non disponibili, Google Drive, UI Native e installazione sui dispositivi. Il piano di estensione è in [Piano di automazione e copertura](test-automation-plan.md).

Non dichiarare una build o un test riuscito senza averne osservato l'esito sul sistema interessato.

## Segnalare un errore durante il test dell'applicazione

Quando durante l'uso manuale di Ciao-GUI compare un problema, raccogliere una segnalazione strutturata con:

```bash
python3 scripts/diagnostics/capture-test-incident.py
```

Il rapporto viene salvato in `build/<host>/test-reports/` e può essere condiviso per la diagnosi e la creazione di un test di regressione. Lo script non invia dati in rete e non raccoglie log grezzi o credenziali. Procedura e limiti sono descritti nel [Piano di automazione e copertura](test-automation-plan.md#8-ciclo-di-segnalazione-durante-il-test-manuale).

## 10. Registro esecuzioni locali

| Data | Host | Step | Esito | Dettagli |
|---|---|---|---|---|
| 2026-12-20 | Kubuntu | `manifest` | PASS (exit 0) | Validazione manifest Cargo tramite `scripts/test/test-suite.py --step manifest`. |
| 2026-12-20 | Kubuntu | `format` | PASS (exit 0) | `cargo fmt --all -- --check`; durata 0,124 s. |
| 2026-12-20 | Kubuntu | `native-tests` | PASS (exit 0) | 41 test superati: 24 ciao-core, 13 ciao-gui-native, 4 ciao-i18n; nessun fallimento. Durata suite 10,602 s. |
| 2026-12-20 | Kubuntu | `native-check` | PASS (exit 0) | `cargo check --locked -p ciao-gui-native`; compilazione Native Linux completata in 5,616 s. |
| 2026-12-20 | Kubuntu | `wasm` | PASS (exit 0) | `cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web`; compilazione completata in 6,715 s. |

| 2026-12-20 | Kubuntu | `all` | 22 PASS, 3 FAIL | Suite completa: manifest, format, 41 test condivisi/Native, check Native, 7 test backend Web e check WASM superati. I 3 FAIL erano falsi positivi: file AppleDouble `._*.sh` inclusi nel glob dei controlli Bash (exit 126). Filtro corretto in `scripts/test/test-suite.py`; rieseguire la suite per confermare il risultato dopo la correzione. |
| 2026-12-20 | Kubuntu | `all` | 22 PASS, 0 FAIL, 0 BLOCKED, 0 SKIP | Riesecuzione completa dopo la correzione del filtro AppleDouble. Manifest, formattazione, 41 test Native/condivisi, check Native Linux, 7 test backend Web, check WebAssembly e tutti i controlli sintattici Bash superati. Exit 0. |
| 2026-12-20 | Kubuntu | `web-e2e` | 1 FAIL | Riesecuzione dopo la modifica del viewport interrotta da `NameError: name 'page' is not defined`. La causa è una sequenza `\\n` letterale nel commento Python che inglobava l'assegnazione di `page`; corretta in `scripts/test/test-web-e2e.py`. Nessun nuovo flusso browser è stato verificato in questa esecuzione. |
| 2026-12-20 | Kubuntu | `web-e2e` | 3 PASS, 1 FAIL | Dopo `git pull` e `scripts/setup/update-environment.sh`, Trunk 0.22.2, Playwright 1.66.1 e Chromium risultano predisposti; `android update` termina con `Already up-to-date`. Apertura UI, titolo e flusso Ciao superati. Il pulsante `button.menu-toggle` esiste ma è nascosto perché il test usa viewport 1280 px: da 860 px il CSS attiva la sidebar desktop permanente e nasconde l'hamburger. Il test è stato corretto impostando viewport 800×800 per esercitare il menu overlay. |
| 2026-12-20 | Kubuntu | `web-e2e` | 6 PASS, 0 FAIL, 0 BLOCKED, 0 SKIP | Dopo la correzione del viewport e del `NameError`, superati apertura UI, titolo, flusso Ciao, navigazione Indovinello, navigazione To Do e controllo errori JavaScript runtime. Durata 2,011 s; exit 0. Report `build/linux/test-reports/web-e2e-latest.json`; log Trunk `build/linux/test-reports/web-e2e-trunk.log`. |
| 2026-12-20 | Kubuntu | `web-e2e` | Implementazione estesa, runtime da verificare | Aggiunti test To Do per creazione gruppo/attività, completamento, lettura diretta di IndexedDB, ripristino dopo reload ed eliminazione con verifica della persistenza. Il contesto Chromium è isolato e usa dati sintetici; il risultato runtime della nuova copertura è ancora da raccogliere. |

| 2026-12-20 | Kubuntu | `web-e2e` | 6 controlli iniziali superati, test To Do interrotto | Creazione gruppo superata; selettore attività ambiguo perché desktop e mobile mantengono entrambe le righe nel DOM. Playwright ha rilevato due elementi e generato strict mode violation. Corretto il selettore per limitare la ricerca alla riga visibile; nuova esecuzione necessaria. |

| 2026-12-20 | Kubuntu | `web-e2e` | 8 controlli PASS, 1 FAIL | Superati apertura UI, titolo, Ciao, navigazione, creazione gruppo/attività e persistenza IndexedDB dell'attività completata. Dopo il reload il test attendeva direttamente `.todo-page`, ma l'applicazione riparte dalla schermata iniziale; corretta la sequenza E2E per riaprire To Do prima di verificare il ripristino. Ripetere il test per verificare reload e operazioni successive. |

| 2026-12-20 | Kubuntu | `web-e2e` | 12 PASS, 0 FAIL, 0 BLOCKED, 0 SKIP | Dopo la correzione del riavvio, superati tutti i controlli: apertura UI, titolo, flusso Ciao, navigazione Indovinello/To Do, creazione gruppo e attività, persistenza IndexedDB dell'attività completata, ripristino di gruppo/attività dopo reload, eliminazione attività e gruppo con persistenza, assenza di errori JavaScript runtime. Durata 2,74 s; exit 0. Report `build/linux/test-reports/web-e2e-latest.json`; log Trunk `build/linux/test-reports/web-e2e-trunk.log`. La copertura CRUD/IndexedDB essenziale è verificata su Kubuntu con dati sintetici e contesto browser isolato. Restano fuori import/export JSON, errori IndexedDB, responsive multi-viewport, tastiera/accessibilità, dialoghi e Google Drive. |

| 2026-12-20 | Kubuntu | `web-e2e` | Import/export JSON implementato, runtime da verificare | Aggiunti test con file sintetici: rifiuto JSON malformato senza alterare IndexedDB, importazione di archivio valido e verifica del download JSON esportato. I test usano il browser isolato e non coinvolgono Google Drive; esito runtime da raccogliere su Kubuntu. |

| 2026-12-20 | Kubuntu | `web-e2e` | 12 controlli PASS prima del FAIL finale | L'utente ha verificato con successo rifiuto del JSON malformato senza alterare IndexedDB, importazione valida persistita ed export `todo.json` leggibile. Il runner è poi fallito nella pulizia perché cercava `.todo-group-item` e `.todo-group-select` desktop a viewport 800 px; il layout attivo usa `.todo-mobile-group` e `.todo-mobile-group-select`. Corretto il runner per usare i selettori mobile e proseguire con eliminazione attività/gruppo. Esecuzione completa ancora da ripetere. |


Esito Kubuntu 2026-12-20 della ripetizione E2E dopo la correzione dei selettori mobile: i 3 controlli JSON (rifiuto del file malformato, importazione valida e download export) sono PASS; il runner si interrompe poi attendendo il gruppo importato nella UI mobile. IndexedDB contiene già correttamente il gruppo e l'attività importati. Diagnosi: le righe della lista usavano come chiave soltanto l'ID, mentre `TodoMobileRow` conserva l'etichetta iniziale in `StoredValue`; importando dati con gli stessi ID ma nomi/testi diversi, Leptos riutilizzava la riga senza aggiornare l'etichetta. Corretto `todo_list_rows` includendo nome gruppo/testo attività nella chiave, così una modifica del contenuto ricrea la riga. Correzione pubblicata su `da-sistemare`; test runtime completo ancora da ripetere su Kubuntu.


Esito Kubuntu 2026-12-20 della ripetizione dopo il fix delle chiavi Leptos: i 12 controlli precedenti, inclusi import/export JSON, sono PASS. Il test fallisce soltanto nella fase di cleanup perché il viewport era 800 px: il menu overlay è attivo sotto 860 px, ma il layout To Do mobile è attivo soltanto fino a 700 px; quindi `.todo-mobile-group` esiste nel DOM ma resta nascosto. Corretto il viewport Playwright a 680×800, che attiva entrambi i layout previsti. Nuova esecuzione completa ancora da verificare su Kubuntu.

Esito Kubuntu 2026-12-20 della successiva esecuzione E2E: superati i controlli di importazione JSON malformato/valido ed export; il cleanup fallisce perché il test usa viewport 800 px, che mantiene il workspace To Do desktop, mentre `.todo-mobile-group` è visibile soltanto con viewport fino a 700 px. Il CSS conferma che 800 px è corretto per i passaggi precedenti basati su `.todo-groups-panel` e `.todo-tasks-panel`. Corretto il runner per mantenere 800 px durante i flussi desktop e passare a 680 px soltanto prima del cleanup mobile. La correzione è pubblicata su `da-sistemare`; esecuzione completa ancora da verificare su Kubuntu.


Il runner è stato inoltre allineato al layout mobile a 680 px anche nei passaggi CRUD iniziali e nel ripristino dopo reload: usa gli input e i pulsanti di `.todo-mobile-create`, le righe `.todo-mobile-group` visibili e il selettore mobile del gruppo. La correzione è pubblicata ma non ancora rieseguita dall'utente.


Esito Kubuntu 2026-12-20 — ripetizione completa Playwright E2E dopo l'allineamento al layout mobile 680×800: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0, durata 2,918 s. Superati tutti i 15 controlli: apertura UI, titolo, flusso Ciao, navigazione Indovinello/To Do, creazione gruppo e attività, persistenza IndexedDB e ripristino dopo reload, rifiuto JSON malformato senza modifiche, import JSON valido persistito, export con download `todo.json`, eliminazione attività e gruppo con persistenza e assenza di errori JavaScript runtime. La copertura CRUD, IndexedDB e import/export JSON locale è quindi verificata su Kubuntu con dati sintetici e browser isolato; non vengono usati Google Drive, credenziali reali o archivi personali. Report: `build/linux/test-reports/web-e2e-latest.json` e `build/linux/test-reports/test-suite-web-e2e.json`; log Trunk: `build/linux/test-reports/web-e2e-trunk.log`. Restano fuori copertura errori IndexedDB, tastiera/accessibilità/dialoghi e verifica responsive su più viewport.


Esito Kubuntu 2026-12-21 — prima esecuzione dei nuovi step Native/Android dopo il pull di `2295c7b`: lo step `native-logging` si è interrotto prima di avviare lo script helper con `TypeError: run_command() missing 1 required positional argument: 'results'`. Diagnosi: entrambe le nuove chiamate a `run_command` (Native logging e smoke Android nel ramo con dispositivo selezionato) omettevano l'elenco risultati richiesto dall'orchestratore. Correzione pubblicata su `da-sistemare` nel commit `6e0f8fd`, aggiungendo `results` a entrambe le chiamate. Lo step Android eseguito nella stessa sessione è risultato `BLOCKED` perché ADB non rilevava dispositivi autorizzati; non è un esito di test dell'app. Da ripetere `native-logging` dopo il pull; ripetere `android-smoke` quando un dispositivo/emulatore risulta autorizzato in `adb devices`.


Esito Kubuntu 2026-12-21 — ripetizione di `python3 scripts/test/test-suite.py --step native-logging` dopo la correzione del runner: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. L'helper ha superato i 41 test Rust dei tre package (24 + 13 + 4), i controlli statici del collegamento MessageBox/logger, i 3 test unitari write/flush e le prove runtime di scrittura INFO/ERROR su file e stderr e fallback su stderr quando il file non è apribile. Restano manuali la verifica visiva del MessageBox e la conferma pratica dei guasti filesystem reali; i test write/flush simulano i guasti. Il test non copre il rendering grafico end-to-end.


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

Esecuzione su Kubuntu: `python3 scripts/test/test-suite.py --step web-tests` (internamente `cargo test --locked -p ciao-gui-web-server`). I test usano solo un server HTTP locale effimero, token sintetici e callback in memoria; non usano credenziali, keyring o account Google reali. Verifica Kubuntu completata il 21/12/2026: `python3 scripts/test/test-suite.py --step web-tests` — `[PASS] Test Rust backend Web`, `14 passed; 0 failed`, suite `PASS=1 FAIL=0 BLOCKED=0 SKIP=0` (exit 0). Il test include i sette casi OAuth sopra descritti e gli altri test backend già presenti. Questa tranche non copre ancora le chiamate Drive Files API (ricerca, creazione, aggiornamento e download) né il popup Google Identity Services nel browser.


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

I test sono inclusi nello step esistente `python3 scripts/test/test-suite.py --step web-tests` (package `ciao-gui-web-server`). La nuova esecuzione Kubuntu del 21/12/2026 dopo la revisione ha eseguito 23 test: 21 PASS e 2 FAIL. I due fallimenti erano nei fixture/assertion introdotti dalla revisione (archivio JSON valido privo di `schema_version`; confronto multipart che presumeva intestazioni Content-Type minuscole). Corretti entrambi nel commit `05d7289`; nuova esecuzione ancora da raccogliere. I test verificano il protocollo HTTP e il comportamento del client contro risposte simulate, non la compatibilità live con Google Drive né l'interfaccia popup GIS. La validazione JSON è ora coperta da un test del parser condiviso; il flusso browser GIS resta una verifica separata.


### Revisione qualità test backend Google Drive — correzioni

Revisione critica dei test già presenti: la copertura era utile, ma la ricerca Drive non seguiva `nextPageToken` e poteva quindi non rilevare backup duplicati distribuiti su più pagine. Corretto `find_file_id_with` per seguire le pagine e interrompersi appena sono stati trovati almeno due backup; rileva anche token di pagina ripetuti. La query richiede ora `nextPageToken` nei campi restituiti.

Aggiunta regressione HTTP con un backup nella prima pagina e un secondo nella pagina successiva: l'esportazione/importazione deve rifiutare l'ambiguità. Aggiunta copertura diretta della validazione JSON nel percorso condiviso usato dall'import Drive, sia per archivio valido sia per struttura non valida. Il test multipart ora controlla i delimitatori MIME, le due intestazioni Content-Type e la chiusura del boundary, non soltanto la presenza di stringhe.

Questi test restano simulazioni HTTP su loopback: non dimostrano l'interoperabilità live con Google. Il retry completo dopo HTTP 401 e il flusso GIS nel browser restano fuori da questa tranche.


### Revisione qualità backend Drive — correzioni

La revisione ha individuato un difetto concreto: la ricerca dei backup non seguiva `nextPageToken` e poteva non rilevare duplicati oltre la prima pagina. Ora la ricerca richiede il campo `nextPageToken`, segue le pagine e interrompe la scansione appena individua due file; token ripetuti vengono rifiutati per evitare cicli. Il modello Rust associa esplicitamente il nome JSON camelCase `nextPageToken`.

Aggiunti test HTTP con due backup distribuiti su pagine diverse, test della validazione JSON nel percorso condiviso di importazione e controlli strutturali del multipart (due parti, Content-Type e delimitatore finale). Questi sono test simulati su loopback, non una verifica live di Google Drive. Il retry completo dopo HTTP 401 e il flusso GIS nel browser restano ancora da verificare.


Nota di accuratezza: il precedente PASS 21/21 si riferisce al codice precedente alla correzione della paginazione. Dopo la revisione non attribuire PASS ai 23 test aggiornati finché l'utente non ripete lo step su Kubuntu.


Esito Kubuntu 2026-12-21 — prima esecuzione dei 23 test dopo la revisione Drive: 21 PASS, 2 FAIL. La paginazione `nextPageToken` e il rilevamento duplicati su pagine successive hanno superato il test dedicato. I due FAIL erano errori dei test: fixture di import privo del campo obbligatorio `schema_version` e asserzioni multipart non corrispondenti alla capitalizzazione effettiva delle intestazioni generate (`Content-Type`, `UTF-8`). Correzioni pubblicate nel commit `05d72899b1525c4c8464c5ebac5a97a57b187c52`: fixture valido ora usa `schema_version: 1`; le asserzioni controllano le intestazioni effettive e mantengono la verifica di entrambe le parti MIME e del boundary finale. I 23 test devono essere rieseguiti su Kubuntu; nessun PASS complessivo attribuito al codice corretto.


Esito Kubuntu 2026-12-21 — seconda esecuzione dei 23 test backend Web: 22 PASS, 1 FAIL. Il test di import JSON, la paginazione multi-page e gli altri 20 test sono PASS. L'unico FAIL è l'asserzione iniziale del multipart, che ricavava il boundary dalle intestazioni HTTP normalizzate e poi lo confrontava con il corpo. Corretto il test nel commit `cb736b428fe3f9a69291825f6e6681056f508842`: il boundary viene ora ricavato dalla prima delimitazione MIME del corpo e confrontato con l'intestazione; restano i controlli sulla prima parte JSON, sulla seconda parte JSON e sul boundary finale. La correzione è pubblicata ma non ancora rieseguita su Kubuntu; non attribuire ancora PASS ai 23 test.

Aggiornamento Kubuntu 2026-12-21: la terza esecuzione dei 23 test backend Web ha dato ancora 22 PASS e 1 FAIL. L'errore era nel server HTTP simulato del test: reqwest invia la richiesta multipart con Transfer-Encoding: chunked, mentre il mock leggeva soltanto Content-Length e quindi il corpo acquisito non iniziava dal boundary MIME. Corretto il mock per decodificare i chunk HTTP prima di verificare la struttura multipart; il codice di produzione dell'upload non è stato modificato. La correzione è pubblicata su da-sistemare e resta in attesa di una nuova esecuzione Kubuntu.


Aggiornamento Kubuntu 2026-12-21: quarta esecuzione dei 23 test backend Web ancora con 22 PASS e 1 FAIL. Il panic avviene nell'asserzione del test multipart mentre tentava di estrarre il boundary dal corpo ricostruito dal mock HTTP. Per eliminare la dipendenza fragile dal framing/trasporto HTTP, la costruzione del corpo multipart è stata estratta nella funzione condivisa multipart_body; un test unitario dedicato verifica direttamente le due parti JSON, le intestazioni e il boundary di chiusura. Il test HTTP continua a verificare la richiesta di creazione, l'autorizzazione, i metadati e le intestazioni multipart senza fare parsing del corpo dal mock. Codice aggiornato su da-sistemare; nuova esecuzione Kubuntu necessaria. Non attribuire ancora PASS ai 23 test.


### Esito Kubuntu 2026-12-21 — backend Google Drive Web, tranche corretta

Dopo il pull fino al commit `ddfec9c`, l'utente ha eseguito `python3 scripts/test/test-suite.py --step web-tests`: tutti i **24 test Rust** del package `ciao-gui-web-server` sono PASS (`24 passed; 0 failed; 0 ignored`); lo step termina con `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono quindi verificati su Kubuntu anche il test diretto di `multipart_body` (due parti JSON e boundary finale), il test HTTP di esportazione multipart, la ricerca paginata con rilevamento duplicati e la validazione JSON dell'import. Questo esito sostituisce gli stati precedenti «in attesa di nuova esecuzione» relativi alla tranche da 24 test. Restano fuori da questa verifica le chiamate live a Google Drive, il flusso GIS/OAuth nel browser e il retry completo dopo HTTP 401; i test usano server HTTP simulati su loopback e dati sintetici.


### Backend Google Drive Web — retry singolo dopo HTTP 401

Le operazioni di import/export Drive eseguono ora un solo nuovo tentativo quando una richiesta Drive risponde `HTTP 401`. Il backend richiede un nuovo access token tramite il refresh token conservato nel portachiavi e ripete l'intera operazione; non ripete gli errori HTTP diversi da 401 e non entra in un ciclo se anche il secondo tentativo fallisce. Un errore di rinnovo OAuth viene restituito senza proseguire.

I test simulati coprono 401 durante la ricerca del backup in export, durante l'aggiornamento di un backup esistente e durante il download in import; verificano l'uso del nuovo token, il numero finito di richieste, il mancato retry su 403 e l'arresto dopo un secondo 401. I test usano server HTTP loopback e token sintetici: non verificano account Google reali né chiamate live.

Verifica Kubuntu 2026-12-21: l'utente ha eseguito `python3 scripts/test/test-suite.py --step web-tests` dopo il pull fino a `5248284`. **29/29 test Rust PASS**, 0 failed, 0 ignored; `[PASS] Test Rust backend Web`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono verificati il retry su 401 nella ricerca di export, nell'aggiornamento di backup esistente e nel download di import, il mancato retry su 403 e l'arresto dopo il secondo 401. I test usano server HTTP loopback e token sintetici; non coprono chiamate live a Google Drive né account reali.


### Backend Google Drive Web — errori durante il rinnovo del token nel retry

Aggiunti due test unitari per precisare i confini del retry: se il recupero iniziale dell'access token fallisce, l'operazione Drive non parte; se una richiesta Drive restituisce 401 ma il successivo rinnovo OAuth fallisce (es. HTTP 503), l'operazione non viene ripetuta e viene propagato l'errore di rinnovo. I test usano callback e token sintetici, senza rete Google né portachiavi reale.

**Stato:** test implementati su `da-sistemare`; esecuzione Kubuntu ancora da raccogliere. Non conteggiare i due casi come verificati finché non viene eseguito `python3 scripts/test/test-suite.py --step web-tests`.


Aggiornamento Kubuntu 2026-12-21: prima esecuzione dei 31 test dopo l'aggiunta dei due casi di errore refresh OAuth: 30 PASS e 1 FAIL. L'unico FAIL era un'asserzione del test `drive_auth_retry_does_not_repeat_operation_when_token_refresh_fails_after_401`: il messaggio restituito inizia con `Rinnovo` maiuscolo, mentre l'asserzione cercava `rinnovo` minuscolo (confronto case-sensitive). Il test ha comunque confermato un solo tentativo dell'operazione e il fallimento del refresh; la correzione limita l'intervento alla capitalizzazione attesa. Nuova esecuzione Kubuntu necessaria; non attribuire ancora PASS ai 31 test.


### Esito Kubuntu 2026-12-21 — backend Google Drive Web, retry e rinnovo OAuth

Dopo il pull fino al commit `688d85c`, l'utente ha rieseguito `python3 scripts/test/test-suite.py --step web-tests`: **31/31 test Rust PASS**, 0 failed, 0 ignored. Lo step riporta `[PASS] Test Rust backend Web`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono verificati anche i due casi aggiunti sui fallimenti del rinnovo OAuth: il fallimento del token iniziale impedisce l'avvio dell'operazione Drive; il fallimento del refresh dopo HTTP 401 impedisce il secondo tentativo e propaga l'errore OAuth. La precedente esecuzione 30/31 era dovuta soltanto a un'asserzione case-sensitive con iniziale minuscola; corretta l'asserzione, la nuova esecuzione è interamente superata. I test usano server HTTP loopback, callback e token sintetici: non verificano chiamate live a Google Drive, account reali, portachiavi reale o il flusso GIS/OAuth nel browser.

### Backend Web Linux — validazione intestazioni HTTP

Documenta test parser HTTP: Content-Length malformato o duplicato e Transfer-Encoding rifiutato esplicitamente; i tre nuovi test sono implementati ma ancora da eseguire su Kubuntu.

### Backend Web Linux — esito verifica Kubuntu

Il test `python3 scripts/test/test-suite.py --step web-tests` è stato eseguito su Kubuntu dopo il pull del commit `3867e56`: **34 test Rust superati, 0 falliti, 0 ignorati** (`cargo test --locked -p ciao-gui-web-server`); step `[PASS] Test Rust backend Web`, riepilogo `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Confermati anche i tre nuovi test: `malformed_content_length_is_rejected`, `duplicate_content_length_is_rejected` e `transfer_encoding_is_rejected_explicitly`. Test locali su Kubuntu, senza chiamate Google live.

### Backend Web Linux — intestazioni HTTP ambigue

Estesa la validazione del parser: ora rifiuta qualsiasi intestazione duplicata (non soltanto `Content-Length`) e qualsiasi riga di intestazione priva di separatore `:`. Aggiunti i test `duplicate_origin_header_is_rejected` e `malformed_header_line_is_rejected`. **Stato: implementati, da eseguire su Kubuntu**; non conteggiare ancora questi due casi come verificati.

Nota diagnostica: la prima esecuzione dei tre casi di validazione header ha evidenziato due stringhe di test con `\\r\\n` letterali invece dei terminatori CRLF e un'asserzione rimasta sul vecchio testo di `Content-Length`. Corretti i test; la correzione è **in attesa di riesecuzione su Kubuntu**. Non considerare ancora i tre casi verificati.


### Backend Web Linux — validazione del nome delle intestazioni HTTP

La seconda esecuzione Kubuntu dopo la correzione CRLF ha superato 35/36 test: duplicazione di Origin e Content-Length sono ora PASS; resta fallito `malformed_header_line_is_rejected`. Diagnosi: `split_once(':')` trovava i due punti interni a `http://` e accettava un nome header contenente spazi. Il parser ora valida il nome secondo i caratteri token ammessi da HTTP prima di inserirlo nella mappa. La correzione è pubblicata su `da-sistemare`; il test va rieseguito su Kubuntu e non è ancora conteggiato come PASS.

Aggiornamento Kubuntu 2026-12-21: la seconda esecuzione dei 36 test backend Web ha dato 35 PASS e 1 FAIL (`malformed_header_line_is_rejected`). Diagnosi: il fixture usava `Origin http://...` senza separatore dopo il nome, ma conteneva comunque `:` nell'URL; `split_once(':')` lo interpretava come separatore e il test non raggiungeva il ramo che rifiuta una riga senza `:`. Il test è stato corretto usando `MalformedHeaderWithoutColon`, una riga priva di qualsiasi due punti. Il parser di produzione non è stato modificato in questa correzione. Nuova esecuzione Kubuntu necessaria; il caso non è ancora verificato.


### Esito Kubuntu 2026-12-21 — backend Web, validazione intestazioni HTTP

Dopo il pull fino al commit `13b287b`, l'utente ha eseguito `python3 scripts/test/test-suite.py --step web-tests`: **36/36 test Rust PASS**, 0 failed, 0 ignored. Lo step riporta `[PASS] Test Rust backend Web`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Sono verificati anche `duplicate_origin_header_is_rejected` e `malformed_header_line_is_rejected`; la fixture `MalformedHeaderWithoutColon` esercita correttamente il caso di riga priva di `:`. Questo esito risolve lo stato «in attesa di riesecuzione» registrato nelle note precedenti. I test backend Drive/OAuth continuano a usare server HTTP simulati su loopback e dati sintetici: non dimostrano chiamate live a Google Drive, account reali, portachiavi reale o il flusso GIS/OAuth nel browser.


Esito implementazione Android — 21 dicembre 2026: individuata la regressione per cui l'entry point `android_main` non inizializzava il logger comune e il logger comune non inoltrava i record a Logcat. Correzione pubblicata su `da-sistemare`: inizializzazione logger/panic hook in `android_main`, sink Logcat per ERROR/WARN/INFO/DEBUG e test di regressione nello script helper; aggiunto un test unitario per mapping severità e sanitizzazione NUL. **Non dichiarare il test superato:** l'esecuzione Kubuntu aggiornata e la verifica runtime su Android devono ancora essere fornite dall'utente.


### Esito Kubuntu 2026-12-21 — regressione logging Native Android

Dopo il pull fino al commit `78be7f6`, l'utente ha eseguito `python3 scripts/test/test-suite.py --step native-logging`: **41 test Rust PASS** (24 ciao-core, 13 ciao-gui-native, 4 ciao-i18n), controlli statici MessageBox/logger e percorso `android_main` → logger comune → Logcat PASS, test unitari write/flush e dispatch Android PASS, prove runtime logger Linux PASS. Riepilogo: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Successivamente è stata compilata e installata con successo la build Android **Debug** sull'emulatore `Medium_Phone_API_37.0` (ABI x86_64); il processo è rimasto attivo. Logcat mostra i messaggi INFO di avvio Ciao-GUI e inizializzazione finestra, confermando il sink Logcat a runtime. L'avviso che il file di log non è disponibile è previsto su Android: i log sono instradati al sistema nativo. **Verifica assistita su emulatore superata; dispositivo USB reale e interazione grafica/funzionale dell'interfaccia ancora da verificare.**



### Probe UI Android via ADB (Kubuntu, diagnostico iniziale)

Lo step `android-ui-probe` avvia Ciao-GUI e acquisisce lo stato della finestra, uno screenshot PNG e la gerarchia di accessibilità UIAutomator. Gli artefatti vengono salvati sotto `build/linux/test-reports/android-ui/` e permettono di verificare se i controlli Slint sono esposti come nodi azionabili ad Android. Non cancella i dati dell'app, non esegue tocchi e non è ancora un test funzionale end-to-end: serve a scegliere un'automazione UI affidabile, evitando coordinate arbitrarie. Se UIAutomator non vede controlli cliccabili, la prossima fase dovrà valutare un canale di automazione accessibile oppure una strategia visiva verificabile.

Esecuzione:

```bash
python3 scripts/test/test-suite.py --step android-ui-probe
```

Il report della suite resta in `build/linux/test-reports/test-suite-android-ui-probe.json`; screenshot, gerarchia XML e stato finestra sono conservati nella sottodirectory `android-ui`. Se sono connessi più target ADB, impostare `CIAO_GUI_ANDROID_SERIAL`.


# Android UI probe — priorità AVD nella fase corrente

In questa fase la priorità delle verifiche Android UI è sugli emulatori AVD; i dispositivi fisici non sono vietati e potranno essere aggiunti in seguito. Il probe `scripts/test/test-android-ui-probe.py` usa attualmente un AVD e resta soltanto diagnostico: avvia l'app, acquisisce screenshot e gerarchia UIAutomator, ma non esegue interazioni funzionali. Se non è disponibile un AVD autorizzato, il risultato corretto è BLOCKED.


### UI E2E Native Desktop e Android AVD con Slint MCP

La UI Native è realizzata con Slint 1.19.1. Per evitare coordinate arbitrarie e duplicazioni di test, il repository usa il server MCP integrato in Slint, attivato soltanto dalla feature Cargo `ui-testing` nelle build di prova. Il server espone l'albero UI, ruoli/etichette accessibili, proprietà, clic, input testo, tasti e screenshot. Il listener resta su `127.0.0.1:8091`; non è attivo nelle build normali/di produzione. Gli elementi To Do e i campi di testo espongono etichette accessibili per l'automazione.

**Desktop Kubuntu:** lo step compila una build Debug con `SLINT_EMIT_DEBUG_INFO=1`, avvia l'app in una directory XDG temporanea e pilota la finestra reale tramite MCP:

```bash
python3 scripts/test/test-suite.py --step native-ui-e2e
```

**Android:** per ora si dà priorità agli AVD. Compilare e avviare la build Debug con il server MCP attivo (selezionare Emulatore Android e un AVD):

```bash
CIAO_GUI_UI_TESTING=1 bash scripts/run/run-androidOS.sh
```

Il launcher compila, installa e avvia l'app sull'AVD selezionato, quindi esegue automaticamente lo step `android-ui-e2e`. Passa un extra esplicito all'Activity Android e attiva il listener solo in questa modalità; ADB inoltra la porta 8091 su loopback. Se si esegue lo step separatamente e sono presenti più AVD, impostare `CIAO_GUI_ANDROID_SERIAL`. Il test non seleziona automaticamente dispositivi fisici. Le verifiche su dispositivi fisici restano possibili in una fase successiva.

Gli scenari automatizzati sono condivisi: navigazione Ciao/Indovinello/To Do, invio di un saluto e di un'ipotesi, creazione gruppo/attività, completamento e riapertura, riavvio per verificare la persistenza, cancellazione separata dell'attività e del gruppo e verifica di entrambe le eliminazioni dopo riavvio. I dati Desktop sono isolati in una directory temporanea; su Android il test usa nomi sintetici univoci e tenta la pulizia anche in caso di errore. Import/export, selettore file, Google Drive, permessi e dialoghi di sistema restano fuori da questa prima tranche.

**Stato:** codice e step pubblicati su `da-sistemare`; compilazione e prima esecuzione runtime Kubuntu/AVD ancora da raccogliere. Non conteggiare questi step come PASS finché l'utente non li esegue e riporta il risultato.

## Esito controllo ambiente Windows — 21 dicembre 2026

L'utente ha eseguito da VS Code la task `23 CONTROL - Controllo ambiente` con elevazione amministrativa, dopo aver aggiornato il PATH utente per rendere disponibili `cl.exe` e `link.exe`.

**Riepilogo:** `OK: 22 | Avvisi: 0 | Errori: 0`.

Verifiche superate:
- root Git corretta e repository Cargo coerente (`cargo metadata --locked --no-deps`);
- DISM `/Online /Cleanup-Image /ScanHealth` e SFC `/verifyonly` completati;
- Rust/rustup/rustc/cargo 1.100.1, toolchain `stable-x86_64-pc-windows-msvc`, rustfmt, clippy e target `wasm32-unknown-unknown`;
- Trunk 0.22.2;
- Visual Studio Build Tools con MSVC C++ e Windows SDK;
- `cl.exe` e `link.exe` disponibili nel PATH;
- Git 2.56.1.2 e tutte le cinque estensioni VS Code richieste.

**Risultati diagnostici da non appiattire nel conteggio:** DISM ha stampato «L'archivio dei componenti è ripristinabile» pur terminando correttamente; quindi il controllo DISM è stato eseguito, ma ha rilevato una condizione ripristinabile e non certifica un archivio integro. SFC ha riportato «nessuna violazione di integrità trovata». Non è stata eseguita una riparazione DISM.

L'inventario `winget` ha trovato Git, ma non il pacchetto `Microsoft.VisualStudio.2022.BuildTools`; Visual Studio Build Tools e i componenti MSVC/SDK risultano comunque presenti dai controlli indipendenti tramite `vswhere` e filesystem. Nessun avviso o errore è stato conteggiato per questa discrepanza dell'inventario.

La task ha mostrato il prompt finale `Premi INVIO per chiudere`. Questo esito documenta il controllo dell'ambiente Windows e non certifica build, avvio o comportamento funzionale della UI Ciao-GUI.

