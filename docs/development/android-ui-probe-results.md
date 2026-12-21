# Android UI probe — risultati

## Kubuntu — 21 dicembre 2026

L'utente ha eseguito `python3 scripts/test-suite.py --step android-ui-probe` dopo `git pull origin da-sistemare` (branch già aggiornato).

Esito riportato:

- `[BLOCKED] Probe UI Android: nessun dispositivo ADB autorizzato.`
- `PASS=0 FAIL=0 BLOCKED=1 SKIP=0`
- Codice di uscita: `0`
- Report locale: `build/linux/test-reports/test-suite-android-ui-probe.json`

Interpretazione: il probe è stato avviato, ma non ha potuto selezionare un emulatore/dispositivo ADB autorizzato. Non è un FAIL e non dimostra né l'avvio dell'app né la visibilità/interattività della UI. Nessuno screenshot o dump UI è stato acquisito secondo l'esito disponibile.

### Passo necessario

Ricollegare/avviare l'emulatore o collegare il dispositivo Android, autorizzare il debug USB accettando la richiesta RSA sul dispositivo quando compare, quindi verificare con `adb devices -l` che la riga del target mostri lo stato `device` (non `unauthorized`). Ripetere quindi `python3 scripts/test-suite.py --step android-ui-probe`.

La verifica resta aperta. Non classificare la UI Android come verificata finché il probe non acquisisce screenshot e gerarchia e finché non viene esaminato il risultato. Il codice di uscita 0 del runner non trasforma un esito `BLOCKED` in PASS.
