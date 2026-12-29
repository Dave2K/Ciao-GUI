# Cronologia macOS

**Ambito:** eventi significativi della fase macOS ancora aperta, con stato ed evidenze verificabili. I dettagli tecnici e gli esiti di test restano nelle guide canoniche [Testing](testing.md) e [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 01:24 | Diagnostica automatizzata K02 per Google Drive Native | Aggiunto alla PR [#65](https://github.com/Dave2K/Ciao-GUI/pull/65) un test Keychain isolato e un job CI su macOS 15. Il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha eseguito il probe perché `rustfmt` si è fermato; la correzione nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb) ha superato lo step di formattazione nel run [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), ma il job macOS è stato cancellato prima del probe. CI riavviata sulla head aggiornata; esito Keychain non ancora disponibile. |
| 2026-12-29 01:31 | Rinvio del probe K02 | Il commit [`5e541a65`](https://github.com/Dave2K/Ciao-GUI/commit/5e541a65c8358d8b4a260b15230298ceda8204a0) condiziona il job Keychain all'etichetta `run-k02-keychain` sulla PR #65. Il job del run #585 è stato cancellato prima del probe; nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279) il job K02 risulta **SKIPPED** nella CI ordinaria. L'etichetta sarà applicata soltanto come ultimo test della fase macOS. |
| 2026-12-29 (ora non riportata) | Task 30 macOS instradata e verificata a runtime con l'updater Python | La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` invoca `scripts/setup/update-environment-macos.py`; il precedente `.sh` resta legacy. Suite updater **20/20 PASS** e runtime **PASS**: `rustup` e Rust stable aggiornati, `rustc`/Cargo **1.101.0**, Trunk **0.22.3**, verifica finale **28 OK, 0 avvisi, 0 errori**. |
| 2026-12-29 05:13–05:16 | Native Desktop UI E2E macOS superato a runtime | Su host macOS, `python3 scripts/test/test-suite.py --step native-ui-e2e`: **1/1 step PASS**, 0 FAIL/BLOCKED/SKIP. Superati i sette scenari di Indovinello, navigazione e moduli, To Do, completamento/riapertura, persistenza dopo riavvio ed eliminazione persistente di attività e gruppo. Report `build/macos/test-reports/test-suite-native-ui-e2e.json`. La stessa prova è stata superata anche dal job `macOS Native desktop UI E2E` della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`: **success**, 7 scenari PASS, 0 FAIL/BLOCKED/SKIP. |
| 2026-12-29 (ora non riportata) | Integrazione Web browser E2E nel target macOS | Il runner Web condiviso è abilitato su macOS con virtualenv Python 3.14/Playwright/Chromium predisposto dalla task 30; aggiunti lo step al target `macos-desktop`, i test di layout alla discovery host-aware e il job CI `macos-web-e2e` su `macos-15`. Job CI runtime E2E completato con **success** nella run [#663](https://github.com/Dave2K/Ciao-GUI/actions/runs/52505726351), sulla head `d8b1a789`. |


| 2026-12-29 | Updater macOS: configurazione centralizzata e Playwright idempotente | MAC-003 e MAC-004 risolti. La suite host-aware Python su macOS è PASS nel job `macOS Web browser E2E` della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860), sul commit `12c05f0f`; coperti configurazione `project.json`, policy Rust/Xcode/Homebrew e riuso selettivo del virtualenv/pacchetti/browser Playwright. | [Problemi macOS](problemi.md#mac-003), [Testing](testing.md) |
| 2026-12-29 (ora non riportata) | Correzione startup workspace per host | `workspace-startup.py` esegue pulizia AppleDouble solo su macOS e passa a ogni script indice/numero effettivo; output `STEP 1/1` su Linux e `STEP 1/2`, `STEP 2/2` su macOS. Test host-specifici PASS; lo step `Prepare macOS workspace` del job macOS nella run [#663](https://github.com/Dave2K/Ciao-GUI/actions/runs/52505726351) è **success**. |

| 2026-12-29 (ora non riportata) | Provenienza task VS Code | Le task condivise e quelle del workspace macOS mostrano ora il file sorgente nel prefisso della label; aggiornati anche `preLaunchTask` e il validatore. `test_validate_vscode_tasks.py` PASS nella run [#663](https://github.com/Dave2K/Ciao-GUI/actions/runs/52505726351). |







| 2026-12-29 | MAC-005 risolto — task Web macOS su launcher Python | Task VS Code 03/04, test statico dei mapping e test Darwin PASS; job `macOS Web browser E2E` della [run #651](https://github.com/Dave2K/Ciao-GUI/actions/runs/52489883860) **success** sul commit `12c05f0f`, con 15 verifiche browser PASS e riepilogo senza FAIL/BLOCKED/SKIP. Avvio interattivo del menu task non effettuato. | [Problemi macOS](problemi.md#mac-005), [Testing](testing.md) |
| 29 dicembre 2026 | K02: correzione trigger del probe Keychain | Il run #653 ha skipped il job dopo un evento `synchronize` generato dall'aggiunta API della label. Il workflow ora ammette `synchronize` soltanto con `run-k02-keychain` presente; probe ancora da eseguire. | [K02](problemi.md#k02-google-drive-native-macos-richiede-la-password-di-sistema) |

| 29 dicembre 2026 | K02 — probe Keychain isolato completato su GitHub Actions | Run [#660](https://github.com/Dave2K/Ciao-GUI/actions/runs/52501576698), head `eefdd74e`: job macOS 15 arm64 **success**, lettura iniziale `NoEntry`, scrittura/rilettura/cancellazione **OK**, 1 test Rust PASS. La label `run-k02-keychain` è stata rimossa. K02 resta aperto perché il runner effimero non riproduce il prompt sul Keychain personale; il job Native Desktop UI E2E del primo tentativo del run è stato cancellato prima di avviare gli step. Vedi [Problemi K02](problemi.md#k02-google-drive-native-macos-richiede-la-password-di-sistema) e [Testing](testing.md). |
| 2026-12-29 (ora non riportata) | Tracciato il flusso Keychain delle azioni To Do Native | I callback UI di Importa/Esporta chiamano `authorization_required()` prima del worker e questa esegue `get_password()`; il worker ripete la lettura tramite `access_token()`, mentre il flusso OAuth può scrivere o cancellare l'elemento. Nessuna chiamata è ancora identificata come causa del prompt; K02 resta aperto. |

- **2026-12-29 — CI PR #65, run #663, head `d8b1a789`:** suite Python macOS **13/13 gruppi, 282/282 test PASS**; Web browser E2E e Native Desktop UI E2E **success**. Il job K02 è stato **SKIPPED** per il gate opt-in; il probe isolato #660 resta PASS ma non riproduce il Keychain personale.

- **2026-12-29 — K02, analisi statica del backend:** confermata la catena `keyring 4.2.0` → `apple-native-keyring-store 1.0.3` → Keychain legacy; il launcher macOS non applica una firma stabile. Un caso upstream con dipendenze e sintomo analoghi ha risolto con ACL aperto e migrazione degli elementi esistenti. Ipotesi forte da verificare su firma e ACL del Mac; nessuna modifica applicativa applicata perché l'ACL aperto consente a ogni processo dello stesso utente di leggere il token e richiede una decisione esplicita.

**Ultimo aggiornamento:** 2026-12-29 — MAC-003/004/005 risolti con CI #651 e #663; Native Desktop e Web browser E2E PASS. Probe K02 eseguito con PASS nella CI #660; K02 resta aperto perché la prova non riproduce il prompt sul Keychain personale.

**Nota:** il probe usa un valore sentinella fittizio su una VM GitHub-hosted effimera; non esegue OAuth e non riproduce il Keychain personale né il prompt interattivo K02.
