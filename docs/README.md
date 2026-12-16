# Documentazione Ciao-GUI

Questa directory raccoglie la documentazione tecnica e operativa del progetto. L'obiettivo è rendere il repository comprensibile e manutenibile anche senza accesso alle conversazioni precedenti: ogni informazione necessaria per sviluppare, compilare, testare, diagnosticare o modificare Ciao-GUI deve essere registrata qui e mantenuta aggiornata.

Il [README principale](../README.md) resta la panoramica introduttiva. Questo file è l'indice della documentazione specialistica.

> **Stato:** l'indice definisce l'organizzazione prevista. I documenti elencati come guide specialistiche devono ancora essere redatti e verificati. Non considerare una guida completata solo perché compare in questo elenco.

## Struttura documentale

I percorsi seguenti sono l'organizzazione prevista. Le guide verranno aggiunte per argomento, evitando di concentrare tutto in un unico file.

### Architettura

| Documento | Contenuto previsto |
|---|---|
| `architecture/overview.md` | Architettura generale, confini tra applicazioni e responsabilità dei livelli. |
| `architecture/workspace.md` | Workspace Cargo, membri, crate, package e dipendenze. |
| `architecture/modules.md` | Moduli, responsabilità, flussi, API condivise e regole di modularizzazione. |

### Gestione dei file e degli artefatti

| Documento | Contenuto previsto |
|---|---|
| `development/file-management.md` | Repository `Ciao-GUI`, directory sorella `Ciao-GUI-build`, percorsi reali per ambiente, condivisioni e mappature dei volumi. |
| `development/build-artifacts.md` | Destinazioni Cargo, Trunk, Android e Xcode; separazione per sistema/target; cache, output temporanei e pulizia sicura. |

Questa sezione dovrà distinguere la configurazione effettivamente presente nel repository dalle modifiche pianificate. In particolare, la separazione della build Web in sottodirectory Linux/Windows/macOS non è ancora stata applicata.

### Sviluppo e strumenti

| Documento | Contenuto previsto |
|---|---|
| `development/environments.md` | Ruolo di Kubuntu, VM Windows e VM macOS; condivisione dei sorgenti e responsabilità di ciascun ambiente. |
| `development/toolchains.md` | Versioni e installazione di Rust, Cargo, rustup, target, Trunk, SDK, NDK, JDK, Xcode e strumenti accessori. |
| `development/vscode.md` | Workspace VS Code, estensioni, `tasks.json`, `launch.json`, variabili d'ambiente e comportamento di ogni task. |
| `development/build-and-run.md` | Procedure riproducibili di compilazione e avvio, profili Debug/Release e differenze tra piattaforme. |
| `development/testing.md` | Test unitari, check, test d'integrazione, verifiche manuali e matrice delle piattaforme. |

### Piattaforme

| Documento | Contenuto previsto |
|---|---|
| `platforms/linux.md` | Build e test Native su Kubuntu, dipendenze e particolarità Linux. |
| `platforms/windows.md` | Build e test nella VM Windows, PowerShell, toolchain e percorsi condivisi. |
| `platforms/macos.md` | Build e test nella VM macOS, filesystem dei volumi condivisi, Xcode e Trunk. |
| `platforms/android.md` | SDK/NDK, JDK, target Rust, emulatore/dispositivo, packaging, firma e log. |
| `platforms/ios.md` | Xcode, XcodeGen, simulatori/iPhone, signing, provisioning, Debug/Release e LLDB. |
| `platforms/web.md` | Leptos, WebAssembly, Trunk, Debug/DWARF, server locale, distribuzione e browser. |

### Applicazione e dati

| Documento | Contenuto previsto |
|---|---|
| `application/features.md` | Funzionalità e flussi di Ciao, Indovinello e To Do per ciascuna interfaccia. |
| `application/data-and-persistence.md` | Modelli, schema JSON, validazione, archiviazione locale, IndexedDB, importazione ed esportazione. |
| `application/localization.md` | Catalogo `ciao-i18n`, identificatori dei messaggi, lingua predefinita e regole per aggiungere traduzioni. |
| `application/ui.md` | Struttura delle schermate, componenti riutilizzabili, comportamento e coerenza tra Native e Web. |

### Operazioni, problemi e decisioni

| Documento | Contenuto previsto |
|---|---|
| `operations/troubleshooting.md` | Procedure diagnostiche riproducibili e risoluzione dei problemi. |
| `operations/known-issues.md` | Problemi aperti, sintomi, impatto, stato della diagnosi e workaround verificati. |
| `operations/incident-history.md` | Registro degli incidenti tecnici significativi, con cronologia, causa verificata o ipotesi e soluzione. |
| `decisions/decisions.md` | Decisioni architetturali e operative, motivazioni, alternative considerate e vincoli da rispettare. |

## Regole di scrittura e aggiornamento

- **Descrivere lo stato reale:** verificare codice, manifest, script, task e configurazioni prima di scrivere una procedura.
- **Separare fatti e ipotesi:** usare esplicitamente le etichette *verificato*, *osservato*, *ipotesi*, *pianificato* e *non verificato*.
- **Registrare il contesto operativo:** indicare sistema operativo, percorso, comando, profilo, target e prerequisiti quando influenzano il risultato.
- **Non nascondere le limitazioni:** una build riuscita su una piattaforma non prova il funzionamento sulle altre.
- **Documentare le cause con evidenze:** non trasformare una correlazione o un sospetto in una causa certa.
- **Aggiornare insieme al codice:** modifiche a moduli, API, dipendenze, task, script, directory, dati o flussi applicativi richiedono l'aggiornamento delle guide interessate.
- **Evitare duplicazioni:** il README principale offre la panoramica; ogni guida specialistica deve avere un ambito preciso e rimandare agli argomenti correlati.
- **Mantenere la tracciabilità:** per problemi e decisioni registrare quando possibile data, ambiente, commit o versione, evidenze e stato.

## Priorità di completamento

1. Ricostruire e documentare la gestione dei file e degli artefatti, inclusi i percorsi effettivi e i problemi di filesystem/condivisione.
2. Documentare workspace, crate, moduli e dipendenze effettive.
3. Documentare task VS Code, script, toolchain e procedure di build/test.
4. Completare le guide per piattaforma.
5. Documentare funzionalità, persistenza, localizzazione, problemi storici e decisioni.

L'indice è un piano documentale, non una dichiarazione che tutte le guide siano già state scritte o che tutte le procedure siano state verificate.
