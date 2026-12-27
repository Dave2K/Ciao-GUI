# Mappatura del progetto sul modello di configurazione

## Scopo e perimetro

Questo documento descrive come l'istanza concreta del progetto è rappresentata nel modello concettuale e nel contratto dati v2 definiti in [Configurazione astratta del progetto](configurazione-progetto.md).

La fonte dati canonica per identità, entità e relazioni è il file [`project.json`](../../project.json). Questo documento ne spiega la mappatura e registra soltanto le decisioni e le evidenze necessarie a interpretarla; non duplica il contenuto completo della configurazione.

## Fonti di verifica

Le fonti canoniche per verificare la mappatura sono [Architettura](architettura.md), [Workspace Cargo](workspace-cargo.md), [Moduli](moduli.md), le guide dei target, i manifest effettivi e il file [`project.json`](../../project.json).

## Applicazione del modello a Ciao-GUI

### Entità rappresentate

| Entità | Istanza | Criterio |
|---|---|---|
| Project | Ciao-GUI | Identità del progetto, distinta dalla repository Git |
| Product | Ciao-GUI | Un prodotto con interfacce Native e Web |
| Component | `ciao-core`, `ciao-i18n` | Librerie condivise |
| Component | Native, Web | Applicazioni distinte |
| Component | Web Server | Servizio locale di supporto, non terza applicazione UI |
| Repository | `Dave2K/Ciao-GUI` | Unica repository attualmente documentata |
| Technology | Rust, Slint, Leptos, WebAssembly, HTML/CSS, Cargo, Trunk, IndexedDB, Google Drive API, Gradle, Android SDK, Xcode | Associate ai componenti secondo il ruolo effettivo |
| Platform | Linux, Windows, macOS, Android, iOS, Web Browser | Piattaforme di esecuzione |
| Host | Kubuntu/Linux, Windows, macOS | Sistemi di sviluppo/build/test distinti |
| Target | Native Linux/Windows/macOS Desktop, Native Android/iOS, Web Browser, Web Server Linux/Windows | Profili di destinazione separati |
| Artifact | Eseguibile desktop, APK, bundle iOS, bundle Web statico, eseguibile Web Server | Tipi logici, non singoli output di build |

Gli asset SVG condivisi restano risorse delle applicazioni: non sono modellati come Component autonomo perché la documentazione non attribuisce loro un ciclo di responsabilità indipendente.

### Dipendenze e comunicazioni rappresentate

- `ciao-i18n` dipende da `ciao-core`.
- Native dipende da `ciao-core` e `ciao-i18n`.
- Web dipende da `ciao-core` e `ciao-i18n`.
- Web Server dipende da `ciao-core`.
- Web comunica con Web Server tramite HTTP su loopback (`127.0.0.1:8081`); il verso è bidirezionale perché il client invia richieste e riceve risposte.

Le dipendenze interne sono state ricavate dai manifest Cargo e confermate dalla documentazione architetturale. Le dipendenze esterne sono rappresentate come Technology, non come Component del progetto.

### Associazione tra componenti e target

| Componente | Target | Stato registrato |
|---|---|---|
| Native | Linux Desktop | verified |
| Native | Windows Desktop | verified |
| Native | macOS Desktop | implemented |
| Native | Android | verified |
| Native | iOS | implemented |
| Web | Web Browser | verified |
| Web Server | Linux | implemented |
| Web Server | Windows | implemented |

Gli stati `verified` hanno riferimenti alle guide che documentano le prove. `implemented` indica che l'implementazione è presente ma che le evidenze disponibili non giustificano una dichiarazione di verifica completa. In particolare, la build iOS su dispositivo non equivale a una copertura funzionale completa; per macOS desktop la documentazione non conserva l'esito dettagliato dei profili.

La relazione Host–Platform descrive i tre host documentati. La compatibilità operativa Host–Target è invece dichiarata esplicitamente in `project.json` → `execution.host_targets`, separata dalla relazione strutturale Platform–Target. Ogni associazione distingue stato di implementazione e verifica; l'abilitazione delle operazioni è registrata nel catalogo operativo e nella configurazione ambiente.

### Configurazione operativa in project.json v2

Oltre alle entità e relazioni strutturali, la sezione `execution` contiene i dati condivisi consumati dagli strumenti:

| Sezione | Mappatura Ciao-GUI |
|---|---|
| `build_layout` | 70 directory relative, organizzate per 8 combinazioni host-target; sono create sotto `build/` da `setup-build.py` |
| `host_targets` | Matrice delle 8 combinazioni operative previste, con stato implementativo e verifica distinti |
| `features` | Native Desktop, Native Android, Native iOS, Web e integrazione Google Drive; abilitazione e implementazione |
| `operations` | Preparazione workspace/ambiente, build, test, run e packaging; abilitazione, implementazione e host previsti |
| `toolchains` | Catalogo degli strumenti e degli host sui quali sono previsti |
| `environment` | Moduli di preparazione per piattaforma/target e parametri condivisi, incluse versioni Android/Gradle, minimum SDK, checksum e ID estensioni VS Code |
| `tools` | Configurazioni dei tool Android: lifecycle, builder e profili runner (`default`, `pipeline`, `lifecycle_only`, `ui_e2e`); porta MCP Native UI E2E condivisa |

La matrice `host_targets` non sostituisce le relazioni strutturali componente-target. Per esempio, una relazione Native–iOS può essere prevista nel modello prodotto anche se la verifica funzionale completa su iOS non è ancora disponibile. Le voci `host_targets` espongono soltanto `implementation` e `verification`: non hanno un campo `enabled`. L'abilitazione è modellata separatamente in `features`, `operations` e nei moduli di `environment`.

Le directory di build sono percorsi relativi alla root locale `build/`; i percorsi assoluti del clone, credenziali e segreti non sono parte del modello. Lo stato effettivo di SDK, toolchain e dispositivi viene rilevato a runtime e non memorizzato come dato statico.

### Tipi di Artifact

| Artifact | Produttore | Target |
|---|---|---|
| Eseguibile Native desktop | Native | Linux, Windows, macOS Desktop |
| Android APK | Native | Android |
| Bundle applicativo iOS | Native | iOS |
| Bundle statico HTML/CSS/WebAssembly | Web | Web Browser |
| Eseguibile Web Server | Web Server | Linux, Windows |

Sono tipi logici formalizzati nella configurazione, non riferimenti a file generati. Gli output concreti, inclusi APK, IPA, DerivedData, directory Trunk e binari, restano nella directory locale `build/` secondo [Artefatti di build](../comuni/artefatti-build.md).

I canali come store, sito di pubblicazione e registry restano fuori dal modello strutturale attuale; potranno essere introdotti come Distribution Channel quando esisteranno requisiti concreti di pubblicazione. Non sono sinonimi di Target né di Artifact: potranno essere introdotti come Distribution Channel quando esisteranno requisiti concreti di pubblicazione.

## Stato della mappatura

Il modello e il contratto dati v2 sono definiti in [Configurazione astratta del progetto](configurazione-progetto.md). La configurazione concreta dell'istanza è mantenuta in `project.json`; questo documento ne descrive le associazioni e i criteri interpretativi. Gli stati `verified` sono assegnati soltanto alle combinazioni con evidenze documentate nelle fonti dei target. La validazione strutturale e operativa è affidata allo schema v2 e al validatore dedicato; i relativi esiti di esecuzione sono registrati nelle fonti di verifica e non costituiscono attributi permanenti della mappatura.

## Manutenzione

Aggiornare questo documento quando cambia la mappatura dell'istanza, una relazione significativa, una decisione sulla configurazione concreta o la relativa evidenza. Il file `project.json` resta la fonte dati canonica: non copiarne qui elenchi completi o valori che possono diventare discordanti.

**Ultimo aggiornamento:** 2026-12-27 — documentata la mappatura operativa v2, inclusa la matrice host-target e il build layout.
