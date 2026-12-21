# Documentazione Ciao-GUI

Indice delle guide del progetto. Le root dei cloni locali sono definite soltanto in [Workspace di sviluppo](operations/development-workspaces.md).

## Riferimenti principali

| Documento | Contenuto |
|---|---|
| [Stato del progetto](project-status.md) | Architettura sintetica e copertura verificata |
| [Problemi aperti](operations/known-issues.md) | Riepilogo delle attività operative residue |\n| [Cronologia attività](operations/activity-history.md) | Eventi e timestamp delle attività ancora aperte |\n| [Tracciabilità](operations/documentation-lifecycle.md) | Regole generali per date, cronologie e consolidamento |
| [Roadmap](roadmap.md) | Obiettivi futuri, non problemi correnti |
| [Workspace di sviluppo](operations/development-workspaces.md) | Percorsi locali ufficiali e sincronizzazione Git |

## Architettura e prodotto

- [Panoramica architetturale](architecture/overview.md)
- [Workspace Cargo e dipendenze](architecture/workspace.md)
- [Moduli e responsabilità](architecture/modules.md)
- [Panoramica applicativa](application/README.md)
- [Piattaforme](platforms/README.md)

## Sviluppo

- [Ambienti di sviluppo](development/environments.md)
- [Struttura del progetto](development/project-layout.md)
- [Gestione dei file](development/file-management.md)
- [Visual Studio Code](development/vscode.md)
- [Toolchain e dipendenze](development/toolchains.md)
- [Script](development/scripts.md)
- [Build e avvio](development/build-and-run.md)
- [Artefatti di build](development/build-artifacts.md)
- [Test e verifiche](development/testing.md)
- [Automazione dei test](development/test-automation-plan.md)
- [Layout responsive](development/responsive-layout.md)
- [Traduzioni Slint](development/slint-translations.md)
- [Integrazione Google Drive](development/google-drive-proof-of-concept.md)
- [Ripristino da zero](development/recovery-from-zero.md)

## Operazioni

- [Backup e recupero](operations/backup-and-recovery.md)
- [Troubleshooting](operations/troubleshooting.md)
- [Cronologia incidenti](operations/incident-history.md)
- [Registro operativo sintetico](operations/assistant-work-log.md)

## Decisioni

- [Registro delle decisioni](decisions/decisions.md)

## Regole di manutenzione

- Aggiornare le guide interessate insieme a codice, script, task e configurazioni.
- Mantenere un solo documento canonico per ciascun argomento.
- Non duplicare percorsi, stato dei problemi o risultati dei test.
- Distinguere implementazione, test eseguito e conferma manuale.
- Rimuovere dal registro operativo le voci chiuse; non conservarvi la cronologia dei tentativi.
