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

## Allineamento task multipiattaforma

Le task VS Code condivise devono essere allineate a quelle disponibili su Windows: stessi controlli e stessi obiettivi dove applicabili, con comandi e prerequisiti specifici per host. In particolare, mantenere coerenti le task di controllo/test Native e Web, la suite aggregata e la task **30 UPDATE - Verifica e aggiorna ambiente**. Le differenze necessarie per Linux (APT, Android SDK/NDK e virtualenv Playwright) devono restare nelle implementazioni specifiche Linux, senza creare divergenze ingiustificate nelle etichette e nel flusso operativo.

La task 30 predispone il virtualenv `build/linux/web-e2e-venv`, Playwright e Chromium. `scripts/check/check-environment.sh` verifica anche questi prerequisiti: la presenza di Playwright senza il browser effettivo non è sufficiente.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente: 30 OK, 0 avvisi, 0 errori.
- **21/12/2026:** `native-storage` superato; 9 test PASS, inclusi JSON corrotto, errore lettura e fallimento scrittura temporanea con archivio originale conservato.
- **21/12/2026:** `native-logging` superato; 41 test Rust, controlli statici/unitari e runtime logger su file/stderr.
- **21/12/2026:** UI E2E Native Desktop e Web Playwright sono riportati come superati nel registro operativo sintetico; collegare il report specifico prima di usare questa baseline come certificazione. Questi scenari costituiscono la baseline funzionale da allineare su Windows e macOS; per iOS/Android occorre adattare l'automazione al target mobile mantenendo, dove pertinenti, gli stessi scenari applicativi.

Non ripetere prove già verificate senza una modifica pertinente. Le prove su Kubuntu non certificano Windows o macOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 — documentato l'allineamento delle task con Windows e la verifica Playwright/Chromium.
