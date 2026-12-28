# Regole comuni di testing

Questa guida definisce il metodo e i criteri comuni. I comandi e gli esiti di ciascuna piattaforma sono nei documenti `testing.md` del relativo target.

## Principi

- Scegliere prima il target applicativo, poi l'host compatibile.
- Usare `--step <nome>` per una verifica circoscritta; `--target <nome>` esegue l'intero gruppo del target e può ripetere prove già superate.
- I test dei crate condivisi non certificano la UI o il runtime di ogni piattaforma.
- Un PASS vale soltanto per host, target, ambiente, versione e scenario effettivamente provati.
- Non ripetere prove già verificate senza una modifica pertinente.
- Registrare test automatici, build, avvio e conferme manuali come eventi distinti.
- I report sono separati per host sotto `build/<host>/test-reports/`.
- Eseguire prima i controlli automatizzabili sui runner GitHub compatibili; richiedere all'utente soltanto le prove che dipendono da risorse o interazioni non disponibili su tali runner.
- Usare una verifica locale progressiva: controlli rapidi e mirati dopo una modifica circoscritta; suite pertinente dopo un insieme coerente di modifiche; CI locale completa dopo una modifica sostanziale o prima della consegna quando serve una verifica complessiva.
- La CI locale accelera il feedback e sfrutta l'ambiente disponibile, ma non sostituisce la CI GitHub indipendente né le prove specifiche dell'host.
- Un commit coerente può essere creato dopo revisione e controlli locali pertinenti senza attendere le Actions; la CI remota resta il gate per il merge.

## Stati

Per una voce nel registro problemi usare:
- **DA SISTEMARE:** correzione necessaria.
- **DA VERIFICARE:** mancano prove sufficienti; il difetto non è confermato.
- **TESTATO:** test pertinente superato; manca una conferma manuale richiesta.
- **TESTATO E VERIFICATO:** test e conferma manuale completati sul target.
- **SOSPESO:** non riprendere senza nuova indicazione.

**VERIFICATO** è un esito di controllo, non uno stato di problema: significa che il controllo non ha rilevato anomalie e non è stata necessaria una correzione. Non sostituisce TESTATO E VERIFICATO.

## Suite e messaggistica

La suite locale è `scripts/test/test-suite.py`. La modalità predefinita è **essenziale**: all'avvio di ogni step mostra timestamp, un punto e il nome del controllo; alla fine mostra il timestamp senza un secondo punto e la riga di esito (`[PASS]`, `[FAIL]`, `[BLOCKED]`, `[SKIP]`). stdout e stderr dei processi figli vengono inoltrati in tempo reale, riga per riga, e conservati nei log. Per `FAIL` e `BLOCKED` viene mostrata anche una motivazione diagnostica sintetica.

Per aggiungere intestazioni e dettagli dei comandi usare `--verbose`, per esempio `python3 scripts/test/test-suite.py --step native-tests --verbose` oppure `python3 scripts/test/test-suite.py --target linux-desktop --verbose`. stdout e stderr dei processi figli sono già mostrati in tempo reale anche in modalità essenziale. I task VS Code usano la modalità essenziale; per una diagnosi più strutturata si rilancia lo stesso step aggiungendo `--verbose`.

Entrambe le modalità eseguono gli stessi controlli e producono gli stessi codici di uscita e report JSON. stdout e stderr vengono acquisiti separatamente, inoltrati al terminale riga per riga e conservati nei file `.log` sotto `build/<host>/test-reports/`. `--verbose` aggiunge intestazioni e dettagli di comando, senza riprodurre una seconda volta l'output dei figli. I timeout interrompono il processo figlio e conservano l'output già ricevuto.

I comandi per host/target sono riportati nelle guide specifiche. I comandi aggregati `--target` eseguono tutti gli step previsti; gli step singoli evitano prove non pertinenti.

Il target trasversale `python-unit-tests` esegue tutti i gruppi di test unitari Python censiti, inclusi quelli relativi a Windows e macOS che usano dipendenze simulate. Non esegue build, UI E2E, test con dispositivi, account o servizi esterni. Questi scenari restano nei target/step specifici dell'host e non sono sostituiti dalla discovery unitaria.

Lo step generale `test-runner` (incluso nel flusso `all`) esegue anche la validazione statica di `.vscode/tasks.json` e dei workspace `.code-workspace`, incluse le varianti per piattaforma, le opzioni e i metadati delle task, le dipendenze tra file, i percorsi workspace e i riferimenti agli script. I test unitari del validatore sono inclusi nella discovery `python-unit-tests`; il controllo viene eseguito anche direttamente dal job CI di qualità. Non richiede l'avvio di VS Code né l'esecuzione delle singole task.

## Registrazione obbligatoria

Per ogni esecuzione annotare:
- target e host;
- comando/task eseguita;
- data e ora, fuso Europe/Rome;
- commit testato;
- OS/toolchain, profilo Debug/Release, AVD/browser e dispositivo quando pertinenti;
- esito PASS/FAIL/BLOCKED;
- percorso del report o altra evidenza.

Non dichiarare un test superato senza output o altra evidenza. Non trasferire un PASS da un target a un altro.

## Ciclo di verifica progressivo

1. **Modifica circoscritta:** eseguire il controllo statico, il test unitario o lo step direttamente coinvolto. Non rilanciare suite estranee.
2. **Insieme coerente di modifiche:** eseguire la suite locale che copre i componenti modificati e le loro dipendenze.
3. **Modifica sostanziale o verifica complessiva:** eseguire la CI locale completa disponibile per il target, prima o durante la pubblicazione del branch.
4. **Commit e push:** revisionare diff e risultati locali, creare il commit e pubblicare il branch. Ogni nuovo push sul branch PR avvia la verifica remota sul nuovo stato.
5. **Attività indipendenti:** proseguire mentre le Actions sono in esecuzione. Attendere soltanto prima di operazioni che dipendono dall'esito, in particolare il merge.
6. **Gate remoto:** verificare che tutti i job richiesti siano PASS sullo SHA esatto della head corrente. Un PASS su uno SHA precedente non certifica modifiche successive.

La scelta tra controllo mirato, suite pertinente e CI completa deve considerare dipendenze e rischio di regressione, non soltanto il numero di file modificati. Se il perimetro delle dipendenze non è chiaro, ampliare la verifica invece di ridurre la copertura.

## Ripartizione tra CI e verifiche locali

La responsabilità primaria di eseguire i test automatizzabili su GitHub Actions è dell'assistente: deve consultare i workflow, avviare i controlli pertinenti e, quando necessario, proporre/realizzare l'estensione della CI con runner GitHub-hosted compatibili con il sistema operativo richiesto. Non delegare all'utente test unitari, controlli statici, validazioni, build o test d'integrazione soltanto perché non sono ancora inseriti nel workflow corrente.

Le verifiche locali dell'utente sono riservate ai casi in cui il runner non può riprodurre la condizione necessaria: dispositivi fisici specifici, periferiche/hardware, simulatori o emulatori che non risultino concretamente eseguibili in CI, account e servizi non delegabili, segreti non disponibili, interazione visiva/manuale o configurazioni peculiari dell'host dell'utente. La classificazione va motivata per il singolo test; non presumere che un'intera categoria (per esempio Android, macOS o Windows) sia sempre esclusa da GitHub.

Per ogni PR distinguere: test eseguiti su GitHub e commit verificato; test non coperti dal workflow ma aggiungibili alla CI; verifiche che richiedono davvero l'utente. Il job Linux dedicato esegue manifest, formattazione, test Rust Native, check Native, Native Logging, storage Native, test backend Web e check WASM su Ubuntu. Evitare di ripetere localmente un test già superato dalla CI con copertura equivalente; mantenere separata la validazione runtime su Kubuntu e i test AVD.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — criteri comuni estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-28 — introdotte verifiche locali progressive, commit indipendenti dalla CI remota e gate sullo SHA corrente.
