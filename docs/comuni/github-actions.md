# GitHub Actions e integrazione

## Scopo

Eseguire controlli automatici ripetibili sulle Pull Request dirette a `main`, prima dell'integrazione. Le Actions forniscono evidenze verificabili; non sostituiscono le prove runtime sui singoli host e target.

## Workflow CI

Il workflow `.github/workflows/ci.yml` si attiva:
- sulle Pull Request con destinazione `main`;
- sui push diretti a `main`, come verifica successiva all'integrazione.

Ogni push pubblicato sul branch di una PR aggiorna quindi la verifica remota; le modifiche non ancora committate o pubblicate non attivano Actions. Il workflow usa `concurrency` con `cancel-in-progress: true`: una run precedente dello stesso gruppo può essere annullata quando arriva un aggiornamento più recente. Il risultato da considerare per il merge è quello riferito allo SHA attuale della head PR, non quello di una run superata.

Il workflow usa sei gruppi di job ordinari GitHub-hosted: qualità su Ubuntu, updater Linux su Ubuntu, infrastruttura Linux su Ubuntu, UI E2E Native Desktop su macOS, Web browser E2E su macOS e matrice Android; il probe Keychain macOS resta un job separato attivato soltanto dall'etichetta K02:

- **CI**: ultima versione Python stabile disponibile (compatibilità minima dichiarata dal progetto), dipendenze del validatore, validazione di `project.json`, test del validatore e target `python-unit-tests` per tutte le suite Python censite.
- **Linux updater latest-stable runtime**: aggiorna su un runner Ubuntu l'ambiente desktop/Web da `project.json`, prepara il layout build, esegue i passi `test-runner` e `setup-environment`, quindi ripete `--check-only` per verificare lo stato aggiornato.
- **Linux host infrastructure and Rust validation**: dipendenze di compilazione Native Linux, desktop-file-utils, Xvfb, Rust stable e target WASM; esecuzione del coordinatore workspace, validazione desktop entry, manifest Cargo, formattazione, test Rust Native, controllo di compilazione Native, test Native Logging e Storage, Native UI E2E su Xvfb, test backend Web, controllo WebAssembly e Web E2E con Trunk/Playwright/Chromium.
- **macOS Native desktop UI E2E**: runner `macos-15`, toolchain Rust stable e test funzionale UI Native tramite il server MCP Slint; verifica navigazione, flusso Ciao/Indovinello, To Do, persistenza dopo riavvio e cancellazione.
- **macOS Web browser E2E**: runner `macos-15`, suite Python host-aware macOS, Python 3.14 isolato, target Rust WebAssembly, Trunk e Chromium Playwright; esegue navigazione Web, flussi To Do, persistenza IndexedDB e import/export JSON.
- **Android emulator runtime**: matrice AVD Phone/Tablet. Un job preliminare interroga il catalogo Android SDK stabile e seleziona l'API più recente con system image Google APIs x86_64; il job prepara JDK corrente (minimo 17), Rust target Android, Gradle, SDK e NDK alle release stabili correnti e abilita KVM quando disponibile.

Il job updater certifica l'aggiornamento reale desktop/Web e il successivo check-only su Ubuntu. Il job Linux host certifica i controlli desktop/Web e Native su Ubuntu, non l'integrazione KDE/Wayland. Il job Android Phone esegue la pipeline completa, gli strumenti Android e infine lo scenario App Test Runner `run_debug` con il launcher usato dalla task 05; verifica build/install/launch/cleanup PASS, test SKIP, app in primo piano e policy AVD `keep_open`. Il job Tablet esegue gli strumenti/lifecycle Android. Non vengono usati gli AVD locali di Linux né dispositivi fisici.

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
2. Applicare modifiche coerenti ed eseguire localmente i controlli progressivi: mirati dopo modifiche circoscritte, suite pertinente dopo un gruppo coerente, CI locale completa dopo una modifica sostanziale.
3. Revisionare il diff e creare il commit senza attendere la conclusione delle Actions, purché i controlli locali pertinenti siano stati eseguiti.
4. Pubblicare il branch e aprire o aggiornare la Pull Request verso `main`; ogni push avvia/aggiorna la verifica remota.
5. Mentre la CI è in corso, proseguire con attività indipendenti. Non dichiarare PASS né integrare la PR sulla base di una run non conclusa o riferita a uno SHA superato.
6. In caso di FAIL, leggere i log e i singoli step, correggere sullo stesso branch, eseguire i controlli locali pertinenti e pubblicare un nuovo commit.
7. Integrare la PR soltanto quando tutti i controlli richiesti sono PASS sullo SHA esatto della head corrente.
8. Verificare anche l'esecuzione avviata dal push su `main`.

## Limiti del controllo

La CI esegue l'updater reale Linux desktop/Web su runner Ubuntu, i runtime Native UI E2E e Web browser E2E su macOS `macos-15`, i controlli Native/Web Linux e i runtime Android sui runner emulatori; i job macOS verificano i rispettivi flussi desktop, ma non certificano l'intera toolchain macOS né l'interazione Keychain dell'utente. Non certifica l'aggiornamento dell'ambiente Linux locale, non verifica la sessione KDE/Wayland e non usa dispositivi fisici o account/servizi esterni. Questi scenari restano disciplinati dalle guide dei target e vanno delegati soltanto quando non sono riproducibili in modo affidabile sui runner GitHub disponibili.

La CI non certifica la compatibilità multipiattaforma: il runner Ubuntu verifica soltanto i controlli esplicitamente elencati sopra. Un PASS non sostituisce le verifiche locali richieste per Linux, Windows, macOS, Android, iOS o Web.

## Applicazione del gate

La regola operativa è non integrare una PR prima del PASS della CI. Al momento della prima introduzione, il branch `main` non dispone di protezione GitHub con status check obbligatorio: il gate è quindi procedurale e deve essere rispettato durante la revisione. La protezione del branch e l'obbligatorietà del check potranno essere abilitate separatamente, dopo aver verificato il nome stabile del controllo CI.

## Evoluzione

Aggiungere nuovi controlli soltanto quando sono deterministici, eseguibili in un runner GitHub-hosted e non richiedono segreti o risorse locali. Mantenere il workflow essenziale; i controlli specifici di piattaforma non devono essere simulati né dichiarati superati da un runner non idoneo.

L'eventuale selezione dei job in base ai file modificati è un'ottimizzazione futura, non una proprietà attuale del workflow. Va introdotta soltanto dopo aver mappato le dipendenze dirette e indirette di script, librerie, configurazioni, schemi, orchestratori e workflow. Se un cambiamento può influenzare più job o la dipendenza non è determinabile, eseguire tutti i controlli potenzialmente interessati; in caso di dubbio mantenere la CI completa. Non usare filtri `paths` che possano saltare la CI necessaria o lasciare una PR senza gate.

**Ultimo aggiornamento:** 2026-12-29 — aggiunti i job macOS Native Desktop UI E2E e Web browser E2E su `macos-15`; restano distinti i limiti del probe Keychain K02.
