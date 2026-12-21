# Testing — macOS desktop

**Host:** VM macOS. **Target:** Native desktop.

## Comandi

Usare gli step `manifest`, `format`, `native-tests` e `native-check` soltanto quando pertinenti. La UI e il launcher devono essere verificati su macOS; un check Native eseguito su Linux non certifica il runtime macOS.

Comando aggregato: `python3 scripts/test/test-suite.py --target macos-desktop`. Per una verifica circoscritta usare `--step <nome>`.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente macOS superato.
- **21/12/2026:** Native Desktop Debug/Release eseguiti; il registro operativo non conserva l'esito dettagliato per ciascun profilo.
- Non usare queste baseline come prova di iOS Simulator o iPhone reale.

## Distinzioni

macOS desktop, iOS Simulator e iPhone reale sono ambienti distinti. Registrare separatamente build, avvio, interazione UI e versione del sistema.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 17:29 — baseline trasferite dal registro operativo sintetico.
