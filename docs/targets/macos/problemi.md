# Problemi macOS

## MAC-001 — Test repository root fallisce per confronto del path non canonico

- **Creato:** 2026-12-28 (ora non riportata nell'output).
- **Ultimo aggiornamento:** 2026-12-28.
- **Stato:** DA VERIFICARE.
- **Target:** macOS / test unitario dello script di aggiornamento ambiente.
- **Gravità/Priorità:** S3/P2.
- **Problema:** il test `test_repository_root_is_derived_from_script` falliva perché il percorso temporaneo usato dalla fixture era espresso come `/var/folders/...`, mentre `repository_root()` canonicalizza il percorso tramite `Path.resolve()` e passa a Git `/private/var/folders/...`.
- **Diagnosi:** l'implementazione applica intenzionalmente la risoluzione canonica sia al percorso dello script sia alla root restituita da Git. Il test confrontava invece il valore canonico con il percorso non risolto della fixture; il controllo della root Git non era il difetto.
- **Correzione applicata:** nel test `test_repository_root_is_derived_from_script`, la root della fixture viene ora costruita con `Path(temporary).resolve()`. Le asserzioni restano rigorose e confrontano lo stesso percorso canonico; l'implementazione Python non è stata modificata.
- **Prossimo passo:** rieseguire la suite su macOS e verificare che tutti i 20 test passino. Solo dopo l'esito PASS chiudere MAC-001.
- **Cronologia:**
  - 2026-12-28 — due esecuzioni locali riportate dall'utente: entrambe 19/20 PASS; falliva esclusivamente `test_repository_root_is_derived_from_script` per la differenza tra `/var/...` e `/private/var/...`.
  - 2026-12-28 — corretta la fixture del test per usare il percorso temporaneo canonico; verifica locale ancora da eseguire.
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
