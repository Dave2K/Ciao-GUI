# update-environment

## Scopo e responsabilità

Conversione progressiva in Python dello strumento specifico Ciao-GUI:
- Linux/macOS: `scripts/setup/update-environment.sh`
- Windows: `scripts/setup/update-environment.ps1`

Ordine della migrazione: **Kubuntu/Linux → Windows → macOS**. In questa fase il nuovo Python è destinato soltanto a Linux. Bash e PowerShell restano disponibili fino al raggiungimento della parità funzionale e alla verifica su tutte e tre le piattaforme.

Questa cartella è la fonte canonica per progettazione, configurazione, inventario, stato e verifiche dello strumento. La documentazione Kubuntu contiene soltanto lo stato sintetico e il rimando a questa pagina.

## Struttura

```text
scripts/setup/update-environment/
├── update-environment.py
├── params.example.json
├── params.json                 # locale, non versionato
├── README.md                   # documentazione canonica
└── tests/
    ├── test_update_environment.py
    └── fixtures/
        └── params.test.json
```

`params.example.json` è il modello versionato; `params.json` è la configurazione operativa locale ed è escluso da Git tramite `**/params.json`. La fixture è una configurazione ridotta per i test. Il Python presente nello scaffold carica e valida la configurazione: non è ancora il sostituto operativo del Bash.

## Contratto JSON e CLI

- `platform` ammette `linux`, `windows`, `macos`; per ora è implementato soltanto `linux`.
- I target Linux sono `desktop`, `web`, `android`.
- Ogni target e ogni modulo ha un campo booleano `enabled`.
- Un modulo potrà essere eseguito soltanto se piattaforma, target e modulo sono tutti abilitati.
- Gli `enabled` sono impostati manualmente in questa fase; in futuro saranno governati dalla configurazione globale.
- Il JSON è l'unica fonte dei parametri operativi. L'unico argomento CLI ammesso è `-path FILE`, facoltativo, per selezionare un JSON alternativo. Senza `-path`, si cerca `params.json` nella cartella dello strumento.
- Non sono previsti prompt interattivi né parametri operativi posizionali.

### Politiche di versione

Sono ammesse soltanto tre politiche:

| Politica | Semantica |
|---|---|
| `exact` | Installa o mantiene la versione indicata in `required_version`; se necessario è ammesso il downgrade alla versione richiesta. |
| `latest` | Segue l'ultima versione stabile della fonte ufficiale. Non effettua downgrade se la versione installata è più recente. È il valore predefinito se omesso. |
| `range` | Mantiene una versione nell'intervallo inclusivo `min_version`–`max_version`. Se quella installata è fuori intervallo, seleziona una versione disponibile compatibile; se non esiste, segnala errore senza installare una versione incompatibile. |

Per `range` entrambi gli estremi sono obbligatori e inclusivi. Non sono ammesse altre policy (per esempio `minimum` o `major`). Le versioni remote devono essere rilevate presso la fonte ufficiale del componente (APT, rustup, PyPI, Android SDK repository, distribuzione ufficiale Gradle, crates.io, VS Code Marketplace, ecc.).

## Inventario iniziale Linux

L'inventario deriva dal confronto con `scripts/setup/update-environment.sh`. È una baseline da completare durante la conversione: non implica che i moduli siano già implementati.

| Target | Moduli presenti nel modello | Ambito |
|---|---|---|
| Desktop | `apt_packages`, `rust`, `rustfmt`, `clippy`, `vscode_extensions` | Dipendenze desktop Linux, Rust stable e strumenti Native/debug. |
| Web | `rust_wasm`, `trunk`, `pip`, `playwright`, `chromium`, `vscode_extensions` | WebAssembly, Trunk, virtualenv Python, Playwright/browser e debug WebAssembly. |
| Android | `rust_android`, `java`, `android_cli`, `android_sdk_cmdline_tools`, `android_platform_tools`, `android_emulator`, `android_platform`, `android_build_tools`, `android_ndk`, `android_system_image`, `gradle` | Target Rust Android, JDK, SDK/NDK, emulator, piattaforma, build tools, system image e Gradle. |

Le verifiche diagnostiche sono configurate separatamente nel blocco `checks` (repository, Linux, Rust, Web e Android); non sono moduli installabili.

### Aspetti da riesaminare

1. Python, strumenti CLI e pacchetti APT di base sono prerequisiti condivisi, ma i moduli sono collocati sotto i target. Definire come evitare duplicazioni e come garantire i prerequisiti quando un target è disabilitato.
2. Rust stable è condiviso da Desktop, Web e Android; i target Rust WebAssembly e Android sono specifici. Definire come gestire la dipendenza condivisa senza aggiornamenti duplicati.
3. Il JDK è necessario per Android, ma viene installato tramite package manager host: verificare la separazione fra pacchetto APT, versione Java effettiva e prerequisito Android.
4. Riesaminare la collocazione delle estensioni VS Code e verificare se mancano moduli rispetto allo script originale.
5. Confrontare puntualmente tutte le operazioni e diagnostiche Bash: fonti remote, casi di errore, cache, revisioni browser e verifiche finali.
6. Verificare la corrispondenza tra ogni voce JSON, modulo Python e adapter.

Questi sono punti aperti di inventario/progettazione, non comportamenti già implementati.

## Architettura prevista

- **Core:** caricamento/validazione JSON, valutazione degli abilitatori e coordinamento, senza conoscere i dettagli dei package manager.
- **Adapter:** rilevamento della versione installata, interrogazione della fonte ufficiale, confronto, selezione, installazione/aggiornamento e verifica finale.
- **Moduli:** componenti configurabili associati a un target.
- **Diagnostica:** stato iniziale, operazioni eseguite e controllo finale distinti.
- **Aggiornamento selettivo:** non installare indiscriminatamente; confrontare prima versione installata e versione disponibile/consentita. Per `range` non installare mai una versione fuori intervallo.

## Stato

| Fase | Stato |
|---|---|
| Cartella, modello JSON e fixture | PRESENTI |
| Caricamento e validazione JSON iniziale | PRESENTI NELLO SCAFFOLD |
| Inventario e mappatura completa Bash | IN REVISIONE |
| Adapter e confronto versioni remote | DA IMPLEMENTARE |
| Installazione/aggiornamento selettivo | DA IMPLEMENTARE |
| Diagnostica iniziale/finale equivalente | DA IMPLEMENTARE |
| Integrazione Web e Android | DA IMPLEMENTARE |
| Verifica runtime Kubuntu | DA ESEGUIRE |
| Parità e verifica Windows | NON AVVIATE |
| Parità e verifica macOS | NON AVVIATE |
| Rimozione Bash/PowerShell | SOLO DOPO PARITÀ MULTIPIATTAFORMA |

I test della sola validazione JSON non certificano l'installazione o l'aggiornamento delle toolchain. Non attribuire PASS a prove non eseguite.

## Configurazione locale

Dalla root del repository:

```bash
cp scripts/setup/update-environment/params.example.json scripts/setup/update-environment/params.json
```

Il file operativo non va aggiunto a Git.

## Riferimenti

- Script Linux originale: [../update-environment.sh](../update-environment.sh)
- Script Windows originale: [../update-environment.ps1](../update-environment.ps1)
- Registro conversioni: [../../../docs/comuni/stato-strumenti.md](../../../docs/comuni/stato-strumenti.md)
- Roadmap configurazione/autorizzazione centralizzata: [../../../docs/generali/roadmap.md](../../../docs/generali/roadmap.md)

**Ultimo aggiornamento:** 2026-12-23.
