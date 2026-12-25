# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Avvio

Dalla root del clone:

```bash
python3 scripts/run/run-linuxOS.py
```

Lo script propone Release (predefinito) o Debug. Le task VS Code `Ciao-GUI: run desktop Release` e `Ciao-GUI: run desktop Debug` usano l'helper `scripts/build/linux-native-cargo.py`. È disponibile la conversione `scripts/build/linux-native-cargo.py`, usata dal launcher diretto legacy `scripts/run/linuxOS-run.py`. L'implementazione Python usa `tee` come il Bash e converte i return code negativi di `subprocess` nella convenzione shell (`128 + segnale`), propagando gli errori di logging e SIGTERM. Su Kubuntu 26.10 (2026-12-23), `py_compile` e la suite `scripts/build/tests/test_linux_native_cargo.py` sono risultati **PASS (14/14)**. Il confronto runtime Bash/Python ha confermato la parità nei casi verificati: stream misto stdout/stderr e byte UTF-8 non validi, apertura log impossibile, Cargo terminato da SIGTERM (exit code 143 per entrambi) e `tee` terminato con exit code 31 (31 per entrambi). Successivamente alla modifica dell'helper, il launcher Python `scripts/run/linuxOS-run.py` ha completato nuovamente le build Native Debug e Release su Kubuntu 26.10: Cargo ha restituito `OK` in entrambi i profili, la finestra Slint è stata creata e i cicli eventi/applicazione sono terminati regolarmente (exit code 0). La parità è confermata per gli scenari elencati, non per ogni possibile errore o condizione di processo. Il launcher e le task Linux usano l'helper Python.

Il log Cargo è cumulativo in `build/linux/native/logs/{debug,release}/cargo-build.log`; stdout e stderr restano visibili nel terminale.

È disponibile la conversione `python3 scripts/run/run-linuxOS.py`, che mantiene il flusso di selezione, build, registrazione desktop entry Wayland/KDE e avvio. Su Kubuntu 26.10, il 2026-12-23, `py_compile` e la suite `scripts/run/tests/test_run_linux_os.py` sono risultati **PASS** (20/20). Le prove runtime Python Debug e Release e Bash Debug e Release sono tutte **PASS**: in tutti e quattro gli avvii Cargo ha restituito OK, la desktop entry è stata scritta, la finestra Slint è stata creata e il ciclo eventi/applicazione sono terminati regolarmente (exit code 0). Il confronto conferma la parità del percorso positivo nei due profili; non copre tutti i casi limite. Resta il warning non bloccante di `desktop-file-validate` sul campo `Categories=Utility;Development;` (più categorie principali), da correggere separatamente. La versione Python usa ora l'helper Python `scripts/build/linux-native-cargo.py`, senza dipendenza dal launcher Bash per la compilazione. Il launcher Linux è gestito dalla versione Python.

**Aggiornamento 2026-12-25:** `scripts/run/linux-nativeOS-run.py` e `scripts/run/run-linuxOS.py` invocano direttamente `linux-native-cargo.py` tramite `sys.executable`. Su Kubuntu 26.10, la suite launcher ha restituito 15/16 test: il solo FAIL era `test_cli_delegates_to_helper_and_propagates_exit_code`, a causa del fixture che scriveva sequenze `\\n` letterali. Il fixture è stato corretto nel commit `19fd3ee7`, sostituendo le sequenze letterali con newline effettivi nel file helper temporaneo. La regressione è stata ripetuta su Kubuntu 26.10 il 2026-12-25: `py_compile` PASS e suite `test_linux_native_os_run.py` **16/16 PASS**. La suite helper `test_linux_native_cargo.py` è stata confermata **14/14 PASS** nella stessa sessione. Restano validi gli esiti già osservati: `py_compile` senza errori, helper `linux-native-cargo.py` 14/14 PASS e runtime Debug/Release PASS (Cargo OK, finestra Slint e terminazione regolare, exit code 0). Le task Linux invocano i launcher Python.

### Launcher diretto legacy con selezione profilo

`python3 scripts/linuxOS-run.py` è l'entry point diretto Native Linux: delega al launcher Python `scripts/run/linuxOS-run.py`, che propone Release (predefinito) o Debug e usa l'helper Python `scripts/build/linux-native-cargo.py`. La suite `scripts/run/tests/test_linux_os_run.py` ha restituito **14/14 PASS su Kubuntu 26.10** (`py_compile` incluso). Le prove runtime Debug e Release su Kubuntu hanno completato la build tramite `scripts/build/linux-native-cargo.py`, creato la finestra Slint e terminato regolarmente il ciclo eventi; helper e launcher hanno restituito exit code 0. Il confronto runtime storico con il launcher Bash ha coperto il percorso positivo Debug/Release. Il launcher diretto non registra la desktop entry Wayland/KDE: per il flusso desktop completo usare `python3 scripts/run/run-linuxOS.py`.

### Helper diretto con selezione profilo

`python3 scripts/run/linux-nativeOS-run.py [debug|release]` resta il riferimento operativo per l'avvio diretto tramite `cargo run`. La baseline del 2026-12-23 su Kubuntu 26.10 aveva superato `py_compile`, 16/16 test e il confronto runtime Python/Bash Debug e Release. Dopo il cambio di delega all'helper Python, il test del 2026-12-25 ha rilevato un errore nel fixture di `test_cli_delegates_to_helper_and_propagates_exit_code` (sequenze `\\n` letterali); il fixture è stato corretto nel commit `19fd3ee7`. La suite `test_linux_native_os_run.py` è stata ripetuta su Kubuntu 26.10 il 2026-12-25 ed è risultata **16/16 PASS**; `test_linux_native_cargo.py` è risultata **14/14 PASS**. La suite helper `test_linux_native_cargo.py` è risultata 14/14 PASS e i runtime Debug/Release sono risultati PASS (Cargo OK, finestra Slint e terminazione regolare, exit code 0). Questo helper è distinto dal launcher principale `run-linuxOS.py` e non ne modifica il flusso.

## Launcher Web Linux/macOS

`scripts/run/run-webOS.py` è il launcher Python operativo su Linux; il precedente launcher Bash è stato rinominato `scripts/run/run-webOS-macos.sh` e limitato a macOS. Su Kubuntu 26.10 (2026-12-24), `py_compile` e la suite `scripts/run/tests/test_run_web_os.py` sono **PASS (17/17)**. Il runtime Python Debug ha compilato il backend Google Drive, avviato il backend su `127.0.0.1:8081`, compilato e servito il client Leptos/WASM con Trunk 0.22.3 su `127.0.0.1:8080`; la pagina è stata verificata manualmente nel browser e il launcher è stato interrotto con Ctrl+C. Il cleanup di questa esecuzione è **PASS**: health backend non raggiungibile, nessun processo `ciao-gui-web-server` e nessuna porta in ascolto su 8080/8081. Il runtime Bash Debug su Kubuntu 26.10 (2026-12-24) ha compilato il backend (profilo dev, artefatti già disponibili), avviato il backend su `127.0.0.1:8081` e Trunk 0.22.3 su `127.0.0.1:8080`; la build client Debug è terminata con successo e Ctrl+C ha interrotto la sessione. La pagina è stata verificata manualmente nel browser. Il cleanup Bash Debug è **PASS**: health backend non raggiungibile, processo backend assente e porte 8080/8081 libere. Il runtime Python Release su Kubuntu 26.10 (2026-12-24) ha compilato il backend (profilo dev, artefatti già disponibili), compilato il client Leptos/WASM in profilo Release con Trunk 0.22.3 e avviato il server su `127.0.0.1:8080`; Ctrl+C ha interrotto la sessione. La pagina è stata verificata manualmente nel browser. Il cleanup Python Release è **PASS**: health backend non raggiungibile, processo backend assente e porte 8080/8081 libere. Il runtime Bash Release su Kubuntu 26.10 (2026-12-24) ha compilato il backend (profilo dev, 0,18 s), avviato il backend su `127.0.0.1:8081`, compilato il client in profilo Release con Trunk 0.22.3 e avviato il server su `127.0.0.1:8080`; Ctrl+C ha interrotto la sessione. La pagina è stata verificata manualmente nel browser; Ctrl+C ha interrotto la sessione. Il cleanup Bash Release è **PASS**: health backend non raggiungibile, processo backend assente e porte 8080/8081 libere. Il confronto runtime Python/Bash Debug e Python/Bash Release ha completato build, avvio Trunk e cleanup per tutti e quattro i percorsi. Browser verificato manualmente per tutti e quattro i percorsi: Python Debug, Python Release, Bash Debug e Bash Release. La verifica browser completa il confronto visivo dei due launcher nei profili Debug e Release su Kubuntu 26.10. Le task VS Code Web Debug/Release su Linux invocano ora `scripts/run/run-webOS.py`; macOS mantiene `scripts/run/run-webOS-macos.sh` fino al test runtime del launcher Python su macOS. macOS resta DA TESTARE.

## Debug con CodeLLDB

In VS Code:
1. aprire Run and Debug;
2. selezionare `Ciao-GUI: Debug desktop (CodeLLDB)`;
3. premere F5.

La configurazione esegue prima la build Debug e poi avvia il binario con CodeLLDB. La build Debug senza debugger non equivale a una sessione di debug.

## Output

Gli artefatti restano nella directory locale `build/linux/native/`. Non copiarli su altri host.

## Verifiche registrate

- **2026-12-23 — Kubuntu 26.10, Native Debug:** dopo il pull del branch `da-sistemare` al commit `4131438`, il launcher Bash storico `scripts/run/run-linuxOS.sh` (ora rimosso) aveva completato la compilazione Cargo con esito OK (profilo `dev`, 6,93 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- **2026-12-23 — Kubuntu 26.10, Native Release:** dopo il pull del branch `da-sistemare` al commit `8b1e04e`, `il launcher Bash storico `scripts/run/run-linuxOS.sh` (ora rimosso) aveva completato la compilazione Cargo con esito OK (profilo `release`, 59,14 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- Durante l'avvio è stato emesso un warning non bloccante sul campo `Categories` del file `~/.local/share/applications/ciao-gui.desktop` (`Utility;Development;`): il valore contiene più di una categoria principale. L'applicazione si è comunque avviata e terminata regolarmente; la correzione del metadato desktop non è inclusa in questa verifica.
- **2026-12-23 — Kubuntu 26.10, launcher Python Native Debug:** `py_compile` PASS; suite `test_run_linux_os.py` 20/20 PASS; `run-linuxOS.py` ha completato Cargo Debug (`Finished dev`, 0,37 s), scritto `~/.local/share/applications/ciao-gui.desktop`, eseguito `kbuildsycoca6` e avviato Ciao-GUI. Log applicativo: finestra Slint creata, ciclo eventi terminato regolarmente e applicazione terminata regolarmente. `desktop-file-validate` ha segnalato il warning non bloccante su `Categories=Utility;Development;`. La prova Release e la parità completa con il launcher Bash restano da verificare.

- **2026-12-23 — Kubuntu 26.10, launcher diretto `linux-nativeOS-run.py`:** `py_compile` e suite `test_linux_native_os_run.py` **16/16 PASS**. Confronto runtime sequenziale Python/Bash: Debug e Release entrambi completati con Cargo OK, finestra Slint creata, ciclo eventi e applicazione terminati regolarmente; exit code 0 per tutti e quattro gli avvii. Parità di base confermata per il percorso positivo; non certifica ogni caso limite.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Linux separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — registrate le verifiche Native Debug/Release e le prove runtime Python Native Debug/Release su Kubuntu 26.10; resta da verificare la parità completa con Bash.

- **2026-12-23 — Kubuntu 26.10, helper `linux-native-cargo.py`:** `py_compile` PASS; suite `test_linux_native_cargo.py` **11/11 PASS**; invocazione reale `cargo --version` con Cargo `1.100.1`, exit code 0 e registrazione nel log cumulativo. Successivamente, `scripts/run/linuxOS-run.py` ha superato `py_compile` e **14/14 test** su Kubuntu; gli avvii Native Debug e Release hanno eseguito Cargo tramite l'helper Python, creato la finestra Slint e terminato regolarmente i cicli eventi. Per Release Cargo ha riutilizzato gli artefatti aggiornati (`Finished release`, 0,38 s). Esito Cargo e exit code launcher: 0 per entrambi i profili. La build reale tramite helper è quindi verificata in Debug e Release; resta da verificare la parità completa con il launcher Bash.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).


- **2026-12-23 — helper Cargo Python, Kubuntu 26.10:** dopo la modifica per allineare SIGTERM e propagazione degli errori `tee`, `py_compile` e suite `test_linux_native_cargo.py` **14/14 PASS**. Confronto runtime con Bash: SIGTERM restituisce 143 per entrambi; `tee` con exit 31 restituisce 31 per entrambi. Insieme alle prove precedenti su stream misto, byte UTF-8 non validi e apertura log impossibile, gli scenari confrontati risultano equivalenti. Dopo la modifica, sono state ripetute con esito positivo anche le build runtime Debug e Release tramite il launcher Python: entrambe hanno avviato Ciao-GUI e terminato regolarmente (exit code 0). La parità resta limitata agli scenari effettivamente confrontati.

### Task VS Code Web — verifica launcher Python (2026-12-24)

I task `03 RUN - Web Debug` e `04 RUN - Web Release` sono stati eseguiti su Kubuntu. Entrambi hanno avviato `scripts/run/run-webOS.py` con il profilo richiesto, compilato il client e avviato Trunk su `127.0.0.1:8080`; il backend Google Drive è stato avviato su `127.0.0.1:8081`. Entrambi i processi sono stati interrotti manualmente con Ctrl+C (exit code 130, atteso). Questa prova conferma l'invocazione dei launcher dai task VS Code e l'avvio dei servizi; non aggiunge una nuova verifica browser né un controllo cleanup finale.
