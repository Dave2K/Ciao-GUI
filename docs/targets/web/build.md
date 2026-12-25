# Build e avvio — Web

**Target:** Leptos CSR / WebAssembly tramite Trunk. Il server di sviluppo usa `http://127.0.0.1:8080` e resta attivo finché la task/processo non viene interrotto con Ctrl+C. Lo script non apre automaticamente il browser.

## Kubuntu e macOS

```bash
python3 scripts/run/run-webOS.py --debug
python3 scripts/run/run-webOS.py --release
```

Su macOS lo script Bash propone una scelta interattiva, Release predefinito. Su Linux usare `python3 scripts/run/run-webOS.py --debug` oppure `--release`. Debug usa `Trunk.debug.toml`; Release usa `Trunk.toml`.

È disponibile la conversione `python3 scripts/run/run-webOS.py --debug` oppure `--release`. `py_compile` e 17/17 test unitari sono PASS nel container Linux dell'assistente. Il launcher Python conserva il backend automatico Google Drive su Linux e il solo frontend su macOS. Esecuzione runtime e confronto di parità su Kubuntu, oltre alla verifica su macOS, sono **DA TESTARE**. Le task VS Code continuano a usare il Bash (su macOS tramite `with-modern-bash.sh`); non sostituirlo prima della verifica.

## Windows

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Debug
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Release
```

Senza `-Profile`, lo script usa Release.

## VS Code e debug WebAssembly

Le task `Ciao-GUI: serve Web Debug` e `Ciao-GUI: serve Web Release` avviano il server in background. Per i breakpoint selezionare `Ciao-GUI: Debug Web (Chrome + DWARF)` e premere F5. La configurazione usa `sources/apps/web` come `webRoot`.

Non avviare contemporaneamente due server sulla porta 8080. Interrompere la task background al termine.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Web separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — documentata la conversione Python del launcher Web Linux/macOS e il suo stato DA TESTARE.

I prerequisiti sono in [toolchain.md](toolchain.md); i test in [testing.md](testing.md).
