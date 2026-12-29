# Cronologia Linux

**Ambito:** problemi e correzioni dell'updater Linux e degli strumenti condivisi quando hanno un impatto verificato sul target Linux. Le evidenze di test restano in [Testing](testing.md), i problemi aperti in [Problemi](problemi.md).

| Data e ora (Europe/Rome) | Evento | Stato / evidenza |
|---|---|---|
| 2026-12-29 (ora non riportata) | Integrazione test Android nelle task VS Code Linux | Aggiunte le task condivise 16 (`--target android`) e 17 (`--target android-tools`) alla task aggregata 10; le task 05/06 restano esclusivamente RUN. Sugli host non Linux i target sono registrati come SKIP. Verifica automatica tramite test del runner e validatore VS Code, CI PR #65 in corso. |
| 2026-12-29 14:20 | Terminale condiviso per la task aggregata VS Code 10 | Gli override Linux delle sei dipendenze eseguono in sequenza nello stesso pannello (`panel: shared`) senza cancellare l'output (`clear: false`); il validatore controlla anche la presentazione negli override host-specifici. Verifica automatica in CI sulla PR #65. |
| 2026-12-29 (ora non riportata) | Audit e correzione updater Linux | LIN-001 **RISOLTO**: APT usa `common.modules.apt.update_command` e i pacchetti dei soli moduli selezionati; VS Code è aggiornato soltanto con `install --only-upgrade code`, senza upgrade globale. Rustup/Rust, VS Code e Playwright consumano le operazioni configurate. **86/86 test PASS** e runtime desktop/Web con controllo finale `--check-only` PASS nella [CI PR #658](https://github.com/Dave2K/Ciao-GUI/actions/runs/52496284768), head `1025afc394e687fd8d6fac25eb2a936795c9beef`. |

| 2026-12-29 (ora non riportata) | Correzione startup workspace per host | Su Linux il coordinatore esegue soltanto `setup-build.py`, mostra `STEP 1/1` e non avvia la pulizia AppleDouble macOS; numerazione passata via ambiente e test host-specifici. In verifica CI. |

| 2026-12-29 (ora non riportata) | Output test e label VS Code Linux | Il runner mostra per default soltanto `PASS/FAIL/BLOCKED`, con dettagli solo per esiti negativi; `--verbose` abilita l'output completo. Le label condivise non mostrano `.vscode/tasks.json` e quelle Linux-specifiche usano `[WS]`. Verifica CI in corso. |

| 2026-12-29 (ora non riportata) | Idempotenza Playwright Linux | Virtualenv riutilizzato se conforme; pip/Playwright aggiornati soltanto quando mancanti/obsoleti; install-deps/browser eseguiti soltanto se revisioni non conformi. Verifica Actions in attesa. |

| 2026-12-29 (ora non riportata) | Correzione mock updater | Il test Rust ora modella l'inventario componenti/target e l'installazione di quelli mancanti; il formato dpkg-query usa il token `-f=` in un unico argomento. Nuova CI in verifica. |

| 2026-12-29 (ora non riportata) | Correzione aspettativa test Playwright Linux | L'asserzione del comando pip usa ora il percorso relativo dichiarato in `install_commands`, non il path assoluto della fixture temporanea; nessuna modifica al comando di produzione. |
| 2026-12-29 (ora non riportata) | Allineamento fallback componenti Rust | La diagnostica applica lo stesso fallback `components` → `update.components` → `items` dell'aggiornamento; test usa la struttura effettiva del manifest (`update.command` più `items`). |
| 2026-12-29 (ora non riportata) | Diagnostica Rust Linux sul canale configurato | `rustc`, Cargo, `cargo metadata` e controlli MSRV eseguiti con `+<toolchain>` dichiarata; test con canale `beta` aggiornati. LIN-006 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Diagnostica Rust Linux configurabile | `check_rust()` usa il canale e i componenti di `common.components.rust`; inventario componenti/target verificato sullo stesso canale usato da `update_rust()`. Test aggiunti; LIN-006 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Centralizzazione requisito Python updater Linux | Python minimo 3.11 dichiarato in `common.executables.python.minimum_version`; controllo runtime basato sul valore configurato, import `tomllib` degradato a diagnostica. Test dedicati aggiunti; LIN-005 in verifica CI. |
| 2026-12-29 (ora non riportata) | Centralizzazione requisito JDK Android Linux | Il minimo JDK 17 è dichiarato in `project.json` (`android.sdk.jdk.minimum_major_version`) e consumato dal controllo Java/Javac; aggiunti test sul valore configurato e sulla coerenza delle versioni. LIN-004 in verifica Actions. |
| 2026-12-29 (ora non riportata) | Centralizzazione del pacchetto GPG Linux | Il pacchetto Debian richiesto per convertire la chiave Microsoft è ora dichiarato in `project.json` come `vscode.repository.gpg_package`; updater e test consumano il valore configurato, senza il nome `gpg` hardcoded nell'installazione APT. In verifica CI. |
| 2026-12-29 (ora non riportata) | Allineamento aspettativa test Rust Linux | Il run Actions [#52459338165](https://github.com/Dave2K/Ciao-GUI/actions/runs/52459338165) ha rilevato che il test si aspettava un unico argomento `update stable`, mentre `shlex.split` restituisce `update` e `stable` separati. Corretta l'aspettativa del test; nessuna modifica al dispatcher configurato. Nuova CI richiesta. |

| 2026-12-29 (ora non riportata) | Correzione parsing inventario pip Playwright | Il log Actions [run #641](https://github.com/Dave2K/Ciao-GUI/actions/runs/52464804185) ha dimostrato che stderr di pip veniva unito al JSON su stdout. Aggiunta cattura separata stderr e test di regressione. Il job Linux updater latest-stable della [run #644](https://github.com/Dave2K/Ciao-GUI/actions/runs/52485686005) è **PASS**, con 82/82 test updater; LIN-002 chiuso. |

**Ultimo aggiornamento:** 2026-12-29 (ora non riportata) — integrate le suite Android nelle task VS Code 16/17 e nella task aggregata 10; configurata la presentazione terminale condivisa per le dipendenze Linux; verifica CI in corso. LIN-001 risolto con 86/86 test e runtime desktop/Web PASS nella CI #658; LIN-002 resta risolto sulla baseline documentata in #644.
