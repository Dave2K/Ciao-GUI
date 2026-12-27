# GitHub Actions e integrazione

## Scopo

Eseguire controlli automatici ripetibili sulle Pull Request dirette a `main`, prima dell'integrazione. Le Actions forniscono evidenze verificabili; non sostituiscono le prove runtime sui singoli host e target.

## Workflow CI

Il workflow `.github/workflows/ci.yml` si attiva:
- sulle Pull Request con destinazione `main`;
- sui push diretti a `main`, come verifica successiva all'integrazione.

Il job usa un runner GitHub-hosted Ubuntu e Python 3.12. I controlli sono:

1. installazione della dipendenza dichiarata in `scripts/project-config/requirements.txt`;
2. validazione di `project.json` rispetto a `schemas/project.schema.json` e ai vincoli semantici;
3. test unitari del validatore di configurazione;
4. target `python-unit-tests` della suite `scripts/test/test-suite.py`, che esegue i gruppi unitari Python censiti dal progetto.

Il job deve terminare con successo integralmente. Un controllo FAIL/BLOCKED impedisce di considerare la PR pronta per l'integrazione.

## Procedura

1. Creare un branch dedicato partendo da `main`.
2. Applicare le modifiche e i controlli locali pertinenti.
3. Pubblicare il branch e aprire una Pull Request verso `main`.
4. Attendere il completamento del job CI.
5. In caso di FAIL, leggere il log del job, correggere sullo stesso branch e attendere la nuova esecuzione.
6. Integrare la PR soltanto quando tutti i controlli richiesti sono PASS.
7. Verificare anche l'esecuzione avviata dal push su `main`.

## Limiti del controllo

La CI iniziale non esegue build Rust, compilazioni Native/Web, test UI/E2E, test Android con AVD, test iOS/macOS o verifiche dipendenti da account e servizi esterni. Questi controlli richiedono toolchain, dispositivi, host o credenziali specifiche e restano disciplinati dalle guide dei target.

La CI non certifica la compatibilità multipiattaforma: il runner Ubuntu verifica soltanto i controlli esplicitamente elencati sopra. Un PASS non sostituisce le verifiche locali richieste per Kubuntu, Windows, macOS, Android, iOS o Web.

## Applicazione del gate

La regola operativa è non integrare una PR prima del PASS della CI. Al momento della prima introduzione, il branch `main` non dispone di protezione GitHub con status check obbligatorio: il gate è quindi procedurale e deve essere rispettato durante la revisione. La protezione del branch e l'obbligatorietà del check potranno essere abilitate separatamente, dopo aver verificato il nome stabile del controllo CI.

## Evoluzione

Aggiungere nuovi controlli soltanto quando sono deterministici, eseguibili in un runner GitHub-hosted e non richiedono segreti o risorse locali. Mantenere il workflow essenziale; i controlli specifici di piattaforma non devono essere simulati né dichiarati superati da un runner non idoneo.

**Ultimo aggiornamento:** 2026-12-27 — introdotta la CI iniziale e definito il flusso PR con verifica prima dell'integrazione.
