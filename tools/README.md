# Strumenti generici

La directory `tools/` raccoglie primitive e strumenti di supporto progettati per essere riutilizzabili fuori da Ciao-GUI. Il codice è organizzato per responsabilità; la configurazione condivisa dell'istanza che li ospita è letta da `project.json` v2 tramite `tools/common/project_config.py`.

**Distinzione importante:** riutilizzabile non significa che ogni strumento sia già indipendente da Ciao-GUI. Le primitive comuni e alcune utility Android sono generiche; il builder e alcune modalità dell'orchestratore Android contengono ancora assunzioni specifiche del progetto. Questa distinzione è riportata per componente, senza attribuire una portabilità non verificata.

## Architettura

Il flusso consigliato è:

1. **Configurazione comune:** il lettore individua `project.json` dalla root della repository, oppure carica una fixture/configurazione alternativa tramite `-c FILE`.
2. **Primitive condivise:** componenti senza conoscenza del prodotto ricevono esplicitamente eseguibili, seriali, package, timeout e callback/parametri necessari.
3. **Adattatori e orchestratori:** combinano le primitive con la configurazione dell'istanza e con i processi/toolchain richiesti.
4. **Test:** test unitari isolano processi e dipendenze esterne; i test runtime sono separati e dichiarano i prerequisiti reali.

La configurazione persistente descrive il progetto e le preferenze operative condivise. Le scelte di una singola esecuzione (per esempio quale AVD usare in quel run) restano argomenti CLI o stato in memoria e non vengono scritte in `project.json`.

## Comandi locali del repository

La directory `tools/bin/` contiene i launcher della CLI locale del repository:

| Comando | Responsabilità |
|---|---|
| `tools/bin/chk-pull` | Avvia `scripts/chk-pull.py` per selezionare e sincronizzare un branch esplicitamente richiesto. |
| `tools/bin/run-script` | Avvia `scripts/test/run-script.py` per eseguire un singolo script prima in modalità predefinita e poi con `--verbose`. |

Questi launcher sono punti di ingresso per il workflow del repository, non primitive da importare. Su Linux, per invocarli come `chk-pull` e `run-script` da una shell, aggiungere `$PWD/tools/bin` al `PATH` dopo essersi posizionati nella root del clone:

```bash
cd /percorso/del/clone/Ciao-GUI
export PATH="$PWD/tools/bin:$PATH"
```

## Componenti comuni

| Percorso | Responsabilità | Stato di riutilizzabilità | Documentazione |
|---|---|---|---|
| `common/project_config.py` | Lettore canonico di `project.json`: risoluzione dalla root, CLI `-c FILE`, controllo versione/struttura e risoluzione dei percorsi dichiarati in `execution.build_layout`. | Comune a tutti gli strumenti che adottano il contratto v2. | [config.md](common/config.md) |
| `common/config.py` | Lettore precedente per `params.json` e `-path`, con primitive di validazione ancora importate dal builder Android. | Il caricamento legacy non va usato per nuovi strumenti; le primitive residue vanno separate quando si rimuove il consumer. | [config.md](common/config.md) |
| `common/interaction.py` | Primitive di input/menu nate nella convenzione precedente; `avd_selection.py` usa `choose_value` per le scelte AVD. | Uso circoscritto alle selezioni esplicite; non usare per raccogliere configurazione persistente. | [interaction.md](common/interaction.md) |


## Layout build condiviso

`execution.build_layout` è la fonte canonica dei percorsi relativi di artefatti, cache, log e report. Gli strumenti che producono o consumano questi dati devono usare `resolve_build_layout_path` dal lettore comune, indicando host, target e suffisso semantico; non devono ricostruire `build/<host>/...` con costanti locali. La funzione supporta anche la risoluzione di directory antenate (per esempio la root Cargo condivisa tra Debug e Release) e rifiuta percorsi ambigui o fuori dalla repository.

I launcher Native Linux, il launcher Web, la suite di test, Native UI E2E, Web E2E, Android Builder e App Test Runner usano il layout selezionato. `setup-build.py` prepara tutte le directory dichiarate, incluse le directory E2E e i report.

## Componenti Android

| Percorso | Responsabilità | Riutilizzabilità effettiva |
|---|---|---|
| `android/avd_selection.py` | Individuazione SDK Emulator, elenco AVD, scelta esplicita, mappatura AVD/seriale e selezione tra AVD già pronti. | **Generico Android.** Non contiene package o nomi app Ciao-GUI. |
| `android/app_process.py` | Esecuzione ADB, lettura PID, `am force-stop` e verifica della scomparsa del processo. | **Generico Android.** Package, seriale e timeout sono parametri ricevuti dal chiamante. |
| `android/emulator-lifecycle.py` | Lifecycle AVD/dispositivo, boot, diagnostica app, Recenti, avvio/arresto app e policy finale AVD. | **Configurabile, non completamente neutro:** legge nome e package da `project.json`, ma mantiene fallback Ciao-GUI nel codice; per riutilizzarlo occorre fornire una sezione lifecycle coerente. |
| `android/android-build.py` | ABI, verifica toolchain, build Cargo/JNI/Gradle e produzione APK. | **Specifico Ciao-GUI:** controlla la root e la struttura Cargo del repository Ciao-GUI. Non è un builder Android universale. |
| `android/app-test-runner/app-test-runner.py` | Orchestrazione lifecycle, build, installazione, test, report e cleanup. | **Parzialmente riutilizzabile:** profili e test sono configurabili, ma builder e modalità `ui_e2e` includono package, Activity, suite e MCP specifici Ciao-GUI. |
| `android/app-test-runner/test_android_settings.py` | Verifica runtime dell'app Android Settings. | Test d'integrazione del repository; richiede AVD reale. |
| `android/test_avd_selection.py`, `android/test_android_app_process.py`, `android/test_emulator_lifecycle.py`, `android/test_android_build.py` | Test unitari delle rispettive primitive e componenti. | Test isolati; non richiedono un AVD reale. |
| `android/app-test-runner/test_app_test_runner.py` | Test unitari del runner. | Test isolati; non certificano runtime o portabilità multipiattaforma. |

La guida dettagliata del runner è [app-test-runner.md](android/app-test-runner.md); quella del lifecycle è [emulator-lifecycle.md](android/emulator-lifecycle.md). Il registro di implementazione e verifica resta [docs/comuni/stato-strumenti.md](../docs/comuni/stato-strumenti.md).

## Configurazione Android e selezione AVD

La configurazione dell'istanza Ciao-GUI è suddivisa in `project.json`:

- `execution.tools.android.lifecycle`: parametri dell'utility lifecycle;
- `execution.tools.android.builder`: profilo di build, feature UI testing e timeout;
- `execution.tools.android.app_test_runner.profiles`: modalità, app/package, script di test, timeout e policy per scenario.

Gli identificativi `avd_name` e `serial` non fanno parte della configurazione condivisa. Il seriale ADB viene passato al builder tramite `--serial` per ogni singola esecuzione. La scelta di un singolo AVD è per-esecuzione:

- senza `--avd-name`, runner e suite mostrano una scelta interattiva, anche quando è disponibile un solo AVD;
- con `--avd-name NOME`, usano l'AVD indicato senza menu;
- la scelta è propagata ai passaggi dello stesso run e non viene persistita;
- per provare un altro AVD si rilancia il comando.

Esempi:

```bash
python3 tools/android/app-test-runner/app-test-runner.py --scenario pipeline
python3 tools/android/app-test-runner/app-test-runner.py --scenario pipeline --avd-name "Nome_AVD"
python3 scripts/test/test-suite.py --target android-tools --avd-name "Nome_AVD"
```

`--avd-name` è un parametro del runner e dei coordinatori che lo espongono; non è un'opzione universale di ogni file sotto `tools/android/`. In particolare, il lifecycle riceve la scelta tramite la propria configurazione temporanea quando viene invocato dal runner.

## Confini con scripts/

`scripts/` contiene entry point e orchestrazioni del repository: suite complessive, test funzionali Ciao-GUI, launcher, setup e task. Non è automaticamente una libreria riutilizzabile. In particolare `scripts/test/test-suite.py` coordina target e step di Ciao-GUI; usa le primitive Android condivise ma non è un orchestratore neutro da copiare in un altro progetto.

## Verifiche e limiti

La CI esegue la discovery delle suite unitarie Python, valida `project.json`, prepara il workspace, verifica la toolchain Rust Native/Web, lancia Native UI E2E su Xvfb e Web E2E con Playwright; un job preliminare risolve l'API stabile più recente con system image Google APIs x86_64; i job Android eseguono il target completo su Phone e `android-tools` su Phone/Tablet. Il PASS non certifica dispositivi fisici o runtime Windows/macOS. Il registro [stato-strumenti](../docs/comuni/stato-strumenti.md) distingue test unitari, runtime Linux e piattaforme non verificate.

Per riutilizzare questi componenti in un altro progetto, il lavoro residuo è separare le assunzioni Ciao-GUI dal builder e dalla modalità UI E2E, mantenendo le primitive AVD/ADB indipendenti; non basta copiare la directory e rinominare i package.


**Ultimo aggiornamento:** 2026-12-27 — documentato l'uso obbligatorio del resolver `execution.build_layout` nei consumer Native, Web e Android; CI estesa a Native/Web E2E e runtime Android sull'API stabile risolta dinamicamente.
