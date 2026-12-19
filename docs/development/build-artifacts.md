# Struttura di Ciao-GUI-build

## Posizione

Ciao-GUI-build è una directory sorella del repository. Il percorso viene calcolato dal percorso reale della root Ciao-GUI, non dalla directory corrente del terminale:

- Kubuntu: /home/davide/My_Workspace/repos/Ciao-GUI-build
- Windows: W:\repos\Ciao-GUI-build
- macOS: /Volumes/My_Workspace/repos/Ciao-GUI-build

La directory non è un repository Git. Non aggiungerla all'indice, non sincronizzarla come sorgente e non inserirla in un backup che la tratti come codice.

## Struttura corrente

~~~text
Ciao-GUI-build/
├── logs/
│   ├── linux/
│   ├── windows/
│   ├── macos/
│   ├── android/
│   ├── ios/
│   └── web/
├── linux/
│   ├── native/cargo/
│   ├── rust-analyzer/
│   ├── web/
│   │   ├── cargo/
│   │   └── dist/
│   └── android/cargo/
├── windows/
│   ├── native/cargo/
│   ├── rust-analyzer/
│   └── web/
│       ├── cargo/
│       └── dist/
└── macos/
    ├── native/cargo/
    ├── rust-analyzer/
    ├── web/
    │   ├── cargo/
    │   └── dist/
    └── ios/
        ├── cargo/
        └── xcode/
~~~

Ogni directory ha una responsabilità precisa:

| Percorso | Contenuto |
|---|---|
| linux/native/cargo | target-dir Cargo per Native e test eseguiti su Kubuntu |
| windows/native/cargo | target-dir Cargo per Native e test nella VM Windows |
| macos/native/cargo | target-dir Cargo per Native e test nella VM macOS |
| {host}/rust-analyzer | cache separata dell'estensione rust-analyzer |
| {host}/web/cargo | artefatti Cargo per il crate WebAssembly compilato dall'host |
| {host}/web/dist | output statico prodotto da Trunk sul medesimo host |
| linux/android/cargo | output Cargo cross-compilato per Android |
| macos/ios/cargo | output Cargo cross-compilato per iOS |
| macos/ios/xcode | DerivedData prodotto da Xcode |

La notazione {host} indica linux, windows o macos. Non significa che gli artefatti siano intercambiabili.

La directory `logs/` raccoglie i log runtime dell'applicazione, separati per piattaforma di destinazione. Le sottocartelle `linux`, `windows`, `macos`, `android`, `ios` e `web` sono create dagli script di preparazione. Questa modifica predispone le directory: il successivo intervento sul logger dovrà assegnare esplicitamente ciascun processo alla sottocartella corretta.

## Perché Web è separato per host

Web compila WebAssembly, ma Cargo esegue anche build script e proc-macro sull'host. Inoltre Trunk crea e sostituisce la distribuzione finale. Condividere CARGO_TARGET_DIR e dist tra Windows, macOS e Linux ha già prodotto errori di scrittura e interferenze nei file di distribuzione.

Per questo ogni ambiente ha sia una cache Cargo sia una cartella dist indipendente. Non usare più la vecchia Ciao-GUI-build/web comune.

## Chi imposta i percorsi

- Gli script desktop impostano CARGO_TARGET_DIR su host/native/cargo.
- Gli script Web impostano CARGO_TARGET_DIR su host/web/cargo e TRUNK_BUILD_DIST su host/web/dist.
- Lo script Android usa linux/android/cargo.
- Lo script iOS e il helper Xcode usano macos/ios/cargo e macos/ios/xcode.
- Le task VS Code impostano i percorsi Native e Web per sistema operativo.
- rust-analyzer usa un percorso distinto configurato nelle impostazioni utente VS Code: host/rust-analyzer.

Il file .cargo/config.toml che definiva un target-dir unico è stato rimosso. I comandi Cargo diretti devono ricevere CARGO_TARGET_DIR esplicitamente; non eseguirli senza destinazione impostata dalla procedura o da una task.

## Preparazione della struttura

Dopo un clone iniziale, eseguire una volta:

~~~bash
bash scripts/setup-build.sh
~~~

Su Windows:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-build.ps1
~~~

Lo script crea tutte le directory della struttura, incluse `logs/linux`, `logs/windows`, `logs/macos`, `logs/android`, `logs/ios` e `logs/web`. Può essere eseguito di nuovo: non svuota, non sposta e non sovrascrive i file. Interrompe l'operazione se un percorso previsto è un file o un collegamento simbolico/reparse point.

Un normale pull non richiede di ripetere la preparazione perché Ciao-GUI-build è esterna al repository e Git non la elimina.

## Regole di pulizia

Non è previsto uno script di pulizia generale. La pulizia di una singola cache è un'operazione manuale e va fatta soltanto dopo aver fermato i processi che la usano e verificato il percorso assoluto.

Non cancellare l'intera Ciao-GUI-build per correggere un errore generico. Non usare variabili d'ambiente arbitrarie per reindirizzare gli script ufficiali. Gli script correnti non cancellano cache o output esistenti.
