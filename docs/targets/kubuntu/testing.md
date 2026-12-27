# Testing — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop, Web e Android tools.

## Copertura GitHub Actions

Il workflow `.github/workflows/ci.yml` usa runner Ubuntu GitHub-hosted e separa due job:

- **CI:** validazione schema/semantica di `project.json` e discovery delle suite unitarie Python censite.
- **Linux host infrastructure and Rust validation:** preparazione workspace, validazione della desktop entry con `desktop-file-validate`, manifest Cargo, formattazione, test Rust Native, check Native, Native Logging, Native Storage, Native UI E2E su Xvfb, test backend Web, compilazione WASM e Web E2E con Playwright/Chromium.

Il job Android separato esegue il target `android` su un emulatore API 37.0 Phone e `android-tools` su Phone e Tablet. Il PASS è limitato agli emulatori x86_64 e agli step effettivamente eseguiti; non certifica dispositivi fisici o profili OEM diversi.

## Comandi della suite

| Ambito | Comando |
|---|---|
| Tutte le suite unitarie Python censite | `python3 scripts/test/test-suite.py --target python-unit-tests` |
| Target Native Linux completo | `python3 scripts/test/test-suite.py --target linux-desktop` |
| Singolo step Native UI E2E | `python3 scripts/test/test-suite.py --step native-ui-e2e` |
| Target Web | `python3 scripts/test/test-suite.py --target web` |
| Singolo step browser E2E | `python3 scripts/test/test-suite.py --step web-e2e` |
| Test unitari updater Linux | `python3 scripts/test/test-suite.py --step setup-environment` |
| Test Android Settings su un AVD locale specifico | `python3 scripts/test/test-suite.py --target android-tools --avd-name NOME_AVD` |

La suite legge timeout, interprete Playwright, directory di build, log e report da `project.json`. Quando viene passato `-c FILE`, lo stesso documento è propagato agli step figli. Le directory di report sono dichiarate in `execution.build_layout`; il percorso predefinito host è `build/linux/test-reports/`.

## Verifiche specifiche di Kubuntu

Le verifiche seguenti non sono sostituite dal runner Ubuntu:

- sessione grafica KDE/Wayland, registrazione e avvio della desktop entry;
- avvio reale dei launcher Native Debug/Release e Web Debug/Release sull'host;
- preparazione e aggiornamento effettivi dell'ambiente Kubuntu;
- integrazione con sessione KDE/Wayland, desktop entry e preferenze locali;
- profili AVD locali personalizzati o dispositivi fisici differenti da quelli coperti dagli emulatori API 37.0 GitHub.

Non ripetere test unitari, build, E2E o suite emulator già superati su GitHub sullo stesso commit con copertura equivalente. Richiedere prove locali soltanto per gli aspetti host-specifici elencati sopra o per dispositivi/AVD con configurazione diversa da quella CI.

## Report e diagnostica

I report della suite sono scritti nella directory di report host dichiarata in `execution.build_layout`. Il runner mantiene output essenziale predefinito e supporta `--verbose` per la diagnostica; stdout/stderr dei processi figli sono inoltrati in tempo reale e conservati nei log.

Gli esiti devono distinguere PASS, FAIL, BLOCKED e SKIP. Un PASS su Ubuntu non va esteso a Kubuntu, Windows, macOS, Android o iOS senza la relativa prova.

**Ultimo aggiornamento:** 2026-12-27 — allineata la guida alla CI Linux con Native UI E2E e Web Playwright; separate le prove Ubuntu automatizzate dalle verifiche specifiche dell'host Kubuntu.
