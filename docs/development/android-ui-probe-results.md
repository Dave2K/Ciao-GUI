# Android UI probe — risultati

## Kubuntu — 21 dicembre 2026

L'utente ha eseguito `python3 scripts/test/test-suite.py --step android-ui-probe` dopo `git pull origin da-sistemare` (branch già aggiornato).

Esito riportato:

- `[BLOCKED] Probe UI Android: nessun dispositivo ADB autorizzato.`
- `PASS=0 FAIL=0 BLOCKED=1 SKIP=0`
- Codice di uscita: `0`
- Report locale: `build/linux/test-reports/test-suite-android-ui-probe.json`

Interpretazione: nessun target ADB autorizzato era disponibile al probe. L'esito non è un FAIL e non dimostra né l'avvio dell'app né la visibilità/interattività della UI. Nessuno screenshot o dump UI è stato acquisito secondo il risultato riportato.

## Target della fase corrente

In questa fase la priorità è agli emulatori Android AVD, perché consentono prove ripetibili e automazione. Il probe `android-ui-probe` seleziona attualmente soltanto un AVD; questo non vieta verifiche future su dispositivi fisici, che potranno essere aggiunte quando opportuno.

Il probe è stato aggiornato per verificare la proprietà Android `ro.kernel.qemu=1` e accettare soltanto emulatori. Se non trova un AVD autorizzato, termina con `BLOCKED`; se sono presenti più emulatori, richiede la selezione tramite `CIAO_GUI_ANDROID_SERIAL`.

## Passo necessario

Avviare l'AVD da Android Studio Device Manager o con l'Android Emulator, attendere che completi l'avvio e verificare che `adb devices -l` mostri l'emulatore come `device`. Quindi ripetere:

```bash
python3 scripts/test/test-suite.py --step android-ui-probe
```

La verifica resta aperta. Non classificare la UI Android come verificata finché il probe non acquisisce screenshot e gerarchia e finché il risultato non viene esaminato. Il codice di uscita 0 del runner non trasforma un esito `BLOCKED` in PASS.


## Verifica funzionale UI Native

Il probe diagnostico non è più il percorso per pilotare i controlli. È stato aggiunto un driver E2E basato sul server MCP integrato in Slint. Per la verifica funzionale su AVD, compilare e avviare la build Debug di test. Il launcher esegue automaticamente lo step E2E al termine dell'installazione:

```bash
CIAO_GUI_UI_TESTING=1 bash scripts/run/run-androidOS.sh
```

La prima compilazione e l'esecuzione runtime restano da raccogliere su Kubuntu; l'esito BLOCKED del probe del 21 dicembre non è una verifica funzionale e non viene reinterpretato come PASS.
