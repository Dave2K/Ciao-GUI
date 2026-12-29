# Cronologia macOS

**Ambito:** eventi significativi della fase macOS ancora aperta, con stato ed evidenze verificabili. I dettagli tecnici e gli esiti di test restano nelle guide canoniche [Testing](testing.md) e [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 01:24 | Diagnostica automatizzata K02 per Google Drive Native | Aggiunto alla PR [#65](https://github.com/Dave2K/Ciao-GUI/pull/65) un test Keychain isolato e un job CI su macOS 15. Il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha eseguito il probe perché `rustfmt` si è fermato; la correzione nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb) ha superato lo step di formattazione nel run [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), ma il job macOS è stato cancellato prima del probe. CI riavviata sulla head aggiornata; esito Keychain non ancora disponibile. |
| 2026-12-29 01:31 | Rinvio del probe K02 | Il commit [`5e541a65`](https://github.com/Dave2K/Ciao-GUI/commit/5e541a65c8358d8b4a260b15230298ceda8204a0) condiziona il job Keychain all'etichetta `run-k02-keychain` sulla PR #65. Il job del run #585 è stato cancellato prima del probe; nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279) il job K02 risulta **SKIPPED** nella CI ordinaria. L'etichetta sarà applicata soltanto come ultimo test della fase macOS. |
| 2026-12-29 (ora non riportata) | Task 30 macOS instradata e verificata a runtime con l'updater Python | La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` invoca `scripts/setup/update-environment-macos.py`; il precedente `.sh` resta legacy. Suite updater **20/20 PASS** e runtime **PASS**: `rustup` e Rust stable aggiornati, `rustc`/Cargo **1.101.0**, Trunk **0.22.3**, verifica finale **28 OK, 0 avvisi, 0 errori**. |
| 2026-12-29 (ora non riportata) | Native Desktop UI E2E esteso a macOS | Il runner usa il build layout macOS e isola i dati del test senza impostare percorsi XDG Linux. Lo step è incluso in `macos-desktop`, nella task VS Code 14 e in un job dedicato su `macos-15`; esito runtime del nuovo job in verifica. |

**Ultimo aggiornamento:** 2026-12-29 — task 30 verificata a runtime; Native Desktop UI E2E esteso a macOS con CI in verifica; probe K02 rinviato all'ultimo passaggio.

**Nota:** il probe usa un valore sentinella fittizio su una VM GitHub-hosted effimera; non esegue OAuth e non riproduce il Keychain personale né il prompt interattivo K02.
