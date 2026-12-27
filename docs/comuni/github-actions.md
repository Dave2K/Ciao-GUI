# GitHub Actions e integrazione

## Scopo

Eseguire controlli automatici ripetibili sulle Pull Request dirette a `main`, prima dell'integrazione. Le Actions forniscono evidenze verificabili; non sostituiscono le prove runtime sui singoli host e target.

## Workflow CI

Il workflow `.github/workflows/ci.yml` si attiva:
- sulle Pull Request con destinazione `main`;
- sui push diretti a `main`, come verifica successiva all'integrazione.

Il workflow usa tre job GitHub-hosted su Ubuntu:

- **CI**: Python 3.12, validazione di `project.json`, test del validatore e target `python-unit-tests` per tutte le suite Python censite.
- **Linux host infrastructure and desktop E2E**: dipendenze Native Linux, Rust stable e target WASM; esecuzione dell'intero target `linux-desktop` sotto Xvfb. Include manifest, formattazione, test runner, test unitari updater Linux, test Rust Native, controllo di compilazione Native, Native Logging, storage e UI E2E Slint.
- **Android tools integration**: matrice AVD API 37 con profilo Phone e Tablet; esegue `android-tools`, inclusi selezione AVD, lifecycle, test dei componenti Android e integrazione con l'app Impostazioni di sistema. Sui runner Ubuntu standard l'accelerazione hardware dell'emulatore è disabilitata; la copertura è valida soltanto se il job completa effettivamente con PASS.

Il job Linux certifica il runtime UI Native su Linux con display X11 virtuale, non l'integrazione specifica KDE/Wayland. Il job Android certifica gli strumenti e il lifecycle su AVD effimeri API 37 Phone/Tablet; non sostituisce la build e l'E2E dell'applicazione Ciao-GUI su un AVD locale.

Tutti e tre i job devono terminare con successo integralmente. Un controllo FAIL/BLOCKED impedisce di considerare la PR pronta per l'integrazione.

## Responsabilità di esecuzione dei test

L'assistente è responsabile di eseguire e verificare direttamente, tramite GitHub Actions, tutti i test pertinenti che possono essere eseguiti in modo affidabile su runner GitHub-hosted. La pubblicità della repository consente di accedere al codice, ma non rende disponibili automaticamente dispositivi, account, segreti o ambienti locali.

Prima di chiedere test all'utente:
1. controllare quali verifiche sono già comprese nei workflow e riutilizzare i risultati validi sul commit esatto;
2. individuare i test pertinenti non ancora eseguiti dalla CI;
3. aggiungere o estendere i job e scegliere il runner GitHub-hosted compatibile (Linux, Windows o macOS) quando il test è automatizzabile e non richiede risorse non disponibili;
4. avviare la CI e analizzarne i risultati, correggendo gli eventuali errori prima di richiedere verifiche esterne.

All'utente vanno richieste soltanto le verifiche che richiedono realmente risorse non disponibili ai runner utilizzabili, per esempio un dispositivo fisico specifico, hardware collegato, un account o servizio non delegabile, credenziali non configurate nei secrets, interazione manuale o una condizione peculiare dell'host. Un test non va classificato come locale soltanto perché oggi non è ancora incluso nel workflow: prima va valutata la possibilità concreta di automatizzarlo su GitHub.

Non chiedere all'utente di ripetere test già superati dalla CI sullo stesso commit e con copertura equivalente. Registrare separatamente i test eseguiti su GitHub e le verifiche residue richieste all'utente, senza estendere un PASS oltre runner, OS, target e scenario effettivamente coperti.

## Procedura

1. Creare un branch dedicato partendo da `main`.
2. Applicare le modifiche e i controlli locali pertinenti.
3. Pubblicare il branch e aprire una Pull Request verso `main`.
4. Attendere il completamento di tutti i job CI.
5. In caso di FAIL, leggere il log del job, correggere sullo stesso branch e attendere la nuova esecuzione.
6. Integrare la PR soltanto quando tutti i controlli richiesti sono PASS.
7. Verificare anche l'esecuzione avviata dal push su `main`.

## Limiti del controllo

La CI non esegue l'aggiornamento dell'ambiente Kubuntu né certifica l'integrità della specifica installazione APT/Rust/Android dell'host locale. Non verifica inoltre la desktop entry KDE/Wayland, il launcher completo su una sessione desktop reale, il flusso OAuth reale o la pipeline completa di build/installazione/E2E dell'app Ciao-GUI su Android. Queste prove restano nelle guide dei target e vanno delegate soltanto quando non sono riproducibili in modo affidabile sui runner GitHub disponibili.

La CI non certifica la compatibilità multipiattaforma: il runner Ubuntu verifica soltanto i controlli esplicitamente elencati sopra. Un PASS non sostituisce le verifiche locali richieste per host, target, toolchain e scenari non coperti.

## Applicazione del gate

La regola operativa è non integrare una PR prima del PASS della CI. Al momento della prima introduzione, il branch `main` non dispone di protezione GitHub con status check obbligatorio: il gate è quindi procedurale e deve essere rispettato durante la revisione. La protezione del branch e l'obbligatorietà del check potranno essere abilitate separatamente, dopo aver verificato il nome stabile del controllo CI.

## Evoluzione

Aggiungere nuovi controlli soltanto quando sono deterministici, eseguibili in un runner GitHub-hosted e non richiedono segreti o risorse locali. Mantenere separati i test UI desktop virtualizzati, i test AVD e le prove specifiche dell'host reale.

**Ultimo aggiornamento:** 2026-12-27 — estesa la CI Linux al target desktop completo con Xvfb e alla suite Android Tools su AVD API 37 Phone/Tablet; esiti da confermare sulla PR.
