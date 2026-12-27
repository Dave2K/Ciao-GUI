# Mappatura del progetto sul modello di configurazione

## Scopo e perimetro

Questo documento descrive come l'istanza concreta del progetto è rappresentata nel modello concettuale e nel contratto dati v1 definiti in [Configurazione astratta del progetto](configurazione-progetto.md).

La fonte dati canonica per identità, entità e relazioni è il file [`project.json`](../../project.json). Questo documento ne spiega la mappatura e registra soltanto le decisioni e le evidenze necessarie a interpretarla; non duplica il contenuto completo della configurazione.

## Fonti di verifica

Le fonti canoniche per verificare la mappatura sono [Architettura](architettura.md), [Workspace Cargo](workspace-cargo.md), [Moduli](moduli.md), le guide dei target e i manifest effettivi.

## Applicazione del modello a Ciao-GUI

La mappatura concreta è registrata in `project.json`. Le fonti canoniche per verificarla sono [Architettura](architettura.md), [Workspace Cargo](workspace-cargo.md), [Moduli](moduli.md) e le guide dei target.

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
- Web comunica con Web Server tramite HTTP su loopback (`127.0.0.1:8081)); il verso è bidirezionale perché il client invia richieste e riceve risposte.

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

La relazione Host–Platform descrive soltanto i tre host documentati. Non codifica automaticamente quali operazioni siano abilitate su ciascun host: la matrice operativa resta nelle guide e negli strumenti dedicati.

### Tipi di Artifact

| Artifact | Produttore | Target |
|---|---|---|
| Eseguibile Native desktop | Native | Linux, Windows, macOS Desktop |
| Android APK | Native | Android |
| Bundle applicativo iOS | Native | iOS |
| Bundle statico HTML/CSS/WebAssembly | Web | Web Browser |
| Eseguibile Web Server | Web Server | Linux, Windows |

Sono tipi logici formalizzati nella configurazione, non riferimenti a file generati. Gli output concreti, inclusi APK, IPA, DerivedData, directory Trunk e binari, restano nella directory locale `build/` secondo [Artefatti di build](../comuni/artefatti-build.md).

I canali come store, sito di pubblicazione e registry restano fuori dal modello v1. Non sono sinonimi di Target né di Artifact: potranno essere introdotti come Distribution Channel quando esisteranno requisiti concreti di pubblicazione.

## Sequenza di progettazione

### Fase 1 — Modello del progetto

- **Completata:** formalizzazione delle entità, relazioni, cardinalità e identificatori stabili.
- **Completata:** verifica concettuale con esempi CLI, multi-prodotto, multi-repository e library-only.
- **Completata:** applicazione del modello all'architettura e ai manifest Cargo di Ciao-GUI.

### Fase 2 — Rappresentazione concreta

- **Completata:** formato JSON, schema Draft 2020-12 e collocazione root `project.json`.
- **Completata:** rappresentazione delle entità e relazioni con identificatori stabili.
- **Completata:** validatore strutturale e semantico, esempi e suite automatica.
- **Completata:** eseguire il validatore sul `project.json` reale nel clone Kubuntu e la suite automatica completa; validazione PASS e 15/15 test PASS il 2026-12-26.

### Fase 3 — Sistema documentale

Dopo aver consolidato il modo di descrivere e organizzare un progetto concreto, affrontare separatamente l'astrazione del sistema documentale: organizzazione dei file, livelli di istruzioni, comportamento dell'assistente, documentazione, decisioni, trace, evidenze, regole di aggiornamento e ciclo di vita.

Questa fase è indipendente dalla configurazione del progetto e potrà essere affrontata dopo la chiusura della validazione del file reale.

## Stato

- Impostazione concettuale: formalizzata e tradotta nel contratto dati v1; la mappatura concreta resta soggetta a revisione.
- Entità concettuali iniziali: Project, Product, Component, Repository, Technology, Platform, Host, Target e Artifact; Distribution Channel è un'estensione futura, non inclusa nel nucleo iniziale.
- Relazioni e cardinalità: catalogo v1 formalizzato; i vincoli tra più entità richiedono il validatore semantico.
- Identificatori: sintassi v1, prefissi tipizzati e unicità globale definiti; il non riuso richiede uno storico esterno.
- Mappatura Ciao-GUI: un Product con applicazioni Native e Web; Web Server come servizio di supporto; componenti, dipendenze, tecnologie, target e tipi di Artifact rappresentati in `project.json`. Gli stati `verified` sono assegnati soltanto alle combinazioni con evidenze documentate.
- Contratto dei dati v1: specificato in questa sezione e implementato in JSON Schema e validatore semantico.
- JSON Schema Draft 2020-12: presente in `schemas/project.schema.json`; il meta-schema è verificato dalla suite dedicata.
- Validatore semantico Python: presente in `scripts/project-config/validate-project.py`; validazione di `project.json` PASS e suite automatica 15/15 PASS su Kubuntu il 2026-12-26.
- Configurazione concreta di Ciao-GUI: presente in `project.json`; validazione locale e revisione delle associazioni completate il 2026-12-26.
- Astrazione del sistema documentale: fase successiva, non inclusa in questo primo obiettivo.

## Manutenzione

Aggiornare questo documento quando cambia la mappatura dell'istanza, una relazione significativa, una decisione sulla configurazione concreta o la relativa evidenza. Il file `project.json` resta la fonte dati canonica: non copiarne qui elenchi completi o valori che possono diventare discordanti.

**Ultimo aggiornamento:** 2026-12-27 — separata la mappatura dell'istanza dal modello riutilizzabile.
