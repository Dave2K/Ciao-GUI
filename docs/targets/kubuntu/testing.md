# Testing — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test Rust condivisi e Native | `python3 scripts/test/test-suite.py --step native-tests` | `ciao-core`, `ciao-i18n`, `ciao-gui-native` |
| Check Native | `python3 scripts/test/test-suite.py --step native-check` | Compilabilità Native sull'host |
| Logging Native Linux | `python3 scripts/test/test-suite.py --step native-logging` | Helper e logging Linux |
| Storage To Do Native Linux | `python3 scripts/test/test-suite.py --step native-storage` | Modulo storage Native |
| UI E2E Desktop | `python3 scripts/test/test-suite.py --step native-ui-e2e` | Flusso UI reale tramite Slint |

Build e avvio Debug/Release sono verifiche distinte dalla suite. Usare lo script Native Linux e la relativa task VS Code.

## Stato noto

- 2026-12-21: UI E2E Desktop, build/run Debug e Release, controllo ambiente e helper OAuth Linux risultano verificati su Kubuntu.
- Non ripetere le prove già verificate senza una modifica pertinente.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti i comandi e gli esiti Kubuntu dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici, se presenti, sono in [problemi.md](problemi.md).
