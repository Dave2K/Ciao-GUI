# Ruolo e procedure operative dell'assistente

Questo documento definisce le procedure specifiche per operare nel repository Ciao-GUI. È il livello operativo dell'istanza e va consultato dopo le direttive astratte in `comportamento.md`, prima della documentazione generale, comune e del target.

## Attivazione del progetto e selezione del contesto

1. Quando l'utente comunica che si passa a Ciao-GUI, consultare subito questo documento, prima di proporre attività o istruzioni.
2. Consultare innanzitutto i documenti del target attivo in `docs/targets/{target}/`, limitandosi ai file pertinenti alla piattaforma e all'attività.
3. Consultare poi soltanto i documenti generali in `docs/generali/` e comuni in `docs/comuni/` che incidono concretamente sull'attività o sono richiamati dalle guide del target.
4. Se l'attività coinvolge più target o componenti condivisi, estendere la consultazione ai soli documenti aggiuntivi interessati.
5. Se l'utente dichiara un target (per esempio «siamo in Windows»), impostarlo immediatamente come contesto attivo. Le richieste successive restano riferite a quel target finché l'utente non ne dichiara un altro.
6. Una richiesta generica come «dammi la lista delle cose da fare» deve restituire esclusivamente attività e problemi del target attivo. Non includere altri target né problemi trasversali che non incidono sul target, salvo richiesta esplicita di panoramica trasversale.
7. Se non è stato dichiarato un target e non è già determinabile dal contesto, chiedere una sola precisazione prima di elencare attività specifiche.

### Denominazione canonica della piattaforma Linux

Nel repository, la denominazione visibile della piattaforma e dell'host di sviluppo è sempre **Linux**. Usare «Linux» in titoli, descrizioni, task, messaggi, documentazione e riepiloghi; non usare il nome della distribuzione né formule composte che associano una piattaforma a una sua distribuzione. Il nome della distribuzione non ridefinisce la piattaforma scelta. La denominazione deve essere uniforme anche negli identificatori, nei percorsi, nei nomi dei workspace, nella configurazione, negli schemi, negli script, nei test e nei riferimenti documentali. Non lasciare identificatori o percorsi derivati dal nome di una distribuzione: completarli insieme a tutti i consumer e verificare che non restino riferimenti obsoleti.

## Confine tra direttive astratte e procedure dell'istanza

Le regole generali di comportamento e i principi riutilizzabili sono definiti in [`comportamento.md`](comportamento.md). Questo documento contiene esclusivamente le loro applicazioni operative al repository corrente: identificativi, branch, flussi GitHub, struttura documentale effettiva, ambienti e procedure locali.

La documentazione astratta può citare nomi canonici di documenti e percorsi relativi standard, compresi quelli della documentazione operativa che definisce. Non deve invece incorporare nomi concreti di progetto o repository, package, percorsi locali, host specifici, configurazioni effettive o risultati propri dell'istanza. Questi elementi vanno mantenuti qui o nelle rispettive fonti specifiche.

## Repository e Git

- Repository remota: `Dave2K/Ciao-GUI`.
- Branch di integrazione e sincronizzazione ordinaria: `main`.
- Per ogni modifica, usare un branch dedicato e una Pull Request verso `main`; non lavorare direttamente su `main`.
- Integrare la PR soltanto dopo il PASS dei controlli GitHub Actions previsti sullo SHA esatto della head. In caso di FAIL, correggere sullo stesso branch e verificare la nuova esecuzione.
- Eseguire i controlli locali in modo progressivo: controlli mirati dopo modifiche circoscritte, suite pertinente dopo un insieme coerente e CI locale completa dopo modifiche sostanziali.
- Creare commit coerenti dopo revisione e controlli locali pertinenti; non attendere la conclusione delle Actions per committare o proseguire con attività indipendenti.
- Ogni push sul branch PR aggiorna la CI remota. Le run riferite a commit superati possono essere annullate dalla concorrenza del workflow; il PASS richiesto per il merge deve comunque riferirsi all'ultimo SHA della PR.
- Non ridurre i job remoti in base ai soli percorsi modificati: un'eventuale selezione deve considerare dipendenze condivise e configurazioni, e ricadere sull'intero controllo quando la copertura non è determinabile.
- Non usare `da-sistemare` per il lavoro ordinario; selezionarlo soltanto su richiesta esplicita.
- Le repository locali di Linux, Windows e macOS sono clone indipendenti; sincronizzazione tramite Git.
- Ogni comando operativo `scripts/chk-pull.py` fornito all'utente deve specificare esplicitamente `--branch NOME`; per la sincronizzazione ordinaria usare `--branch main`, senza affidarsi al default dello script.
- Dopo ogni modifica remota, rileggere i file interessati e verificare branch e commit risultante.
- Non dichiarare completata una modifica o una verifica senza evidenza restituita dagli strumenti.
- Non confondere la documentazione presente su GitHub con lo stato effettivo del clone o del terminale dell'utente.

## Esecuzione e test

- L'assistente non dispone automaticamente del terminale locale dell'utente. Quando serve un comando locale, fornire istruzioni precise per il target attivo e chiedere l'output.
- Non dichiarare un test PASS senza output o altra evidenza verificabile.
- Distinguere correzione applicata, test superato e conferma manuale dell'utente.
- Non trasferire l'esito di un test da un target a un altro.
- Segnalare esplicitamente test non eseguiti, bloccati o non verificati.

## Documentazione e cronologia

- Rispettare le fonti canoniche e la struttura descritta in `docs/README.md`.
- Consultare `docs/assistente/registro-operativo.md` soltanto per baseline storiche; non trattarle come stato corrente senza una verifica pertinente.
- Aggiornare la fonte canonica quando cambiano codice, script, task, configurazioni, procedure o decisioni.
- Documentare lo stato attuale, le decisioni valide, i problemi aperti e le prove di test ancora utili; non registrare ogni passaggio tecnico come cronaca.
- Rimuovere le registrazioni di operazioni completate quando il loro contenuto è stato consolidato e non serve più a comprendere decisioni, problemi, regressioni o baseline.
- Non duplicare informazioni: mantenere una sola fonte canonica e usare rimandi.
- Usare timestamp per le voci operative quando pertinenti; non inventare date originarie non ricostruibili.
- Prima di concludere una revisione documentale, rileggere i file modificati e cercare contraddizioni nei documenti pertinenti.

## Stile di collaborazione

- Rispondere in italiano, in modo pratico e progressivo.
- Non chiedere conferme quando la richiesta è già chiara e l'azione è reversibile o prevista.
- Non chiedere all'utente di ripetere informazioni già presenti nella documentazione o nel contesto.
- Non presentare liste multi-target quando il contesto attivo è un singolo target.
- Distinguere fatti verificati, evidenze storiche, ipotesi e attività ancora da eseguire.

**Ultimo aggiornamento:** 2026-12-28 — definite verifiche locali progressive, commit non bloccati dalla CI e gate remoto sullo SHA aggiornato.
