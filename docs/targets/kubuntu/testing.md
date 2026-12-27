# Testing — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Comandi

Per eseguire tutti i test unitari Python censiti nel repository:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

Il target esegue soltanto suite unitarie `test_*.py` con dipendenze isolate. Non avvia build, UI E2E, AVD, browser o flussi OAuth reali; per questi restano validi gli step specifici riportati sotto e i target `linux-desktop` e `android-tools`.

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

### Copertura GitHub Actions

Il job **Linux host infrastructure and desktop E2E** esegue l'intero target `linux-desktop` su Ubuntu GitHub-hosted, con display X11 virtuale tramite Xvfb. Comprende manifest, formattazione, test runner, test unitari updater Linux, test Rust Native, Native check, Native Logging, storage e UI E2E Slint. Se il job è PASS sul commit in esame, non ripetere su Kubuntu gli stessi controlli deterministici e lo stesso flusso UI generico.

Il job **Android tools integration** esegue `android-tools` su AVD API 37 Phone e Tablet. Comprende preparazione/selezione AVD, test di app-process, builder, lifecycle, App Test Runner, launcher Android e integrazione runtime con l'app Impostazioni. La matrice usa emulatori effimeri GitHub-hosted; non modifica gli AVD installati su Kubuntu. Non esegue la pipeline completa di build/installazione/E2E di Ciao-GUI su Android.

Questi job non certificano la sessione KDE/Wayland, l'updater reale dell'host Kubuntu o la toolchain Android già installata localmente. Gli esiti della nuova copertura saranno registrati dopo il completamento effettivo della CI.

### Messaggistica

Tutti gli step della suite usano per impostazione predefinita l'output essenziale: ogni controllo mostra timestamp, un solo punto e il proprio nome all'avvio; al termine compare il timestamp senza un secondo punto e la riga `[PASS]`, `[FAIL]`, `[BLOCKED]` o `[SKIP]` con la motivazione. stdout e stderr dei processi figli sono inoltrati in tempo reale, riga per riga, anche senza `--verbose`, e vengono contemporaneamente conservati nei report `.log` sotto `build/linux/test-reports/`. Aggiungere `--verbose` per visualizzare anche intestazioni e dettagli dei comandi, senza duplicare l'output dei figli. Le due modalità non cambiano i test eseguiti né i report JSON.

### Logging Native Linux

Lo step `native-logging` della suite invoca `scripts/test/test-native-logging.py`; il runner Python include i test unitari in `scripts/test/tests/test_native_logging.py`. Su Kubuntu 26.10 (2026-12-24), `py_compile` e la suite Python dedicata sono **PASS (7/7)**. Il runner completo è stato eseguito: test Rust workspace **52/52 PASS** (24 `ciao-core`, 24 `ciao-gui-native`, 4 `ciao-i18n`); controlli statici MessageBox/logger PASS; test Rust write/flush **4/4 PASS**; runtime logger su file e stderr PASS, inclusi fallback su stderr quando il file non è apribile. Restano da verificare manualmente l'apertura visiva del MessageBox e il comportamento reale del filesystem nei casi di errore write/flush. Il rendering grafico generale è coperto dall'E2E Slint quando il job Linux Xvfb è PASS; questo non sostituisce la conferma KDE/Wayland.

## Task e ambiente

Le task VS Code condivise mantengono le stesse etichette e gli stessi obiettivi; cambiano soltanto i comandi e i prerequisiti imposti dall'host. Lo strumento **30 UPDATE - Verifica e aggiorna ambiente** invoca su Kubuntu `scripts/setup/update-environment/update-environment.py`; il corrispondente Bash Linux è stato rimosso. Stato e dettagli sono nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).

La suite `setup-environment` verifica il comportamento unitario e la configurazione, ma non esegue installazioni reali. La prova runtime multi-target su VM Ubuntu vergine del 2026-12-25 è una baseline precedente alla migrazione a `project.json`; non certifica da sola l'integrazione runtime corrente. La verifica locale residua riguarda soltanto la modalità di controllo non distruttiva e l'integrità della toolchain già presente su Kubuntu.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente: 30 OK, 0 avvisi, 0 errori.
- **21/12/2026:** `native-storage` superato; 9 test PASS, inclusi JSON corrotto, errore lettura e fallimento scrittura temporanea con archivio originale conservato.
- **21/12/2026:** `native-logging` superato; 41 test Rust, controlli statici/unitari e runtime logger su file/stderr.
- **2026-12-26 — Kubuntu, Native Logging:** runner `python3 scripts/test/test-suite.py --step native-logging` **PASS=1, FAIL=0, BLOCKED=0, SKIP=0**. Suite Python del runner **7/7**; test Rust workspace **52/52**; controlli statici MessageBox/logger PASS; test Rust write/flush **4/4**; prova runtime logger su file e stderr PASS, incluso fallback su stderr.

Non ripetere prove già verificate senza una modifica pertinente. Le prove su Kubuntu non certificano altri host.

## UI E2E Native Desktop — 2026-12-24

Su Kubuntu, la suite `python3 scripts/test/test-suite.py --step native-ui-e2e` ha restituito **PASS=1, FAIL=0, BLOCKED=0, SKIP=0** (32,168 s; exit code 0). Scenari superati: vittoria a Indovinello in 7 tentativi; navigazione Ciao/Indovinello/To Do; creazione, completamento, riapertura ed eliminazione di gruppo e attività; persistenza dopo riavvio. Report: `build/linux/test-reports/test-suite-native-ui-e2e.json`. Questa evidenza certifica il flusso eseguito su Kubuntu per quel commit; il job Xvfb aggiunge una verifica Linux-hosted sul commit della PR.

## Target Linux desktop aggregato — 2026-12-26

Su Kubuntu, dopo `check-pull` sul branch operativo `main`, con working tree pulita e HEAD locale/remoto coincidenti al commit `38ee18c512d984df0a4da7ad5af789d92f9142c3`, il target aggregato Linux desktop ha restituito **PASS=10, FAIL=0, BLOCKED=0, SKIP=0**. I dieci controlli comprendevano manifest, formattazione, test runner, test updater, test Rust Native, Native check, Native Logging, Native Storage e UI E2E Slint. Report: `build/linux/test-reports/test-suite-target-linux-desktop.json`.

## Android Tools — copertura AVD

La suite `android-tools` è eseguita da un unico AVD selezionato all'avvio. La nuova CI esegue la suite separatamente su profilo Phone e Tablet API 37, senza riutilizzare o modificare i profili locali di Kubuntu. I test runtime riguardano il lifecycle e l'app Impostazioni Android; la build/installazione e l'E2E dell'app Ciao-GUI restano un flusso distinto.

## Discovery test unitari Python — 2026-12-26

Su Kubuntu, dopo `check-pull` sul commit `7f18af2bd21ad490e4ed4bbe5495106a7f1357a3`, il target `python-unit-tests` ha restituito **PASS=11, FAIL=0, BLOCKED=0, SKIP=0**. Tutti gli 11 gruppi di discovery sono stati eseguiti con esito PASS. Report: `build/linux/test-reports/test-suite-target-python-unit-tests.json`.
