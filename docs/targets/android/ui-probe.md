# Android UI probe

**Host:** Kubuntu/Linux. **Target:** Android AVD.

## Esito documentato — 21 dicembre 2026

Eseguito:

```bash
python3 scripts/test/test-suite.py --step android-ui-probe
```

Risultato riportato:
- `BLOCKED`: nessun dispositivo ADB autorizzato.
- `PASS=0 FAIL=0 BLOCKED=1 SKIP=0`.
- Codice di uscita del runner: 0.
- Report: `build/linux/test-reports/test-suite-android-ui-probe.json`.

Interpretazione: non è stato eseguito alcun test UI e non sono stati acquisiti screenshot o gerarchia. Il codice di uscita 0 indica che il runner ha gestito l'esito BLOCKED, non che il probe sia passato.

## Esecuzione successiva

1. Avviare un AVD da Android Studio Device Manager.
2. Attendere il completamento dell'avvio.
3. Verificare che `adb devices -l` mostri l'emulatore come `device`.
4. Il probe mostra l'elenco degli AVD installati e già pronti su ADB, quindi richiede di scegliere quello desiderato. Per una selezione automatizzata è possibile impostare `CIAO_GUI_ANDROID_SERIAL`, che deve comunque identificare un AVD installato e collegato.
5. Ripetere lo step UI probe e controllare screenshot e gerarchia acquisiti.

Il probe accetta soltanto emulatori (proprietà `ro.kernel.qemu=1`). La verifica funzionale E2E è separata. Il runtime UI E2E Android ha superato la suite il 22/12/2026; una regressione successiva nel riavvio interno dell'Activity ha bloccato le prove del 24/12. Il runner è stato corretto con `am force-stop` prima dei riavvii interni; la nuova verifica runtime dopo questa correzione resta da eseguire.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:29 — report storico riclassificato nella cartella Android e interpretazione BLOCKED preservata.
- **Ultimo aggiornamento:** 2026-12-21 17:29.
