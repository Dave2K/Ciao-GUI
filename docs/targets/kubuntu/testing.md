# Testing — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Comandi

Per eseguire tutti i test unitari Python censiti nel repository, inclusi quelli delle conversioni Windows/macOS:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

Il target esegue soltanto suite unitarie `test_*.py` con dipendenze isolate. Non avvia build, UI E2E, AVD, browser o flussi OAuth reali; per questi restano validi gli step specifici riportati sotto e il target `linux-desktop`.

| Step | Comando | Scopo |
|---|---|---|
| Test runner, messaggistica e branch predefinito | `python3 scripts/test/test-suite.py --step test-runner` | Verifica le modalità essenziale/verbosa, la diagnostica e il default `main` di check-pull |
| Test updater ambiente | `python3 scripts/test/test-suite.py --step setup-environment` | Test unitari CLI, selezione target e dispatch updater; nessuna installazione reale |
| Test Rust e Native | `python3 scripts/test/test-suite.py --step native-tests` | `ciao-core`, `ciao-i18n`, `ciao-gui-native` |
| Check Native | `python3 scripts/test/test-suite.py --step native-check` | Compilabilità Native sull'host |
| Logging Native Linux | `python3 scripts/test/test-suite.py --step native-logging` | Helper e logging Linux |
| Storage To Do Native Linux | `python3 scripts/test/test-suite.py --step native-storage` | Modulo storage Native |
| UI E2E Desktop | `python3 scripts/test/test-suite.py --step native-ui-e2e` | Flusso UI reale tramite Slint |

Build e avvio Debug/Release sono verifiche distinte dalla suite.

Il job GitHub Actions `Linux host infrastructure and Rust validation` esegue su Ubuntu: preparazione workspace, manifest, formattazione Rust, test Native, check Native, Native Logging, storage Native, test backend Web e check WebAssembly. Questi controlli non richiedono una seconda esecuzione su Kubuntu sullo stesso commit. Restano specifiche di Kubuntu le prove che dipendono dalla sessione desktop, dall'updater reale dell'host e dagli AVD locali.

### Messaggistica

Tutti gli step della suite usano per impostazione predefinita l'output essenziale: ogni controllo mostra timestamp, un solo punto e il proprio nome all'avvio; al termine compare il timestamp senza un secondo punto e la riga `[PASS]`, `[FAIL]` o `[BLOCKED]` con la motivazione. stdout e stderr dei processi figli sono inoltrati in tempo reale, riga per riga, anche senza `--verbose`, e vengono contemporaneamente conservati nei report `.log` sotto `build/linux/test-reports/`. Aggiungere `--verbose` per visualizzare anche intestazioni e dettagli dei comandi, senza duplicare l'output dei figli. Le due modalità non cambiano i test eseguiti né i report JSON.

### Logging Native Linux

Lo step `native-logging` della suite invoca `scripts/test/test-native-logging.py`; `scripts/test/test-native-logging.py` è il percorso operativo Linux. Il runner Python include i test unitari in `scripts/test/tests/test_native_logging.py`. Su Kubuntu 26.10 (2026-12-24), `py_compile` e la suite Python dedicata sono **PASS (7/7)**. Il runner completo è stato eseguito: test Rust workspace **52/52 PASS** (24 `ciao-core`, 24 `ciao-gui-native`, 4 `ciao-i18n`); controlli statici MessageBox/logger PASS; test Rust write/flush **4/4 PASS**; runtime logger su file e stderr PASS, inclusi fallback su stderr quando il file non è apribile. Restano da verificare manualmente l'apertura visiva del MessageBox, il rendering grafico e il comportamento reale del filesystem nei casi di errore write/flush. UI E2E non eseguito da questo step. La parità dei controlli automatici Bash/Python è stata revisionata staticamente; la suite aggregata è stata instradata a Python il 2026-12-24 e il 26/12/2026 lo step `native-logging` aggregato è stato ripetuto con esito PASS. Il 27/12/2026 il target `linux-desktop`, eseguito dal branch `work/project-json-centralization`, ha restituito FAIL esclusivamente per il vincolo artificiale che richiedeva il branch `main`; il vincolo è stato rimosso nel branch di lavoro. La ripetizione runtime Kubuntu dello step dopo la correzione è ancora pendente.

## Task e ambiente

Le task VS Code condivise mantengono le stesse etichette e gli stessi obiettivi di Windows; cambiano soltanto i comandi e i prerequisiti imposti dall'host. Lo strumento **30 UPDATE - Verifica e aggiorna ambiente** invoca su Kubuntu `scripts/setup/update-environment/update-environment.py`; il corrispondente Bash Linux è stato rimosso. macOS usa lo script dedicato `scripts/setup/update-environment-macos.sh`, Windows il PowerShell. Stato e dettagli sono nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).

La versione Python implementa anche la gestione dell'ambiente Web (virtualenv Playwright e browser) e le dipendenze specifiche Linux. Su VM Ubuntu vergine (2026-12-25), `python3 scripts/test/test-suite.py --step setup-environment` ha restituito **38/38 test unitari PASS** e `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`; i comandi esterni dei test unitari sono simulati. La successiva prova runtime multi-target ha completato gli aggiornamenti. Rimossa la sola directory installata Gradle, l'estrazione pulita e l'esecuzione di Gradle 9.3.1 sono riuscite senza workaround manuale; la diagnostica finale ha riportato Gradle e toolchain Rust validi. È stata verificata anche la predisposizione delle directory. Questa prova da ambiente vergine non va ripetuta sull'host Kubuntu.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente: 30 OK, 0 avvisi, 0 errori.
- **21/12/2026:** `native-storage` superato; 9 test PASS, inclusi JSON corrotto, errore lettura e fallimento scrittura temporanea con archivio originale conservato.
- **21/12/2026:** `native-logging` superato; 41 test Rust, controlli statici/unitari e runtime logger su file/stderr.
- **21/12/2026:** UI E2E Native Desktop e Web Playwright sono riportati come superati nel registro operativo sintetico; collegare il report specifico prima di usare questa baseline come certificazione. Questi scenari costituiscono la baseline funzionale da allineare su Windows e macOS; per iOS/Android occorre adattare l'automazione al target mobile mantenendo, dove pertinenti, gli stessi scenari applicativi.

Non ripetere prove già verificate senza una modifica pertinente. Le prove su Kubuntu non certificano Windows o macOS.


- **2026-12-26 — Kubuntu, Native Logging:** runner `python3 scripts/test/test-suite.py --step native-logging` **PASS=1, FAIL=0, BLOCKED=0, SKIP=0**. Suite Python del runner **7/7**; test Rust workspace **52/52** (24 `ciao-core`, 24 `ciao-gui-native`, 4 `ciao-i18n`); controlli statici MessageBox/logger PASS; test Rust write/flush **4/4**; prova runtime logger su file e stderr PASS, incluso fallback su stderr. Restano fuori da questa automazione la conferma visiva del MessageBox/rendering e il comportamento reale del filesystem in caso di errore write/flush; UI E2E non eseguito.


## Verifica runner, check-pull e Native Logging — 2026-12-26

Su Kubuntu, dopo la sincronizzazione del branch operativo `main` al commit `7536fe0388ca9defea2dc10b550fccc5e8d32fd9`, l'utente ha eseguito:

- `python3 scripts/chk-pull.py`: **PASS**, branch richiesto `main`, working tree pulita, HEAD locale e remoto coincidenti.
- `python3 scripts/test/test-suite.py --step test-runner`: **PASS=2, FAIL=0, BLOCKED=0, SKIP=0**. Superati i test automatici del runner/messaggistica e il test del branch predefinito di `chk-pull`.
- `python3 scripts/test/test-suite.py --step native-logging`: **PASS=1, FAIL=0, BLOCKED=0, SKIP=0**. Superato il collaudo Native Logging Linux, che comprende i test unitari Python dedicati, i test Rust, i controlli statici MessageBox/logger, i test write/flush e la prova runtime del logger.

Report: `build/linux/test-reports/test-suite-test-runner.json` e `build/linux/test-reports/test-suite-native-logging.json`. Questi risultati certificano gli step indicati su Kubuntu; non costituiscono una verifica dell'intera suite Linux desktop né di altri host.

## UI E2E Native Desktop — 2026-12-24

Su Kubuntu, la suite `python3 scripts/test/test-suite.py --step native-ui-e2e` ha restituito **PASS=1, FAIL=0, BLOCKED=0, SKIP=0** (32,168 s; exit code 0). Lo step accetta anche `-c FILE` e inoltra lo stesso documento allo script Native UI E2E. Il runner ha invocato `scripts/test/test-native-ui-e2e.py --target desktop`. Scenari superati: vittoria a Indovinello in 7 tentativi con verifica del messaggio e del conteggio; navigazione Ciao/Indovinello/To Do e invio dei moduli; creazione di gruppo e attività; completamento e riapertura; persistenza dopo riavvio; eliminazione dell'attività e persistenza; eliminazione del gruppo e persistenza dell'eliminazione. Report: `build/linux/test-reports/test-suite-native-ui-e2e.json`. Questa evidenza certifica gli scenari UI E2E Native Desktop eseguiti su Kubuntu; non certifica Windows, macOS, Android o iOS.

## Verifica runner e crate condivisi — 2026-12-26

Su Kubuntu, sul commit cc0f8d23f6a46a346f141e6313c7f59383b03df9, l'utente ha eseguito:

- py_compile di scripts/test/test-suite.py e scripts/test/tests/test_test_suite_output.py: completato senza errori.
- --step test-runner in modalità essenziale: **PASS**, suite messaggistica **7/7**.
- --step test-runner --verbose: **PASS**, stessi **7/7** test; output dettagliato mostrato senza duplicare la riga dell'esito.
- --step core-tests: **PASS** (ciao-core).
- --step cloud-native-tests: **PASS** (ciao-gui-native).
- --step cloud-web-tests: **PASS** (ciao-gui-web-server).

Tutti i comandi hanno restituito PASS=1 FAIL=0 BLOCKED=0 SKIP=0. Report generati in build/linux/test-reports/test-suite-{test-runner,core-tests,cloud-native-tests,cloud-web-tests}.json; per il runner è stato generato anche il log dettagliato test-suite-test-runner.log. Questa verifica copre gli step indicati, non equivale all'esecuzione dell'intero target linux-desktop.


## Test unitari Native UI E2E — 2026-12-26

Su Kubuntu, dopo la sincronizzazione di `main` al commit `d7191518ad79f83323a47b10d2f723ec8f9b1d2e`, l'utente ha eseguito:

```bash
python3 -m unittest discover -s scripts/test/tests -p 'test_native_ui_e2e.py' -v
```

Esito: **6/6 test PASS**. Verificati i test unitari di riavvio dell'app Android (force-stop, avvio Activity e gestione dei fallimenti) e i controlli condivisi della lista TODO (hint canonici di scroll e identificatore della lista mobile). Sono test unitari con dipendenze simulate: non avviano l'app, non interagiscono con un dispositivo e non costituiscono una verifica UI E2E runtime. L'esito è limitato a questi sei test su Kubuntu.

## Target Linux desktop aggregato — 2026-12-26

Su Kubuntu, dopo `check-pull` sul branch operativo `main`, con working tree pulita e HEAD locale/remoto coincidenti al commit `38ee18c512d984df0a4da7ad5af789d92f9142c3`, l'utente ha eseguito il target aggregato Linux desktop.

Esito: **PASS=10, FAIL=0, BLOCKED=0, SKIP=0**. Tutti i dieci controlli risultano superati:

- Manifest Cargo.
- Formattazione Rust.
- Test automatici del runner e della messaggistica.
- Test del branch predefinito di `chk-pull`.
- Test unitari `update-environment` Linux.
- Test Rust Native e crate condivisi.
- Controllo di compilazione Native Linux.
- Test Native Logging Linux.
- Test Native Storage To Do Linux.
- UI E2E Native Desktop Slint.

Report aggregato: `build/linux/test-reports/test-suite-target-linux-desktop.json`.

Questa esecuzione costituisce la verifica aggregata del target Native Linux desktop su Kubuntu per il commit indicato. Non certifica gli host Windows/macOS né i target Android/iOS/Web.


## Discovery test unitari Python — 2026-12-26

Su Kubuntu, dopo `check-pull` sul branch operativo `main`, con working tree pulita e HEAD locale/remoto coincidenti al commit `7f18af2bd21ad490e4ed4bbe5495106a7f1357a3`, l'utente ha eseguito:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

Esito: **PASS=11, FAIL=0, BLOCKED=0, SKIP=0**. Tutti gli 11 gruppi di discovery sono stati eseguiti con esito PASS: scripts/android, scripts/build, scripts/configure/google-drive, scripts/lib, scripts/run, scripts/setup, scripts/setup/update-environment, scripts/test, tools/android/app-test-runner, tools/android e tools/common. Il report è `build/linux/test-reports/test-suite-target-python-unit-tests.json`.

Questa evidenza certifica le suite unitarie Python censite e incluse nel target sul commit indicato. Non certifica test runtime, UI E2E, AVD, browser, OAuth reale o l'esecuzione su host Windows/macOS.
