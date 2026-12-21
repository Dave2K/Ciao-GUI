# Testing — Windows desktop

**Host:** VM Windows. **Target:** Native desktop.

## Comandi

Usare gli step `manifest`, `format`, `native-tests` e `native-check` quando pertinenti. La UI e il launcher devono essere verificati nella VM Windows: un PASS su Kubuntu non vale come PASS Windows.

Comando aggregato: `python scripts/test/test-suite.py --target windows-desktop`. Per una verifica circoscritta usare `--step <nome>`; il comando aggregato può ripetere test già superati.

## Baseline registrate

- **21/12/2026:** 38 test Rust superati e check Native riuscito (baseline riportata nel registro operativo).
- **21/12/2026:** CONTROL ambiente: 19 OK, 0 errori, 2 avvisi.
- Il controllo ambiente non è un test funzionale UI né una verifica E2E.
- DISM `/ScanHealth` ha riportato «L'archivio dei componenti è ripristinabile» pur terminando con codice 0; non è stata eseguita una riparazione. SFC `/verifyonly` non ha rilevato violazioni.

Non interpretare il controllo ambiente come certificazione completa dell'applicazione.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 17:29 — baseline trasferite dal registro operativo sintetico.
