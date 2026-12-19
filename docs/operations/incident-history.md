# Cronologia del progetto, degli incidenti e delle correzioni

**Ambito:** eventi tecnici e correzioni per i quali repository, commit, PR o registro problemi forniscono una traccia verificabile. Non è una trascrizione di tutte le conversazioni né un registro esaustivo di ogni errore sperimentale.

## Cronologia documentata

| Data | Evento / sintomo | Correzione o stato | Evidenza |
|---|---|---|---|
| 14 dicembre 2026 | Consolidamento iniziale dell'app multipiattaforma e To Do | Prima integrazione del lavoro Native/Web e delle funzionalità To Do nel repository principale | [PR #1](https://github.com/Dave2K/Ciao-GUI/pull/1) |
| 14 dicembre 2026 | Rifinitura del flusso To Do e multipiattaforma | Aggiornamenti To Do integrati in main | [PR #2](https://github.com/Dave2K/Ciao-GUI/pull/2) |
| 15 dicembre 2026 | Modularizzazione progressiva del progetto | Separazione graduale dei moduli applicativi | [PR #3](https://github.com/Dave2K/Ciao-GUI/pull/3) |
| 15 dicembre 2026 | Riorganizzazione di ciao-core | Rifattorizzazione del crate condiviso di dominio | [PR #4](https://github.com/Dave2K/Ciao-GUI/pull/4) |
| 16 dicembre 2026 | Autofocus e invio di Indovinello su iOS | Correzione integrata per la gestione del campo input iOS | [PR #6](https://github.com/Dave2K/Ciao-GUI/pull/6) |
| 17 dicembre 2026 | Protezione dell'archivio To Do dopo errori di caricamento | Introdotta protezione che impedisce di modificare/salvare l'archivio in stato non valido | [PR #7](https://github.com/Dave2K/Ciao-GUI/pull/7) |
| 17 dicembre 2026 | Dialogo Native riutilizzabile per avvisi, conferme ed errori | Introdotto il componente comune AppDialog | [PR #8](https://github.com/Dave2K/Ciao-GUI/pull/8) |
| 17 dicembre 2026 | Integrazione manuale Google Drive Native per il backup To Do | Integrato il flusso OAuth e trasferimento esplicito su Drive; restano anomalie di piattaforma e verifiche funzionali elencate nel registro operativo | [PR #9](https://github.com/Dave2K/Ciao-GUI/pull/9) |
| 18 dicembre 2026 | Supporto mobile e Google Drive Web | Integrati i target Android/iOS e il backend OAuth Web; le verifiche di completamento restano differenziate per target e sono elencate nel registro operativo | [PR #10](https://github.com/Dave2K/Ciao-GUI/pull/10) |
| 18 dicembre 2026 | Allineamento responsive della UI Native al riferimento Web | Prima tranche integrata; build iOS Release e prova specifica su iPhone registrate; matrice altri target ancora aperta | [PR #11](https://github.com/Dave2K/Ciao-GUI/pull/11), [guida responsive](../development/responsive-layout.md) |
| 18 dicembre 2026 | Icona applicazione non uniforme/errata sui desktop | Icona condivisa e packaging desktop verificati su Linux, Windows e macOS | [PR #12](https://github.com/Dave2K/Ciao-GUI/pull/12) |
| 19 dicembre 2026 | Testi lunghi nei MessageBox Native non dimensionati in funzione dell'altezza effettiva | Misurazione invisibile del testo, crescita del dialogo e scrolling; verifica grafica su Linux, Windows, macOS, iOS e Android completata | [PR #13](https://github.com/Dave2K/Ciao-GUI/pull/13) |

[PR #5](https://github.com/Dave2K/Ciao-GUI/pull/5), relativo alla centralizzazione delle azioni condivise To Do Web, è stato chiuso senza merge: non è indicato come una modifica entrata in main. La tabella registra i merge e le correzioni effettivamente integrati.

## Incidenti e anomalie ancora aperti

I casi seguenti sono mantenuti nel registro operativo, che contiene sintomo, ambito, evidenze e verifiche necessarie. Non duplicare qui la diagnosi in corso.

- [Google Drive Native macOS: richiesta password del sistema](known-issues.md): osservata in Debug e Release; la causa non è identificata.
- [Helper OAuth Desktop Windows: errore ACL](known-issues.md): osservato errore Set-Acl relativo a SeSecurityPrivilege; collaudo ACL da ripetere.
- [Scrollbar To Do su iPhone](known-issues.md): anomalia riprodotta con due gruppi.
- [Gestione centralizzata degli errori Native e logging](known-issues.md): percorso di segnalazione non ancora uniforme e verificato end-to-end.
- [Google Drive Web su Kubuntu](known-issues.md): build e prova end-to-end ancora da completare.
- [Errori Web e dialoghi modali](known-issues.md): componente modale da progettare/implementare.

## Regole di aggiornamento

1. Aggiungere un evento solo quando esiste una data e una fonte verificabile (output, commit, PR, issue o registrazione in documentazione).
2. Separare sempre sintomo osservato, diagnosi dimostrata e causa ipotizzata.
3. Registrare la correzione con commit o PR e distinguere la merge dalla verifica runtime.
4. Lasciare nel registro problemi le attività non concluse.
5. Non dedurre dai titoli dei commit che una piattaforma sia stata collaudata.
