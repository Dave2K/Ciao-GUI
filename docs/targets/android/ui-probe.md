# Android UI probe

**Host:** Kubuntu/Linux. **Target:** Android AVD.

## Scopo e limiti

Il probe acquisisce screenshot e gerarchia UIAutomator per diagnosticare l'ambiente Android. Non è un test funzionale: Slint non espone a UIAutomator i controlli cliccabili necessari per certificare le interazioni. Un esito PASS conferma l'esecuzione e la raccolta delle evidenze, non la copertura dei controlli UI.

Per i flussi funzionali usare [UI E2E Android](testing.md).

## Gestione AVD nel target aggregato

Nel target aggregato `--target android`, UI E2E viene eseguito prima del probe. Il profilo `ui_e2e` in `project.json` identifica l'AVD; dopo il PASS la suite risolve il relativo seriale ADB e lo propaga nell'ambiente condiviso dal coordinatore. Smoke e probe ricevono quindi lo stesso seriale e non devono ripetere la selezione.

Per uno step probe eseguito singolarmente, se non viene fornito un seriale e risulta pronto un solo AVD, questo viene selezionato automaticamente. Se sono pronti più AVD, viene richiesta una scelta esplicita. Un dispositivo fisico USB non è accettato come fallback.

## Evidenza runtime disponibile

Il 26/12/2026, come parte del target aggregato su Kubuntu, il probe ha restituito PASS su `Medium_Phone_API_37.0` già attivo (`emulator-5554`). Ha acquisito uno screenshot PNG e una gerarchia UIAutomator di due nodi; cleanup app e port forwarding riuscito, AVD mantenuto acceso. Questa evidenza precede la correzione della propagazione del seriale del 27/12; il runtime aggregato aggiornato deve ancora essere confermato su Kubuntu.

**Ultimo aggiornamento:** 2026-12-27.
