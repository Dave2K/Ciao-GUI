# Strumenti generici

Questa directory raccoglie strumenti autonomi e riutilizzabili che non fanno parte del funzionamento specifico di Ciao-GUI. Ogni strumento mantiene la propria documentazione accanto al codice, con nome corrispondente.

## Strumenti disponibili

| Strumento | Descrizione | Documentazione |
|---|---|---|
| `common/interaction.py` | Primitive condivise per modalità interattiva/non interattiva e richiesta esplicita dei parametri mancanti. | [interaction.md](common/interaction.md) |
| `common/test_interaction.py` | Test unitari delle primitive interattive condivise. | [interaction.md](common/interaction.md) |
| `android/android-build.py` | Build helper Android Python: compila Cargo/Gradle e conserva l'APK senza gestire lifecycle o installazione. | [app-test-runner.md](android/app-test-runner.md) |
| `android/test_android_build.py` | Test unitari simulati del builder Android Python. | [app-test-runner.md](android/app-test-runner.md) |
| `android/emulator-lifecycle.py` | Gestione multipiattaforma del ciclo di vita di un AVD e di un'app Android tramite ADB. | [emulator-lifecycle.md](android/emulator-lifecycle.md) |
| `android/test_emulator_lifecycle.py` | Test automatici simulati dello strumento lifecycle; nessun dispositivo richiesto. | [emulator-lifecycle.md](android/emulator-lifecycle.md) |
| `android/app-test-runner.py` | Orchestratore Android per build, installazione, test funzionali indipendenti e pulizia finale. | [app-test-runner.md](android/app-test-runner.md) |

Gli strumenti possono essere aggiunti in sottodirectory per area funzionale o piattaforma. La root della repository è il punto di partenza dei comandi, salvo diversa indicazione nella documentazione del singolo strumento.
