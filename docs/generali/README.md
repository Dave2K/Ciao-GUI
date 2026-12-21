# Documentazione generale

Contiene soltanto informazioni valide per l'intero progetto, indipendenti dall'host o dal target su cui si sta lavorando.

## Argomenti

- **Prodotto e dominio:** funzionalità, modelli e invarianti applicativi.
- **Architettura:** livelli, package, moduli e dipendenze condivise.
- **Decisioni:** scelte architetturali e operative trasversali.
- **Stato e roadmap:** sintesi del progetto e obiettivi futuri.

## Fonti esistenti da riclassificare

| Documento attuale | Destinazione prevista |
|---|---|
| `application/README.md` | `applicazione.md` |
| `architecture/overview.md` | `architettura.md` |
| `architecture/modules.md` | `moduli.md` |
| `architecture/workspace.md` | `workspace-cargo.md` |
| `architecture/cloud-modularization-plan.md` | `piano-modularizzazione-cloud.md` |
| `decisions/decisions.md` | `decisioni.md` |
| `project-status.md` | `stato-progetto.md` |
| `roadmap.md` | `roadmap.md` |

Durante la migrazione i documenti originali restano disponibili e sono la fonte dei dettagli non ancora trasferiti. Evitare di duplicare qui contenuti già presenti: ogni nuova pagina deve diventare la fonte canonica dell'argomento.
