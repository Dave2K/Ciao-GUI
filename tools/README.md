# Strumenti generici

Questa directory raccoglie strumenti autonomi e riutilizzabili che non fanno parte del funzionamento specifico di Ciao-GUI. La struttura dedicata di ogni strumento con codice, test, guida e configurazione di esempio viene applicata progressivamente.

## Componenti comuni

| Percorso | Responsabilità | Documentazione |
|---|---|---|
| `common/config.py` | Caricamento, risoluzione e validazione condivisi di `params.json`; unico argomento CLI `-path`. | [config.md](common/config.md) |
| `common/test_config.py` | Test unitari del caricamento e della validazione JSON. | [config.md](common/config.md) |
| `common/interaction.py` | Primitive prompt della precedente convenzione, mantenute temporaneamente per gli strumenti non ancora migrati. | [interaction.md](common/interaction.md) |
| `common/test_interaction.py` | Test delle primitive legacy. | [interaction.md](common/interaction.md) |

## Strumenti Android

| Strumento | Descrizione | Configurazione e documentazione |
|---|---|---|
| `android/android-build.py` | Build helper Android Python: compila Cargo/Gradle e conserva l'APK senza gestire lifecycle o installazione. | `android/build/params.json`; [app-test-runner.md](android/app-test-runner.md) |
| `android/test_android_build.py` | Test unitari simulati del builder Android Python. | [app-test-runner.md](android/app-test-runner.md) |
| `android/emulator-lifecycle.py` | Gestione del ciclo di vita di un AVD e di un'app Android tramite ADB. Configurazione JSON obbligatoria e solo `-path`. | `android/params.json`; [emulator-lifecycle.md](android/emulator-lifecycle.md) |
| `android/test_emulator_lifecycle.py` | Test automatici simulati dello strumento lifecycle; nessun dispositivo richiesto. | [emulator-lifecycle.md](android/emulator-lifecycle.md) |
| `android/app-test-runner/app-test-runner.py` | Orchestratore Python per lifecycle, build, installazione, avvio, test funzionale e cleanup. | `android/app-test-runner/params.json`; [app-test-runner.md](android/app-test-runner.md) |
| `android/app-test-runner/test_app_test_runner.py` | Test automatici di configurazione e primitive dell'orchestratore. | [app-test-runner.md](android/app-test-runner.md) |
| `android/app-test-runner/test_android_settings.py` | Primo test d'integrazione runtime su Android Settings. | [app-test-runner.md](android/app-test-runner.md) |

I tre componenti Android hanno schemi distinti e quindi file `params.json` separati. Non usare un unico JSON per lifecycle, builder e orchestratore.

## Avanzamento

Il registro canonico è [docs/comuni/stato-strumenti.md](../docs/comuni/stato-strumenti.md). Non dichiarare uno strumento conforme allo standard JSON finché codice, modello `params.example.json`, test e documentazione non sono stati aggiornati e verificati.
