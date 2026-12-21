# Testing — macOS desktop

**Host:** VM macOS. **Target:** Native desktop.

## Comandi e criteri

Usare gli step `manifest`, `format`, `native-tests` e `native-check` soltanto quando pertinenti. La verifica UI e launcher deve avvenire su macOS; un check Native eseguito su Linux non certifica il runtime macOS.

Comando aggregato, solo quando si intende ripetere l'intero gruppo:

```bash
python3 scripts/test/test-suite.py --target macos-desktop
```

Per una verifica circoscritta usare `--step <nome>`.

## Distinzioni

- macOS desktop, iOS Simulator e iPhone reale sono ambienti distinti.
- Una build iOS riuscita non equivale a un test funzionale iOS.
- Registrare separatamente build, avvio, interazione UI e versione del sistema.

## Stato noto

Il riepilogo di progetto registra prove Native desktop Debug/Release su macOS; questa informazione non sostituisce un report di test specifico. Prima di dichiarare superato un test, acquisire la relativa evidenza.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti i criteri macOS dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici sono in [problemi.md](problemi.md).
