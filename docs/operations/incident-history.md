# Cronologia consolidata del progetto

**Ambito:** eventi tecnici conclusi per i quali repository, commit, PR o documentazione forniscono una traccia verificabile. Non è una trascrizione delle conversazioni né un registro di ogni tentativo.

## Cronologia documentata

| Data | Evento / sintomo | Correzione o stato | Evidenza |
|---|---|---|---|
| 14 dicembre 2026 | Consolidamento iniziale dell'app multipiattaforma e To Do | Prima integrazione del lavoro Native/Web e delle funzionalità To Do | [PR #1](https://github.com/Dave2K/Ciao-GUI/pull/1) |
| 14 dicembre 2026 | Rifinitura del flusso To Do e multipiattaforma | Aggiornamenti To Do integrati in main | [PR #2](https://github.com/Dave2K/Ciao-GUI/pull/2) |
| 15 dicembre 2026 | Modularizzazione progressiva del progetto | Separazione graduale dei moduli applicativi | [PR #3](https://github.com/Dave2K/Ciao-GUI/pull/3) |
| 15 dicembre 2026 | Riorganizzazione di ciao-core | Rifattorizzazione del crate condiviso di dominio | [PR #4](https://github.com/Dave2K/Ciao-GUI/pull/4) |
| 16 dicembre 2026 | Autofocus e invio di Indovinello su iOS | Correzione integrata per la gestione del campo input iOS | [PR #6](https://github.com/Dave2K/Ciao-GUI/pull/6) |
| 17 dicembre 2026 | Protezione dell'archivio To Do dopo errori di caricamento | Introdotta protezione che impedisce di modificare/salvare l'archivio in stato non valido | [PR #7](https://github.com/Dave2K/Ciao-GUI/pull/7) |
| 17 dicembre 2026 | Dialogo Native riutilizzabile per avvisi, conferme ed errori | Introdotto il componente comune AppDialog | [PR #8](https://github.com/Dave2K/Ciao-GUI/pull/8) |
| 17 dicembre 2026 | Integrazione manuale Google Drive Native per il backup To Do | Integrato il flusso OAuth e trasferimento esplicito su Drive | [PR #9](https://github.com/Dave2K/Ciao-GUI/pull/9) |
| 18 dicembre 2026 | Supporto mobile e Google Drive Web | Integrati i target Android/iOS e il backend OAuth Web; verifiche residue separate per target | [PR #10](https://github.com/Dave2K/Ciao-GUI/pull/10) |
| 18 dicembre 2026 | Allineamento responsive della UI Native al riferimento Web | Prima tranche integrata; matrice degli altri target ancora aperta | [PR #11](https://github.com/Dave2K/Ciao-GUI/pull/11), [guida responsive](../development/responsive-layout.md) |
| 18 dicembre 2026 | Icona applicazione non uniforme/errata sui desktop | Icona condivisa e packaging desktop verificati su Linux, Windows e macOS | [PR #12](https://github.com/Dave2K/Ciao-GUI/pull/12) |
| 19 dicembre 2026 | Testi lunghi nei MessageBox Native non dimensionati in funzione dell'altezza effettiva | Misurazione invisibile del testo, crescita del dialogo e scrolling; verifica grafica sui cinque target Native | [PR #13](https://github.com/Dave2K/Ciao-GUI/pull/13) |

[PR #5](https://github.com/Dave2K/Ciao-GUI/pull/5), relativo alla centralizzazione delle azioni condivise To Do Web, è stato chiuso senza merge: non è indicato come una modifica entrata in main.

## Problemi ancora aperti

Le voci non concluse sono mantenute nei registri isolati per target:
- [Problemi trasversali](../comuni/problemi-trasversali.md)
- [Android](../targets/android/problemi.md)
- [Windows](../targets/windows/problemi.md)
- [macOS](../targets/macos/problemi.md)
- [iOS](../targets/ios/problemi.md)
- [Web](../targets/web/problemi.md)

## Regole di aggiornamento

1. Aggiungere eventi conclusi solo con timestamp e fonte verificabile (output, commit, PR o registrazione).
2. Separare sintomo osservato, diagnosi dimostrata e causa ipotizzata.
3. Registrare la correzione con commit/PR e distinguere merge da verifica runtime.
4. Non dedurre dai titoli dei commit che una piattaforma sia stata collaudata.
5. Le cronologie operative delle attività ancora aperte restano nel target interessato; qui confluiscono soltanto dopo il consolidamento.
