# Build e avvio — macOS desktop

**Host:** VM macOS. **Target:** Native / Slint desktop.

## Avvio

Dalla root del clone:

```bash
python3 scripts/run/run-macOS.py
```

Lo script propone Release o Debug; Invio seleziona Release. L'output è separato in `build/<host>/native/cargo`.

Il launcher operativo macOS è `python3 scripts/run/run-macOS.py`: seleziona Debug/Release, compila il package Native con Cargo, genera il bundle `.app`, crea l'icona e valida `Info.plist`. La suite `scripts/run/tests/test_run_macos.py` è **19/19 PASS**; il launcher è stato verificato a runtime in Debug e Release. Lo script Bash `run-macOS.sh` resta soltanto come riferimento legacy.

## Debug

La procedura desktop usa le task VS Code e CodeLLDB descritte nel workspace macOS. Una build Debug non equivale a un avvio sotto debugger.

## Output

Gli artefatti restano nel clone macOS sotto `build/`; non copiarli su altri host.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native macOS separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
