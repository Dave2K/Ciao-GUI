# Roadmap

La roadmap contiene soltanto obiettivi futuri. I difetti concreti e le verifiche residue sono nel [registro dei problemi aperti](../targets/README.md).

## Priorità di prodotto e manutenzione

1. Allineare gli script di Kubuntu e macOS alla versione Windows, che è il riferimento: mantenere soltanto le differenze tecniche necessarie per ciascun sistema operativo e allineare contestualmente le task VS Code e la documentazione. Attività aperta e distinta dalla copertura UI E2E.
2. Allineare e completare la copertura UI multipiattaforma: portare su Windows e macOS gli E2E Native Desktop Slint e Web Playwright già presenti su Kubuntu; adattare gli scenari Native condivisi ad Android e iOS, mantenendo distinti host, simulatori e dispositivi reali. Aggiornare suite e task VS Code dove tecnicamente supportato.
3. Stabilizzare i flussi Google Drive Native/Web per i target supportati.
4. Completare l'allineamento responsive Native.
5. Migliorare accessibilità, navigazione da tastiera e gestione degli errori Web.
6. Valutare la pubblicazione Web con backend HTTPS remoto.
7. Valutare PWA e funzionalità offline.
8. Valutare ulteriori lingue oltre all'italiano.

## Interfaccia CLI e interazione degli script

- **Estendere la convenzione comune di messaggistica e filtraggio dell'output.** La suite di test Python adotta già l'output essenziale predefinito e `--verbose` per la diagnostica completa; estendere questa convenzione agli altri strumenti che orchestrano test o verifiche, senza introdurre flag negli strumenti operativi non dedicati ai test. Definire per ciascun gruppo di strumenti i messaggi mostrati, i canali stdout/stderr e il comportamento predefinito, mantenendo invariati esiti, report e codici di uscita.
- **Rendere non interattivi gli script selezionati.** Aggiungere parametri opzionali soltanto agli script che ne hanno bisogno, per consentire l'esecuzione automatizzata senza prompt; mantenere il comportamento interattivo predefinito quando tali parametri non sono forniti. Definire come gestire input mancanti, valori non validi, EOF e conferme, senza introdurre risposte implicite o comportamenti distruttivi.
- **Allineare il contratto CLI allo standard comune.** Definire come questi parametri di presentazione e non-interattività convivono con la configurazione JSON e con l'argomento `-path`, evitando duplicazioni di configurazione operativa. Centralizzare implementazione, documentazione e test di contratto; migrare gli script per gruppi selezionati e verificare sia le modalità interattive sia quelle automatizzate.

## Strumenti di consultazione del progetto

- **Sviluppare un viewer di `project.json`** che consenta di selezionare le sezioni da consultare e visualizzare in modo leggibile configurazione, stato e TODO del progetto. Attività futura, da affrontare dopo il consolidamento del modello e del relativo schema.

## Manutenzione della documentazione dell'assistente

- **Introdurre un livello di astrazione per le direttive dell'assistente.** Definire una fonte di livello superiore che raccolga principi fondamentali, gerarchia e regole comuni, da cui derivino in modo coerente `docs/assistente/comportamento.md` e `docs/assistente/ruolo-e-procedure.md`. Chiarire responsabilità e confini dei tre livelli, eliminare sovrapposizioni e duplicazioni e aggiornare i rimandi tra i documenti. Valutare in questa progettazione se e come una configurazione globale dell'assistente debba essere separata dalla configurazione centralizzata degli strumenti di progetto già descritta più avanti.

## Fase futura — configurazione e autorizzazione centralizzate

**Prerequisito:** avviare questa fase soltanto dopo aver completato la conversione degli strumenti da Bash/PowerShell a Python e aver consolidato il loro funzionamento sulle piattaforme previste. Non anticipare questa implementazione durante la fase di conversione.

Obiettivo: fare in modo che gli strumenti del progetto si adeguino a una configurazione centrale, senza mantenere nei singoli script elenchi o controlli duplicati relativi alle piattaforme e ai target.

La soluzione prevede due componenti:

**Impatto su `update-environment`:** lo script Python Linux è stato verificato su una VM Ubuntu vergine, inclusa la predisposizione delle directory necessarie. La versione attuale resta però intermedia rispetto all'architettura centralizzata: quando verrà ripreso e definito il file di configurazione globale, `update-environment` dovrà essere rivisto per consumare la configurazione comune e non mantenere una configurazione autonoma parallela. Questa integrazione appartiene a questa fase futura e non va anticipata durante la chiusura della conversione Bash → Python.

1. **Catalogo centrale JSON**
   - Organizzazione gerarchica: piattaforma host → target → categoria operativa.
   - Per piattaforme, target e categorie indicare separatamente se il supporto è implementato e se l'utilizzo è abilitato.
   - Le categorie comprendono le operazioni del progetto, per esempio preparazione/aggiornamento dell'ambiente, setup, compilazione, test, avvio, packaging, distribuzione, diagnostica e pulizia.
   - Il catalogo è la fonte comune letta dagli strumenti; non contiene la logica specifica per eseguire le operazioni.

2. **Controllore Python comune**
   - Un unico componente, richiamato dagli strumenti prima di iniziare il lavoro.
   - Riceve quattro informazioni: piattaforma, target, categoria operativa e nome descrittivo del modulo chiamante (`module_name`).
   - Legge e valida il catalogo e verifica, in sequenza, che piattaforma, target e categoria siano implementati e abilitati.
   - Restituisce un risultato strutturato di autorizzazione o diniego, con codice e messaggio diagnostico già composto e identificazione del modulo chiamante.
   - Non stampa messaggi e non gestisce i log: lo strumento chiamante decide come visualizzare o registrare il messaggio e prosegue soltanto se l'esito è autorizzato.
   - Il controllo deve essere applicato anche agli avvii diretti degli strumenti, non soltanto alle esecuzioni tramite VS Code Tasks o orchestratori.

La distinzione tra supporto implementato, utilizzo abilitato e ambiente effettivamente pronto deve rimanere esplicita: la disponibilità delle dipendenze è una verifica operativa separata dall'autorizzazione.

**Caso di verifica successivo:** estendere il supporto Android agli host Windows e macOS, dove tecnicamente possibile, usando questa estensione come prova concreta della capacità di configurazione e aggiornamento multipiattaforma degli strumenti comuni. Questa verifica viene affrontata soltanto dopo il completamento e il consolidamento delle fasi precedenti.

## Idee non pianificate

- Impostazioni applicative per preferenze e logging.
- Rotazione e conservazione configurabile dei log.
- Cloud Browser e supporto a provider cloud aggiuntivi.

Queste voci sono proposte, non decisioni né funzionalità implementate. Non trasformarle in attività operative finché non viene definito un requisito concreto.

## Manutenzione

Quando un obiettivo viene approvato, descriverne requisito e criteri di completamento. Se emerge un difetto riproducibile, spostarlo nel [registro dei problemi aperti](../targets/README.md). Evitare di duplicare stati, percorsi e risultati dei test.


**Ultimo aggiornamento:** 2026-12-27 — aggiunto il viewer di `project.json` tra gli strumenti futuri di consultazione.
