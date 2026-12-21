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

## Priorità

Dopo la tranche Android, la priorità è completare e verificare i test automatici Windows, macOS e iOS. I warning Android non bloccanti non devono rallentare tale sequenza. Non trasferire automaticamente gli esiti di un target a un altro.

## Requisiti di qualità

Ogni test deve avere motivazione, criterio osservabile, codice di uscita affidabile e output leggibile. Registrare target, host, commit, ambiente, comando, data/ora, PASS/FAIL/BLOCKED ed evidenza. Non dichiarare PASS senza risultato effettivamente osservato.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).