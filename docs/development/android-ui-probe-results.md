# Android UI probe — risultati

## Kubuntu — 21 dicembre 2026

L'utente ha eseguito `python3 scripts/test-suite.py --step android-ui-probe` dopo `git pull origin da-sistemare` (branch già aggiornato).

Esito riportato:

- `[BLOCKED] Probe UI Android: nessun dispositivo ADB autorizzato.`
- `PASS=0 FAIL=0 BLOCKED=1 SKIP=0`
- Codice di uscita: `0`
- Report locale: `build/linux/test-reports/test-suite-android-ui-probe.json`

Interpretazione: nessun target ADB autorizzato era disponibile al probe. L'esito non è un FAIL e non dimostra né l'avvio dell'app né la visibilità/interattività della UI. Nessuno screenshot o dump UI è stato acquisito secondo il risultato riportato.

## Vincolo di esecuzione

Le verifiche Android UI di Ciao-GUI devono essere eseguite esclusivamente su emulatori Android AVD. I dispositivi fisici USB sono esclusi: non collegarli e non chiedere autorizzazioni di debug su telefoni reali.

Il probe è stato aggiornato per verificare la proprietà Android `ro.kernel.qemu=1` e accettare soltanto emulatori. Se non trova un AVD autorizzato, termina con `BLOCKED`; se sono presenti più emulatori, richiede la selezione tramite `CIAO_GUI_ANDROID_SERIAL`.

## Passo necessario

Avviare l'AVD da Android Studio Device Manager o con l'Android Emulator, attendere che completi l'avvio e verificare che `adb devices -l` mostri l'emulatore come `device`. Quindi ripetere:

```bash
python3 scripts/test-suite.py --step android-ui-probe
```

La verifica resta aperta. Non classificare la UI Android come verificata finché il probe non acquisisce screenshot e gerarchia e finché il risultato non viene esaminato. Il codice di uscita 0 del runner non trasforma un esito `BLOCKED` in PASS.
