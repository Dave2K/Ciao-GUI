# Ciao-GUI

Ciao-GUI è un'applicazione multipiattaforma sviluppata in Rust. Comprende un'interfaccia nativa basata su Slint e un'interfaccia Web basata su Leptos e WebAssembly. Le regole di dominio, i modelli dei dati e il catalogo dei messaggi sono condivisi tra le interfacce.

Questo README presenta il progetto. Le guide tecniche e operative sono raccolte in [docs/README.md](docs/README.md). Prima di una formattazione consultare [Backup e recupero dei dati locali](docs/operations/backup-and-recovery.md), quindi seguire il [Ripristino completo dell'ambiente](docs/development/recovery-from-zero.md).

## Piattaforme

| Destinazione | Implementazione | Ambiente previsto |
|---|---|---|
| Linux desktop | Native / Slint | Kubuntu |
| Windows desktop | Native / Slint | VM Windows |
| macOS desktop | Native / Slint | VM macOS |
| Android | Native / Slint | Kubuntu con Android SDK/NDK |
| iOS | Native / Slint | macOS con Xcode |
| Web | Leptos / WebAssembly; backend locale separato per Google Drive su Kubuntu e Windows | Kubuntu, Windows o macOS |

Le VM Windows e macOS accedono alla stessa area di lavoro condivisa: non devono contenere una seconda copia indipendente del repository né una copia locale degli artefatti di compilazione.

## Funzionalità

- **Ciao**: raccolta e normalizzazione del nome e presentazione del saluto.
- **Indovinello**: gioco numerico con validazione, conteggio dei tentativi e nuova partita dopo la vittoria.
- **To Do**: gruppi e attività, completamento, eliminazione, importazione ed esportazione JSON.
- **Google Drive**: trasferimento manuale del backup To Do tramite un singolo file JSON; non è una sincronizzazione automatica. I flussi OAuth e le piattaforme verificate sono descritti nella [guida Google Drive](docs/development/google-drive-proof-of-concept.md).
- **Localizzazione**: catalogo centralizzato; la lingua attualmente implementata è italiano (it-IT).

La persistenza To Do è locale all'installazione nativa o all'origine del browser. Google Drive consente un trasferimento manuale del backup; non esiste sincronizzazione automatica fra dispositivi.

## Struttura del repository

La root è un workspace Cargo (resolver 2, Rust edition 2024, MSRV dichiarata 1.95).

| Percorso | Package | Responsabilità |
|---|---|---|
| sources/crates/ciao-core | ciao-core | Regole di dominio, gioco, modelli e validazione To Do |
| sources/crates/ciao-i18n | ciao-i18n | Testi e messaggi localizzati condivisi |
| sources/apps/native | ciao-gui-native | UI Slint desktop, Android e iOS |
| sources/apps/web | ciao-gui-web | UI Leptos CSR e target WebAssembly |
| sources/apps/web-server | ciao-gui-web-server | Backend HTTP locale per OAuth e trasferimenti Google Drive Web |
| sources/crates/robius-android-env | robius-android-env | Adattamento locale usato dal packaging Android |

I membri effettivi del workspace sono i primi cinque package della tabella, incluso il backend Web. sources/crates/robius-android-env è invece un package Cargo separato, selezionato dal workspace tramite [patch.crates-io]; non è un membro del workspace principale. Il dettaglio è in [Workspace Cargo e dipendenze](docs/architecture/workspace.md).

La panoramica dei livelli e dei confini applicativi è in [Architettura](docs/architecture/overview.md); la mappa dei singoli file e moduli è in [Moduli e responsabilità](docs/architecture/modules.md).

## Repository e artefatti

La struttura canonica, con la separazione tra `sources/`, `build/` e il workspace VS Code versionato, è descritta in [Struttura del progetto](docs/development/project-layout.md).

Il progetto separa i sorgenti dagli output generati:

- **Ciao-GUI** è il repository Git: codice, asset originali, manifest, configurazioni, script e documentazione.
- **build/** è l'unica directory locale di output, interna al repository ma esclusa da Git. Linux, macOS e Windows separano Native e Web sotto `build/<host>/`; Android e iOS hanno radici dedicate. Ogni componente separa output Cargo, log, cache, artefatti e temporanei.

Gli script e le task ufficiali impostano directory Cargo indipendenti per piattaforma e componente. Non eseguire build simultanee da host diversi sullo stesso volume condiviso: cache e strumenti esterni possono comunque interferire. Vedere [Gestione degli artefatti](docs/development/build-artifacts.md).

Dopo un clone iniziale, aprire `Ciao-GUI.code-workspace` e avviare una volta lo script di preparazione relativo al sistema operativo. Uno strumento equivalente è disponibile anche come task VS Code. Un normale git pull non elimina né ricrea la directory locale `build/`, quindi non richiede di ripetere la preparazione. Lo script è idempotente e crea solo directory mancanti: non cancella né sposta file. La procedura completa è in [Ripristino da zero](docs/development/recovery-from-zero.md).

## Build, esecuzione e verifiche

Gli script ufficiali sono:

- Linux desktop: scripts/run/run-linuxOS.sh
- macOS desktop: scripts/run/run-macOS.sh
- Windows desktop: scripts/run/windowsOS-run.ps1
- Web su Linux/macOS: scripts/run/run-webOS.sh
- Web su Windows: scripts/run/webOS-run.ps1
- Android su Kubuntu/Linux: scripts/run/run-androidOS.sh
- iOS su macOS: scripts/run/run-iOS.sh

La compilazione iOS richiama sources/apps/native/ios/build_for_ios_with_cargo.bash tramite la fase Xcode definita in project.yml. La guida [Script e responsabilità](docs/development/scripts.md) descrive i chiamanti e gli effetti collaterali; l'[indice degli script](scripts/README.md) ne riassume la struttura.

Per verificare lo stato dell'ambiente usare la task VS Code **Ciao-GUI: controllo ambiente** oppure eseguire bash scripts/check/check-environment.sh su Kubuntu/macOS o powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/check/check-environment.ps1 su Windows. Per aggiornare i componenti richiesti dal progetto usare **Ciao-GUI: aggiorna ambiente**: lo script chiede una conferma esplicita e non effettua l'aggiornamento generale del sistema operativo. Le procedure e i limiti sono descritti in [Script e responsabilità](docs/development/scripts.md) e [Toolchain e dipendenze](docs/development/toolchains.md).

Le verifiche locali sono eseguibili con `python scripts/test/test-suite.py`. Il workflow `.github/workflows/test-suite.yml` avvia la baseline automatizzata su Linux, Windows e macOS e conserva il report JSON come artefatto; il workflow specifico `linux-native-cargo-test.yml` mantiene i controlli dell'helper Cargo Linux. L'effettiva disponibilità dei runner GitHub deve essere confermata dagli esiti delle esecuzioni.

## Come riprendere il lavoro

1. Ripristinare la condivisione dei sorgenti e i percorsi previsti per Kubuntu, Windows e macOS.
2. Installare le toolchain richieste nella guida [Toolchain e dipendenze](docs/development/toolchains.md).
3. Clonare o aggiornare il repository sul ramo main.
4. Eseguire lo script setup-build relativo al sistema operativo per creare build.
5. Aprire la root Ciao-GUI in VS Code e usare le task documentate.

Non eseguire script di pulizia generici e non cancellare l'intera directory build per risolvere un errore di compilazione.

## Documentazione tecnica

Per una fotografia consolidata di funzionalità, verifiche, problemi aperti e roadmap consultare [Stato del progetto e roadmap](docs/project-status.md).

**Architettura**
- [Panoramica architetturale](docs/architecture/overview.md)
- [Workspace Cargo e dipendenze](docs/architecture/workspace.md)
- [Moduli e responsabilità](docs/architecture/modules.md)

**Applicazione e piattaforme**
- [Panoramica applicativa](docs/application/README.md)
- [Guida alle piattaforme](docs/platforms/README.md)

**Operazioni e manutenzione**
- [Backup e recupero dei dati locali](docs/operations/backup-and-recovery.md)
- [Problemi noti e debito tecnico](docs/operations/known-issues.md)
- [Roadmap e obiettivi futuri](docs/roadmap.md)
- [Registro delle decisioni](docs/decisions/decisions.md)
- [Cronologia incidenti](docs/operations/incident-history.md)

**Sviluppo e manutenzione**
- [Ripristino completo da zero](docs/development/recovery-from-zero.md)
- [Ambienti di sviluppo](docs/development/environments.md)
- [Struttura del progetto](docs/development/project-layout.md)
- [Visual Studio Code](docs/development/vscode.md)
- [Toolchain e dipendenze](docs/development/toolchains.md)
- [Build e avvio](docs/development/build-and-run.md)
- [Test e verifiche locali](docs/development/testing.md)
- [Repository e condivisioni](docs/development/file-management.md)
- [Struttura degli artefatti](docs/development/build-artifacts.md)
- [Script](docs/development/scripts.md)

L'indice [docs/README.md](docs/README.md) distingue le guide disponibili da quelle ancora pianificate. Le guide descrivono lo stato effettivo del repository e distinguono le verifiche sul codice dalle procedure non ancora collaudate. Aggiornare la documentazione insieme a ogni modifica di script, percorsi, dipendenze, build o funzionalità.
