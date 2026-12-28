# Roadmap

La roadmap contiene soltanto obiettivi futuri. I difetti concreti e le verifiche residue sono nel [registro dei problemi aperti](../targets/README.md).

## Priorità di prodotto e manutenzione

La baseline dell'infrastruttura Linux/Android e il contratto centralizzato restano il riferimento. La fase macOS è stata riaperta esplicitamente: oltre alle conversioni Bash→Python specifiche dell'host, comprende la compatibilità su macOS delle componenti Python condivise già presenti nel flusso Linux e la verifica dei relativi test. Windows resta parcheggiato. L'allineamento dei test funzionali Native iOS agli scenari Android è compreso nel lavoro iOS svolto da host macOS, con verifiche distinte su Simulator e iPhone reale.

1. Allineare gli strumenti Linux e macOS: convertire in Python gli script Bash specifici macOS e verificare su host macOS le componenti Python già presenti su Linux che sono condivise o necessarie anche su questo host. Mantenere la logica comune allineata e isolare le differenze tramite adattatori; non portare automaticamente gli strumenti esclusivamente Linux. Allineare contestualmente task VS Code, test e documentazione. La fase macOS è riaperta; Windows resta sospeso.
2. Allineare e completare la copertura UI multipiattaforma: portare su macOS gli E2E Native Desktop Slint e Web Playwright già presenti su Linux; confrontare gli scenari funzionali Native Android (avvio/smoke, navigazione, Indovinello, To Do/CRUD, persistenza e uscita) con gli equivalenti iOS, implementandoli con automazione nativa per Simulator e iPhone reale. Non riutilizzare su iOS l'infrastruttura esclusiva Android (ADB/AVD, Activity, APK, Gradle/NDK). Windows resta fuori dalla fase corrente. Aggiornare suite, report e task VS Code dove tecnicamente supportato.
3. Stabilizzare i flussi Google Drive Native/Web per i target supportati.
4. Completare l'allineamento responsive Native.
5. Migliorare accessibilità, navigazione da tastiera e gestione degli errori Web.
6. Valutare la pubblicazione Web con backend HTTPS remoto.
7. Valutare PWA e funzionalità offline.
8. Valutare ulteriori lingue oltre all'italiano.

## Interfaccia CLI e interazione degli script


- **Condividere il nucleo comune degli updater Linux, Windows e macOS.** Dopo il completamento delle conversioni e dell'allineamento funzionale dei rispettivi script, valutare l'estrazione in un modulo Python condiviso delle funzionalità realmente indipendenti dal sistema operativo (ad esempio esecuzione dei comandi, gestione degli errori, parsing e confronto delle versioni e utilità comuni per le estensioni VS Code). Mantenere entrypoint distinti per Linux, Windows e macOS, con adattatori e flussi specifici per ciascun sistema operativo e i relativi strumenti. Definire test comuni per il modulo condiviso e test specifici per gli adattatori, evitando duplicazioni senza forzare in un unico flusso operazioni che hanno prerequisiti diversi.

- **Estendere la convenzione comune di messaggistica e filtraggio dell'output.** La suite di test Python adotta già l'output essenziale predefinito e `--verbose` per la diagnostica completa; estendere questa convenzione agli altri strumenti che orchestrano test o verifiche, senza introdurre flag negli strumenti operativi non dedicati ai test. Definire per ciascun gruppo di strumenti i messaggi mostrati, i canali stdout/stderr e il comportamento predefinito, mantenendo invariati esiti, report e codici di uscita.
- **Rendere non interattivi gli script selezionati.** Aggiungere parametri opzionali soltanto agli script che ne hanno bisogno, per consentire l'esecuzione automatizzata senza prompt; mantenere il comportamento interattivo predefinito quando tali parametri non sono forniti. Definire come gestire input mancanti, valori non validi, EOF e conferme, senza introdurre risposte implicite o comportamenti distruttivi.
- **Allineare il contratto CLI allo standard comune.** Definire come questi parametri di presentazione e non-interattività convivono con la configurazione JSON e con l'argomento `-c`, evitando duplicazioni di configurazione operativa. Centralizzare implementazione, documentazione e test di contratto; migrare gli script per gruppi selezionati e verificare sia le modalità interattive sia quelle automatizzate.

## Strumenti di consultazione del progetto

- **Sviluppare un viewer di `project.json`** che consenta di selezionare le sezioni da consultare e visualizzare in modo leggibile configurazione, stato e TODO del progetto. Attività futura, da affrontare dopo il consolidamento del modello e del relativo schema.

## Manutenzione della documentazione dell'assistente

- **Introdurre un livello di astrazione per le direttive dell'assistente.** Definire una fonte di livello superiore che raccolga principi fondamentali, gerarchia e regole comuni, da cui derivino in modo coerente `docs/assistente/comportamento.md` e `docs/assistente/ruolo-e-procedure.md`. Chiarire responsabilità e confini dei tre livelli, eliminare sovrapposizioni e duplicazioni e aggiornare i rimandi tra i documenti. Valutare in questa progettazione se e come una configurazione globale dell'assistente debba essere separata dalla configurazione centralizzata degli strumenti di progetto già descritta più avanti.

## Fase prioritaria — configurazione centralizzata in project.json

**Decisione:** anticipare la centralizzazione della configurazione rispetto al completamento della conversione Bash/PowerShell → Python. Il contratto `project.json` v2 è stato implementato per la tranche Linux/Android; la fase macOS è stata successivamente riaperta e procede con il perimetro descritto nella sezione iniziale. Le conversioni Windows restano sospese; gli strumenti di ogni fase devono essere adeguati al contratto centrale prima di estendere la migrazione.

**Obiettivo:** rendere `project.json` la fonte strutturata unica per i dati propri del progetto, inclusi modello architetturale, piattaforme, host, target, funzionalità, abilitazioni e configurazioni operative condivise. La documentazione resta la fonte delle spiegazioni e delle procedure dettagliate; non deve duplicare i valori configurabili.

La fase è articolata in passaggi verificabili:

1. **Contratto e modello dati — IMPLEMENTATO v2:** il contratto versionato comprende configurazione operativa, matrice host-target, categorie di operazione, funzionalità, toolchain, requisiti, versioni e build layout. Distinguere sempre supporto previsto, implementazione disponibile, abilitazione e verifica.
2. **Schema e validatore — IMPLEMENTATI e CI PASS:** JSON Schema v2, controlli semantici, esempi generici e test aggiornati; introdurre fixture di test dedicate, incluso `project-test.json` quando utile.
3. **Lettore comune — IMPLEMENTATO:** componente Python per caricare `project.json` (o il file indicato da `-c FILE`) con risoluzione indipendente dal cwd e controlli minimi del contratto; la risoluzione del file non deve dipendere dalla directory corrente.
4. **Migrazione degli strumenti — Linux integrato, migrazione multipiattaforma PARZIALE:** `setup-build`, updater Linux, launcher Native/Web, suite di test, Native/Web E2E e tool Android (lifecycle, builder, runner) usano `project.json` e `execution.build_layout`. La PR #55 ha centralizzato il layout Linux e aggiornato l'updater/toolchain latest-stable; PR #59 ha aggiunto la riparazione della SDK Platform incompleta; PR #60 ha corretto il filtro delle system image, limitandole a API numeriche associate a SDK Platform stabili. Restano fuori dal JSON segreti, credenziali, identificativi runtime dei dispositivi, stato volatile e preferenze strettamente locali. La migrazione Windows/macOS non viene proseguita in questa fase.
5. **CI Linux/Android — CI PR PASS, post-merge in verifica:** la CI esegue updater desktop/Web su Ubuntu, setup-build, i passi `test-runner` e `setup-environment`, infrastruttura Native/Web, UI E2E su Xvfb e suite Android su emulatori Phone/Tablet con API stabile risolta dinamicamente. La PR #60 ha superato tutti i 6 job. La run post-merge [52254171660](https://github.com/Dave2K/Ciao-GUI/actions/runs/52254171660) è stata avviata sul commit `151d5afa31492c4226e574d8fa46636a095d3041`; il PASS completo è ancora da verificare. **Conferma Linux locale — PENDENTE:** ripetere update e `--check-only` dopo il PASS post-merge; limitare le prove locali agli aspetti specifici dell'host non riproducibili su runner.
6. **Preparazione multipiattaforma:** Windows resta **PARCHEGGIATO**. La fase macOS è **RIAPERTA** per le attività di conversione Python e compatibilità inter-host; iOS è incluso limitatamente all'allineamento della copertura funzionale Native Android/iOS da host macOS, con verifiche distinte su Simulator e iPhone reale.
7. **Ripresa della conversione:** conversioni Bash macOS/iOS riaperte e in corso secondo la fase documentata in `docs/targets/macos/README.md`; conversioni Windows ancora **PARCHEGGIATE** fino a una selezione esplicita della relativa fase.

**Politica delle versioni:** evitare pin di release correnti. Quando esiste un requisito di compatibilità, dichiarare soltanto la versione minima e accettare versioni successive; per le toolchain aggiornabili risolvere e installare la release stabile più recente dai cataloghi ufficiali, verificando integrità/checksum quando disponibili. Escludere preview, Beta e Canary dagli aggiornamenti ordinari. Le versioni minime di runtime dell'app (ad esempio `minSdk`) sono requisiti di compatibilità e restano distinte dalle versioni della toolchain.

Il file centrale non deve contenere stato runtime volatile (tool installati, dispositivi collegati, esiti dell'ultima esecuzione), credenziali o percorsi assoluti specifici dell'utente. Il layout relativo e convenzionale degli artefatti di progetto può invece essere configurato centralmente. Le guide continuano a spiegare procedure, motivazioni, vincoli e verifiche; i valori strutturati devono avere una sola fonte canonica.

## Idee non pianificate

- Impostazioni applicative per preferenze e logging.
- Rotazione e conservazione configurabile dei log.
- Cloud Browser e supporto a provider cloud aggiuntivi.

Queste voci sono proposte, non decisioni né funzionalità implementate. Non trasformarle in attività operative finché non viene definito un requisito concreto.

## Manutenzione

Quando un obiettivo viene approvato, descriverne requisito e criteri di completamento. Se emerge un difetto riproducibile, spostarlo nel [registro dei problemi aperti](../targets/README.md). Evitare di duplicare stati, percorsi e risultati dei test.

**Ultimo aggiornamento:** 2026-12-29 — fase macOS riaperta per la conversione Python, la compatibilità su macOS del codice Python condiviso proveniente da Linux e l'allineamento della copertura Native iOS agli scenari Android.
