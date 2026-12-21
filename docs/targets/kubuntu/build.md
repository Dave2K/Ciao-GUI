# Build e avvio — Kubuntu / Linux desktop

**Host:** Kubuntu/Linux. **Target:** Native desktop.

## Avvio

Dalla root del clone:

```bash
bash scripts/run/run-linuxOS.sh
```

Lo script propone Release (predefinito) o Debug. Le task VS Code `Ciao-GUI: run desktop Release` e `Ciao-GUI: run desktop Debug` usano l'helper `scripts/build/linux-native-cargo.sh`.

Il log Cargo è cumulativo in `build/linux/native/logs/{debug,release}/cargo-build.log`; stdout e stderr restano visibili nel terminale.

## Debug con CodeLLDB

In VS Code:
1. aprire Run and Debug;
2. selezionare `Ciao-GUI: Debug desktop (CodeLLDB)`;
3. premere F5.

La configurazione esegue prima la build Debug e poi avvia il binario con CodeLLDB. La build Debug senza debugger non equivale a una sessione di debug.

## Output

Gli artefatti restano nella directory locale `build/linux/native/`. Non copiarli su altri host.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Linux separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
