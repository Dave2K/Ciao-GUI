# Documentazione comune

Contiene regole e procedure applicabili a tutti i target. Le istruzioni specifiche di un sistema operativo o di una destinazione mobile/Web appartengono invece alla cartella del target.

## Fonti canoniche

- [Workspace e sincronizzazione Git](workspace-e-sincronizzazione.md) — unica fonte per le root locali e il flusso Git.
- [Documentazione e cronologia](documentazione-e-cronologia.md) — timestamp, ID, eventi e consolidamento.
- [Testing comune](testing.md) — criteri, stati ed evidenze.
- [Problemi trasversali](problemi-trasversali.md) — problemi che coinvolgono più target o non sono attribuibili a uno solo.

## Argomenti da riclassificare

| Documento attuale | Destinazione prevista |
|---|---|
| `development/test-automation-plan.md` | `automazione-test.md` |
| `development/build-artifacts.md` | `artefatti-build.md` |
| `development/file-management.md` | `gestione-file.md` |
| `development/scripts.md` | `script.md` |
| `development/recovery-from-zero.md` | `ripristino.md` |
| `operations/backup-and-recovery.md` | `backup.md` |
| `operations/troubleshooting.md` | `diagnostica.md` |

Le guide attuali che mescolano procedure di più sistemi sono fonti transitorie: i passaggi specifici vanno estratti nei rispettivi target. Non trasformare una procedura specifica in una regola comune soltanto perché compare in un documento condiviso.
