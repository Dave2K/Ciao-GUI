# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Avvio

Dalla root del clone:

```bash
bash scripts/run/run-linuxOS.sh
```

Lo script propone Release (predefinito) o Debug. Le task VS Code `Ciao-GUI: run desktop Release` e `Ciao-GUI: run desktop Debug` usano l'helper `scripts/build/linux-native-cargo.sh`. È disponibile la conversione `scripts/build/linux-native-cargo.py`, usata dal launcher diretto legacy `scripts/run/linuxOS-run.py`. L'implementazione Python usa `tee` come il Bash e converte i return code negativi di `subprocess` nella convenzione shell (`128 + segnale`), propagando gli errori di logging e SIGTERM. Su Kubuntu 26.10 (2026-12-23), `py_compile` e la suite `scripts/build/tests/test_linux_native_cargo.py` sono risultati **PASS (14/14)**. Il confronto runtime Bash/Python ha confermato la parità nei casi verificati: stream misto stdout/stderr e byte UTF-8 non validi, apertura log impossibile, Cargo terminato da SIGTERM (exit code 143 per entrambi) e `tee` terminato con exit code 31 (31 per entrambi). Le prove precedenti di build Debug/Release tramite il launcher Python restano evidenza della build reale; non è stata ripetuta una build dopo quest'ultima modifica dell'helper. La parità è confermata per gli scenari elencati, non per ogni possibile errore o condizione di processo. Gli altri launcher e le task continuano a usare il Bash come riferimento operativo.

Il log Cargo è cumulativo in `build/linux/native/logs/{debug,release}/cargo-build.log`; stdout e stderr restano visibili nel terminale.

È disponibile la conversione `python3 scripts/run/run-linuxOS.py`, che mantiene il flusso di selezione, build, registrazione desktop entry Wayland/KDE e avvio. Su Kubuntu 26.10, il 2026-12-23, `py_compile` e la suite `scripts/run/tests/test_run_linux_os.py` sono risultati **PASS** (20/20). La prova runtime Debug è **PASS**: Cargo ha completato la build, la desktop entry è stata scritta, KDE ha aggiornato la cache, la finestra Slint è stata creata e il ciclo eventi/applicazione sono terminati regolarmente. È stato emesso un warning non bloccante da `desktop-file-validate` sul campo `Categories=Utility;Development;` (più categorie principali); da correggere separatamente. La versione Python usa ancora l'helper Bash `scripts/build/linux-native-cargo.sh`; non è ancora documentata una prova di parità completa con il launcher Bash. Bash e task VS Code restano invariati e operativi.

### Launcher diretto legacy con selezione profilo

`bash scripts/linuxOS-run.sh` resta il riferimento operativo legacy: propone Release (predefinito) o Debug e delega all'helper Bash Cargo. È disponibile la conversione `python3 scripts/run/linuxOS-run.py`, che mantiene la stessa scelta e gli stessi argomenti Cargo ma usa l'helper Python `scripts/build/linux-native-cargo.py`. La suite `scripts/run/tests/test_linux_os_run.py` ha restituito **14/14 PASS su Kubuntu 26.10** (`py_compile` incluso). Le prove runtime Debug e Release su Kubuntu hanno completato la build tramite `scripts/build/linux-native-cargo.py`, creato la finestra Slint e terminato regolarmente il ciclo eventi; helper e launcher hanno restituito exit code 0. Il confronto runtime positivo con `scripts/linuxOS-run.sh` Bash è stato eseguito su Kubuntu 26.10 per entrambi i profili: Bash e Python hanno completato build Cargo e avvio/chiusura dell'applicazione con exit code 0. La parità funzionale di base è confermata per il percorso positivo Debug/Release; restano da confrontare streaming, logging e casi limite. Questo launcher diretto non registra la desktop entry Wayland/KDE: per il flusso desktop completo usare `scripts/run/run-linuxOS.sh`.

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
- **2026-12-23 — Kubuntu 26.10, launcher Python Native Debug:** `py_compile` PASS; suite `test_run_linux_os.py` 20/20 PASS; `run-linuxOS.py` ha completato Cargo Debug (`Finished dev`, 0,37 s), scritto `~/.local/share/applications/ciao-gui.desktop`, eseguito `kbuildsycoca6` e avviato Ciao-GUI. Log applicativo: finestra Slint creata, ciclo eventi terminato regolarmente e applicazione terminata regolarmente. `desktop-file-validate` ha segnalato il warning non bloccante su `Categories=Utility;Development;`. La prova Release e la parità completa con il launcher Bash restano da verificare.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Linux separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — registrate le verifiche Native Debug/Release e le prove runtime Python Native Debug/Release su Kubuntu 26.10; resta da verificare la parità completa con Bash.

- **2026-12-23 — Kubuntu 26.10, helper `linux-native-cargo.py`:** `py_compile` PASS; suite `test_linux_native_cargo.py` **11/11 PASS**; invocazione reale `cargo --version` con Cargo `1.100.1`, exit code 0 e registrazione nel log cumulativo. Successivamente, `scripts/run/linuxOS-run.py` ha superato `py_compile` e **14/14 test** su Kubuntu; gli avvii Native Debug e Release hanno eseguito Cargo tramite l'helper Python, creato la finestra Slint e terminato regolarmente i cicli eventi. Per Release Cargo ha riutilizzato gli artefatti aggiornati (`Finished release`, 0,38 s). Esito Cargo e exit code launcher: 0 per entrambi i profili. La build reale tramite helper è quindi verificata in Debug e Release; resta da verificare la parità completa con il launcher Bash.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).


- **2026-12-23 — helper Cargo Python, correzione in attesa di verifica:** dopo il confronto Kubuntu Bash/Python, l'helper Python è stato modificato per delegare lo stream a `tee` e normalizzare i codici di terminazione da segnale. La suite è stata estesa da 11 a 14 test per coprire SIGTERM e fallimento di `tee`; nuova suite e confronto runtime non ancora eseguiti. Bash e task restano il riferimento operativo fino alla verifica.
- **2026-12-23 — helper Cargo Python, Kubuntu 26.10:** dopo la modifica per allineare SIGTERM e propagazione degli errori `tee`, `py_compile` e suite `test_linux_native_cargo.py` **14/14 PASS**. Confronto runtime con Bash: SIGTERM restituisce 143 per entrambi; `tee` con exit 31 restituisce 31 per entrambi. Insieme alle prove precedenti su stream misto, byte UTF-8 non validi e apertura log impossibile, gli scenari confrontati risultano equivalenti. Non è stata eseguita una nuova build Cargo Debug/Release dopo questa modifica; la parità generale resta limitata agli scenari verificati.
