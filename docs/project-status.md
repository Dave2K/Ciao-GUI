# Stato del progetto, copertura e roadmap

**Snapshot documentale:** 19 dicembre 2026  
**Branch di riferimento:** `main`  
**Ultimo aggiornamento documentale:** 19 dicembre 2026  
**Commit di integrazione esaminato:** `6ad81f72` — merge PR #16  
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
| Layout responsive Native | Parzialmente verificato | Prima tranche integrata in `main`; iOS/iPhone provato; copertura completa degli altri target e degli scenari geometrici ancora da completare |
| Icona Native desktop | Verificata | Linux/Kubuntu, Windows e macOS; Android/iOS mantengono le risorse native esistenti |
| MessageBox Native: dimensionamento, testo lungo, selezione e copia | Verificato | Conferma grafica su Linux, Windows, macOS, iOS e Android |
| Error reporting Native: percorso unico errore → log → MessageBox | Da sistemare | Il logger e il callback dei MessageBox esistono, ma il percorso centralizzato end-to-end non è ancora dimostrato |
| Google Drive Native desktop | Implementato; verifiche per scenario | Linux/Windows/macOS; su macOS resta la richiesta password del sistema durante Cloud import/export |
| Google Drive Native Android | Implementato | OAuth tramite Google Play Services; rinnovo dopo HTTP 401 presente nel codice, prova mirata del rinnovo ancora da eseguire |
| Google Drive Native iOS | Implementato nel codice | Configurazione Client ID iOS e bridge presenti; build/collaudo Cloud su iPhone da confermare |
| Google Drive Web su Windows | Verificato | Configurazione OAuth Web e avvio Web/backend provati con esito positivo il 18 dicembre 2026 |
| Google Drive Web su Kubuntu | Parzialmente verificato | Backend e client sono presenti; completare la prova end-to-end aggiornata sul setup corrente |
| Google Drive Web su macOS | Da sistemare / non supportato dallo script attuale | Il client punta a loopback `127.0.0.1:8081`, ma lo script macOS non avvia il backend |
| Dialoghi di errore Web | Da implementare | Gli errori significativi sono ancora comunicati principalmente tramite la riga di stato |
| PWA e hosting pubblico | Futuro | GitHub Pages e backend HTTPS remoto richiedono progettazione separata |

## 5. Matrice piattaforme: cosa non confondere

| Target | Codice presente | Verifiche note | Residuo da non dare per scontato |
|---|---|---|---|
| Linux/Kubuntu desktop | Native, script, storage, Google Drive | Icona e MessageBox confermati; script/ambiente documentati | Percorso errori/log centralizzato; verifiche funzionali cloud aggiornate |
| Windows desktop | Native, script PowerShell, storage, Google Drive | Icona e MessageBox confermati; configurazione OAuth Desktop/Web e Web Google Drive confermate | Errore `Set-Acl`/privilegio osservato nell'helper; percorso errori/log centralizzato |
| macOS desktop | Native, bundle icona, Xcode, OAuth, Web | Icona e MessageBox confermati | Prompt password Keychain durante Cloud import/export; Web backend non avviato dallo script macOS |
| Android | Native, Gradle, bridge Google Play Services | Build/installazione Release e MessageBox confermati | Prova mirata del rinnovo token 401 e completamento logging Logcat |
| iOS/iPhone | Native, Xcode, bridge OAuth e tastiera | Build Release, prove UI/MessageBox e correzione scrollbar To Do con due gruppi confermate | Collaudo end-to-end Google Drive iOS |
| Web su Windows | Leptos/WASM, Trunk, backend locale | Avvio Web e Google Drive Windows confermati | Error dialog Web e test regressione approfonditi |
| Web su Kubuntu | Leptos/WASM, Trunk, backend locale | Integrazione e backend implementati; prova precedente di collegamento account riportata nella PR #10 | Ripetere il flusso completo sul setup corrente e conservare evidenze |
| Web su macOS | Leptos/WASM, Trunk | Anomalia Web macOS segnalata ma non descritta in modo riproducibile | Raccogliere sintomo, browser, console e testare backend locale assente |

Questa matrice non è una certificazione di compatibilità universale. Per ogni nuova prova registrare data, sistema/versione, dispositivo o browser, profilo, comando e risultato.

## 6. Registro sintetico delle attività da sistemare

Le voci operative complete sono in [Problemi noti e debito tecnico](operations/known-issues.md). L'elenco seguente è una vista prioritaria, non un duplicato dei dettagli.

### Priorità 1 — correttezza, diagnosi e protezione dei dati

1. **Centralizzare gli errori Native.** Definire un percorso unico con contesto e dettaglio originale; registrare il messaggio nel log prima di mostrare un MessageBox significativo; evitare doppie registrazioni; non perdere l'errore originale.
2. **Completare logging Android.** Collegare coerentemente il logger al Logcat e verificare cosa resta disponibile dopo errori e terminazioni.
3. **Verificare il percorso Google Drive Web su Kubuntu.** Build del backend, avvio, OAuth, refresh token, export, aggiornamento dello stesso file, import e gestione di backup remoto assente/non valido.
4. **Diagnosticare il prompt macOS Keychain.** Acquisire testo completo e identificare il processo/elemento richiesto; non disabilitare protezioni e non salvare token in chiaro.
5. **Verificare il rinnovo token Android dopo HTTP 401.** Il codice effettua un solo rinnovo e retry; manca una prova mirata documentata.
6. **Provare Google Drive iOS end-to-end.** Verificare configurazione, consenso, upload/download e gestione errori sul dispositivo reale.

### Priorità 2 — UI e regressioni

7. **Helper OAuth Desktop Linux/Windows.** Chiudere il problema ACL Windows e riconciliare le evidenze discordanti del helper Linux. Le verifiche sono separate dai test funzionali Google Drive e sono dettagliate in [DA SISTEMARE](operations/known-issues.md).
8. **Dialoghi di errore Web.** Componente modale riutilizzabile con messaggio, dettaglio, wrapping, accessibilità e protezione dei segreti.
9. **Layout responsive Native.** Completare la copertura di geometrie, hit-area, dialoghi, resize, safe area e tastiera virtuale sui target non ancora verificati.
10. **Tastiera e focus.** Riesaminare Tab/Shift+Tab, Invio/Spazio, Esc, focus iniziale e ripristino nei controlli e dialoghi Native/Web; non introdurre scorciatoie indiscriminate.
11. **Web macOS.** Riprodurre l'anomalia segnalata e chiarire se riguarda il client, il browser, l'ambiente o il backend locale.


### Priorità 3 — evoluzione e distribuzione

13. **GitHub Pages / hosting statico.** Valutare pubblicazione del solo frontend, base path, routing e pipeline; Google Drive richiede un backend remoto HTTPS separato.
14. **PWA.** Valutare manifest, icone, service worker, caching, offline e aggiornamenti.
15. **Impostazioni applicative.** Progettare la sezione Opzioni/Impostazioni, inclusa configurazione del logging e conservazione/rotazione dei file, prima di introdurre preferenze non definite.
16. **Localizzazione.** Definire il processo per aggiungere lingue oltre a italiano senza duplicare stringhe nelle UI.
17. **Cloud Browser.** È una fase successiva: non confonderla con il backup JSON Google Drive già implementato.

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

- Una sola working tree del repository condivisa tra Kubuntu, Windows e macOS; non creare copie indipendenti per le VM.
- Sorgenti e documentazione in `Ciao-GUI`; tutti gli artefatti di build nella directory locale `build/Ciao-GUI-build`, con directory indipendenti `linux`, `windows`, `macos`, `android` e `ios`. Web resta sotto il target host.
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
