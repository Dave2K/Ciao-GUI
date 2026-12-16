# Ciao-GUI — Progetto ZERO

**Ciao-GUI è il Progetto ZERO:** il progetto pilota con cui definiamo, sperimentiamo e documentiamo una base tecnica riutilizzabile per applicazioni future, multipiattaforma e molto più complesse. Non è il prodotto finale: è il riferimento pratico per architettura, organizzazione del codice, toolchain, build, debugging, test, packaging e manutenzione.

La documentazione è parte integrante del progetto. Ogni problema significativo, decisione, workaround e limite verificato deve essere registrato affinché il lavoro possa riprendere da zero senza ripetere diagnosi o tentativi già svolti. Distinguere sempre fatti verificati, ipotesi e attività ancora da provare.

## Da dove iniziare

1. Leggere [la guida di ripresa](docs/START-HERE.md) prima di intervenire sul repository.
2. Consultare [l'indice della documentazione](docs/README.md).
3. Per predisporre una macchina, seguire la guida del sistema operativo in [Setup](docs/setup/README.md).
4. Per compilare o verificare un target, seguire [Build e test locali](docs/testing/local-ci.md).
5. Prima di cambiare architettura o strumenti, consultare [Decisioni tecniche](docs/decisions/README.md) e [Problemi noti](docs/troubleshooting/README.md).

## Obiettivi del Progetto ZERO

- Separare il dominio dalle interfacce e dai dettagli di piattaforma.
- Condividere logica e contratti tra le implementazioni Native e Web.
- Rendere espliciti i confini tra dominio, localizzazione, UI e integrazioni di sistema.
- Mantenere build riproducibili e artefatti fuori dal repository.
- Definire procedure di test locali ripetibili per ogni piattaforma.
- Conservare le lezioni apprese in documenti permanenti e aggiornabili.
- Evitare dipendenze da procedure non verificate o da conoscenze implicite nella conversazione.

## Funzionalità attuali

Ciao-GUI contiene schermate Ciao, Indovinello e To Do. Il gioco e le regole del dominio sono condivisi; il To Do consente gruppi e attività, completamento/riapertura, selezione, eliminazione con conferma, controllo duplicati e import/export JSON versionato. I dati sono persistiti localmente sul dispositivo: non esiste sincronizzazione cloud.

La localizzazione è centralizzata in `ciao-i18n`; al momento è disponibile soltanto l'italiano (`it-IT`).

## Architettura

| Componente | Responsabilità |
|---|---|
| `crates/ciao-core` | Modelli, regole di dominio, validazione e risultati strutturati; indipendente dalle UI. |
| `crates/ciao-i18n` | Catalogo e traduzione dei messaggi del dominio. |
| `apps/native` | Interfaccia Slint e integrazione con desktop, Android e iOS. |
| `apps/web` | Interfaccia Leptos compilata in WebAssembly. |

Principi: il dominio non dipende da Slint, Leptos, browser o sistema operativo; le UI invocano il dominio e presentano risultati strutturati; i testi non appartengono alle regole di business; la logica condivisa ha un'unica implementazione, mentre le differenze UX restano nelle viste specifiche.

Per il percorso di lettura del codice e i contratti tra crate: [Architettura](docs/architecture.md).

## Target

- Linux desktop
- Windows desktop
- macOS desktop
- WebAssembly (browser)
- Android
- iOS (simulatore e dispositivo)

Le guide di installazione, prerequisiti e toolchain sono separate per target in [docs/setup](docs/setup/README.md). Non assumere che una macchina abbia installati strumenti o SDK solo perché un altro target compila.

## Regole operative non negoziabili

### Repository e build condivisi

Repository e directory di build sono raggiunti tramite **SMB**. La radice di build unica è `Ciao-GUI-build`, sorella di `Ciao-GUI`, condivisa tra Kubuntu, Windows e macOS. Non creare cloni locali standard né radici di build locali alternative.

Ogni target usa una sottodirectory dedicata: `cargo/`, `linux/`, `windows/`, `macos/`, `web/`, `android/`, `ios/cargo/`, `ios/xcode/` e `ci/`. Non eseguire build simultanee nella stessa sottodirectory target.

**VirtIOFS è disabilitato e non va riproposto per questo progetto.** È stato accantonato dopo problemi durante l'accesso concorrente a più file. SMB è il metodo previsto. Dettagli in [decisione filesystem](docs/decisions/README.md#filesystem-condiviso).

### CI locale

La procedura ordinaria di verifica è **locale**, eseguita sulla macchina/VM del sistema operativo e del target interessato. Questo permette di usare direttamente toolchain e SDK reali, diagnosticare gli errori nello stesso ambiente in cui si sviluppa, controllare le cache e non dipendere dalla disponibilità o dalle quote di runner remoti.

GitHub non è il sistema di esecuzione ordinario della CI del Progetto ZERO. Le procedure e i comandi locali sono descritti in [Build e test locali](docs/testing/local-ci.md). Una verifica su Kubuntu non certifica automaticamente Windows, macOS, Android o iOS: ogni target deve essere verificato nel proprio ambiente.

### Debug desktop

VS Code usa CodeLLDB per il debug desktop. La configurazione F5 mantiene `sourceLanguages: ["rust"]` per i formatter Rust. Su Kubuntu è noto un problema durante l'ispezione delle variabili Rust dopo aver raggiunto un breakpoint; non equivale a un mancato avvio o a un breakpoint non funzionante. Non rimuovere permanentemente `sourceLanguages` come workaround. Vedi [Problemi noti — CodeLLDB](docs/troubleshooting/README.md#codelldb-e-formatter-rust).

## Build output

Tutti gli artefatti restano fuori dal repository, nella radice condivisa `../Ciao-GUI-build`. La configurazione Cargo predefinita usa `cargo/`; gli script e le task VS Code impostano la directory specifica del target. La struttura completa e le regole sono in [Build e test locali](docs/testing/local-ci.md#directory-degli-artefatti).

## Documentazione

- [Guida di ripresa da zero](docs/START-HERE.md)
- [Indice documentazione](docs/README.md)
- [Architettura e flusso del codice](docs/architecture.md)
- [Setup per sistema operativo e target](docs/setup/README.md)
- [Build, test e CI locale](docs/testing/local-ci.md)
- [Decisioni tecniche e alternative scartate](docs/decisions/README.md)
- [Problemi noti, diagnosi e workaround](docs/troubleshooting/README.md)

## Stato del lavoro

Lo stato Git, il branch attivo, la PR e i risultati delle verifiche sono informazioni dinamiche: vanno controllate su GitHub e nel checkout prima di riprendere il lavoro. Non trattare SHA, conteggi di test o risultati CI riportati in vecchie conversazioni come necessariamente attuali.

**Vincolo:** non modificare `main`, non integrare PR e non creare release/tag senza approvazione esplicita dell'utente.
