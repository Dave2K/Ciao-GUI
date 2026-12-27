# Trace generale del progetto

**Ambito:** eventi consolidati che riguardano il progetto nel suo complesso e dispongono di un'evidenza verificabile. Non è un diario delle attività, né sostituisce le evidenze dei singoli target o gli inventari dedicati agli strumenti.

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
| 26 dicembre 2026 | Ripristino di `main` come branch operativo | `main` è il branch ordinario; `da-sistemare` è riservato a richieste esplicite | [PR #24](https://github.com/Dave2K/Ciao-GUI/pull/24), direttive in [ruolo-e-procedure.md](../assistente/ruolo-e-procedure.md) |
| 26 dicembre 2026 | Standard comune di messaggistica test | Output essenziale predefinito e diagnostica completa con `--verbose`; esiti e report restano invariati | Commit [cc0f8d23](https://github.com/Dave2K/Ciao-GUI/commit/cc0f8d23f6a46a346f141e6313c7f59383b03df9) |
| 26 dicembre 2026 | Discovery trasversale test Python e policy conversione multipiattaforma | Target `python-unit-tests` per tutte le suite unitarie censite; conversioni future Windows/macOS/iOS adottano output essenziale/verboso; script legacy non convertiti singolarmente | Commit [2cb78867](https://github.com/Dave2K/Ciao-GUI/commit/2cb78867555200186cfc9b0540880badb8954f73) |
| 27 dicembre 2026 | Introduzione della CI GitHub Actions iniziale | Workflow `CI` attivo sulle PR verso `main` e sui push su `main`; validazione configurazione e suite Python superate prima dell'integrazione | [PR #26](https://github.com/Dave2K/Ciao-GUI/pull/26), [workflow CI](../../.github/workflows/ci.yml) |

[PR #5](https://github.com/Dave2K/Ciao-GUI/pull/5), relativo alla centralizzazione delle azioni condivise To Do Web, è stato chiuso senza merge e non è indicato come modifica entrata in main.

## Regole

- Aggiungere soltanto eventi generali conclusi con timestamp e fonte verificabile.
- Separare sintomo, diagnosi dimostrata e ipotesi.
- Distinguere integrazione Git da verifica runtime.
- Non dedurre dai titoli dei commit che una piattaforma sia stata collaudata.
- Gli esiti di test per host/target restano nei rispettivi documenti `testing.md`.
- Gli stati e i trace dedicati agli strumenti restano nella loro documentazione canonica.

**Ultimo aggiornamento:** 2026-12-27.
