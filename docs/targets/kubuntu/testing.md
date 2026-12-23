# Testing — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test Rust e Native | `python3 scripts/test/test-suite.py --step native-tests` | `ciao-core`, `ciao-i18n`, `ciao-gui-native` |
| Check Native | `python3 scripts/test/test-suite.py --step native-check` | Compilabilità Native sull'host |
| Logging Native Linux | `python3 scripts/test/test-suite.py --step native-logging` | Helper e logging Linux |
| Storage To Do Native Linux | `python3 scripts/test/test-suite.py --step native-storage` | Modulo storage Native |
| UI E2E Desktop | `python3 scripts/test/test-suite.py --step native-ui-e2e` | Flusso UI reale tramite Slint |

Build e avvio Debug/Release sono verifiche distinte dalla suite.

### Logging Native Linux

Lo step `native-logging` della suite continua a usare `scripts/test/test-native-logging.sh`, che resta il riferimento operativo. È disponibile la conversione `python3 scripts/test/test-native-logging.py`, con test unitari Python in `scripts/test/tests/test_native_logging.py`. La conversione è **DA TESTARE su Kubuntu**: non è ancora collegata alla suite aggregata e non sostituisce il Bash finché non è stata verificata la parità. I test unitari Python isolati non eseguono Cargo, rustc o la prova runtime del logger.

## Task e ambiente

Le task VS Code condivise mantengono le stesse etichette e gli stessi obiettivi di Windows; cambiano soltanto i comandi e i prerequisiti imposti dall'host. Lo strumento **30 UPDATE - Verifica e aggiorna ambiente** è in fase di conversione da Bash a Python, iniziando da Linux. Fino alla parità verificata, gli script originali restano disponibili. Stato e dettagli sono nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).

La conversione dello strumento di aggiornamento deve mantenere la gestione dell'ambiente Web (virtualenv Playwright e browser) e le dipendenze specifiche Linux. Questi dettagli sono tracciati nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md); non sono ancora certificati dal nuovo Python.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente: 30 OK, 0 avvisi, 0 errori.
- **21/12/2026:** `native-storage` superato; 9 test PASS, inclusi JSON corrotto, errore lettura e fallimento scrittura temporanea con archivio originale conservato.
- **21/12/2026:** `native-logging` superato; 41 test Rust, controlli statici/unitari e runtime logger su file/stderr.
- **21/12/2026:** UI E2E Native Desktop e Web Playwright sono riportati come superati nel registro operativo sintetico; collegare il report specifico prima di usare questa baseline come certificazione. Questi scenari costituiscono la baseline funzionale da allineare su Windows e macOS; per iOS/Android occorre adattare l'automazione al target mobile mantenendo, dove pertinenti, gli stessi scenari applicativi.

Non ripetere prove già verificate senza una modifica pertinente. Le prove su Kubuntu non certificano Windows o macOS.
