# Gestione ciclo di vita Android

Documentazione dello script multipiattaforma `emulator-lifecycle.py`.

## Scopo

Verifica o avvia un Android Virtual Device tramite Android SDK e ADB, gestisce l'apertura dell'app configurata e, per impostazione predefinita, chiude l'emulatore al termine.

## Uso

Eseguire dalla root della repository:

```bash
python3 tools/android/emulator-lifecycle.py
```

## Parametri CLI

- `--keep-emulator-open`: lascia acceso l'emulatore al termine; non esegue la chiusura né la verifica di arresto.
- `--leave-app-open`: se l'app è già aperta la chiude, quindi la avvia nuovamente; al termine la lascia aperta in primo piano.
- `--keep-app-open-if-running`: se l'app risulta già aperta all'avvio, non la chiude e non la riavvia. Se non è già aperta, esegue il normale avvio e ciclo di chiusura.

I due parametri relativi all'app sono alternativi per intenzione: `--leave-app-open` forza un nuovo avvio pulito; `--keep-app-open-if-running` conserva l'istanza esistente. Se entrambi vengono indicati e l'app è già aperta, prevale la conservazione dell'istanza esistente.

## Variabili d'ambiente

| Variabile | Predefinito | Descrizione |
|---|---|---|
| `APP_NAME` | `Ciao-GUI` | Nome visuale usato nei messaggi e per individuare la scheda Recenti. |
| `APP_PACKAGE` | `com.dave2k.ciaogui` | Package Android dell'app. |
| `AVD_NAME` | `Medium_Phone_API_37.0` | Nome dell'AVD da riutilizzare o avviare. |
| `TIMEOUT` | `10` | Timeout, in secondi, per ciascuna verifica. |
| `WAIT_TIME` | `5` | Durata, in secondi, delle attese programmate. |
| `ANDROID_HOME` / `ANDROID_SDK_ROOT` | rilevamento automatico | Percorso dell'Android SDK. |
| `ADB` / `EMULATOR` | SDK individuato o `PATH` | Percorsi alternativi degli eseguibili ADB ed Emulator. |

## Funzionamento

1. Individua Android SDK, ADB ed Emulator.
2. Avvia il server ADB e ne verifica la disponibilità.
3. Riutilizza l'AVD richiesto se già attivo; altrimenti lo avvia.
4. Attende il collegamento ADB, il completamento del boot Android e la disponibilità dell'emulatore.
5. Controlla se l'app è presente tra le attività recenti. Gli errori di lettura o una risposta ADB vuota non vengono interpretati come app assente.
6. In modalità ordinaria, chiude l'eventuale istanza già presente tramite Recenti e verifica la rimozione.
7. Avvia l'app e verifica che sia in primo piano.
8. In modalità ordinaria, chiude l'app tramite Recenti e verifica la rimozione.
9. Chiude l'emulatore, salvo `--keep-emulator-open`.

Con `--leave-app-open`, i passaggi di chiusura finale dell'app vengono saltati dopo aver effettuato l'eventuale chiusura iniziale e il nuovo avvio. Con `--keep-app-open-if-running`, se l'app è già presente, viene conservata senza chiusura, nuovo avvio o ulteriori interazioni con la sua finestra.

Lo script usa la libreria standard di Python e non utilizza `force-stop`.
