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

## Verifiche registrate

- **2026-12-23 — Kubuntu 26.10, Native Debug:** dopo il pull del branch `da-sistemare` al commit `4131438`, `scripts/run/run-linuxOS.sh` ha completato la compilazione Cargo con esito OK (profilo `dev`, 6,93 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- **2026-12-23 — Kubuntu 26.10, Native Release:** dopo il pull del branch `da-sistemare` al commit `8b1e04e`, `scripts/run/run-linuxOS.sh` ha completato la compilazione Cargo con esito OK (profilo `release`, 59,14 s). La finestra Slint è stata creata, il ciclo eventi è terminato regolarmente e il processo ha registrato la terminazione regolare. Questa prova conferma build e avvio/chiusura; non certifica l'interazione manuale con tutte le funzionalità.
- Durante l'avvio è stato emesso un warning non bloccante sul campo `Categories` del file `~/.local/share/applications/ciao-gui.desktop` (`Utility;Development;`): il valore contiene più di una categoria principale. L'applicazione si è comunque avviata e terminata regolarmente; la correzione del metadato desktop non è inclusa in questa verifica.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Linux separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — registrate le verifiche Native Debug e Release su Kubuntu 26.10.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
