# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Launcher principale

Dalla root del clone:

```bash
python3 scripts/run/run-linuxOS.py
python3 scripts/run/run-linuxOS.py --debug
python3 scripts/run/run-linuxOS.py --release
python3 scripts/run/run-linuxOS.py -c project-test.json --debug
```

Senza profilo viene proposta la scelta Debug/Release, con Release predefinito. Il launcher compila tramite `scripts/build/linux-native-cargo.py`, aggiorna la desktop entry KDE e avvia l'applicazione. La voce desktop usa una sola categoria principale (`Development;`) ed è verificata con `desktop-file-validate`.

## Launcher e helper diretti

- `python3 scripts/linuxOS-run.py`: entry point diretto, senza registrazione della desktop entry.
- `python3 scripts/run/linuxOS-run.py --debug`: launcher diretto Debug/Release tramite helper Cargo.
- `python3 scripts/run/linux-nativeOS-run.py debug`: selettore di profilo per `cargo run`.
- `python3 scripts/build/linux-native-cargo.py build --locked`: helper Cargo con logging e propagazione dei codici di uscita.
- I launcher e l'helper supportano `-c FILE` per selezionare la configurazione alternativa; il percorso viene propagato ai processi figli quando necessario.

I percorsi di Cargo, log e report sono risolti da `project.json` → `execution.build_layout` tramite il lettore comune. Non ricostruire manualmente `build/linux/...` nei launcher o nelle task. Con la configurazione corrente, il log Cargo è in `build/linux/native/logs/{debug,release}/cargo-build.log`.

## Task VS Code

- `01 RUN - Desktop Debug`
- `02 RUN - Desktop Release`
- `05 RUN - Android Debug (Linux)` — build Debug, installazione e avvio Ciao-GUI senza test; app ed emulatore restano aperti.
- `20 CONTROL - Check Native`
- `Ciao-GUI: build desktop Debug` — build preliminare del debugger CodeLLDB.

Le task Native usano i launcher project-aware o `scripts/test/test-suite.py`; non impostano autonomamente `CARGO_TARGET_DIR` o `CIAO_GUI_LOG_DIR`. La configurazione CodeLLDB usa il binario Debug previsto dal layout e una suite di contratto verifica che il percorso coincida con `project.json`.

## Launcher Web

`scripts/run/run-webOS.py` è il launcher Python Linux. Esempi:

```bash
python3 scripts/run/run-webOS.py --debug
python3 scripts/run/run-webOS.py --release
python3 scripts/run/run-webOS.py -c project-test.json --debug
```

Legge la versione minima di Trunk dalla configurazione dell'host e risolve Cargo target, distribuzione e log dal build layout. Gli endpoint locali di sviluppo restano il contratto Web: Trunk su `127.0.0.1:8080`, backend su `127.0.0.1:8081`. Le task VS Code sono `03 RUN - Web Debug` e `04 RUN - Web Release`. Per la procedura Web completa consultare la [guida Web](../web/build.md).

## Output e verifiche

`scripts/setup/setup-build.py` prepara soltanto le directory dichiarate per l'host corrente. Su Kubuntu seleziona `host.kubuntu` e predispone i percorsi Native Linux, Web Linux e Android; non crea directory Windows, macOS o iOS. Le directory E2E e i report sono inclusi nei layout del rispettivo host/target.

La CI Linux esegue su Ubuntu GitHub-hosted:
- validazione del desktop entry;
- manifest Cargo, formattazione, test Rust Native, check Native, logging e storage;
- Native UI E2E tramite Xvfb;
- test backend Web, compilazione WASM e Web E2E tramite Playwright.

Questi risultati coprono i runner e gli scenari dichiarati nella [guida testing](testing.md). Le verifiche che richiedono l'host Kubuntu reale o AVD locali restano distinte; non sono dedotte dal PASS Ubuntu.

Prerequisiti e toolchain sono descritti in [toolchain.md](toolchain.md).

**Ultimo aggiornamento:** 2026-12-27 — i launcher Native/Web, i test runner e le task VS Code risolvono i percorsi dal build layout centrale; desktop entry validata e E2E Linux automatizzati in CI.
