# Build e avvio — macOS desktop

**Host:** VM macOS. **Target:** Native / Slint desktop.

## Avvio

Dalla root del clone:

```bash
bash scripts/run/run-macOS.sh
```

Lo script propone Release o Debug; Invio seleziona Release. L'output è separato in `build/<host>/native/cargo`.

È disponibile la conversione Python `python3 scripts/run/run-macOS.py`, con la stessa selezione del profilo e la generazione del bundle `.app`. La conversione e i suoi 19 test unitari sono **NON ESEGUITI**; nessuna build o prova di avvio è stata effettuata su macOS. Bash resta il riferimento operativo fino alla verifica di parità.

## Debug

La procedura desktop usa le task VS Code e CodeLLDB descritte nel workspace macOS. Una build Debug non equivale a un avvio sotto debugger.

## Output

Gli artefatti restano nel clone macOS sotto `build/`; non copiarli su altri host.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native macOS separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
