# Documentazione Ciao-GUI

La documentazione è organizzata per ambito, così da consultare soltanto il contesto necessario al lavoro corrente.

## Struttura canonica

| Area | Contenuto |
|---|---|
| [generali/](generali/README.md) | Prodotto, architettura e decisioni valide per l'intero progetto |
| [comuni/](comuni/README.md) | Regole, procedure e strumenti condivisi |
| [targets/](targets/README.md) | Documentazione isolata per Kubuntu, Windows, macOS, Android, iOS e Web |

## Riferimenti principali

- [Stato del progetto](generali/stato-progetto.md)
- [Roadmap](generali/roadmap.md)
- [Workspace e sincronizzazione Git](comuni/workspace-e-sincronizzazione.md)
- [Documentazione e cronologia](comuni/documentazione-e-cronologia.md)
- [Testing comune](comuni/testing.md)
- [Problemi trasversali](comuni/problemi-trasversali.md)
- [Indice target e problemi specifici](targets/README.md)
- [Cronologia incidenti consolidata](comuni/cronologia-incidenti.md)

## Regola di consultazione

Per un'attività su un target consultare soltanto le informazioni generali necessarie, le regole comuni pertinenti e la cartella del target attivo. Non caricare automaticamente cronologie o risultati degli altri target. Per attività trasversali registrare separatamente esiti ed evidenze di ciascun target.

## Convenzioni

- Nomi dei file omologhi identici nei diversi target, quando l'argomento è pertinente.
- Nessun file vuoto creato per uniformità.
- Una sola fonte canonica per ogni informazione; gli altri documenti rimandano a essa.
- Documenti brevi, mirati e senza duplicazioni.
- ID nuovi: `GEN`, `COM`, `KUB`, `WIN`, `MAC`, `AND`, `IOS`, `WEB`. Gli ID già assegnati restano invariati.
- Timestamp in formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`.

## Manutenzione

Quando cambia una procedura, aggiornare la sua fonte canonica e soltanto gli indici o i riferimenti coinvolti. Prima di rimuovere un documento, verificare che contenuto utile e link siano stati migrati.

**Ultimo aggiornamento:** 2026-12-21 17:29.