# Documentazione Ciao-GUI

La documentazione è organizzata per ambito, così da consultare soltanto il contesto necessario al lavoro corrente.

## Struttura canonica

| Area | Contenuto |
|---|---|
| [generali/](generali/README.md) | Prodotto, architettura e decisioni valide per l'intero progetto |
| [comuni/](comuni/README.md) | Regole, procedure e strumenti condivisi |
| [targets/](targets/README.md) | Documentazione isolata per Kubuntu, Windows, macOS, Android, iOS e Web |

## Regola di consultazione

Per un'attività su un target consultare, nell'ordine: `generali/`, le sole parti pertinenti di `comuni/` e la cartella del target attivo. Non caricare automaticamente cronologie o risultati degli altri target. Per attività trasversali registrare separatamente esiti ed evidenze di ciascun target.

## Riferimenti operativi correnti

- [Problemi trasversali](comuni/problemi-trasversali.md)
- [Standard documentazione e cronologia](comuni/documentazione-e-cronologia.md)
- [Workspace e percorsi locali](operations/development-workspaces.md)
- [Cronologia incidenti consolidata](operations/incident-history.md)
- [Roadmap](roadmap.md)

## Convenzioni

- Nomi dei file omologhi identici nei diversi target, quando l'argomento è pertinente.
- Nessun file vuoto creato per uniformità.
- Una sola fonte canonica per ogni informazione; gli altri documenti rimandano a essa.
- Documenti brevi, mirati e senza duplicazioni.
- ID nuovi: `GEN`, `COM`, `KUB`, `WIN`, `MAC`, `AND`, `IOS`, `WEB`. Gli ID già assegnati restano invariati.
- Timestamp in formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`.

## Migrazione

La nuova struttura è stata introdotta il 21/12/2026. Gli indici di [generali](generali/README.md), [comuni](comuni/README.md) e dei singoli [target](targets/README.md) mappano le fonti precedenti e le destinazioni previste. I documenti legacy restano disponibili durante la migrazione: contenuti e collegamenti saranno trasferiti e verificati prima di rimuovere o archiviare le vecchie copie.
