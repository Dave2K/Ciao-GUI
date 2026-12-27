# Problemi Android

## AND-001 — Riuso dell'AVD tra UI E2E, smoke e probe nel target aggregato

- **Creato:** 2026-12-27.
- **Ultimo aggiornamento:** 2026-12-27.
- **Stato:** DA VERIFICARE.
- **Target:** Android (host Kubuntu/Linux).
- **Problema:** dopo il PASS dello step UI E2E, gli step smoke e probe riproponevano la selezione dell'AVD invece di riutilizzare automaticamente il dispositivo scelto.
- **Diagnosi:** il coordinatore scriveva il seriale in `os.environ`, ma i processi figli successivi ricevevano copie di `base_env` create separatamente. Inoltre il seriale era ricavato da un nome AVD hardcoded anziché dal profilo `ui_e2e` di `project.json`. La selezione di un singolo AVD pronto mostrava comunque il menu.
- **Correzione implementata:** risoluzione del seriale dal profilo `ui_e2e`, propagazione in `base_env` prima della creazione degli ambienti figli e selezione automatica quando è disponibile un solo AVD pronto. La selezione resta esplicita quando sono disponibili più AVD e manca un seriale.
- **Verifiche:** test unitari per profilo configurato con più emulatori attivi, profilo senza AVD esplicito e selezione singola senza prompt superati nella CI GitHub Actions della PR #34 (27/12/2026). La conferma runtime richiede una nuova esecuzione di `python3 scripts/test/test-suite.py --target android` su Kubuntu.
- **Prossimo passo:** verificare che UI E2E, smoke e probe riportino e usino lo stesso seriale nell'esecuzione aggregata; poi aggiornare lo stato a TESTATO se l'esito è PASS.

## AND-002 — Il runner UI E2E non ripristina lo stato iniziale dell'AVD

- **Creato:** 2026-12-27.
- **Ultimo aggiornamento:** 2026-12-27.
- **Stato:** CORREZIONE INTEGRATA, VERIFICA RUNTIME DA ESEGUIRE.
- **Target:** Android (host Kubuntu/Linux).
- **Problema:** il target aggregato lasciava acceso l'AVD anche quando era stato avviato dalla suite.
- **Diagnosi:** il profilo `ui_e2e` impostava `emulator_policy: keep_open`; il runner applicava correttamente tale policy nel cleanup. Il riepilogo aggregato poteva quindi risultare PASS pur lasciando l'emulatore aperto.
- **Comportamento richiesto:** ripristinare lo stato iniziale. Se l'AVD era spento all'ingresso e viene avviato dal runner, deve essere spento al termine; se era già acceso, deve restare acceso.
- **Correzione:** introdotta la policy runner `restore_initial`. Nell'esecuzione autonoma viene risolta in `close_after` oppure `keep_open` in base a `avd_started_by_runner`. Nel target aggregato il runner mantiene l'AVD disponibile per smoke e probe; il coordinatore rileva lo stato iniziale e ripristina lo stato al termine dell'intera suite. Il report del runner registra policy configurata, policy applicata e ownership.
- **Verifica residua:** eseguire il target aggregato con AVD inizialmente spento e verificare lo spegnimento dopo probe; ripetere con AVD inizialmente acceso e verificare che resti acceso.

## AND-003 — Verifica effettiva dell'arresto app prima del nuovo avvio UI E2E

- **Creato:** 2026-12-27.
- **Ultimo aggiornamento:** 2026-12-27.
- **Stato:** CORREZIONE INTEGRATA, CI PASS, VERIFICA RUNTIME KUBUNTU DA ESEGUIRE.
- **Target:** Android (host Kubuntu/Linux).
- **Problema:** il runner inviava `am force-stop` prima di avviare `CiaoActivity`, ma non verificava che il processo precedente fosse effettivamente terminato. Il cleanup finale del lifecycle rimuoveva la task Recenti, ma non eseguiva sempre `force-stop` quando la task era presente.
- **Correzione:** il runner interroga il PID prima e dopo `am force-stop`, attende la scomparsa del processo e non avvia l'Activity se l'arresto non viene confermato. La fase `prelaunch_cleanup` registra metodo, PID precedente e verifica. Smoke e probe usano la stessa primitive condivisa per arrestare/verificare il processo prima dell'avvio; smoke lo arresta anche dopo il controllo. Il lifecycle esegue sempre `am force-stop` nella modalità `stop`, dopo l'eventuale rimozione della task, e controlla la diagnostica finale. Il coordinatore aggregato esegue un cleanup finale dopo tutti gli step, anche se uno step fallisce.
- **Verifiche:** PR #38 integrata il 27/12/2026; CI GitHub Actions PASS 11/11 gruppi, inclusi i test della primitive PID, runner, lifecycle e coordinatore.
- **Verifica residua:** prova runtime aggregata su Kubuntu; verificare `prelaunch_cleanup.verified=true`, l'arresto prima di smoke e probe e il cleanup finale PASS.

## K01 — Google Drive Android: bridge AuthorizationClient e rinnovo HTTP 401

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-26.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Android (host Kubuntu/Linux).
- **Gravità/Priorità:** S2/P2.
- **Problema:** bridge AuthorizationClient e rinnovo token in seguito a HTTP 401.
- **Correzione applicata:** il gateway dichiara e propaga `ApiException` da `getAuthorizationResultFromIntent`; il chiamante Activity gestisce già l'eccezione tramite il proprio blocco `catch (Exception)`. Il test JVM usa un proxy locale per `AuthorizationClient` e oggetti Google costruiti tramite API pubbliche, senza Mockito né mock strumentali di classi Android/Play Services. Il test `android-auth-bridge` è stato eseguito su Kubuntu il 26/12/2026: `BUILD SUCCESSFUL`, 1 step PASS, 0 FAIL/BLOCKED.
- **Verifiche completate il 26/12/2026 su Kubuntu:** `android-auth-bridge` PASS; build Rust Android x86_64 e Gradle `:app:assembleDebug` PASS; installazione APK e avvio `CiaoActivity`/MCP PASS; target Android aggregato PASS (5/5 step, inclusi UI E2E, smoke e probe). I 3 test deterministici del retry HTTP 401 risultano PASS. **Prossimo passo:** completare i casi Activity/PendingIntent, annullamento ed errori Task per il flusso AuthorizationClient. Non usare token reali.
- **Cronologia:** 2026-12-21 17:14 — voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K13 — Warning Android SDK XML versione 4

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-23.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Android.
- **Gravità/Priorità:** S4/P4.
- **Problema:** warning Android SDK XML versione 4.
- **Diagnostica disponibile:** `scripts/android/diagnose-sdk-xml-warning.py` raccoglie in modo non distruttivo versioni host/SDK, metadati XML, log Android/Gradle e installazioni Android Studio; report in `tmp/android-sdk-xml-warning/`. La ricerca log è circoscritta a un massimo di 100 log di build e 20 file daemon Gradle nelle directory note, con lettura massima di 2 MiB per file. È stata rimossa la scansione ricorsiva generica di `build/android/`, `~/.gradle/` e `~/.android/`. Il 26/12/2026 la suite aggiornata è stata eseguita su Kubuntu: **13/13 PASS**. La raccolta diagnostica dello stesso giorno ha prodotto `tmp/android-sdk-xml-warning/20261226-001803.txt`. L'output terminale è limitato a una sola riga con esito e percorso, mentre i dettagli restano nel report.
- **Prossimo passo:** analizzare il report raccolto per individuare l'origine del warning. La suite unitaria è già PASS 13/13; non ripeterla senza modifiche pertinenti. Non ripetere build già superate né rallentare i test automatici Windows, macOS e iOS.
- **Cronologia:** 2026-12-21 17:14 — voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
