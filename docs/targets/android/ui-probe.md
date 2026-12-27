# Android UI probe

**Host:** Kubuntu/Linux. **Target:** Android AVD.

## Scopo e limiti

Il probe acquisisce screenshot e gerarchia UIAutomator per diagnosticare l'ambiente Android. Non è un test funzionale: Slint non espone a UIAutomator i controlli cliccabili necessari per certificare le interazioni. Un esito PASS conferma l'esecuzione e la raccolta delle evidenze, non la copertura dei controlli UI.

Per i flussi funzionali usare [UI E2E Android](testing.md).

## Gestione AVD nel target aggregato

Nel target aggregato `--target android`, la suite acquisisce una sola scelta AVD all'ingresso e la passa a UI E2E; dopo il PASS propaga il seriale ADB dello stesso dispositivo agli step smoke e probe. La scelta non viene salvata in `project.json` o in altri file di configurazione. Per selezionare un dispositivo senza menu usare `--avd-name NOME`.

Per uno step probe eseguito singolarmente, senza `--avd-name` viene richiesto di scegliere tra gli AVD già avviati e pronti su ADB, anche quando ne è disponibile uno solo. Con `--avd-name NOME` il nome deve corrispondere a un AVD pronto. Un dispositivo fisico USB non è accettato come fallback.

## Evidenza runtime disponibile

Il 26/12/2026, come parte del target aggregato su Kubuntu, il probe ha restituito PASS su `Medium_Phone_API_37.0` già attivo (`emulator-5554`). Ha acquisito uno screenshot PNG e una gerarchia UIAutomator di due nodi; cleanup app e port forwarding riuscito, AVD mantenuto acceso. Questa evidenza precede la selezione AVD per-esecuzione integrata nella PR #42; il runtime aggiornato deve ancora essere confermato su Kubuntu.

**Ultimo aggiornamento:** 2026-12-27.
