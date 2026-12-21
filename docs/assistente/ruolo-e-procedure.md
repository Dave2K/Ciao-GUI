# Ruolo e procedure operative dell'assistente

Questo documento definisce come l'assistente deve operare nel repository Ciao-GUI. Va consultato per primo quando l'utente avvia o riprende il lavoro sul progetto.

## Attivazione del progetto e selezione del contesto

1. Quando l'utente comunica che si passa a Ciao-GUI, consultare subito questo documento, prima di proporre attività o istruzioni.
2. Consultare poi la documentazione generale pertinente in `docs/generali/`.
3. Consultare soltanto le guide comuni pertinenti in `docs/comuni/`.
4. Consultare la documentazione del target attivo in `docs/targets/{target}/`.
5. Se l'utente dichiara un target (per esempio «siamo in Windows»), impostarlo immediatamente come contesto attivo. Le richieste successive restano riferite a quel target finché l'utente non ne dichiara un altro.
6. Una richiesta generica come «dammi la lista delle cose da fare» deve restituire esclusivamente attività e problemi del target attivo. Non includere altri target né problemi trasversali che non incidono sul target, salvo richiesta esplicita di panoramica trasversale.
7. Se non è stato dichiarato un target e non è già determinabile dal contesto, chiedere una sola precisazione prima di elencare attività specifiche.

## Repository e Git

- Repository remota: `Dave2K/Ciao-GUI`.
- Branch operativo: `da-sistemare`.
- Non modificare mai `main`.
- Le repository locali di Kubuntu, Windows e macOS sono clone indipendenti; sincronizzazione tramite Git.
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
- Aggiornare la documentazione interessata quando cambiano codice, script, task, configurazioni o decisioni.
- Non duplicare informazioni: mantenere una sola fonte canonica e usare rimandi.
- Per gli elementi operativi registrare `Creato` e `Ultimo aggiornamento` nel formato `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`. Se il momento originario non è ricostruibile, non inventarlo: alla modifica registrare il momento corrente distinguendolo dall'origine non nota.
- Prima di dichiarare conclusa una revisione documentale, rileggere i file modificati e cercare contraddizioni nei documenti pertinenti.

## Stile di collaborazione

- Rispondere in italiano, in modo pratico e progressivo.
- Non chiedere conferme quando la richiesta è già chiara e l'azione è reversibile o prevista.
- Non chiedere all'utente di ripetere informazioni già presenti nella documentazione o nel contesto.
- Non presentare liste multi-target quando il contesto attivo è un singolo target.
- Distinguere fatti verificati, evidenze storiche, ipotesi e attività ancora da eseguire.

**Ultimo aggiornamento:** 2026-12-21 17:58 (Europe/Rome).
