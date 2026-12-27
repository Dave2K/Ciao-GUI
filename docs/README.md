# Documentazione Ciao-GUI

La documentazione è organizzata per ambito, così da consultare soltanto il contesto necessario al lavoro corrente. La distinzione tra documentazione astratta e documentazione specifica dell'istanza è trasversale alle directory: non coincide con la distinzione tra documentazione generale, comune e target.

## Struttura canonica

| Area | Contenuto |
|---|---|
| [generali/](generali/README.md) | Prodotto, architettura e decisioni valide per l'intero progetto |
| [comuni/](comuni/README.md) | Regole, procedure e strumenti condivisi |
| [targets/](targets/README.md) | Documentazione isolata per Kubuntu, Windows, macOS, Android, iOS e Web |

## Istruzioni operative dell'assistente

- [Direttive astratte di comportamento](assistente/comportamento.md) — principi indipendenti dall'identità dell'istanza.
- [Ruolo e procedure operative](assistente/ruolo-e-procedure.md) — applicazione delle direttive al repository corrente; da consultare prima della documentazione generale, comune e del target.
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

## Livelli di astrazione

- **Direttive astratte riutilizzabili:** definiscono principi e regole indipendenti dall'identità di un progetto. Possono richiamare nomi canonici di file e percorsi relativi standard, anche della documentazione operativa che definiscono; per i valori variabili usano segnaposto. Non contengono nomi concreti di progetti o repository, package, percorsi locali, host effettivi, configurazioni o risultati propri di una singola istanza.
- **Modelli e standard documentali:** definiscono strutture, entità, contratti, nomi canonici e criteri che possono essere applicati a più istanze. I riferimenti ai file standard sono ammessi se relativi e indipendenti dall'identità dell'istanza.
- **Documentazione specifica dell'istanza:** descrive il progetto reale, le sue scelte, repository, package, tecnologie effettive, host e target, percorsi, procedure, configurazioni ed evidenze. Può usare nomi e identificativi concreti.
- **Documentazione generale del progetto:** significa valida per l'intero progetto, non necessariamente astratta o riutilizzabile. Per esempio architettura, moduli, stato e trace descrivono l'istanza concreta anche se non sono legati a un singolo target.
- **Documentazione comune e dei target:** è specifica dell'istanza; la prima raccoglie procedure condivise, la seconda procedure e prove del singolo target.

La presenza di un nome di file nella documentazione astratta non costituisce di per sé una violazione: conta se il nome è parte dello standard documentale oppure identifica un dettaglio concreto dell'istanza.

## Convenzioni

- Nomi dei file omologhi identici nei diversi target, quando l'argomento è pertinente.
- Nessun file vuoto creato per uniformità.
- Una sola fonte canonica per ogni informazione; gli altri documenti rimandano a essa.
- Documenti brevi, mirati e senza duplicazioni.
- ID nuovi: `GEN`, `COM`, `KUB`, `WIN`, `MAC`, `AND`, `IOS`, `WEB`. Gli ID già assegnati restano invariati.
- Timestamp in formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`.

## Manutenzione

Quando cambia una procedura, aggiornare la sua fonte canonica e soltanto gli indici o i riferimenti coinvolti. Prima di rimuovere un documento, verificare che contenuto utile e link siano stati migrati.

**Ultimo aggiornamento:** 2026-12-27 — formalizzata la distinzione tra livelli astratti, standard e documentazione specifica dell'istanza.
