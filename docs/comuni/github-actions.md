# GitHub Actions e integrazione

## Scopo

Eseguire controlli automatici ripetibili sulle Pull Request dirette a `main`, prima dell'integrazione. Le Actions forniscono evidenze verificabili; non sostituiscono le prove runtime sui singoli host e target.

## Workflow CI

Il workflow `.github/workflows/ci.yml` si attiva:
- sulle Pull Request con destinazione `main`;
- sui push diretti a `main`, come verifica successiva all'integrazione.

Il workflow contiene due job GitHub-hosted. `quality` usa Ubuntu e Python 3.12 per:

1. installazione della dipendenza dichiarata in `scripts/project-config/requirements.txt`;
2. validazione di `project.json` rispetto a `schemas/project.schema.json` e ai vincoli semantici;
3. test unitari del validatore di configurazione;
4. target `python-unit-tests` della suite `scripts/test/test-suite.py`, che esegue i gruppi unitari Python censiti dal progetto.

Il job `windows-setup-config` usa `windows-latest` e Python 3.12: compila il bridge Windows, esegue i test del contratto updater e usa il parser PowerShell per verificare la sintassi di `update-environment.ps1`. Non avvia la task 30 e non esegue installazioni o aggiornamenti reali. Entrambi i job devono terminare con successo; un controllo FAIL/BLOCKED impedisce di considerare la PR pronta per l'integrazione.

## Responsabilità di esecuzione dei test

L'assistente è responsabile di eseguire e verificare direttamente, tramite GitHub Actions, tutti i test pertinenti che possono essere eseguiti in modo affidabile su runner GitHub-hosted. La pubblicità della repository consente di accedere al codice, ma non rende disponibili automaticamente dispositivi, account, segreti o ambienti locali.

Prima di chiedere test all'utente, l'assistente deve:
1. controllare quali verifiche sono già comprese nei workflow e riutilizzare i risultati validi sul commit esatto;
2. individuare i test pertinenti non ancora eseguiti dalla CI;
3. aggiungere o estendere i job e scegliere il runner GitHub-hosted compatibile (Linux, Windows o macOS) quando il test è automatizzabile e non richiede risorse non disponibili;
4. avviare la CI e analizzarne i risultati, correggendo gli eventuali errori prima di richiedere verifiche esterne.

All'utente vanno richieste soltanto le verifiche che richiedono realmente risorse non disponibili ai runner utilizzabili, per esempio un dispositivo fisico specifico, hardware collegato, un account o servizio non delegabile, credenziali non configurate nei secrets, interazione manuale o una condizione del suo ambiente locale. Un test non va classificato come locale soltanto perché oggi non è ancora incluso nel workflow: prima va valutata la possibilità concreta di automatizzarlo su GitHub.

Non chiedere all'utente di ripetere test già superati dalla CI sullo stesso commit e con copertura equivalente. Registrare separatamente i test eseguiti su GitHub e le verifiche residue richieste all'utente, senza estendere un PASS oltre runner, OS, target e scenario effettivamente coperti.

## Procedura

1. Creare un branch dedicato partendo da `main`.
2. Applicare le modifiche e i controlli locali pertinenti.
3. Pubblicare il branch e aprire una Pull Request verso `main`.
4. Attendere il completamento del job CI.
5. In caso di FAIL, leggere il log del job, correggere sullo stesso branch e attendere la nuova esecuzione.
6. Integrare la PR soltanto quando tutti i controlli richiesti sono PASS.
7. Verificare anche l'esecuzione avviata dal push su `main`.

## Limiti del controllo

La CI esegue ora anche test contrattuali e parsing PowerShell su Windows, ma non avvia la task 30 né installa/aggiorna toolchain. Non esegue build Rust, compilazioni Native/Web, test UI/E2E, test Android con AVD, test iOS/macOS o verifiche dipendenti da account e servizi esterni. Questi controlli richiedono toolchain, dispositivi, host o credenziali specifiche e restano disciplinati dalle guide dei target.

La CI non certifica la compatibilità runtime multipiattaforma: i job Ubuntu e Windows verificano soltanto i controlli esplicitamente elencati sopra. Un PASS non sostituisce le verifiche runtime richieste per Kubuntu, Windows, macOS, Android, iOS o Web.

## Applicazione del gate

La regola operativa è non integrare una PR prima del PASS della CI. Al momento della prima introduzione, il branch `main` non dispone di protezione GitHub con status check obbligatorio: il gate è quindi procedurale e deve essere rispettato durante la revisione. La protezione del branch e l'obbligatorietà del check potranno essere abilitate separatamente, dopo aver verificato il nome stabile del controllo CI.

## Evoluzione

Aggiungere nuovi controlli soltanto quando sono deterministici, eseguibili in un runner GitHub-hosted e non richiedono segreti o risorse locali. Mantenere il workflow essenziale; i controlli specifici di piattaforma non devono essere simulati né dichiarati superati da un runner non idoneo.

**Ultimo aggiornamento:** 2026-12-27 — CI estesa al runner Windows per test contrattuali e parsing PowerShell dell'updater; responsabilità GitHub-first confermata.
