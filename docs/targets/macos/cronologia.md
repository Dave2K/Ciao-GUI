# Cronologia macOS

**Ambito:** eventi significativi della fase macOS ancora aperta, con stato ed evidenze verificabili. I dettagli tecnici e gli esiti di test restano nelle guide canoniche [Testing](testing.md) e [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 01:23 | Avvio della diagnostica automatizzata K02 per Google Drive Native | Aggiunto alla PR [#65](https://github.com/Dave2K/Ciao-GUI/pull/65) un test Keychain isolato e un job CI su macOS 15. Il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha raggiunto il probe perché il controllo Rust formatting è fallito prima; corretta la formattazione e avviato il run [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), con job macOS in coda. Nessun risultato Keychain è ancora disponibile. |

**Nota:** il probe usa un valore sentinella fittizio su una VM GitHub-hosted effimera; non esegue OAuth e non riproduce il Keychain personale né il prompt interattivo K02.
