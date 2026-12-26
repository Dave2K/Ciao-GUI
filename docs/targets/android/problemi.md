# Problemi Android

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
- **Diagnostica disponibile:** `scripts/android/diagnose-sdk-xml-warning.py` raccoglie in modo non distruttivo versioni host/SDK, metadati XML, log Android/Gradle e installazioni Android Studio; report in `tmp/android-sdk-xml-warning/`. La ricerca log è circoscritta a un massimo di 100 log di build e 20 file daemon Gradle nelle directory note, con lettura massima di 2 MiB per file. È stata rimossa la scansione ricorsiva generica di `build/android/`, `~/.gradle/` e `~/.android/`. La versione precedente della suite ha superato 13/13 test su Kubuntu; la modifica per ridurre l'output terminale richiede una nuova esecuzione. La raccolta diagnostica del 2026-12-26 ha prodotto `tmp/android-sdk-xml-warning/20261226-001803.txt`. L'output terminale è limitato a una sola riga con esito e percorso, mentre i dettagli restano nel report.
- **Prossimo passo:** rieseguire la suite unitaria dopo la modifica dell'output, poi analizzare il report raccolto per individuare l'origine del warning. Non ripetere build già superate né rallentare i test automatici Windows, macOS e iOS.
- **Cronologia:** 2026-12-21 17:14 — voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
