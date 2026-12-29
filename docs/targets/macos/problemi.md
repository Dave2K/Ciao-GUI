# Problemi macOS

## MAC-001 — Test repository root: fixture temporanea non canonica

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28.
- **Stato:** RISOLTO.
- **Target:** macOS / test unitario dello script di aggiornamento ambiente.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test `test_repository_root_is_derived_from_script` confrontava il percorso canonico passato a Git (`/private/var/folders/...`) con il percorso non risolto della fixture (`/var/folders/...`).
- **Diagnosi:** `repository_root()` canonicalizza correttamente il percorso dello script con `Path.resolve()`; il difetto era nell'aspettativa testuale della fixture, non nel controllo della root Git.
- **Correzione:** la root temporanea della fixture viene costruita con `Path(temporary).resolve()`. Le asserzioni del test restano invariate; l'implementazione Python non è stata modificata.
- **Verifica:** il 28/12/2026, dopo il pull del commit `c8f7a261`, la suite `python3 scripts/setup/tests/test_update_environment_macos.py -v` ha eseguito 20 test con **20 PASS e 0 FAIL** (`Ran 20 tests in 0.015s`, `OK`).
- **Cronologia:**
  - 2026-12-28 — due esecuzioni iniziali: 19/20 PASS; falliva esclusivamente `test_repository_root_is_derived_from_script` per la differenza tra `/var/...` e `/private/var/...`.
  - 2026-12-28 — fixture corretta; esecuzione successiva al pull: 20/20 PASS. Problema chiuso.

## MAC-002 — Test repository root: fixture temporanea non canonica

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28.
- **Stato:** RISOLTO.
- **Target:** macOS / test unitario del launcher Native desktop.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test `test_repository_root` confrontava il percorso temporaneo non canonico `/var/folders/...` con il percorso canonico `/private/var/folders/...` restituito da `repository_root()`.
- **Diagnosi:** l'implementazione usa correttamente `Path.resolve()`; la divergenza era nel fixture del test, che non canonicalizzava la directory temporanea.
- **Correzione:** il fixture costruisce la root con `Path(self.temp.name).resolve()`. L'implementazione `scripts/run/run-macOS.py` non è stata modificata.
- **Verifica:** dopo il pull del commit `8af75de4`, il 28/12/2026 la suite `python3 scripts/run/tests/test_run_macos.py -v` ha concluso **19/19 PASS, 0 FAIL** (`Ran 19 tests in 0.056s`, `OK`).
- **Cronologia:** la prima esecuzione, precedente al pull della correzione, aveva 18/19 PASS; la riesecuzione sul codice aggiornato ha superato tutti i test.

## K02 — Google Drive Native macOS richiede la password di sistema

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-29.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** macOS / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** durante Google Drive Native compare una richiesta della password di sistema. Il testo completo del prompt e il processo/risorsa che lo provoca non sono ancora stati acquisiti.
- **Punto del codice da isolare:** il flusso desktop crea l'elemento tramite `token_entry()` (`keyring::Entry::new`) e usa `get_password()`, `set_password()` e `delete_credential()` sul servizio `com.dave2k.Ciao-GUI` e account `google-drive-refresh-token`. Il codice distingue l'assenza dell'elemento (`KeyringError::NoEntry`) dagli altri errori del portachiavi. Questo individua il confine Keychain da diagnosticare, ma non dimostra ancora quale chiamata generi il prompt osservato.
- **Diagnostica automatizzata predisposta e rinviata:** `macos_google_drive_keychain_roundtrip` è un test Rust esplicitamente `#[ignore]`. Il job GitHub Actions `macOS Google Drive Keychain diagnostic` su `macos-15` viene avviato soltanto quando alla PR #65 viene aggiunta l'etichetta `run-k02-keychain`; le esecuzioni ordinarie non lo eseguono. Il probe controlla su una VM effimera l'assenza iniziale dell'elemento, la scrittura di un valore sentinella fittizio, la rilettura e la cancellazione; si arresta se l'elemento è già presente. Non avvia Ciao-GUI, non esegue OAuth e non usa credenziali Google reali. L'etichetta sarà applicata soltanto come ultimo test della fase.
- **Esito della CI:** il run [#582](https://github.com/Dave2K/Ciao-GUI/actions/runs/52415948952) non ha eseguito il probe: il controllo Linux `rustfmt` ha rilevato una differenza di formattazione nel test; il job macOS è stato cancellato prima dell'esecuzione. La formattazione è stata corretta nel commit [2a95f26](https://github.com/Dave2K/Ciao-GUI/commit/2a95f26eaf8fd1d0cfe848d1a57c8f4d37ab34fb). Nel run successivo [#583](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416368375), lo step `rustfmt` è PASS, ma il job macOS è stato cancellato in seguito all'aggiornamento della head PR prima di eseguire il probe. Nessun risultato Keychain è ancora disponibile; la CI è stata riavviata sulla head aggiornata. Nel run [#585](https://github.com/Dave2K/Ciao-GUI/actions/runs/52416635273) il job Keychain è stato cancellato prima del probe in seguito al successivo aggiornamento della head. La modifica di gating è verificata nel run [#586](https://github.com/Dave2K/Ciao-GUI/actions/runs/52417509279): sulla head `5e541a65`, il job Keychain risulta **SKIPPED** nella CI ordinaria; gli altri job continuano. Il probe non è stato eseguito.
- **Limite della prova:** anche un round-trip PASS dimostrerebbe soltanto che il runner macOS effimero riesce a effettuare quelle operazioni Keychain con un elemento nuovo. Non riproduce le autorizzazioni, gli elementi preesistenti, la sessione utente o il prompt della macchina macOS usata per Ciao-GUI; non chiude K02.
- **Prossimo passo:** completare prima le altre attività macOS. Soltanto alla fine applicare l'etichetta `run-k02-keychain` alla PR #65 e acquisire risultato e log del job. Mantenere separata la verifica Keychain dalla verifica OAuth e dall'identificazione del prompt reale. Non salvare token in chiaro.
- **Cronologia:**
  - 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
  - 2026-12-29 01:24 — aggiunto un probe Keychain isolato su GitHub Actions macOS; il primo tentativo si è fermato su `rustfmt`; la correzione ha superato lo step di formattazione nel run #583, ma il job macOS è stato cancellato prima del probe. Esito Keychain ancora non disponibile.
