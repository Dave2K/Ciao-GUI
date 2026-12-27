# Documentazione generale

Contiene informazioni valide per l'intero progetto, indipendenti dall'host o dal target su cui si sta lavorando. **Generali** indica quindi l'ambito di validità all'interno di questa istanza, non implica che ogni documento sia astratto o riutilizzabile da altri progetti.

## Fonti canoniche

- [Applicazione](applicazione.md) — funzionalità, dominio, persistenza e invarianti.
- [Architettura](architettura.md) — livelli, confini e flussi.
- [Moduli](moduli.md) — responsabilità dei crate e componenti UI.
- [Workspace Cargo](workspace-cargo.md) — package e dipendenze.
- [Configurazione astratta del progetto](configurazione-progetto.md) — modello concettuale e contratto dati v2, inclusa la configurazione operativa condivisa, indipendenti dall'identità dell'istanza.
- [Mappatura del progetto](mappatura-progetto.md) — applicazione del modello all'istanza corrente; la configurazione effettiva è in [`project.json`](../../project.json).
- [Decisioni](decisioni.md) — scelte architetturali e operative generali.
- [Stato del progetto](stato-progetto.md) — fotografia sintetica delle funzionalità e delle evidenze.
- [Trace generale](trace-generale.md) — unico registro degli eventi generali consolidati e verificabili.
- [Roadmap](roadmap.md) — obiettivi futuri.
- [Piano di modularizzazione Cloud](piano-modularizzazione-cloud.md) — proposta tecnica per i provider Google Drive.

## Regola

Questi documenti descrivono il progetto complessivo. Non inserirvi procedure specifiche di Kubuntu, Windows, macOS, Android, iOS o Web: collocarle nel relativo target. I dettagli comuni a tutte le piattaforme appartengono a [comuni](../comuni/README.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — fonti architetturali e di prodotto riclassificate nella cartella generale.
- **Ultimo aggiornamento:** 2026-12-27 — separati il modello astratto v2 e la mappatura concreta dell'istanza.
