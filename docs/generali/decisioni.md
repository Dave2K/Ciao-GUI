# Registro delle decisioni architetturali e operative

**Ambito:** decisioni correnti ricostruite da manifest, sorgenti e guide versionate. Questo registro non pretende di ricostruire motivazioni storiche che non sono presenti nelle evidenze consultabili. Dove la motivazione non è esplicitata, viene indicato il vincolo osservabile invece di attribuire intenzioni.

## D-001 — Dominio condiviso in ciao-core

**Decisione attuale:** regole di Ciao, Indovinello, modelli e validazione To Do restano in sources/crates/ciao-core, indipendenti dalle UI.

**Evidenza:** API pubbliche in sources/crates/ciao-core/src/lib.rs; dipendenze delle applicazioni Native e Web dai crate condivisi.

**Vincolo:** non introdurre Slint, Leptos, filesystem o API browser nel dominio condiviso.

## D-002 — Catalogo dei messaggi condiviso

**Decisione attuale:** gli esiti strutturati del dominio vengono trasformati in testi in sources/crates/ciao-i18n.

**Evidenza:** sources/crates/ciao-i18n/src/lib.rs; dipendenza da ciao-core.

**Stato:** italiano it-IT è la sola lingua attualmente implementata.

## D-003 — UI Native e Web indipendenti

**Decisione attuale:** Native usa Slint; Web usa Leptos CSR e WebAssembly. Le UI condividono dominio e catalogo messaggi, non i componenti grafici.

**Evidenza:** package sources/apps/native, sources/apps/web, manifest Cargo e struttura delle UI.

**Vincolo:** mantenere la logica di business comune nei crate condivisi; le API di piattaforma restano negli adattatori.

## D-004 — Persistenza locale separata per interfaccia

**Decisione attuale:** Native salva l'archivio in un file JSON nella directory dati dell'applicazione; Web usa IndexedDB.

**Evidenza:** sources/apps/native/src/todo/storage.rs, moduli storage Web e [Architettura](architettura.md).

**Vincolo:** i dati non sono condivisi automaticamente tra installazioni o origini browser. Il formato JSON permette trasferimenti espliciti, non una sincronizzazione implicita.

## D-005 — Google Drive come trasferimento manuale

**Decisione attuale:** il backup gestito è un singolo file Ciao-GUI-ToDo.json nella root del Drive; importazione ed esportazione sono azioni esplicite.

**Evidenza:** integrazione Native, sources/apps/web-server/src/main.rs e [Prima integrazione Google Drive](../comuni/google-drive.md).

**Limite:** non sono implementati merge, sincronizzazione continua o storico delle versioni applicativo. Il file viene riconosciuto anche tramite appProperties.

## D-006 — Backend locale Web separato dal bundle WASM

**Decisione attuale:** il client Web usa un processo Rust host per il flusso OAuth Google Drive; il browser non deve ricevere Client Secret o refresh token.

**Evidenza:** sources/apps/web-server/src/main.rs, scripts/run/run-webOS.py, scripts/run/webOS-run.ps1.

**Vincoli osservabili:** backend su loopback 127.0.0.1:8081; frontend Trunk su 127.0.0.1:8080; origine verificata; refresh token memorizzato nel portachiavi del sistema. Il Client Secret resta nei file locali o nelle variabili d'ambiente del backend.

## D-007 — OAuth mobile specifico per piattaforma

**Decisione attuale:** Android usa Google Play Services AuthorizationClient; iOS usa il flusso nativo e un client OAuth iOS distinto.

**Evidenza:** codice Android/iOS e [Prima integrazione Google Drive](../comuni/google-drive.md).

**Vincolo:** non copiare file OAuth Desktop o Web sui target mobili. Android non mantiene un refresh token locale nel flusso documentato; iOS usa il Portachiavi per la credenziale persistente.

## D-008 — Package robius-android-env esterno ai membri del workspace

**Decisione attuale:** sources/crates/robius-android-env mantiene un proprio blocco workspace ed è sostituito tramite [patch.crates-io]; non è membro del workspace principale.

**Evidenza:** Cargo.toml, manifest del package locale e [Workspace Cargo](workspace-cargo.md).

**Vincolo:** non aggiungerlo all'elenco dei membri senza rivedere la struttura di package e il motivo della patch.

## D-009 — Directory build locale, unica e separata per host/target

**Decisione attuale:** ogni clone locale mantiene una sola directory `build/` nella propria root, esclusa da Git. Gli artefatti sono organizzati sotto `build/<host>/...`: `linux/`, `windows/`, `macos/`, `android/` e `ios/`; Web è sotto l'host compilatore (`<host>/web/`). Android non è annidato in Linux e iOS non è annidato in macOS. Non esiste una directory `build/Ciao-GUI-build`.

**Evidenza:** `.gitignore`, `scripts/setup/setup-build.py`, `scripts/setup/setup-build.ps1`, task e script di esecuzione, [Artefatti di build](../comuni/artefatti-build.md).

**Motivazione:** ogni host mantiene cache, log e artefatti nel proprio clone locale; le directory di output non sono condivise tra piattaforme e non vengono versionate.

## D-010 — Build mobile assegnate agli host compatibili

**Decisione attuale:** Android viene costruito su Kubuntu/Linux; iOS viene costruito su macOS/Xcode; Windows e macOS gestiscono i rispettivi target desktop.

**Evidenza:** script Android/iOS, controlli ambiente e guide toolchain.

**Vincolo operativo:** non spostare Android sulla VM Windows o la build iOS su Kubuntu.

## D-011 — Tracciabilità temporale delle attività

- Creato: non registrato (timestamp della richiesta originaria non disponibile).
- Ultimo aggiornamento: 2026-12-21 16:58.

**Decisione attuale:** ogni elemento operativo registra data/ora di creazione e ultima modifica; le attività aperte mantengono una cronologia timestampata, archiviata e consolidata alla chiusura.

**Regola:** applicare il fuso `Europe/Rome`; non inventare timestamp storici. Dettagli e flusso sono definiti in [Tracciabilità delle attività](../comuni/documentazione-e-cronologia.md).

## D-012 — Configurazione strutturale e operativa centralizzata

**Decisione attuale:** anticipare la centralizzazione della configurazione in `project.json` rispetto al completamento della conversione degli strumenti Bash/PowerShell su Windows e macOS. Il contratto dovrà comprendere sia la descrizione strutturale del progetto sia i dati operativi condivisi necessari agli strumenti, inclusa la matrice host-target e le abilitazioni.

**Motivazione:** completare prima le conversioni multipiattaforma e modificare successivamente ogni strumento per introdurre la configurazione centrale produrrebbe lavoro duplicato e più cicli di adeguamento. La prima implementazione viene quindi consolidata su Kubuntu e successivamente riutilizzata sugli altri host.

**Vincoli:**
- `project.json` è la fonte canonica dei dati strutturati propri del progetto e dei parametri operativi condivisi.
- La documentazione mantiene spiegazioni, motivazioni, procedure e prove; non duplica valori configurabili.
- Segreti, credenziali, identificativi di dispositivi e percorsi assoluti o preferenze strettamente locali restano fuori dal file versionato.
- Stato di implementazione, abilitazione e verifica sono dimensioni distinte; lo stato runtime dell'ambiente non viene memorizzato come configurazione statica.
- Gli strumenti selezionano la configurazione tramite `-c FILE`; in assenza del parametro usano il `project.json` canonico della repository.
- La conversione Bash/PowerShell residua riprende dopo la stabilizzazione del contratto e della prima implementazione Kubuntu.

**Stato:** decisione approvata; contratto v2, primi consumer Linux e tool Android migrati. CI PASS 11/11 gruppi; verifica runtime Kubuntu e migrazione degli altri consumer ancora da completare.

## Manutenzione del registro

- Aggiungere una decisione quando un vincolo architetturale o operativo viene scelto e mantenuto nel progetto.
- Registrare motivazione e alternative soltanto quando sono state realmente discusse o documentate.
- Aggiornare la decisione se i manifest o il codice cambiano.
- Non usare questo documento come registro delle attività aperte: la fonte canonica è [Problemi noti e debito tecnico](../comuni/problemi-trasversali.md).


**Ultimo aggiornamento:** 2026-12-27 — approvata la centralizzazione della configurazione strutturale e operativa in `project.json` (D-012).
