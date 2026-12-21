# Stato del progetto, copertura e roadmap

**Snapshot documentale:** 21 dicembre 2026  
**Branch operativo di riferimento:** `da-sistemare`  
**Ultimo aggiornamento documentale:** 21 dicembre 2026  
**Priorità corrente:** test automatici su Windows, macOS e iOS; le anomalie Android non bloccanti restano in backlog  
**Scopo:** offrire una fotografia operativa unica del progetto, distinguendo codice presente, prove effettivamente confermate, problemi aperti e obiettivi futuri. Questo documento non sostituisce le guide tecniche: le collega e ne segnala le lacune.

## 1. Regole per leggere lo stato

Le etichette hanno un significato preciso:

- **Implementato:** il codice o la configurazione sono presenti nel branch esaminato. Non implica che siano stati provati su ogni piattaforma.
- **Verificato:** esiste una conferma di build o prova pratica riferita a una piattaforma e a un caso specifici.
- **Parzialmente verificato:** alcune piattaforme o scenari sono stati provati; gli altri restano esplicitamente aperti.
- **Da sistemare:** problema riprodotto o attività tecnica necessaria ancora non completata.
- **Da verificare:** manca una riproduzione, una prova funzionale o un'evidenza sufficiente.
- **Futuro:** obiettivo non ancora pianificato o implementato.

Un merge in `main`, una compilazione riuscita o la presenza di un test non equivalgono a una verifica runtime. Le prove manuali sono riferite esclusivamente al sistema, al dispositivo, al profilo e allo scenario dichiarati.

## 2. Identità e obiettivo

Ciao-GUI è un'applicazione multipiattaforma Rust con due front-end distinti:

- **Native:** UI Slint per Linux, Windows, macOS, Android e iOS.
- **Web:** UI Leptos compilata in WebAssembly e renderizzata nel browser.

Le applicazioni condividono dominio e catalogo dei messaggi, ma non UI, ciclo eventi o persistenza. L'obiettivo architetturale è mantenere regole e modelli indipendenti dalla piattaforma, lasciando agli adattatori Native/Web il compito di gestire grafica, input, storage, filesystem, OAuth e servizi del sistema.

Le funzionalità applicative correnti sono:
- **Ciao:** acquisizione e normalizzazione del nome, presentazione del saluto.
- **Indovinello:** gioco numerico 1–100, validazione, tentativi e nuova partita.
- **To Do:** gruppi e attività, selezione, completamento, eliminazione, import/export JSON e persistenza locale.
- **Google Drive:** trasferimento esplicito di un singolo archivio To Do JSON; non è sincronizzazione automatica.

La lingua implementata nel catalogo condiviso è italiano (`it-IT`).

## 3. Architettura effettiva

| Percorso / package | Responsabilità |
|---|---|
| `sources/crates/ciao-core` / `ciao-core` | Dominio, gioco, modelli To Do, validazione e JSON |
| `sources/crates/ciao-i18n` / `ciao-i18n` | Catalogo e conversione degli errori in messaggi |
| `sources/apps/native` / `ciao-gui-native` | Slint, callback Rust, storage locale, file picker, OAuth e adattatori di piattaforma |
| `sources/apps/web` / `ciao-gui-web` | Leptos CSR, WebAssembly, IndexedDB e client browser |
| `sources/apps/web-server` / `ciao-gui-web-server` | Backend locale HTTP per OAuth e trasferimenti Google Drive Web |
| `sources/crates/robius-android-env` | Patch locale di un package esterno al workspace principale, usata dall'integrazione Android |

Il workspace principale comprende cinque membri: i tre crate condivisi/app Native/Web sopra elencati e il backend `ciao-gui-web-server`. `robius-android-env` resta un workspace separato selezionato con `[patch.crates-io]`.

Riferimenti: [panoramica architetturale](architecture/overview.md), [workspace e dipendenze](architecture/workspace.md), [mappa dei moduli](architecture/modules.md).

### Persistenza e confini dei dati

- Native conserva l'archivio To Do nella directory dati dell'applicazione, in JSON.
- Web conserva un archivio distinto nell'IndexedDB dell'origine browser.
- Google Drive trasferisce un file denominato `Ciao-GUI-ToDo.json`, individuato tramite proprietà applicativa; importazione ed esportazione sono azioni esplicite.
- Non esiste merge, sincronizzazione continua o risoluzione dei conflitti fra dispositivi.
- Un archivio locale, un profilo browser, un token OAuth, un certificato o un provisioning profile non sono recuperabili da Git.

Prima di formattare o ricreare un ambiente seguire [backup e recupero](operations/backup-and-recovery.md).

## 4. Stato delle funzionalità

| Area | Stato al 19-12-2026 | Evidenza / limite |
|---|---|---|
| Dominio Ciao, Indovinello e To Do | Implementato | Regole e modelli in `ciao-core`; test unitari presenti |
| Localizzazione | Implementata parzialmente | Catalogo condiviso italiano `it-IT`; altre lingue non implementate |
| To Do Native/Web | Implementato | Persistenze distinte; le prove UI restano specifiche per piattaforma |
| Layout responsive Web | Implementato | È il riferimento di comportamento per il lavoro Native |
| Layout responsive Native | Parzialmente verificato | Prima tranche integrata con PR #11; iOS/iPhone provato; copertura completa degli altri target e degli scenari geometrici ancora da completare |
| Icona Native desktop | Verificata | Linux/Kubuntu, Windows e macOS; Android/iOS mantengono le risorse native esistenti |
| MessageBox Native: dimensionamento, testo lungo, selezione e copia | Verificato | Conferma grafica su Linux, Windows, macOS, iOS e Android |
| Error reporting Native: percorso unico errore → log → MessageBox | TESTATO, verifica UI residua | Su Kubuntu test Rust, controlli statici, write/flush simulati e logger runtime PASS il 21/12; resta la conferma visiva del MessageBox e la prova pratica dei guasti filesystem |
| Google Drive Native desktop | Implementato; verifiche per scenario | Linux/Windows/macOS; su macOS resta la richiesta password del sistema durante Cloud import/export |
| Google Drive Native Android | Implementato; verifica 401 pendente | Tre test host PASS; resta il test Release su AVD con token rifiutato, rinnovo e retry singolo |
| Google Drive Native iOS | Implementato nel codice | Configurazione Client ID iOS e bridge presenti; build/collaudo Cloud su iPhone da confermare |
| Google Drive Web su Windows | Verificato | Configurazione OAuth Web e avvio Web/backend provati con esito positivo il 18 dicembre 2026 |
| Google Drive Web su Kubuntu | Verificato per il flusso provato | Il 20 dicembre 2026 l'utente ha confermato OAuth reale, export su Drive e successiva importazione; test backend e helper superati. Non estendere l'esito a scenari non provati |
| Google Drive Web su macOS | Da sistemare / non supportato dallo script attuale | Il client punta a loopback `127.0.0.1:8081`, ma lo script macOS non avvia il backend |
| Dialoghi di errore Web | Da implementare | Gli errori significativi sono ancora comunicati principalmente tramite la riga di stato |
| PWA e hosting pubblico | Futuro | GitHub Pages e backend HTTPS remoto richiedono progettazione separata |

## 5. Matrice piattaforme: cosa non confondere

| Target | Codice presente | Verifiche note | Residuo da non dare per scontato |
|---|---|---|---|
| Linux/Kubuntu desktop | Native, script, storage, Google Drive | Icona e MessageBox confermati; script/ambiente documentati | Percorso errori/log centralizzato; verifiche funzionali cloud aggiornate |
| Windows desktop | Native, script PowerShell, storage, Google Drive | Icona e MessageBox confermati; configurazione OAuth Desktop/Web e Web Google Drive confermate | Errore `Set-Acl`/privilegio osservato nell'helper; percorso errori/log centralizzato |
| macOS desktop | Native, bundle icona, Xcode, OAuth, Web | Icona e MessageBox confermati | Prompt password Keychain durante Cloud import/export; Web backend non avviato dallo script macOS |
| Android | Native, Gradle, bridge Google Play Services | UI E2E AVD e logging Logcat verificati; tre test host 401 PASS | Test Release mirato del rinnovo token 401; verifica del packaging strip dopo la modifica del launcher; warning SDK XML non bloccante da diagnosticare |
| iOS/iPhone | Native, Xcode, bridge OAuth e tastiera | Build Release, prove UI/MessageBox e correzione scrollbar To Do con due gruppi confermate | Collaudo end-to-end Google Drive iOS |
| Web su Windows | Leptos/WASM, Trunk, backend locale | Avvio Web e Google Drive Windows confermati | Error dialog Web e test regressione approfonditi |
| Web su Kubuntu | Leptos/WASM, Trunk, backend locale | OAuth reale, export su Drive e successiva importazione confermati dall'utente il 20 dicembre 2026 | Verificare soltanto scenari non coperti; non ripetere il flusso già confermato senza modifiche pertinenti |
| Web su macOS | Leptos/WASM, Trunk | Anomalia Web macOS segnalata ma non descritta in modo riproducibile | Raccogliere sintomo, browser, console e testare backend locale assente |

Questa matrice non è una certificazione di compatibilità universale. Per ogni nuova prova registrare data, sistema/versione, dispositivo o browser, profilo, comando e risultato.

## 6. Attività aperte e ordine di intervento

Il registro canonico e completo è [Problemi noti e debito tecnico](operations/known-issues.md). Questa sezione ne riporta soltanto la coda operativa corrente, senza duplicare sintomi e criteri di chiusura.

La classificazione separa **gravità** e **priorità**:
- **S1 critica:** app inutilizzabile, perdita/corruzione dati o rischio sicurezza;
- **S2 alta:** funzione principale compromessa;
- **S3 media:** difetto funzionale circoscritto o regressione UI;
- **S4 bassa:** warning non bloccante o debito tecnico;
- **P1 immediata**, **P2 alta**, **P3 normale**, **P4 bassa**.

Si ordina prima per gravità (S1→S4), poi per priorità (P1→P4). Le attività in **Tutte** non vengono mescolate con quelle assegnate a Kubuntu.

### Priorità corrente — test automatici Windows, macOS e iOS

Dopo il completamento della fase Android, la priorità passa alla copertura automatica dei target Windows, macOS e iOS. Non riportare automaticamente su questi host gli esiti ottenuti su Kubuntu. Le attività Android non bloccanti, incluso il warning SDK XML, restano nel backlog e non devono rallentare questa sequenza.

### Backlog Kubuntu/Linux e Android AVD — non bloccante per la priorità corrente

| Ordine | Attività | Gravità | Priorità | Prossimo passo |
|---:|---|---|---|---|
| 1 | Google Drive Android — bridge AuthorizationClient e rinnovo HTTP 401 | S2 | P2 | I 3 test Rust host e la prova offline AVD sono già conclusi. Primo strato gateway Java e test JVM Mockito aggiunti su `da-sistemare`; test non ancora eseguiti. Estendere i test al coordinamento Activity (PendingIntent, annullamento, failure Task, timeout/interruzione), senza account/token reali. |
| 2 | Native — gestione centralizzata errori/logging | S3 | P2 | Test script e logger runtime Kubuntu PASS il 21/12; resta verifica visiva MessageBox e conferma pratica write/flush. Non ripetere test già superati. |
| 3 | Android — strip libreria nativa Release | S4 | P3 | **TESTATO E VERIFICATO** su AVD Medium_Phone_API_37.0 (x86_64), 21/12: APK contiene la libreria stripped, 28.023.408 byte, SHA-256 identico allo staging; nessuna ulteriore build necessaria. |
| 4 | Android — warning SDK XML v4 | S4 | P4 | Diagnostica mirata del componente che emette il warning; non ripetere build già riuscite. |

### Attività trasversali — non assegnate esclusivamente a Kubuntu

- **Scrollbar To Do al fine corsa — S3/P2:** resta in “Tutte” perché riguarda più target.
- **Tastiera e focus — S3/P3:** revisione trasversale da pianificare.
- **Rotazione log, audit dipendenze, multilingua e toolchain su VM pulite — S4/P3–P4:** debito tecnico/evoluzione, fuori dalla coda Kubuntu.

Le attività specifiche di Windows, macOS e iOS costituiscono la priorità corrente e sono tracciate nel registro canonico. Non ripetere test già superati: in particolare UI E2E AVD, logging Logcat, test host HTTP 401 e test unitari Web server (36/36) sono già registrati come completati.

known-issues.md è l'unica fonte operativa per gli stati e le evidenze; questa pagina ne offre solo una sintesi aggiornata.

## 7. Obiettivi futuri e criteri di completamento

### Stabilizzazione prima di nuove funzioni

- Rendere affidabile la catena errore → log → presentazione su tutte le piattaforme Native.
- Rendere riproducibili i problemi aperti e associare a ciascuno una condizione di chiusura osservabile.
- Completare i collaudi Cloud per piattaforma, senza estendere prematuramente il concetto di sincronizzazione.
- Chiudere le regressioni di scrollbar, focus e layout con prove sui dispositivi interessati.

### Distribuzione Web

- Separare in modo esplicito frontend statico e backend OAuth.
- Non pubblicare Client Secret o token nel bundle WASM, nel repository o nei log.
- Se si sceglie GitHub Pages, predisporre un backend remoto HTTPS con origine e redirect OAuth definiti.
- Valutare PWA solo dopo aver definito hosting, backend e comportamento offline.

### Manutenibilità

- Aggiornare le guide quando cambiano manifest, package, script, percorsi o flussi.
- Tenere un solo registro delle attività aperte: `known-issues.md`; questa pagina ne offre la sintesi.
- Conservare i test come documentazione del livello di copertura disponibile; i test mancanti o le verifiche da fare vanno registrati tra le attività da sistemare, senza dichiarare test eseguiti.
- Non inserire nei documenti credenziali, token, password, chiavi private o contenuti di log non sanificati.

## 8. Vincoli operativi da preservare

- Kubuntu/Linux, Windows e macOS mantengono ciascuno un clone Git locale indipendente della stessa repository remota `Dave2K/Ciao-GUI`; sincronizzare le modifiche tramite commit, push e pull sul branch operativo `da-sistemare`, non tramite filesystem condiviso.
- Ogni clone mantiene una sola directory locale `build/`, esclusa da Git. Gli artefatti sono organizzati sotto `build/<host>/`: `linux`, `windows`, `macos`, `android` e `ios`; Web resta sotto il target host. Non esiste una directory `build/Ciao-GUI-build`.
- Non cancellare indiscriminatamente cache o directory dati per risolvere errori.
- Prima di formattare, esportare gli archivi To Do e salvare separatamente VM, credenziali, chiavi, certificati, profili e configurazioni.
- Non considerare il backup Google Drive un sistema di sincronizzazione automatica o un backup completo dell'ambiente.

Guide operative: [ambienti](development/environments.md), [build e avvio](development/build-and-run.md), [script](development/scripts.md), [test e verifiche](development/testing.md), [ripristino da zero](development/recovery-from-zero.md), [backup](operations/backup-and-recovery.md). Le guide di sintesi, le decisioni e la roadmap sono raggiungibili dall'[indice documentale](README.md).

## 9. Riferimenti GitHub esaminati

- PR #10 — supporto Android, iOS e Google Drive Web, merge in `main`.
- PR #11 — prima tranche responsive Native, merge in `main`; il testo della PR mantiene aperta la copertura completa.
- PR #12 — icona Native desktop, verificata su Linux, Windows e macOS.
- PR #13 — dimensionamento MessageBox Native, verifica grafica su Linux, Windows, macOS, iOS e Android; il consolidamento di logging e segnalazione degli errori resta aperto ed è tracciato in `known-issues.md`.
- PR #15 — correzione della scrollbar To Do su iPhone con due o più gruppi; prova manuale confermata dall'utente, build automatica non attestata.
- PR #16 — consolidamento directory artefatti e logging multipiattaforma, merge in `main` il 19 dicembre 2026; le attività residue restano nel registro canonico.

I riferimenti alle PR documentano il contenuto integrato; le verifiche riportate restano circoscritte agli esiti esplicitamente dichiarati.
