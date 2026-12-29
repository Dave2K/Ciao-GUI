# Automazione dei test

## Obiettivo

Usare test deterministici e ripetibili per ridurre le verifiche manuali. I test unitari restano nei crate Rust; Python orchestra processi, browser, dispositivi e report. Le verifiche manuali restano necessarie per comportamenti che dipendono da UI, hardware, account o servizi esterni.

## Architettura

1. **Unitari:** regole isolate e casi limite.
2. **Regressione:** riproduce un bug prima della correzione e passa dopo la modifica del prodotto.
3. **Integrazione/contratto:** verifica confini tra moduli, storage, filesystem, HTTP, OAuth e logger; usare dipendenze simulate quando opportuno.
4. **UI/E2E:** verifica flussi osservabili su browser, desktop o dispositivo.
5. **Smoke:** controlla avvio e sopravvivenza del processo; non sostituisce un E2E.

## Ciclo bug-first

Segnalazione → riproduzione minima → test fallito per la ragione attesa → correzione applicativa → stesso test superato → documentazione. Non modificare un test per nascondere il difetto e non considerare riprodotto un caso che fallisce per fixture o compilazione.

## Runner

La suite locale è `scripts/test/test-suite.py`. Usare `--step <nome>` per un controllo circoscritto; `--target <nome>` esegue il gruppo completo e può ripetere test già superati. I comandi e gli esiti sono esclusivamente nelle guide `testing.md` dei target.

## Discovery trasversale dei test Python

Il target `python-unit-tests` seleziona le suite in base all'host. Su macOS esegue soltanto i gruppi esplicitamente associati al launcher macOS, al runner Web condiviso, ai moduli di setup e supporto usati su questo host e agli strumenti comuni; esclude gli adattatori e le suite esclusivi di Linux, Windows e Android. Sugli altri host mantiene la discovery generale dei test `test_*.py` nelle directory censite di `scripts/` e `tools/`. In entrambi i casi la discovery è unitaria: i test devono isolare le dipendenze di piattaforma tramite mock quando possibile. Non include gli script di collaudo con nome `test-*.py` né `tools/android/app-test-runner/test_android_settings.py`, che richiede un'app installata e un dispositivo/AVD attivo. Il file Settings è eseguito dalla suite coordinata `python3 scripts/test/test-suite.py --target android-tools`, che gestisce un solo AVD per l'intero ciclo. Gli altri test runtime restano negli step specifici (E2E, OAuth, logging e browser). I test che richiedono un host nativo o risorse reali devono essere eseguiti anche sul rispettivo host; i test unitari con dipendenze simulate non certificano il runtime.

## Allineamento tra host e scenari mobili

Quando una componente Python è nata o viene già usata nel flusso Linux ma deve essere utilizzata anche su macOS, la fase di compatibilità deve:
- classificare la componente come condivisa, adattabile con un'interfaccia host-specifica oppure esclusivamente Linux;
- mantenere allineati contratto e comportamento della logica condivisa;
- eseguire su macOS i test pertinenti e le verifiche native delle dipendenze di host; i mock non dimostrano da soli la compatibilità runtime;
- non trasferire su macOS strumenti strettamente Linux né estendere a macOS i relativi risultati senza una motivazione tecnica.

Per la UI Native mobile, Android e iOS devono condividere una matrice di scenari funzionali dell'applicazione, pur mantenendo runner e adattatori specifici. Gli scenari Android (avvio/smoke, navigazione, Indovinello, To Do/CRUD, persistenza e uscita) costituiscono la base di confronto per i corrispondenti test iOS. Non sono da portare su iPhone i test di infrastruttura Android che dipendono da ADB, AVD, Activity, APK o Gradle/NDK: vanno realizzati equivalenti iOS soltanto per le funzioni che hanno un corrispettivo. Simulator e dispositivo fisico restano ambienti distinti.

## Esecuzione su GitHub e prove esterne

La prima scelta per i test automatici è un runner GitHub-hosted compatibile. L'assistente deve verificare la copertura esistente e attivare o estendere i workflow per i test deterministici eseguibili su Linux, Windows o macOS, secondo le necessità reali. La discovery unitaria cross-platform con mock non sostituisce test d'integrazione o runtime nativi: questi vanno aggiunti a job su runner nativi quando tecnicamente fattibile.

L'utente non deve essere incaricato di lanciare nuovamente test che l'assistente può eseguire e verificare nella CI. Le richieste manuali vanno limitate a risorse fisiche, account/segreti non disponibili, interazione umana o condizioni ambientali che non possono essere riprodotte in modo affidabile sui runner GitHub. La motivazione e l'ambito della prova richiesta devono essere espliciti.

## Priorità

Dopo la tranche Android, la priorità è completare e verificare i test automatici Windows, macOS e iOS. I warning Android non bloccanti non devono rallentare tale sequenza. Non trasferire automaticamente gli esiti di un target a un altro.

## Requisiti di qualità

Ogni test deve avere motivazione, criterio osservabile, codice di uscita affidabile e output leggibile. Registrare target, host, commit, ambiente, comando, data/ora, PASS/FAIL/BLOCKED ed evidenza. Non dichiarare PASS senza risultato effettivamente osservato.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Ultimo aggiornamento:** 2026-12-29 — aggiunti i criteri di compatibilità inter-host per il Python condiviso e di parità degli scenari Native Android/iOS con runner specifici per piattaforma.