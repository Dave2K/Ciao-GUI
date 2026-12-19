# Documentazione Ciao-GUI

Questa directory raccoglie la documentazione tecnica e operativa del progetto. L'obiettivo è rendere il repository comprensibile e manutenibile anche senza accesso alle conversazioni precedenti.

Il [README principale](../README.md) presenta l'applicazione e i suoi componenti. Questo file è l'indice della documentazione specialistica.

## Documenti disponibili

| Documento | Ambito | Stato |
|---|---|---|
| [Stato del progetto e roadmap](project-status.md) | Fotografia del progetto, funzionalità, copertura per piattaforma, attività da sistemare e obiettivi futuri | Snapshot di main al 19 dicembre 2026; revisione in corso sul branch docs/consolidate-project-documentation |

### Architettura

| Documento | Ambito | Stato |
|---|---|---|
| [Panoramica architetturale](architecture/overview.md) | Livelli, applicazioni, flussi, persistenza e confini | Verificata sul codice |
| [Workspace Cargo e dipendenze](architecture/workspace.md) | Membri Cargo, package, dipendenze interne e patch locale Android | Verificata sui manifest |
| [Moduli e responsabilità](architecture/modules.md) | Mappa dei moduli Rust e dei componenti UI | Verificata sulla struttura e sui sorgenti |

### Sviluppo e manutenzione

| Documento | Ambito | Stato |
|---|---|---|
| [Ripristino completo dell'ambiente](development/recovery-from-zero.md) | Runbook per host, VM, condivisione, toolchain, build, verifiche e dati | Procedura ricavata da script e configurazioni; non collaudata da zero su tutte le macchine |
| [Toolchain e dipendenze](development/toolchains.md) | Rust, Slint, Leptos, Trunk, SDK/NDK/JDK, Xcode e requisiti per host | Verifica documentale; test reali ancora da eseguire |
| [Gestione dei file](development/file-management.md) | Repository, directory sorella di build e condivisione dei sorgenti | Documentato |
| [Artefatti di build](development/build-artifacts.md) | Directory Cargo, Trunk, Android e Xcode separate per host | Documentato |
| [Script del repository](development/scripts.md) | Script di preparazione, build, controllo, aggiornamento e helper per credenziali Google Drive | Helper Desktop macOS/Windows e helper Web Windows eseguiti; stato degli altri helper e dei flussi funzionali distinto nel documento |
| [Ambienti di sviluppo](development/environments.md) | Ruolo dei tre host, repository condiviso, percorsi e regole operative | Configurazione documentata; ripristino automatico dei mount non collaudato |
| [Visual Studio Code](development/vscode.md) | Estensioni, cache rust-analyzer, task, launch e debug | Configurazioni verificate nei file versionati; esecuzione reale non verificata |
| [Prima integrazione Google Drive](development/google-drive-proof-of-concept.md) | Importazione/esportazione To Do tramite un singolo JSON nella root di Drive e configurazione locale delle credenziali OAuth | Integrazione Native macOS presente; avvio Debug confermato; in Release osservata richiesta password di sistema da investigare; collaudo end-to-end da completare. Helper Windows non testato |
| [Traduzioni dei widget Slint](development/slint-translations.md) | Localizzazione italiana dei menu contestuali dei widget standard, con traduzioni incorporate | Implementazione introdotta; test visivo Windows da completare |
| [Build e avvio](development/build-and-run.md) | Procedure Native desktop, Web, Android e iOS; profili, destinazioni e output | Procedure descritte dal codice degli script; prove multipiattaforma non certificate |
| [Test e verifiche locali](development/testing.md) | Test presenti, controlli Cargo, verifiche manuali e matrice piattaforme | Test e task inventariati; nessuna esecuzione dichiarata in questa revisione |

I documenti distinguono la verifica statica del codice dalle prove operative sui sistemi. La presenza di una guida non significa che la procedura sia stata provata su tutte le piattaforme.

### Backup, problemi noti e continuità

| Documento | Ambito | Stato |
|---|---|---|
| [Backup e recupero dei dati locali](operations/backup-and-recovery.md) | Dati To Do, sorgenti non committati, VM, chiavi e impostazioni da salvare prima della formattazione | Inventario documentato; ripristino completo non collaudato |
| [Problemi noti e debito tecnico](operations/known-issues.md) | Problemi aperti, sintomi osservati, priorità e verifiche future | Registro iniziale; voci da verificare |

## Documenti ancora da redigere

Le voci seguenti descrivono il piano documentale: non sono link a file già presenti.

### Piattaforme

| Documento previsto | Contenuto |
|---|---|
| platforms/linux.md | Build e test Native su Kubuntu |
| platforms/windows.md | Build e test nella VM Windows, PowerShell e MSVC |
| platforms/macos.md | Build e test nella VM macOS, filesystem condiviso, Xcode e Trunk |
| platforms/android.md | SDK/NDK, JDK, target Rust, emulatore/dispositivo, packaging e firma |
| platforms/ios.md | Xcode, XcodeGen, simulatori/iPhone, signing, provisioning e LLDB |
| platforms/web.md | Leptos, WebAssembly, Trunk, Debug/DWARF, server locale e browser |

### Applicazione e dati

| Documento previsto | Contenuto |
|---|---|
| application/features.md | Funzionalità e flussi di Ciao, Indovinello e To Do |
| application/data-and-persistence.md | Modelli, schema JSON, validazione, persistenza nativa e IndexedDB |
| application/localization.md | Catalogo ciao-i18n, identificatori, lingua predefinita e traduzioni |
| application/ui.md | Schermate, componenti riutilizzabili e coerenza Native/Web |
| application/settings.md | Voce **Opzioni/Impostazioni**: preferenze applicative, logging abilitato/disabilitato e modalità incrementale con file di log separati per sessione, conservazione e rotazione dei file precedenti |

### Operazioni, problemi e decisioni

| Documento previsto | Contenuto |
|---|---|
| operations/troubleshooting.md | Diagnostica riproducibile e risoluzione dei problemi |
| operations/incident-history.md | Registro degli incidenti tecnici significativi e delle relative evidenze |
| decisions/decisions.md | Decisioni architetturali e operative, motivazioni e alternative |

## Principi di manutenzione

- **Descrivere lo stato reale:** verificare codice, manifest, script, task e configurazioni prima di scrivere una procedura.
- **Separare fatti e ipotesi:** usare esplicitamente le etichette *verificato*, *osservato*, *ipotesi*, *pianificato* e *non verificato*.
- **Registrare il contesto operativo:** indicare sistema, percorso, comando, profilo, target e prerequisiti quando influenzano il risultato.
- **Non nascondere le limitazioni:** una build riuscita su una piattaforma non prova il funzionamento sulle altre.
- **Documentare le cause con evidenze:** non trasformare una correlazione o un sospetto in una causa certa.
- **Aggiornare insieme al codice:** modifiche a moduli, API, dipendenze, task, script, directory, dati o flussi applicativi richiedono l'aggiornamento delle guide interessate.
- **Evitare duplicazioni:** il README principale offre la panoramica; ogni guida specialistica ha un ambito preciso e rimanda agli argomenti correlati.

## Priorità documentali successive

1. Guide specifiche per le sei piattaforme.
2. Guide applicative dedicate a funzionalità, persistenza, localizzazione, UI e impostazioni.
3. Troubleshooting riproducibile, cronologia degli incidenti e registro delle decisioni.

Lo stato consolidato e la roadmap sono raccolti in [project-status.md](project-status.md); il registro operativo delle attività aperte resta [known-issues.md](operations/known-issues.md).

Questo indice separa documenti disponibili e documenti pianificati; non dichiara completate procedure che non sono state collaudate.
