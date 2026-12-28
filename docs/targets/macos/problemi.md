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
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** macOS / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** durante Google Drive Native compare una richiesta della password di sistema.
- **Prossimo passo:** acquisire il testo completo del prompt e identificare risorsa/processo; verificare separatamente Keychain e OAuth. Non salvare token in chiaro.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.
