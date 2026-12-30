# Testing — iOS

**Host:** macOS con Xcode. **Target:** Native iOS Simulator e/o iPhone reale.

## Verifiche

La discovery trasversale dei test unitari Python, inclusi quelli dei moduli iOS/macOS con dipendenze simulate, si esegue dall'host macOS:

```bash
python3 scripts/test/test-suite.py --target python-unit-tests
```

Questo controllo non sostituisce build Xcode, firma/provisioning, Simulator o test su iPhone reale. Le future conversioni Python di script iOS/macOS che svolgono test o verifiche automatiche adottano la convenzione di output essenziale/verboso comune; gli script Bash legacy restano temporanei e non vengono convertiti uno-a-uno per conservarli.

La suite Python non dispone attualmente di un target iOS automatico. Le verifiche seguono Xcode e gli script iOS del repository.

**Allineamento funzionale con Android — APERTO.** La suite Native Android è il riferimento per definire la copertura applicativa da riprodurre su iOS. L'obiettivo è la parità degli scenari e delle asserzioni osservabili, non l'identità dell'implementazione del test o dei gesti specifici della piattaforma. La realizzazione iOS deve usare strumenti compatibili con Xcode/iOS (per esempio XCTest/XCUITest, previa verifica di fattibilità) e produrre report separati per Simulator e iPhone reale.

La matrice funzionale da allineare comprende:
- avvio dell'app e smoke test;
- navigazione tra le schermate;
- flusso di Indovinello;
- To Do: lettura/elenco, creazione, modifica o completamento ed eliminazione degli elementi;
- persistenza dei dati dopo la chiusura e il riavvio dell'app;
- uscita e cleanup, adattati al lifecycle iOS.

Non vanno copiati su iOS i test dell'infrastruttura esclusiva Android (ADB, AVD, Activity, installazione APK, builder Gradle/NDK o lifecycle dell'emulatore). Questi richiedono equivalenti iOS distinti soltanto quando esiste una funzione corrispondente; i test funzionali dell'app restano invece confrontabili tra le piattaforme. La copertura Web su Safari iOS va valutata e documentata separatamente, senza confonderla con Native iOS.

Registrare separatamente compilazione Debug/Release, installazione, avvio, interazione UI e versione iOS/modello dispositivo. Una build riuscita non equivale a una verifica funzionale; simulatore e iPhone reale sono ambienti distinti.

## Copertura da allineare

- **Native iOS UI:** realizzare la matrice funzionale descritta sopra e confrontare scenari e asserzioni con la suite Native Android. La suite Android resta il riferimento dei casi applicativi; l'automazione iOS deve essere nativa e indipendente da ADB/AVD.
- **iOS Simulator:** eseguire la matrice sul simulatore, registrando modello, versione iOS, build, installazione, avvio e report.
- **iPhone reale:** ripetere gli stessi casi applicativi pertinenti sul dispositivo fisico, registrando modello/versione, provisioning, installazione, avvio, interazione e report separati. Un PASS sul Simulator non certifica l'iPhone e viceversa.
- **Web su iOS:** valutare e documentare la verifica browser Safari come scenario Web distinto dal target Native iOS.
- Non esiste al momento uno step iOS nella suite Python: definire e implementare runner, test e report prima di dichiarare copertura automatica.

## Baseline registrate

- **21/12/2026:** build iOS Debug su iPhone reale riuscita secondo il registro operativo sintetico.
- Questa build non dimostra il flusso Google Drive end-to-end né certifica il simulatore.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-29 — definito l'allineamento della copertura funzionale Native iOS agli scenari Android, con matrice applicativa e verifiche separate per Simulator e iPhone reale.
