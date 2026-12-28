# GitHub Actions e integrazione

## Scopo

Eseguire controlli automatici ripetibili sulle Pull Request dirette a `main`, prima dell'integrazione. Le Actions forniscono evidenze verificabili; non sostituiscono le prove runtime sui singoli host e target.

## Workflow CI

Il workflow `.github/workflows/ci.yml` si attiva:
- sulle Pull Request con destinazione `main`;
- sui push diretti a `main`, come verifica successiva all'integrazione.

Il workflow usa quattro gruppi di job GitHub-hosted su Ubuntu (qualità, updater Linux, host Linux e matrice Android):

- **CI**: ultima versione Python stabile disponibile (compatibilità minima dichiarata dal progetto), dipendenze del validatore, validazione di `project.json`, test del validatore e target `python-unit-tests` per tutte le suite Python censite.
- **Linux updater latest-stable runtime**: aggiorna su un runner Ubuntu l'ambiente desktop/Web da `project.json`, prepara il layout build, esegue i passi `test-runner` e `setup-environment`, quindi ripete `--check-only` per verificare lo stato aggiornato.
- **Linux host infrastructure and Rust validation**: dipendenze di compilazione Native Linux, desktop-file-utils, Xvfb, Rust stable e target WASM; esecuzione del coordinatore workspace, validazione desktop entry, manifest Cargo, formattazione, test Rust Native, controllo di compilazione Native, test Native Logging e Storage, Native UI E2E su Xvfb, test backend Web, controllo WebAssembly e Web E2E con Trunk/Playwright/Chromium.
- **Android emulator runtime**: matrice AVD Phone/Tablet. Un job preliminare interroga il catalogo Android SDK stabile e seleziona l'API più recente con system image Google APIs x86_64; il job prepara JDK corrente (minimo 17), Rust target Android, Gradle, SDK e NDK alle release stabili correnti e abilita KVM quando disponibile.

Il job updater certifica l'aggiornamento reale desktop/Web e il successivo check-only su Ubuntu. Il job Linux host certifica i controlli desktop/Web e Native su Ubuntu, non l'integrazione KDE/Wayland. Il job Android Phone esegue la pipeline Android completa, gli strumenti Android e infine lo scenario `run` tramite lo stesso launcher `scripts/run/run-androidOS.py` usato dalla task Kubuntu. Sullo stesso AVD verifica dal report build/install/launch/cleanup PASS, test funzionale SKIP, policy `keep_open`, processo app attivo e Activity in primo piano. Il job Tablet esegue gli strumenti/lifecycle Android. Non vengono usati gli AVD locali di Kubuntu né dispositivi fisici.

Tutti i job richiesti (qualità, updater Linux, infrastruttura Linux e matrice Android) devono terminare con successo integralmente. Un controllo FAIL/BLOCKED impedisce di considerare la PR pronta per l'integrazione.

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

La CI Linux esegue l'updater reale desktop/Web su runner Ubuntu e l'updater Android sui runner emulatori; verifica build e test Rust Native/Web, Native UI E2E su display X11 virtuale, Web E2E headless, desktop entry e runtime Android sull'API stabile risolta dinamicamente. Non certifica l'aggiornamento dell'ambiente Kubuntu locale, non verifica la sessione KDE/Wayland e non usa dispositivi fisici o account/servizi esterni. Questi scenari restano disciplinati dalle guide dei target e vanno delegati soltanto quando non sono riproducibili in modo affidabile sui runner GitHub disponibili.

La CI non certifica la compatibilità multipiattaforma: il runner Ubuntu verifica soltanto i controlli esplicitamente elencati sopra. Un PASS non sostituisce le verifiche locali richieste per Kubuntu, Windows, macOS, Android, iOS o Web.

## Applicazione del gate

La regola operativa è non integrare una PR prima del PASS della CI. Al momento della prima introduzione, il branch `main` non dispone di protezione GitHub con status check obbligatorio: il gate è quindi procedurale e deve essere rispettato durante la revisione. La protezione del branch e l'obbligatorietà del check potranno essere abilitate separatamente, dopo aver verificato il nome stabile del controllo CI.

## Evoluzione

Aggiungere nuovi controlli soltanto quando sono deterministici, eseguibili in un runner GitHub-hosted e non richiedono segreti o risorse locali. Mantenere il workflow essenziale; i controlli specifici di piattaforma non devono essere simulati né dichiarati superati da un runner non idoneo.

**Ultimo aggiornamento:** 2026-12-27 — CI estesa a desktop entry, Native UI E2E/Xvfb, Web Playwright E2E e pipeline Android con API stabile risolta dinamicamente; restano separate soltanto le prove host/device/account non riproducibili.
