# Problemi macOS

## MAC-001 — Test repository root fallisce per confronto del path non canonico

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28 (ora non riportata nell'output).
- **Stato:** DA SISTEMARE.
- **Target:** macOS / test unitario dello script di aggiornamento ambiente.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test test_repository_root_is_derived_from_script fallisce in due esecuzioni consecutive della suite scripts/setup/tests/test_update_environment_macos.py. In entrambi i casi risultano 20 test eseguiti, 19 PASS e 1 FAIL. Il mock si aspetta str(root) con prefisso /var/folders/..., ma repository_root() passa a Git str(root) dopo Path(script_file).resolve(), che su questo host restituisce il percorso canonico /private/var/folders/....
- **Diagnosi:** l'evidenza mostra una discrepanza nell'aspettativa testuale del mock rispetto al path canonico passato dall'implementazione. Non è ancora stata applicata una correzione; prima di scegliere la modifica va mantenuto il requisito di confronto della root Git e corretto il test affinché verifichi il percorso canonico atteso, senza indebolire il controllo.
- **Prossimo passo:** aggiornare l'aspettativa del mock in test_repository_root_is_derived_from_script per confrontare root.resolve() (sia nell'argomento -C, sia nel risultato atteso), quindi rieseguire la suite e registrare il nuovo esito.
- **Cronologia:**
  - 2026-12-28 — due esecuzioni locali riportate dall'utente: entrambe 19/20 PASS; fallisce esclusivamente test_repository_root_is_derived_from_script per differenza tra /var/... e /private/var/.... L'ora non è presente nell'output.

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
