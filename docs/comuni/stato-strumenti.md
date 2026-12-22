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
| `tools/android/emulator-lifecycle.py` | Python esistente, lifecycle AVD/app | JSON implementato; configurazione obbligatoria e solo `-path` | NON ESEGUITO dopo migrazione; 19 test aggiornati | NON ESEGUITO | NON ESEGUITO | Verificare su Kubuntu/AVD, poi Windows e macOS |
| `tools/android/android-build.py` | Builder Python migrato a `params.json`; modello di configurazione disponibile | JSON implementato | PASS: build Debug reale su AVD Phone (ABI x86_64; Cargo e Gradle completati); suite unitaria aggiornata NON ESEGUITA | NON ESEGUITO | NON ESEGUITO | Verificare adattamento e build reale su Windows, poi macOS |
| `tools/android/app-test-runner.py` | Non implementato | DA IMPLEMENTARE CON LO STANDARD | NON ESEGUITO | NON ESEGUITO | NON ESEGUITO | Implementare orchestratore dopo i componenti |
| `scripts/run/run-androidOS.sh` | Launcher Bash operativo esistente | NON APPLICABILE FINO ALLA CONVERSIONE | NON ESEGUITO COME SOSTITUTO PYTHON | NON ESEGUITO | NON ESEGUITO | Convertire la logica in Python e mantenere il launcher fino a parità |

## Evidenze di verifica

- `tools/common/test_config.py`: 13/13 test PASS su Kubuntu, confermati il 2026-12-22.
- `tools/common/test_interaction.py`: 11/11 test PASS su Kubuntu, confermati il 2026-12-22; suite delle primitive legacy.
- `tools/android/test_emulator_lifecycle.py`: la versione precedente aveva 35 test simulati PASS su Kubuntu, confermati il 2026-12-22. Dopo la migrazione a `params.json` la suite è stata aggiornata a 19 test di configurazione e primitive; NON ESEGUITA sulla versione migrata. Le prove runtime Phone e Tablet riportate sotto appartengono alla versione pre-migrazione.
- AVD Phone `Medium_Phone_API_37.0`: ciclo lifecycle completo PASS (avvio, boot, app, chiusura app da Recenti, spegnimento), confermato il 2026-12-22.
- AVD Tablet `Small_Tablet`: ciclo lifecycle completo PASS, confermato il 2026-12-22.
- `tools/android/android-build.py`: build Debug reale PASS su Kubuntu il 2026-12-22, con AVD Phone `Medium_Phone_API_37.0`, seriale `emulator-5554`, ABI `x86_64`, target Rust `x86_64-linux-android`, JDK 17.0.21.1, NDK 30.0.16248370 e Gradle 9.3.1. Cargo ha completato la compilazione e Gradle ha restituito `BUILD SUCCESSFUL`; APK generato in `build/android/artifacts/apk/app-debug.apk`.
- La suite aggiornata di `tools/android/test_android_build.py` (28 test) NON È STATA ESEGUITA. La build reale non equivale all'esecuzione della suite.
- La build verificata genera l'APK, ma non ne verifica installazione, avvio o comportamento applicativo: queste responsabilità appartengono all'orchestratore non ancora implementato.

## Decisioni e limiti

1. La configurazione operativa risiede nel JSON, non nella CLI o in parametri operativi ambientali.
2. `-path` è l'unico argomento CLI e seleziona un file JSON alternativo.
3. Il JSON predefinito è cercato nella cartella dello strumento.
4. La configurazione effettiva `params.json` non deve essere confusa con il modello versionabile `params.example.json`.
5. La conversione procede per strumenti; il vecchio launcher non viene rimosso prima che la sostituzione Python abbia coperto responsabilità e verifiche.
6. La struttura dedicata per codice, test, documentazione e configurazione va applicata durante la riorganizzazione progressiva, senza spostare file in blocco prima di aver aggiornato import, invocazioni e riferimenti.
7. Le variabili d'ambiente usate per individuare toolchain installate (per esempio `JAVA_HOME`) descrivono l'ambiente tecnico e non sostituiscono il JSON come fonte dei parametri operativi. La build Kubuntu è stata eseguita impostando temporaneamente `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`, perché la variabile preesistente puntava al JBR di Android Studio (Java 25).

## Prossimi passi

1. Verificare la versione migrata di `emulator-lifecycle.py` su Kubuntu/AVD, poi Windows e macOS.
2. Organizzare ciascuno strumento nella propria cartella con test, guida e modello JSON.
3. Implementare l'orchestratore Android e i test di integrazione.
4. Verificare il builder su Windows e macOS/iOS, registrando prove distinte per piattaforma.
5. Proseguire con le altre famiglie di script secondo la sequenza Linux, Windows, macOS/iOS.

**Ultimo aggiornamento:** 2026-12-22 — build Debug Android reale PASS su AVD Phone in Kubuntu; migrazione lifecycle a params.json implementata, suite aggiornata NON ESEGUITA.
