# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Avvio principale

Dalla root del clone:

```bash
python3 scripts/run/run-linuxOS.py
```

Il launcher propone Debug o Release (predefinito), compila l'applicazione, aggiorna la desktop entry Wayland/KDE e avvia Ciao-GUI. Su Linux usa l'helper `scripts/build/linux-native-cargo.py`; il launcher Bash Linux è stato rimosso.

Le task VS Code per l'avvio diretto tramite Cargo sono:

- `01 RUN - Desktop Debug`
- `02 RUN - Desktop Release`

Entrambe invocano `scripts/build/linux-native-cargo.py` con il profilo corrispondente. Non sono le task del launcher completo `run-linuxOS.py`: quest'ultimo gestisce anche desktop entry e avvio.

## Launcher e helper diretti

- `python3 scripts/linuxOS-run.py`: entry point diretto che delega a `scripts/run/linuxOS-run.py`; seleziona Debug/Release e avvia Cargo tramite l'helper Python. Non registra la desktop entry Wayland/KDE.
- `python3 scripts/run/linux-nativeOS-run.py [debug|release]`: selettore di profilo per l'avvio diretto tramite `cargo run`; è distinto dal launcher principale.
- `scripts/build/linux-native-cargo.py`: helper comune per l'esecuzione Cargo, con logging tramite `tee`, propagazione degli errori e conversione dei return code da segnale nella convenzione shell.

Il log Cargo è cumulativo in `build/linux/native/logs/{debug,release}/cargo-build.log`; stdout e stderr restano visibili nel terminale.

## Launcher Web

`scripts/run/run-webOS.py` è il launcher Python operativo su Linux. Le task VS Code sono `03 RUN - Web Debug` e `04 RUN - Web Release`. Il launcher Bash `scripts/run/run-webOS-macos.sh` è mantenuto per macOS; su Linux è stato rimosso il launcher Bash precedente.

Su Kubuntu 26.10 (2026-12-24), i test unitari Python sono risultati **17/17 PASS**. I runtime Python e Bash Debug/Release sono stati confrontati: build backend/client, avvio Trunk, verifica browser e cleanup sono risultati PASS per i quattro percorsi. macOS resta da verificare. Per i dettagli del target Web consultare la [guida Web](../web/README.md).

## Debug con CodeLLDB

In VS Code:

1. aprire Run and Debug;
2. selezionare `Ciao-GUI: Debug desktop (CodeLLDB)`;
3. premere F5.

La configurazione esegue prima la build Debug e poi avvia il binario con CodeLLDB. La build Debug senza debugger non equivale a una sessione di debug.

## Output

Gli artefatti restano nella directory locale `build/linux/native/`. Non copiarli su altri host.

## Verifiche e stato

- **Launcher principale Native — Kubuntu 26.10 (2026-12-25):** `py_compile` PASS; suite `test_run_linux_os.py` **21/21 PASS**; suite helper Cargo **14/14 PASS**; runtime Debug e Release PASS, con Cargo OK, desktop entry Wayland/KDE scritta, finestra Slint creata e terminazione regolare (exit code 0).
- **Launcher diretto `linuxOS-run.py` — Kubuntu 26.10 (2026-12-25):** suite `test_linux_os_run.py` **14/14 PASS**; runtime Debug e Release PASS.
- **Helper `linux-nativeOS-run.py` — Kubuntu 26.10 (2026-12-25):** suite `test_linux_native_os_run.py` **16/16 PASS**; suite helper Cargo **14/14 PASS**; runtime Debug e Release PASS.
- **Helper Cargo:** confronto Bash/Python superato per stream misto stdout/stderr, byte UTF-8 non validi, apertura log impossibile, SIGTERM (exit code 143) e `tee` (exit code 31). La parità è limitata agli scenari confrontati.

Resta un warning non bloccante di `desktop-file-validate` sul campo `Categories=Utility;Development;` della desktop entry: il valore contiene più categorie principali. La correzione è separata dal flusso di build e avvio.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).

**Ultimo aggiornamento:** 2026-12-27 — consolidate le procedure Native, corretti i nomi delle task VS Code e rimossa la cronologia operativa duplicata.
