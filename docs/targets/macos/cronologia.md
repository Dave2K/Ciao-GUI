# Cronologia macOS

**Ambito:** eventi significativi della fase macOS ancora aperta, con stato ed evidenze verificabili. I dettagli tecnici e gli esiti di test restano nelle guide canoniche [Testing](testing.md) e [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 01:24 | Diagnostica automatizzata K02 per Google Drive Native | Aggiunto alla PR [#65](https://github.com/Dave2K/Ciao-GUI/pull/65) un test Keychain isolato e un job CI su macOS 15. Il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha eseguito il probe perché `rustfmt` si è fermato; la correzione nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb) ha superato lo step di formattazione nel run [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), ma il job macOS è stato cancellato prima del probe. CI riavviata sulla head aggiornata; esito Keychain non ancora disponibile. |
| 2026-12-29 01:31 | Rinvio del probe K02 | Il commit [`5e541a65`](https://github.com/Dave2K/Ciao-GUI/commit/5e541a65c8358d8b4a260b15230298ceda8204a0) condiziona il job Keychain all'etichetta `run-k02-keychain` sulla PR #65. Il job del run #585 è stato cancellato prima del probe; nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279) il job K02 risulta **SKIPPED** nella CI ordinaria. L'etichetta sarà applicata soltanto come ultimo test della fase macOS. |
| 2026-12-29 (ora non riportata) | Task 30 macOS instradata e verificata a runtime con l'updater Python | La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` invoca `scripts/setup/update-environment-macos.py`; il precedente `.sh` resta legacy. Suite updater **20/20 PASS** e runtime **PASS**: `rustup` e Rust stable aggiornati, `rustc`/Cargo **1.101.0**, Trunk **0.22.3**, verifica finale **28 OK, 0 avvisi, 0 errori**. |
| 2026-12-29 05:13–05:16 | Native Desktop UI E2E macOS superato a runtime | Su host macOS, `python3 scripts/test/test-suite.py --step native-ui-e2e`: **1/1 step PASS**, 0 FAIL/BLOCKED/SKIP. Superati i sette scenari di Indovinello, navigazione e moduli, To Do, completamento/riapertura, persistenza dopo riavvio ed eliminazione persistente di attività e gruppo. Report `build/macos/test-reports/test-suite-native-ui-e2e.json`. Il job GitHub Actions macOS del run [#592](https://github.com/Dave2K/Ciao-GUI/actions/runs/52423286939) è stato cancellato prima di avviare gli step; il risultato locale resta la prova runtime disponibile. |
| 2026-12-29 (ora non riportata) | Integrazione Web browser E2E nel target macOS | Il runner Web condiviso è abilitato su macOS con virtualenv Python 3.14/Playwright/Chromium predisposto dalla task 30; aggiunti lo step al target `macos-desktop`, i test di layout alla discovery host-aware e il job CI `macos-web-e2e` su `macos-15`. Verifica runtime locale ancora da eseguire. |

| 2026-12-29 (ora non riportata) | Audit updater macOS | Registrati MAC-003 (configurazione e policy duplicate) e MAC-004 (preparazione Playwright distruttiva) in [Problemi](problemi.md); origine: revisione statica del commit `cec1acffa799f4402c602726b912aa253f65fbf6`. Correzioni e verifiche ancora da eseguire. |

| 2026-12-29 (ora non riportata) | Correzione startup workspace per host | `workspace-startup.py` esegue pulizia AppleDouble solo su macOS e passa a ogni script indice/numero effettivo; output `STEP 1/1` su Linux e `STEP 1/2`, `STEP 2/2` su macOS. Test host-specifici e job macOS Actions; in verifica CI. |

| 2026-12-29 (ora non riportata) | Provenienza task VS Code | Le task condivise e quelle del workspace macOS mostrano ora il file sorgente nel prefisso della label; aggiornati anche `preLaunchTask` e il validatore. IN VERIFICA CI. |

| 2026-12-29 (ora non riportata) | Centralizzazione updater macOS | Rimosse le liste hard-coded di formule/estensioni e le policy duplicate; updater derivato da `project.json`, MSRV da `Cargo.toml`, CLI `-c FILE` supportata. Correzione MAC-003 in verifica CI. |

| 2026-12-29 (ora non riportata) | Verifica delle formule Homebrew macOS | I controlli Python e OpenSSL usano gli eseguibili risolti con `brew --prefix python` e `brew --prefix openssl@3`, invece di `python3`/`openssl` generici in `PATH`. Test unitario aggiunto; MAC-003 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Diagnostica Rust macOS sul canale configurato | `rustc`, Cargo, `cargo metadata` e inventario target eseguiti con `+<toolchain>`/`--toolchain <toolchain>` dalla configurazione, senza dipendere dal default Rust dell'utente. Test dedicato aggiunto; MAC-003 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Completamento centralizzazione toolchain macOS | Canale Rust derivato da `rustup update <toolchain>` e applicato a verifica, inventario e installazione; Xcode controllato eseguendo `requirements.xcode.validation_command` soltanto quando `required=true`. Aggiunti test unitari specifici; MAC-003 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Playwright macOS idempotente | Il virtualenv dedicato viene riutilizzato se Python base/minimo sono conformi; pip/Playwright sono aggiornati solo se mancanti/obsoleti e i browser soltanto per revisioni mancanti/discordanti. MAC-004 in verifica CI. |

| 2026-12-29 (ora non riportata) | Correzione fixture Playwright macOS | Allineati gli inventari pip del mock allo scenario di ambiente conforme e rimossa l'aspettativa che il test reinstalli Playwright già presente. Nuova CI in verifica. |

| 2026-12-29 (ora non riportata) | Correzione verifica browser/macOS | Evitata una seconda verifica Playwright quando ambiente e browser risultano già conformi; il probe finale viene ripetuto soltanto dopo un'installazione correttiva. Correzione del fallimento unitario MAC-004 osservato in Actions. |

| 2026-12-29 (ora non riportata) | MAC-005 registrato — task Web macOS ancora su Bash | Le task 03/04 usano `with-modern-bash.sh` e `run-webOS-macos.sh` benché `run-webOS.py` supporti già Darwin e il build layout macOS da `project.json`. Registrato MAC-005; correzione e verifica host-aware/CI ancora da eseguire. | [Problemi macOS](problemi.md#mac-005), [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65) |

| 2026-12-29 (ora non riportata) | MAC-005 — task Web Debug/Release migrate al launcher Python | Le override macOS in `.vscode/tasks.json` invocano `run-webOS.py`; aggiunte asserzioni host Darwin per build layout/log/Trunk e test statico task VS Code. Shell macOS mantenuto come riferimento legacy non invocato. CI macOS Web in verifica. | [Problemi macOS](problemi.md#mac-005), [PR #65](https://github.com/Dave2K/Ciao-GUI/pull/65) |

**Ultimo aggiornamento:** 2026-12-29 — task 03/04 Web macOS migrate al launcher Python; suite host-aware e browser E2E in verifica CI; probe K02 rinviato all'ultimo passaggio.

**Nota:** il probe usa un valore sentinella fittizio su una VM GitHub-hosted effimera; non esegue OAuth e non riproduce il Keychain personale né il prompt interattivo K02.
