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
- [Problemi specifici dei target](targets/README.md#problemi-aperti)
- [Cronologia incidenti consolidata](operations/incident-history.md)

## Regola di consultazione

Per un'attività su un target consultare soltanto le informazioni generali necessarie, le regole comuni pertinenti e la cartella del target attivo. Non caricare automaticamente cronologie o risultati degli altri target. Per attività trasversali registrare separatamente esiti ed evidenze di ciascun target.

## Convenzioni

- Nomi dei file omologhi identici nei diversi target, quando l'argomento è pertinente.
- Nessun file vuoto creato per uniformità.
- Una sola fonte canonica per ogni informazione; gli altri documenti rimandano a essa.
- Documenti brevi, mirati e senza duplicazioni.
- ID nuovi: `GEN`, `COM`, `KUB`, `WIN`, `MAC`, `AND`, `IOS`, `WEB`. Gli ID già assegnati restano invariati.
- Timestamp in formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`.

## Migrazione

La nuova struttura è stata introdotta il 21/12/2026. Architettura, prodotto, decisioni, stato/roadmap, build, toolchain, test e problemi sono già stati riclassificati. Le altre guide operative multipiattaforma (ambiente, script, VS Code, backup/ripristino, diagnostica e integrazioni specialistiche) sono ancora in migrazione. Le vecchie posizioni restano come pagine di compatibilità o fonti transitorie: non eliminarle finché contenuto e collegamenti non sono stati verificati.
