# Strumenti generici

Questa directory raccoglie strumenti autonomi e riutilizzabili. La configurazione condivisa del progetto è centralizzata in `project.json` v2; le configurazioni locali restano riservate a dati sensibili o specifici dell'ambiente.

## Componenti comuni

| Percorso | Responsabilità | Documentazione |
|---|---|---|
| `common/project_config.py` | Lettore canonico di `project.json`: risoluzione dalla root, CLI `-c FILE`, controllo versione e struttura minima. | [config.md](common/config.md) |
| `common/config.py` | Primitive legacy per i consumer ancora basati su `params.json` e `-path`; non usare per nuovi strumenti. | [config.md](common/config.md) |
| `common/test_project_config.py` | Test unitari del lettore canonico. | [config.md](common/config.md) |
| `common/test_config.py` | Test delle primitive legacy. | [config.md](common/config.md) |
| `common/interaction.py` | Primitive prompt della precedente convenzione, mantenute temporaneamente per gli strumenti non ancora migrati. | [interaction.md](common/interaction.md) |
| `common/test_interaction.py` | Test delle primitive legacy. | [interaction.md](common/interaction.md) |

## Strumenti Android

| Strumento | Descrizione | Configurazione |
|---|---|---|
| `android/android-build.py` | Builder Android: Cargo, JNI, Gradle e produzione APK. | `project.json` → `execution.tools.android.builder`; CLI `-c FILE` |
| `android/test_android_build.py` | Test unitari simulati del builder. | Fixture `project-test.json` temporanea |
| `android/emulator-lifecycle.py` | Lifecycle AVD/app tramite ADB. | `project.json` → `execution.tools.android.lifecycle`; CLI `-c FILE` |
| `android/test_emulator_lifecycle.py` | Test automatici simulati lifecycle; nessun dispositivo richiesto. | Fixture `project-test.json` temporanea |
| `android/app-test-runner/app-test-runner.py` | Orchestratore lifecycle, build, installazione, avvio, test e cleanup. | `project.json` → `execution.tools.android.app_test_runner.profiles`; `--scenario ID`, `-c FILE` |
| `android/app-test-runner/test_app_test_runner.py` | Test automatici di configurazione e primitive dell'orchestratore. | Fixture `project-test.json` temporanea |
| `android/app-test-runner/test_android_settings.py` | Test d'integrazione runtime su Android Settings. | Profilo runner in `project.json` |
| `../scripts/test/test-native-ui-e2e.py` | Suite Native UI E2E; porta MCP condivisa letta dal progetto. | `project.json` → `execution.tools.native_ui_e2e.port` |

I tre strumenti Android hanno sezioni distinte nello stesso file canonico, non JSON di configurazione paralleli. I precedenti `params.example.json` Android sono stati rimossi dopo la migrazione.

## Avanzamento

Il registro canonico è [docs/comuni/stato-strumenti.md](../docs/comuni/stato-strumenti.md). La CI Linux ha superato 11/11 gruppi di test; la verifica runtime sul clone Kubuntu resta necessaria prima di dichiarare completata la migrazione Linux. Gli updater Windows/macOS e gli altri consumer legacy sono ancora da migrare.
