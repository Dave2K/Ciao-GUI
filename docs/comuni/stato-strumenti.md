# Stato della conversione degli strumenti Python

## Scopo e regole del registro

Questo documento è la fonte canonica per lo stato della conversione degli script e per l'adozione dello standard JSON. Viene aggiornato nel repository insieme a ogni fase significativa della migrazione, non soltanto al termine.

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
| `tools/android/emulator-lifecycle.py` | Python esistente, lifecycle AVD/app | NON CONFORME: CLI, JSON opzionale ed env | PASS storico: 35 test simulati; Phone e Tablet runtime PASS | NON ESEGUITO | NON ESEGUITO | Migrare configurazione a params.json e organizzare tool/test |
| `tools/android/android-build.py` | Builder Python migrato a `params.json`; esempio configurazione aggiunto | JSON implementato; verifica test ancora da eseguire | NON ESEGUITO dopo la migrazione (20 test precedenti sono baseline legacy) | NON ESEGUITO | NON ESEGUITO | Eseguire nuova suite su Kubuntu e verificare build reale AVD |
| `tools/android/app-test-runner.py` | Non implementato | DA IMPLEMENTARE CON LO STANDARD | NON ESEGUITO | NON ESEGUITO | NON ESEGUITO | Implementare orchestratore dopo i componenti |
| `scripts/run/run-androidOS.sh` | Launcher Bash operativo esistente | NON APPLICABILE FINO ALLA CONVERSIONE | NON ESEGUITO COME SOSTITUTO PYTHON | NON ESEGUITO | NON ESEGUITO | Convertire la logica in Python e mantenere il launcher fino a parità |

## Evidenze storiche disponibili

- Suite `test_emulator_lifecycle.py`: 35 test simulati PASS su Kubuntu, confermati dall'output dell'utente il 2026-12-22.
- AVD Phone `Medium_Phone_API_37.0`: ciclo lifecycle completo PASS (avvio, boot, app, chiusura app da Recenti, spegnimento), confermato dall'utente il 2026-12-22.
- AVD Tablet `Small_Tablet`: ciclo lifecycle completo PASS, confermato dall'utente il 2026-12-22.
- Suite `test_android_build.py`: 20 test simulati PASS su Kubuntu, confermati dall'output dell'utente il 2026-12-22.
- Suite `test_config.py`: 13/13 test PASS su Kubuntu, confermati dall'output dell'utente il 2026-12-22.
- Suite `test_interaction.py`: 11/11 test PASS su Kubuntu, confermati dall'output dell'utente il 2026-12-22; sono test delle primitive legacy e non certificano la conformità allo standard JSON.

## Decisioni e limiti

1. La configurazione operativa risiede nel JSON, non nella CLI o nelle variabili d'ambiente.
2. `-path` è l'unico argomento CLI e seleziona un file JSON alternativo.
3. Il JSON predefinito è cercato nella cartella dello strumento.
4. La configurazione effettiva `params.json` non deve essere confusa con il modello versionabile `params.example.json`.
5. La conversione procede per strumenti; il vecchio launcher non viene rimosso prima che la sostituzione Python abbia coperto responsabilità e verifiche.
6. La struttura dedicata per codice, test, documentazione e configurazione va applicata durante la riorganizzazione progressiva, senza spostare file in blocco prima di aver aggiornato import, invocazioni e riferimenti.

## Prossimi passi

1. Eseguire la nuova suite di `android-build.py` su Kubuntu e correggere eventuali regressioni; successivamente verificare una build reale su AVD.
2. Integrare lo standard JSON in `emulator-lifecycle.py`, includendo configurazione e test aggiornati.
3. Organizzare ciascuno strumento nella propria cartella con test, guida e modello JSON.
4. Implementare l'orchestratore Android e i test di integrazione.
5. Proseguire con le altre famiglie di script secondo la sequenza Linux, Windows, macOS/iOS.

**Ultimo aggiornamento:** 2026-12-22 — migrato `android-build.py` al contratto `params.json`; test della versione migrata e build reale ancora da eseguire.
