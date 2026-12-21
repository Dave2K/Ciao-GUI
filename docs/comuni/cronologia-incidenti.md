# Cronologia consolidata del progetto

**Ambito:** eventi tecnici conclusi con traccia verificabile in repository, commit, PR o documentazione. Non è una trascrizione delle conversazioni né un registro di ogni tentativo.

| Data | Evento | Correzione / stato | Evidenza |
|---|---|---|---|
| 14 dicembre 2026 | Consolidamento iniziale dell'app multipiattaforma e To Do | Prima integrazione Native/Web e funzionalità To Do | [PR #1](https://github.com/Dave2K/Ciao-GUI/pull/1) |
| 14 dicembre 2026 | Rifinitura del flusso To Do e multipiattaforma | Aggiornamenti To Do integrati in main | [PR #2](https://github.com/Dave2K/Ciao-GUI/pull/2) |
| 15 dicembre 2026 | Modularizzazione progressiva del progetto | Separazione graduale dei moduli applicativi | [PR #3](https://github.com/Dave2K/Ciao-GUI/pull/3) |
| 15 dicembre 2026 | Riorganizzazione di ciao-core | Rifattorizzazione del crate condiviso | [PR #4](https://github.com/Dave2K/Ciao-GUI/pull/4) |
| 16 dicembre 2026 | Autofocus e invio di Indovinello su iOS | Correzione gestione campo input iOS | [PR #6](https://github.com/Dave2K/Ciao-GUI/pull/6) |
| 17 dicembre 2026 | Protezione archivio To Do dopo errori di caricamento | Evita modifiche/salvataggi in stato non valido | [PR #7](https://github.com/Dave2K/Ciao-GUI/pull/7) |
| 17 dicembre 2026 | Dialogo Native riutilizzabile | Componente comune AppDialog | [PR #8](https://github.com/Dave2K/Ciao-GUI/pull/8) |
| 17 dicembre 2026 | Integrazione manuale Google Drive Native | OAuth e trasferimento esplicito su Drive | [PR #9](https://github.com/Dave2K/Ciao-GUI/pull/9) |
| 18 dicembre 2026 | Supporto mobile e Google Drive Web | Android/iOS e backend OAuth Web; verifiche residue separate | [PR #10](https://github.com/Dave2K/Ciao-GUI/pull/10) |
| 18 dicembre 2026 | Allineamento responsive UI Native al riferimento Web | Prima tranche integrata | [PR #11](https://github.com/Dave2K/Ciao-GUI/pull/11) |
| 18 dicembre 2026 | Icona applicazione desktop | Icona condivisa e packaging Linux/Windows/macOS | [PR #12](https://github.com/Dave2K/Ciao-GUI/pull/12) |
| 19 dicembre 2026 | Testi lunghi nei MessageBox Native | Misurazione testo, crescita dialogo e scrolling | [PR #13](https://github.com/Dave2K/Ciao-GUI/pull/13) |

[PR #5](https://github.com/Dave2K/Ciao-GUI/pull/5), relativo alla centralizzazione delle azioni condivise To Do Web, è stato chiuso senza merge e non è indicato come modifica entrata in main.

## Regole

- Aggiungere soltanto eventi conclusi con timestamp e fonte verificabile.
- Separare sintomo, diagnosi dimostrata e ipotesi.
- Registrare correzione con commit/PR e distinguere merge da verifica runtime.
- Non dedurre dai titoli dei commit che una piattaforma sia stata collaudata.
- Le cronologie operative delle attività aperte restano nel target interessato; qui confluiscono dopo il consolidamento.

**Cronologia introdotta:** 2026-12-21 17:29 — archivio trasferito dalla precedente posizione operations.