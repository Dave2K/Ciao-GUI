# Piano di automazione e copertura dei test

**Branch di lavoro:** `da-sistemare`  
**Scopo:** sostituire le ripetute verifiche manuali con test deterministici, ripetibili e automatici, mantenendo manuali soltanto le verifiche che dipendono davvero da dispositivi, account o servizi esterni.

Questo piano amplia la guida [Test e verifiche locali](testing.md). Non dichiara test eseguiti: definisce il lavoro necessario e i criteri per considerare affidabile la copertura.

## 1. Principi

1. **Un test deve poter essere rieseguito senza preparazione manuale**, senza usare dati personali e senza modificare gli archivi reali dell'utente.
2. **Ogni bug riproducibile diventa una regressione automatica** prima o insieme alla correzione.
3. **I problemi intermittenti non si chiudono perché non si riproducono una volta.** Si raccolgono condizioni, log e tracce; quando possibile si costruisce un test deterministico che controlli l'ordine degli eventi.
4. **Build, test unitario, test d'integrazione e test UI sono risultati distinti.** Un successo non sostituisce gli altri.
5. **Niente OAuth reale nella suite ordinaria.** Le chiamate Google si simulano con un server HTTP locale; un test live separato e opt-in può verificare periodicamente le credenziali reali.
6. **Python orchestra, non riscrive il dominio.** Le regole Rust restano testate in Rust; Python coordina processi, browser, report e matrice.
7. Ogni test produce un esito leggibile, un codice di uscita affidabile e, quando utile, log e screenshot sanificati.

## 2. Inventario iniziale rilevato

| Area | Presenza nel repository | Lacuna principale |
|---|---|---|
| `ciao-core` | Test unitari per saluto, gioco, To Do e JSON | Ampliare casi limite, proprietà e regressioni |
| `ciao-i18n` | Test dei messaggi principali | Verificare sistematicamente ogni variante/esito |
| Native storage | Test unitari per archivio assente e archivio non valido | Scrittura, rollback, corruzione, permessi e trasferimento end-to-end |
| Native logging | Test e script dedicato già presenti | Uniformità degli adattatori e catena completa errore → log → MessageBox per target |
| Backend Google Drive Web | Test unitari inline per PKCE, callback, query e selezione file | HTTP, CORS/CSRF, limiti richiesta, token e API Drive con server simulato |
| Helper Cargo Linux | Script di test e workflow GitHub Actions mirato | Estendere i controlli agli altri script e alla suite generale |
| Web UI | Nessun test browser end-to-end individuato | Interazioni, IndexedDB, import/export, tastiera, responsive e regressioni |
| Native UI | Nessuna suite end-to-end multipiattaforma individuata | Interazioni Slint e differenze fra sistemi |
| Android/iOS | Script di build/installazione | Test funzionali ripetibili su emulatore/simulatore |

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

Introdurre una suite `pytest` con un entry point unico, ad esempio:

```bash
python -m pytest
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

Prima scelta: test Rust d'integrazione sui confini tra callback, dominio, storage e servizi. Per la UI Slint valutare un harness supportato dalla versione Slint adottata, evitando di introdurre automazione basata su coordinate e tempi arbitrari.

Successivamente:
- Linux/Windows/macOS: test UI automatizzati solo dove esiste un'interfaccia di automazione stabile;
- Android: emulatori CI per installazione, avvio, logcat e flussi locali;
- iOS: Simulator su runner macOS per build, installazione e flussi supportati.

Dispositivi fisici, tastiere virtuali, permessi di sistema, Keychain/portachiavi e comportamenti specifici del produttore possono richiedere una verifica assistita. La suite deve comunque automatizzare tutto ciò che precede e segue l'interazione manuale.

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

## 5. Pipeline GitHub Actions

La pipeline sarà progressiva e separata per responsabilità:

1. **Sempre:** formattazione, Clippy, test workspace Rust e controlli degli script.
2. **Web:** build WASM/Trunk e test Playwright headless.
3. **Linux/Windows/macOS:** controlli Native host-specific e test compatibilità.
4. **Android:** build e test su emulatore quando il costo e la disponibilità del runner lo consentono.
5. **iOS:** build e test Simulator su macOS; firma e dispositivo fisico restano fuori dalla CI ordinaria.
6. **Nightly/opt-in:** stress test, browser aggiuntivi, coverage e smoke test esterni autorizzati.

I job devono pubblicare i report anche in caso di fallimento, senza caricare credenziali o dati utente.

## 6. Ordine di implementazione

| Fase | Risultato richiesto | Criterio di completamento |
|---|---|---|
| 1. Baseline | Runner Python, inventario eseguibile e report | Un comando esegue i test esistenti e restituisce esito corretto |
| 2. Copertura Rust | Test mancanti per dominio, storage, logging e backend | Casi positivi, negativi e regressioni principali automatizzati |
| 3. Backend simulato | Test HTTP/OAuth/Drive senza rete reale | Tutti gli endpoint e gli errori sono verificabili localmente |
| 4. Web E2E | Playwright e fixture isolate | Flussi principali e problemi intermittenti coperti |
| 5. Native/mobile | Harness UI e test emulatori/simulatori fattibili | Distinzione chiara tra automatico, assistito e non automatizzabile |
| 6. CI completa | Workflow per piattaforma e report | Ogni push/PR esegue i job pertinenti e conserva le evidenze |

## 7. Regole per chiudere un problema

Un problema si chiude soltanto quando:
- esiste un test automatico che falliva prima e passa dopo la correzione, oppure una prova assistita motivata quando l'automazione è impossibile;
- il test è ripetibile e non dipende da dati o credenziali personali;
- il test viene eseguito nella pipeline appropriata;
- la documentazione collega problema, test, piattaforme coperte e commit.

Un test che non riesce a riprodurre un'anomalia intermittente non è una prova di correzione. Le attività non automatizzabili restano elencate separatamente, con motivazione e procedura minima.
