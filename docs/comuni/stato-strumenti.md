# Stato della conversione degli strumenti Python

## Scopo e regole del registro

Questo documento è la fonte canonica per lo stato della conversione degli script e per l'adozione dello standard JSON. Viene aggiornato insieme a ogni fase significativa della migrazione.

La strategia multipiattaforma resta: **Kubuntu/Linux → Windows → macOS/iOS**. La logica condivisa viene implementata una volta in Python; le verifiche di compatibilità sono registrate separatamente per ogni piattaforma.

Gli esiti ammessi sono:
- **PASS** — prova eseguita e superata, con evidenza disponibile;
- **FAIL** — prova eseguita e non superata;
- **NON ESEGUITO** — prova non ancora effettuata;
- **NON APPLICABILE** — prova non pertinente allo strumento o alla piattaforma.

Un test unitario simulato non equivale a una prova runtime. Un risultato su Kubuntu non certifica Windows o macOS.

## Standard comune

| Requisito | Stato |
|---|---|
| Parametri operativi esclusivamente in JSON | DECISO |
| Un `params.json` effettivo per ogni strumento | DA APPLICARE |
| `params.example.json` per ogni strumento | DA APPLICARE |
| Unico argomento CLI `-path` | IMPLEMENTATO NEL MODULO COMUNE; DA INTEGRARE NEGLI STRUMENTI |
| Ricerca predefinita nella cartella dello strumento | IMPLEMENTATA NEL MODULO COMUNE |
| Validazione rigorosa e diagnostica | IMPLEMENTATA NEL MODULO COMUNE |
| Test automatici del modulo comune | `config.py`: 13/13 PASS su Kubuntu; `interaction.py`: 11/11 PASS su Kubuntu (suite legacy) |

## Inventario strumenti

| Strumento / area | Implementazione attuale | Standard JSON | Test Kubuntu/Linux | Windows | macOS/iOS | Prossimo lavoro |
|---|---|---|---|---|---|---|
| `tools/common/config.py` | Prima versione implementata | Nativo | PASS: 13/13 test unitari | NON ESEGUITO | NON ESEGUITO | Integrare nei tool |
| `tools/common/interaction.py` | Primitive prompt precedenti | LEGACY, da superare | PASS: 11/11 test della suite legacy; non certifica la conformità allo standard JSON | NON ESEGUITO | NON ESEGUITO | Rimuovere solo dopo aver verificato che nessun consumer la usi |
| `tools/android/emulator-lifecycle.py` | Python lifecycle AVD/app; apertura Recenti tramite gesto verificato; riconoscimento schede Pixel Launcher tramite etichetta accessibile localizzata | JSON implementato; configurazione obbligatoria e solo `-path`; params in `tools/android/params.json` | Suite PASS 24/24 sulla versione precedente; nuova suite 25 test NON ESEGUITA dopo aggiunta regressione Tablet ruotato; runtime Android Settings su AVD Phone PASS; runtime Tablet FAIL al cleanup, fix coordinate applicato e da verificare | NON ESEGUITO | NON ESEGUITO | Eseguire suite automatica aggiornata su Kubuntu, poi verificare Windows e macOS |
| `tools/android/android-build.py` | Builder Python; configurazione dedicata in `tools/android/build/params.json` e modello in `build/params.example.json` | JSON implementato; solo `-path` | PASS: build Debug reale su AVD Phone (ABI x86_64; Cargo e Gradle completati); suite aggiornata di 28 test NON ESEGUITA | NON ESEGUITO | NON ESEGUITO | Verificare orchestrazione su Kubuntu, poi adattamento e build su Windows e macOS |
| `tools/android/app-test-runner/app-test-runner.py` | Orchestratore Python; coordina lifecycle, builder, installazione, avvio, test e cleanup; configurazione dedicata | JSON implementato; solo `-path`; `params.example.json` disponibile | Suite di 14 test NON ESEGUITA; runtime `installed_app` Android Settings su AVD Phone PASS; runtime Tablet preflight/launch/test PASS ma cleanup FAIL, fix coordinate applicato e da verificare; pipeline completa Ciao-GUI NON ESEGUITA | NON ESEGUITO | NON ESEGUITO | Verificare su Kubuntu/AVD Phone e Tablet; poi Windows e macOS |
| `scripts/run/run-androidOS.sh` | Launcher Bash operativo esistente | NON APPLICABILE FINO ALLA CONVERSIONE | NON ESEGUITO COME SOSTITUTO PYTHON | NON ESEGUITO | NON ESEGUITO | Convertire la logica in Python e mantenere il launcher fino a parità |

## Evidenze di verifica

- `tools/common/test_config.py`: 13/13 test PASS su Kubuntu, confermati il 2026-12-22.
- `tools/common/test_interaction.py`: 11/11 test PASS su Kubuntu, confermati il 2026-12-22; suite delle primitive legacy.
- `tools/android/test_emulator_lifecycle.py`: PASS 24/24 sulla versione precedente su Kubuntu il 2026-12-22; dopo l'aggiunta del test per coordinate UI ruotate la suite è a 25 test e NON ESEGUITA; copertura di configurazione e primitive, inclusi apertura gestuale verificata di Recenti e riconoscimento delle schede Pixel Launcher tramite etichetta accessibile localizzata. L'output mostra tutti i 24 test `ok` e termina con `Ran 24 tests` / `OK`. La suite non avvia ADB o AVD e non certifica da sola il comportamento runtime.
- Orchestratore Android Settings, modalità `installed_app`, su Kubuntu/AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`), 2026-12-22: PASS completo. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; test funzionale `test_android_settings.py` PASS; cleanup tramite gesto Recenti e swipe sulla scheda PASS; diagnostica finale `in_recents=false`, `foreground=false`, `process_running=false`; spegnimento AVD e verifica chiusura PASS. Report `build/android/test-reports/app-test-runner-20261222-215838.json`; durata 34,58 s; risultato orchestratore `SUCCESS`. La precedente prova con cleanup FAIL è superata da questa nuova evidenza.
- Le prove runtime Phone e Tablet di ciclo lifecycle completo PASS sono precedenti alla migrazione JSON e non certificano da sole la versione attuale.
- `tools/android/app-test-runner/test_app_test_runner.py`: 14 test di configurazione e primitive dell'orchestratore; NON ESEGUITI.
- `tools/android/app-test-runner/test_android_settings.py`: PASS nel runtime `installed_app` Android Settings su AVD Phone del 2026-12-22.
- AVD Phone `Medium_Phone_API_37.0`: ciclo lifecycle completo PASS (avvio, boot, app, chiusura app da Recenti, spegnimento), confermato il 2026-12-22.
- AVD Tablet `Small_Tablet`: runtime integrato `installed_app` Android Settings del 2026-12-22 con preflight, avvio app e test funzionale PASS, cleanup FAIL. Il gesto Recenti non si è aperto con `wm size=1920x1200` mentre il display era in rotation=3 e la UI era 1200x1920. Report `build/android/test-reports/app-test-runner-20261222-221322.json`, risultato orchestratore `FAIL`. Correzione del gesto applicata: ora le coordinate sono ricavate dai bounds UIAutomator effettivi; runtime dopo il fix NON ESEGUITO.
- `tools/android/android-build.py`: build Debug reale PASS su Kubuntu il 2026-12-22, con AVD Phone `Medium_Phone_API_37.0`, seriale `emulator-5554`, ABI `x86_64`, target Rust `x86_64-linux-android`, JDK 17.0.21.1, NDK 30.0.16248370 e Gradle 9.3.1. Cargo ha completato la compilazione e Gradle ha restituito `BUILD SUCCESSFUL`; APK generato in `build/android/artifacts/apk/app-debug.apk`.
- La suite aggiornata di `tools/android/test_android_build.py` (28 test) NON È STATA ESEGUITA. La build reale non equivale all'esecuzione della suite.
- La build verificata genera l'APK, ma non ne verifica installazione, avvio o comportamento applicativo: queste responsabilità sono ora implementate in `tools/android/app-test-runner/app-test-runner.py`, ma la pipeline coordinata non è ancora stata verificata.

## Decisioni e limiti

1. La configurazione operativa risiede nel JSON, non nella CLI o in parametri operativi ambientali.
2. `-path` è l'unico argomento CLI e seleziona un file JSON alternativo.
3. Il JSON predefinito è cercato nella cartella dello strumento.
4. La configurazione effettiva `params.json` non deve essere confusa con il modello versionabile `params.example.json`.
5. La conversione procede per strumenti; il vecchio launcher non viene rimosso prima che la sostituzione Python abbia coperto responsabilità e verifiche.
6. La struttura dedicata per codice, test, documentazione e configurazione va applicata durante la riorganizzazione progressiva, senza spostare file in blocco prima di aver aggiornato import, invocazioni e riferimenti.
7. Le variabili d'ambiente usate per individuare toolchain installate (per esempio `JAVA_HOME`) descrivono l'ambiente tecnico e non sostituiscono il JSON come fonte dei parametri operativi. La build Kubuntu è stata eseguita impostando temporaneamente `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`, perché la variabile preesistente puntava al JBR di Android Studio (Java 25).

## Prossimi passi

1. Ripetere il runtime `installed_app` Android Settings su AVD Tablet dopo il fix delle coordinate ruotate.
2. Eseguire le suite aggiornate del builder (28 test) e dell'orchestratore (14 test) su Kubuntu.
3. Provare la pipeline completa Ciao-GUI su Kubuntu: build Debug, installazione, avvio, smoke test e cleanup; confrontare la copertura con il launcher Bash.
4. Dopo le verifiche su Kubuntu, adattare e verificare lifecycle, builder e orchestratore su Windows, poi macOS/iOS.
5. Completare la struttura dedicata dei singoli strumenti e proseguire con le altre famiglie secondo la sequenza Linux, Windows, macOS/iOS.

**Ultimo aggiornamento:** 2026-12-22 — suite lifecycle PASS 24/24 sulla versione precedente; la nuova suite 25 test è da eseguire. Runtime `installed_app` Android Settings PASS completo su AVD Phone; su Tablet il test funzionale è PASS ma il cleanup è FAIL e il fix delle coordinate ruotate è da verificare. Restano da eseguire le suite builder (28 test) e orchestratore (14 test), il runtime Settings su Tablet e la pipeline completa Ciao-GUI.
