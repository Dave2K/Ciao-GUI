# Problemi Android

## K01 — Google Drive Android: bridge AuthorizationClient e rinnovo HTTP 401

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-22.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Android (host Kubuntu/Linux).
- **Gravità/Priorità:** S2/P2.
- **Problema:** bridge AuthorizationClient e rinnovo token in seguito a HTTP 401.
- **Correzione applicata:** il gateway dichiara e propaga `ApiException` da `getAuthorizationResultFromIntent`; il chiamante Activity gestisce già l'eccezione tramite il proprio blocco `catch (Exception)`. Il test JVM del gateway dichiara l'eccezione.
- **Prossimo passo:** verificare la compilazione APK e i test JVM su Kubuntu; poi completare i casi Activity/PendingIntent, annullamento, errori Task e retry 401. Eseguire UI E2E su AVD. Non usare token reali.
- **Cronologia:** 2026-12-21 17:14 — voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K13 — Warning Android SDK XML versione 4

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-23.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Android.
- **Gravità/Priorità:** S4/P4.
- **Problema:** warning Android SDK XML versione 4.
- **Diagnostica disponibile:** `scripts/android/diagnose-sdk-xml-warning.py` raccoglie in modo non distruttivo versioni host/SDK, metadati XML, log Gradle/Android e installazioni Android Studio; report in `tmp/android-sdk-xml-warning/`. La conversione Python è implementata, ma la suite dedicata non è ancora eseguita; `diagnose-sdk-xml-warning.sh` resta fallback.
- **Prossimo passo:** quando utile, eseguire la diagnostica su Kubuntu e analizzare il report; non rallentare i test automatici Windows, macOS e iOS né ripetere build già superate.
- **Cronologia:** 2026-12-21 17:14 — voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
