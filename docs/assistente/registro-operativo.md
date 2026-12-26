# Archivio delle baseline storiche

## Scopo e perimetro

Questo documento è un archivio storico, non un trace generale né un registro operativo corrente. Conserva soltanto le baseline recuperate dal documento `docs/operations/assistant-work-log.md`. I risultati non rappresentano automaticamente lo stato attuale e possono essere riutilizzati soltanto dopo aver verificato che codice, configurazione, toolchain e scenario siano ancora pertinenti.

Lo stato generale corrente è descritto in `docs/generali/stato-progetto.md`; gli eventi generali consolidati sono nel solo `docs/generali/trace-generale.md`; problemi ed evidenze correnti restano nelle fonti canoniche comuni e dei singoli target.

## Provenienza e tracciabilità

- **Documento originario:** `docs/operations/assistant-work-log.md`.
- **Commit di creazione del documento originario:** `941a931c7435bcd04e35e1657d733a9477080afa`.
- **Commit in cui il documento originario è stato rimosso:** `102a808f8859ab2918de8f301cb30ccb9f1f6518`.
- **Creato:** data e ora originarie non ricostruite con precisione.
- **Cronologia introdotta:** 2026-12-21 17:58 (Europe/Rome), durante il recupero e l'adeguamento allo standard corrente.
- **Ultimo aggiornamento:** 2026-12-21 17:58 (Europe/Rome).

La cronologia introdotta indica il momento in cui questa registrazione è stata ricostruita e normalizzata; non attribuisce una data retroattiva alle singole prove storiche.

## Baseline storiche

Le seguenti informazioni sono quelle riportate nel documento originario. Dove il documento non indicava una data, la data della prova resta **non specificata nella fonte**.

### Kubuntu

- CONTROL ambiente: 30 OK, 0 avvisi, 0 errori. Data della prova non specificata nella fonte.
- Native Desktop Debug/Release: build e avvio riusciti. Data della prova non specificata nella fonte.
- UI E2E Native Desktop, Android AVD e Web Playwright: superati il 2026-12-21.
- Android AVD prioritario indicato: `Medium_Phone_API_37.0`.

### Windows

- Test Rust: 38 superati; check Native riuscito. Data delle prove non specificata nella fonte.
- CONTROL ambiente: 19 OK, 0 errori, 2 avvisi. Data della prova non specificata nella fonte.

### macOS e iOS

- CONTROL ambiente macOS: superato. Data della prova non specificata nella fonte.
- Native Desktop Debug/Release: eseguiti; la fonte non specifica l'esito dettagliato né la data.
- Build iOS Debug su iPhone reale: riuscita. Data della prova non specificata nella fonte.
- La build iOS riuscita non equivale al collaudo del flusso Google Drive su iOS.

## Criteri operativi conservati

- Registrare nuove baseline soltanto quando aggiungono evidenze o cambiano una decisione operativa.
- Per ogni nuova evidenza indicare target, data/ora, comando o task e risultato osservato.
- Non registrare output estesi, tentativi intermedi o dettagli già conservati nei report pertinenti.
- Non ripetere test superati senza una modifica pertinente o una regressione.
- Non dichiarare PASS senza evidenza.
- Per attività aperte, mantenere la cronologia nel documento canonico del problema o dell'attività, applicando lo standard in [Documentazione e cronologia](../comuni/documentazione-e-cronologia.md).
- Consultare e aggiornare soltanto il target attivo, salvo richiesta esplicita di lavoro trasversale; per le attività trasversali conservare evidenze separate per ciascun target.

## Cronologia di questa registrazione

- **2026-12-21 17:58 — Assistente:** recuperato il contenuto del registro storico dalla cronologia Git e trasferito in questo percorso; preservate le baseline, la provenienza e le date effettivamente presenti nella fonte; marcate come non specificate le date mancanti. Adeguati i riferimenti allo standard e alla struttura documentale correnti.

