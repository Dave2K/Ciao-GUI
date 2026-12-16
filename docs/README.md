# Documentazione Ciao-GUI

La documentazione è la memoria tecnica persistente del **Progetto ZERO**. Prima di riprendere un'attività, consultare le pagine pertinenti e verificare lo stato reale del repository.

| Documento | Contenuto |
|---|---|
| [START-HERE](START-HERE.md) | Procedura per riprendere il progetto da zero e regole di lavoro. |
| [Architettura](architecture.md) | Workspace, responsabilità dei crate, flussi e principi. |
| [Setup](setup/README.md) | Indice installazione e prerequisiti per ogni piattaforma. |
| [Build e CI locale](testing/local-ci.md) | Comandi ripetibili, test, build per target e directory output. |
| [Decisioni](decisions/README.md) | Scelte tecniche, motivazioni e alternative escluse. |
| [Problemi noti](troubleshooting/README.md) | Sintomi, diagnosi, workaround, stato e cosa non ripetere. |

## Regole di manutenzione

- Aggiornare la documentazione nello stesso cambiamento che introduce una nuova procedura o una decisione.
- Registrare data/versione per requisiti che possono cambiare.
- Non presentare ipotesi come cause certe.
- Ogni problema deve indicare sintomo, ambiente, causa (se dimostrata), workaround, stato e verifica successiva.
- Non duplicare istruzioni: mantenere una pagina canonica e collegarla dagli altri documenti.
- Non inserire segreti, token, password, certificati o dati personali.
- Prima di dichiarare una procedura verificata, eseguirla nell'ambiente indicato e registrarne l'esito.
