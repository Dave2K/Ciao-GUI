# Documentazione Ciao-GUI

La documentazione è organizzata per ambito, così da consultare soltanto il contesto necessario al lavoro corrente.

## Struttura canonica

| Area | Contenuto |
|---|---|
| [generali/](generali/README.md) | Prodotto, architettura e decisioni valide per l'intero progetto |
| [comuni/](comuni/README.md) | Regole, procedure e strumenti condivisi |
| [targets/](targets/README.md) | Documentazione isolata per Kubuntu, Windows, macOS, Android, iOS e Web |

## Istruzioni operative dell'assistente

- [Ruolo e procedure operative](assistente/ruolo-e-procedure.md) — da consultare prima della documentazione generale, comune e del target.
- [Archivio delle baseline storiche](assistente/registro-operativo.md) — evidenze storiche recuperate dalla cronologia Git; non è un trace operativo corrente.

## Riferimenti principali

- [Stato del progetto](generali/stato-progetto.md)
- [Trace generale del progetto](generali/trace-generale.md) — unico archivio degli eventi generali consolidati.
- [Roadmap](generali/roadmap.md)
- [Workspace e sincronizzazione Git](comuni/workspace-e-sincronizzazione.md)
- [GitHub Actions e integrazione](comuni/github-actions.md)
- [Documentazione e cronologia](comuni/documentazione-e-cronologia.md)
- [Testing comune](comuni/testing.md)
- [Problemi trasversali](comuni/problemi-trasversali.md)
- [Stato conversione strumenti Python](comuni/stato-strumenti.md)
- [Indice target e problemi specifici](targets/README.md)

## Regola di consultazione e contesto attivo

Quando l'utente dichiara il contesto operativo (per esempio «siamo in Windows»), quel target diventa immediatamente il contesto attivo. Prima di rispondere o proporre attività, consultare automaticamente le informazioni generali necessarie, le guide comuni pertinenti e la documentazione del solo target dichiarato. Non chiedere di ripetere il target finché non viene cambiato.

Le richieste successive sono contestuali al target attivo: per esempio «dammi la lista delle cose da fare» significa elencare soltanto le attività e i problemi del target attivo, includendo le procedure comuni solo quando pertinenti. Escludere problemi, test e attività degli altri target. Ampliare a più target soltanto se l'utente chiede esplicitamente una panoramica trasversale o dichiara un cambio di contesto.

Per attività trasversali consultare separatamente i target coinvolti e registrare esiti ed evidenze distinti per ciascuno. Non caricare automaticamente cronologie o risultati degli altri target.

## Convenzioni

- Nomi dei file omologhi identici nei diversi target, quando l'argomento è pertinente.
- Nessun file vuoto creato per uniformità.
- Una sola fonte canonica per ogni informazione; gli altri documenti rimandano a essa.
- Documenti brevi, mirati e senza duplicazioni.
- ID nuovi: `GEN`, `COM`, `KUB`, `WIN`, `MAC`, `AND`, `IOS`, `WEB`. Gli ID già assegnati restano invariati.
- Timestamp in formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`.

## Manutenzione

Quando cambia una procedura, aggiornare la sua fonte canonica e soltanto gli indici o i riferimenti coinvolti. Prima di rimuovere un documento, verificare che contenuto utile e link siano stati migrati.

**Ultimo aggiornamento:** 2026-12-27 — aggiunto il riferimento alla guida GitHub Actions.
