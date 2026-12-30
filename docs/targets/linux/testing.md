# Testing — Linux desktop

**Host:** Linux. **Target:** Native desktop, Web, Android applicativo e strumenti Android.

## Copertura GitHub Actions

Il workflow `.github/workflows/ci.yml` usa questi job GitHub-hosted su Ubuntu:

- **CI / quality:** validazione schema e semantica di `project.json`, discovery delle suite unitarie Python e test updater (86 casi).
- **Linux updater latest-stable runtime:** aggiornamento reale desktop/Web da `project.json`, preparazione del build layout, esecuzione degli step `test-runner` e `setup-environment`, quindi verifica `--check-only` sullo stesso runner.
- **Linux host infrastructure and Rust validation:** preparazione workspace, validazione desktop entry, manifest Cargo, formattazione, test Rust Native, check Native, Native Logging, Native Storage, Native UI E2E su Xvfb, test backend Web, compilazione WASM e Web E2E con Playwright/Chromium.
- **Android SDK resolver + emulator runtime:** il resolver individua l'API stabile più recente e seleziona esclusivamente system image con percorso API numerico associato a una SDK Platform stabile. Le directory Preview/Canary e le API non corrispondenti sono escluse. I job Phone/Tablet aggiornano la toolchain Android da `project.json`, verificano JDK e `--check-only`, poi eseguono i target `android` e `android-tools` su AVD effimeri con nomi indipendenti dall'API.

Il target `android` sul Phone comprende Authorization Bridge JVM, build/installazione, Native UI E2E, smoke test e UI probe. `android-tools` su entrambi i form factor copre selezione AVD, lifecycle, app-process, builder e integrazione runtime con Android Settings. Il job Phone esegue inoltre lo scenario RUN-only reale tramite `scripts/run/run-androidOS.py`, verificando dal report build/install/launch/cleanup PASS, test funzionale SKIP, policy AVD `keep_open`, processo app attivo e Activity in primo piano.

## Separazione RUN / TEST Android

La task VS Code `05 [WS] RUN - Android Debug (Linux)` richiama `--scenario run_debug`: compila Ciao-GUI in Debug, installa l'APK e avvia l'app senza eseguire test funzionali o smoke test. App ed emulatore restano aperti al termine. Boot, build, installazione e avvio non hanno limiti temporali automatici: gli script attendono l'esito del comando o la condizione operativa verificata; `Ctrl+C` resta l'interruzione manuale. Le task condivise `16 TEST - Android (Linux)` e `17 TEST - Android tools (Linux)` eseguono rispettivamente `--target android` e `--target android-tools`; entrambe sono incluse nella task aggregata `10 TEST - Esegue tutti i test`, dopo i test Web. Il primo target comprende bridge, build/installazione, Native UI E2E, smoke test e UI probe; il secondo copre gli strumenti Android, inclusa la preparazione AVD e l'integrazione con Android Settings. Entrambi richiedono Linux e i prerequisiti Android configurati. Sugli host diversi da Linux il runner registra `SKIP` nel report senza interrompere le altre task.

La selezione AVD del target aggregato segue una regola unica: un solo AVD già pronto viene riutilizzato automaticamente; con più AVD attivi il terminale chiede quale usare; se nessuno è attivo, l'unico profilo installato viene selezionato automaticamente oppure viene mostrata la scelta tra più profili installati. La suite acquisisce la scelta una sola volta e propaga il seriale ADB agli step figli. Il lifecycle avvia l'AVD scelto quando necessario; il coordinatore ripristina lo stato iniziale a fine target, mantenendo acceso un AVD preesistente e spegnendo quello avviato dalla suite. I test smoke e UI probe lanciati singolarmente delegano al runner, mentre i test figli ricevono il seriale e non effettuano una seconda selezione.

Nel target aggregato `android`, il runner UI E2E mantiene temporaneamente l'AVD aperto perché i successivi smoke test e UI probe riutilizzano lo stesso dispositivo. La policy `keep_open` riportata dal cleanup intermedio del runner non è lo stato finale del target: `test-suite.py` registra lo stato iniziale e lo ripristina al termine. Se l'AVD era già acceso viene mantenuto; se era spento e viene avviato dalla suite, viene inviato `adb emu kill` e si attende che il seriale scompaia da `adb devices`. Il cleanup finale non usa soglie o limiti temporali: invia `adb emu kill` e attende che il seriale scompaia da `adb devices`, confermando il ripristino con PASS. Anche la chiusura dell'app viene confermata verificando l'assenza del PID.

Per il cleanup della scheda Recenti, il lifecycle avvia `adb shell uiautomator events` prima dello swipe e attende l'annuncio `TYPE_ANNOUNCEMENT` di Launcher3 con il testo localizzato `task_view_closed` («Attività chiusa» in italiano o «Task Closed» in inglese). La conferma deriva dal messaggio effettivamente ricevuto, non dal polling della gerarchia Recenti. Il listener viene terminato dopo la ricezione; non vengono usati timeout. `TAPL_DISMISS_ANIMATION_ENDS` è un evento distinto e non viene usato. La nuova acquisizione è implementata ma deve ancora essere provata sull'AVD API 37 locale. Dettagli e fonti AOSP: [Gestione ciclo di vita Android](../../../tools/android/emulator-lifecycle.md#conferma-della-rimozione-in-launcher3).

Il PASS è limitato agli emulatori x86_64 e all'API stabile effettivamente selezionata durante il run; non certifica dispositivi fisici o profili OEM diversi.

## Comandi della suite

| Ambito | Comando |
|---|---|
| Tutte le suite unitarie Python censite (incluso updater) | `python3 scripts/test/test-suite.py --target python-unit-tests` |
| Target Native Linux completo | `python3 scripts/test/test-suite.py --target linux-desktop` |
| Singolo step Native UI E2E | `python3 scripts/test/test-suite.py --step native-ui-e2e` |
| Target Web | `python3 scripts/test/test-suite.py --target web` |
| Target Android applicativo | `python3 scripts/test/test-suite.py --target android` |
| Target strumenti Android | `python3 scripts/test/test-suite.py --target android-tools` |
| Singolo step browser E2E | `python3 scripts/test/test-suite.py --step web-e2e` |
| Workspace startup / setup environment | `python3 scripts/test/test-suite.py --step setup-environment` |
| Updater Linux non modificante | `python3 scripts/setup/update-environment/update-environment.py --platform linux --target desktop web android --check-only` |
| Singolo script Python in modalità predefinita e verbose | `run-script scripts/test/tests/test_chk_pull.py` |
| Test Android Settings su un AVD locale specifico | `python3 scripts/test/test-suite.py --target android-tools --avd-name NOME_AVD` |

La suite usa il Python globale con cui viene avviata (`sys.executable`); `project.json` dichiara versione minima, pacchetto e browser Playwright, non un interprete o un virtualenv. I percorsi di build, log e report restano dichiarati in `execution.build_layout`. Quando viene passato `-c FILE`, lo stesso documento è propagato agli step figli. Il percorso predefinito dei report è `build/linux/test-reports/`.

## Task aggregata VS Code 10 e terminale Linux

La task `10 TEST - Esegue tutti i test` esegue in sequenza le dipendenze 09, 11, 12, 13, 14, 15, 16 e 17. Nei rispettivi override Linux, tutte condividono lo stesso terminale integrato (`presentation.panel: shared`) e dichiarano `presentation.clear: false`: l'output dei passaggi resta nello stesso pannello e non viene cancellato a ogni avvio della dipendenza.

Le task Android 16 e 17 dichiarano inoltre `presentation.reveal: always`, `presentation.focus: true` e `presentation.close: false`. Il focus viene richiesto all'avvio del task; `close: false` mantiene aperto il terminale dopo la fine del processo, così l'output finale resta disponibile. La configurazione Tasks non definisce un evento separato per trasferire nuovamente il focus alla fine dello script.

`clear` controlla soltanto la cancellazione del contenuto; `focus` controlla il focus del terminale. È `panel: dedicated` o `panel: new` a separare i pannelli. Gli override Linux delle task 14 e 15 sostituiscono il precedente comportamento dedicato senza cambiare la presentazione usata dagli altri host.

## Output dei test

Gli script Python seguono la convenzione comune descritta in [Script del repository](../../comuni/script.md): modalità essenziale predefinita, esiti nominativi dei controlli effettivamente eseguiti, diagnostica ordinata e output completo con `--verbose`. Per confrontare le due modalità di un singolo script, usare `run-script PERCORSO/FILE`: `tools/bin/run-script` gestisce pulizia iniziale, esecuzione predefinita, pausa e pulizia prima della modalità `--verbose`; per `test_chk_pull.py` il comando è riportato nella tabella. L'adeguamento Linux parte dallo script autonomo `scripts/setup/update-environment/update-environment.py`. Il 2026-12-30 l'utente ha verificato `--check-only` in modalità essenziale e verbosa sulla head `8a4aafef26c647e3e65222c4c1081a6407f469c0`: entrambi i comandi terminano con codice 1 perché il pacchetto APT richiesto `python3-pip` non è installato (`FAIL`) e il controllo Playwright non è eseguibile con `/usr/bin/python3` privo di pip (`BLOCKED`). Python e Rust/workspace risultano PASS. È il risultato atteso della modalità non modificante: `apt-get check` conferma la coerenza delle dipendenze già installate, mentre il controllo puntuale rileva il pacchetto richiesto mancante; la simulazione `--only-upgrade` non installa pacchetti assenti. Nessuna installazione è stata eseguita. La suite updater ha superato **89/89 test** nella CI #52663281360; il job CI generale è rimasto FAIL per cinque test della suite `scripts/test/tests`, già estranei a questo script. La suite aggregata `scripts/test/test-suite.py` viene adeguata e validata dopo i singoli script che avvia; la sua modifica già presente non è ancora validata localmente.

## Verifiche specifiche di Linux

Le verifiche seguenti non sono sostituite dal runner Ubuntu:

- sessione grafica KDE/Wayland e comportamento della desktop entry nella sessione reale;
- avvio dei launcher Native Debug/Release e Web Debug/Release sull'host;
- esecuzione non distruttiva dell'updater sullo stato reale di Linux e verifica della toolchain già installata;
- profili AVD locali personalizzati o dispositivi fisici differenti dall'emulatore x86_64/API stabile selezionato da GitHub Actions.

Non ripetere test unitari, build, E2E o suite emulator già superati su GitHub sullo stesso commit con copertura equivalente. Richiedere prove locali soltanto per gli aspetti host-specifici elencati sopra o per dispositivi/AVD con configurazione diversa da quella CI.

## Report e diagnostica

I report della suite sono scritti nella directory di report host dichiarata in `execution.build_layout`. Per impostazione predefinita il runner stampa una sola riga con `PASS`, `FAIL` e `BLOCKED`; se tutto passa non mostra dettagli, timestamp, messaggi ripetuti o percorsi dei report. In presenza di `FAIL` o `BLOCKED` mostra soltanto i relativi nomi e motivi. In modalità silent vengono comunque inoltrate le righe di warning riconoscibili (per esempio `WARNING`, `WARN`, `AVVISO`, `ATTENZIONE` e warning Python come `DeprecationWarning`), sia dallo script coordinatore sia dai processi figli; il normale output stdout/stderr resta nascosto. `BLOCKED` indica che un controllo non è stato eseguito perché mancava un prerequisito o l'ambiente necessario; non equivale a un test fallito. `SKIP` resta registrato nel JSON ma non compare nel riepilogo. `--verbose` abilita l'output completo, compreso quello dei processi figli; i log dettagliati e il report JSON vengono comunque conservati.

L'App Test Runner Android applica la stessa distinzione: in modalità predefinita mostra l'esito e, per ogni FAIL/BLOCKED, la fase e la causa specifica; raccoglie e mostra anche i warning rilevati nell'output dei processi figli, compresi quelli emessi da una fase conclusa con PASS. Non riversa il JSON completo nel terminale: il report integrale resta salvato e viene stampato con `--verbose`. Gli esiti devono distinguere PASS, FAIL, BLOCKED e SKIP. Se l'interprete globale non dispone di `pip`, la verifica Playwright è `BLOCKED`; la presenza del pacchetto APT `python3-pip` viene controllata separatamente e può determinare `FAIL`. `apt-get check` verifica la coerenza delle dipendenze installate: il suo PASS non contraddice il FAIL specifico per un pacchetto richiesto ma assente. La modalità `--check-only` non installa il pacchetto e la simulazione `--only-upgrade` salta i pacchetti non ancora installati. In `--verbose` i comandi leggibili sono mostrati integralmente, mentre i payload strutturati acquisiti solo per il parsing (ad esempio metadata Cargo e inventario puntuale dei pacchetti) restano catturati. Un PASS su Ubuntu non va esteso ad altri ambienti senza la relativa prova.

**Ultimo aggiornamento:** 2026-12-30 — selezione AVD unica per target aggregato e lifecycle con ripristino dello stato iniziale.  label delle task workspace Linux ordinate con numero prima di `[WS]`; output predefinito ridotto al riepilogo PASS/FAIL/BLOCKED con warning utili visibili anche in modalità silent; task Android 16/17 con focus all'avvio e terminale aperto al termine. Aggiornamento corrente: rimossi i timeout applicativi da `project.json`, dagli script Android e dal coordinatore Linux; cleanup AVD e app basati sulla conferma di disconnessione/PID assente. I limiti `timeout-minutes` dei job GitHub Actions e `emulator-boot-timeout` sono guardrail dell'infrastruttura CI, distinti dai timeout degli script. CI PR [#658](https://github.com/Dave2K/Ciao-GUI/actions/runs/52496284768), head `1025afc394e687fd8d6fac25eb2a936795c9beef`: quality CI **PASS**, 86/86 test updater e riepilogo 11/11 gruppi PASS; `Linux updater latest-stable runtime` **success** con aggiornamento desktop/Web, step `test-runner` e `setup-environment` PASS e verifica `--check-only` finale PASS. Il controllo finale conferma i pacchetti APT richiesti, Playwright/Chromium, Rust stable, Trunk e le estensioni VS Code. Anche `Linux host infrastructure and Rust validation` è **success**, inclusi compilazione e scenari Native UI/Web E2E. La run complessiva non è green, ma tutti i job Linux pertinenti risultano conclusi con successo; l'evidenza non viene estesa ai job fuori perimetro.
