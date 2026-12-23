# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Avvio

Dalla root del clone:

```bash
bash scripts/run/run-linuxOS.sh
```

Lo script propone Release (predefinito) o Debug. Le task VS Code `Ciao-GUI: run desktop Release` e `Ciao-GUI: run desktop Debug` usano l'helper `scripts/build/linux-native-cargo.sh`. È disponibile la conversione `scripts/build/linux-native-cargo.py`, ma è **DA TESTARE su Kubuntu** e non è ancora collegata ai launcher o alle task; il Bash resta il riferimento operativo.

Il log Cargo è cumulativo in `build/linux/native/logs/{debug,release}/cargo-build.log`; stdout e stderr restano visibili nel terminale.

È disponibile la conversione `python3 scripts/run/run-linuxOS.py`, che mantiene il flusso di selezione, build, registrazione desktop entry Wayland/KDE e avvio. La suite `scripts/run/tests/test_run_linux_os.py` ha restituito **20/20 PASS nel container Linux dell'assistente**; la prova reale su Kubuntu è **DA TESTARE**. La versione Python usa ancora l'helper Bash `scripts/build/linux-native-cargo.sh`; il launcher Bash principale e le task VS Code non sono stati modificati e restano il riferimento operativo.

### Launcher diretto legacy con selezione profilo

`bash scripts/linuxOS-run.sh` resta il riferimento operativo legacy: propone Release (predefinito) o Debug e delega all'helper Bash Cargo. È disponibile la conversione `python3 scripts/run/linuxOS-run.py`, che mantiene la stessa scelta e gli stessi argomenti Cargo ma usa l'helper Python `scripts/build/linux-native-cargo.py`. La suite `scripts/run/tests/test_linux_os_run.py` ha restituito **14/14 PASS nel container Linux dell'assistente** (`py_compile` incluso); non è stata eseguita una build Cargo reale. **DA TESTARE su Kubuntu** e confrontare con il Bash prima di considerare raggiunta la parità. Questo launcher diretto non registra la desktop entry Wayland/KDE: per il flusso desktop completo usare `scripts/run/run-linuxOS.sh`.

### Helper diretto con selezione profilo

`bash scripts/run/linux-nativeOS-run.sh [debug|release]` resta il riferimento operativo per l'avvio diretto tramite `cargo run`. È disponibile anche la conversione `python3 scripts/run/linux-nativeOS-run.py [debug|release]`, ma lo stato è **DA TESTARE su Kubuntu**: non usarla come sostituto finché la verifica reale non è completata. La versione Python continua temporaneamente a delegare a `scripts/build/linux-native-cargo.sh`; anche il nuovo `linux-native-cargo.py` deve essere verificato su Kubuntu prima di sostituire l'helper Bash. Questo helper è distinto dal launcher principale `run-linuxOS.sh` e non ne modifica il flusso.

## Debug con CodeLLDB

In VS Code:
1. aprire Run and Debug;
2. selezionare `Ciao-GUI: Debug desktop (CodeLLDB)`;
3. premere F5.

La configurazione esegue prima la build Debug e poi avvia il binario con CodeLLDB. La build Debug senza debugger non equivale a una sessione di debug.

## Output

Gli artefatti restano nella directory locale `build/linux/native/`. Non copiarli su altri host.

## Verifiche registrate

- **2026-12-23 — Kubuntu 26.10, Native Debug:** dopo il pull del branch `da-sistemare` al commit `4131438`, `scripts/run/run-linuxOS.sh` ha completato la compilazione Cargo con esito OK (profilo `dev`, 6,93 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- **2026-12-23 — Kubuntu 26.10, Native Release:** dopo il pull del branch `da-sistemare` al commit `8b1e04e`, `scripts/run/run-linuxOS.sh` ha completato la compilazione Cargo con esito OK (profilo `release`, 59,14 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- Durante l'avvio è stato emesso un warning non bloccante sul campo `Categories` del file `~/.local/share/applications/ciao-gui.desktop` (`Utility;Development;`): il valore contiene più di una categoria principale. L'applicazione si è comunque avviata e terminata regolarmente; la correzione del metadato desktop non è inclusa in questa verifica.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Linux separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — registrate le verifiche Native Debug/Release su Kubuntu 26.10 e le conversioni del selettore profilo, dell'helper Cargo Linux e del launcher diretto legacy (tutte DA TESTARE).

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
