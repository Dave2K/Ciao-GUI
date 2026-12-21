# Testing — macOS desktop

**Host:** VM macOS. **Target:** Native desktop.

## Comandi

Usare gli step `manifest`, `format`, `native-tests` e `native-check` soltanto quando pertinenti. La UI Native desktop, il launcher e il comportamento Web devono essere verificati anche su macOS; un PASS su Kubuntu non certifica il runtime macOS. È aperta l'attività di allineamento della copertura UI Linux su macOS: portare/eseguire l'E2E Native Desktop Slint (`native-ui-e2e`) e l'E2E Web Playwright (`web-e2e`), adattando harness e prerequisiti a macOS. Integrare gli scenari nella suite `macos-desktop` e nella relativa task VS Code quando compatibili. Fino ad allora non considerarli coperti.

Comando aggregato: `python3 scripts/test/test-suite.py --target macos-desktop`. Per una verifica circoscritta usare `--step <nome>`.

## Copertura da allineare

- **Native Desktop:** riprodurre su macOS gli scenari E2E già presenti su Kubuntu, con report macOS dedicato.
- **Web:** portare ed eseguire Playwright anche su host macOS, includendo navigazione, To Do, IndexedDB e import/export JSON.
- La suite aggregata `macos-desktop` attualmente non include questi due step; la suite `web` su host non Linux esegue soltanto backend e check WASM. Aggiornare suite e task VS Code dopo aver reso gli step compatibili.

## Baseline registrate

- **21/12/2026:** CONTROL ambiente macOS superato.
- **21/12/2026:** Native Desktop Debug/Release eseguiti; il registro operativo non conserva l'esito dettagliato per ciascun profilo.
- Non usare queste baseline come prova di iOS Simulator o iPhone reale.

## Distinzioni

macOS desktop, iOS Simulator e iPhone reale sono ambienti distinti. Registrare separatamente build, avvio, interazione UI e versione del sistema.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 17:29 — baseline trasferite dal registro operativo sintetico.
