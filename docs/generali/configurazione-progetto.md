# Configurazione astratta del progetto

## Scopo

Definire un modello che descriva un progetto software come entità autonoma, senza identificarlo con una singola repository e senza confondere la sua struttura con quella degli strumenti usati per svilupparlo.

Il modello dovrà permettere di comprendere il progetto a partire dalla sua identità e dalle sue caratteristiche: che cosa realizza, quali tecnologie impiega, quali piattaforme e target supporta, da quali componenti è composto e in quali repository sono mantenuti i relativi sorgenti.

Questo documento registra l'impostazione concordata e guida la progettazione. **Non definisce ancora uno schema JSON definitivo né introduce una configurazione eseguibile.**

## Principi del modello

1. **Il progetto non coincide con una repository.** Il nome e l'identità del progetto sono indipendenti dai nomi delle repository che ne ospitano il codice o gli artefatti.
2. **Le repository sono elementi del progetto.** Una repository può contenere uno o più componenti; un progetto può essere distribuito su più repository. Il modello deve descrivere il ruolo e la relazione di ciascuna repository, senza assumere una corrispondenza uno-a-uno.
3. **Tecnologie e linguaggi descrivono l'implementazione.** Vanno distinti linguaggi, framework, toolchain e tecnologie di supporto, evitando di dedurre l'identità del progetto dai soli manifest presenti in una repository.
4. **Piattaforme, host e target non sono sinonimi.** Il modello deve poter descrivere le piattaforme supportate e distinguere l'ambiente sul quale si sviluppa o compila (host) dal prodotto o ambiente verso cui si costruisce (target).
5. **Componenti e responsabilità descrivono la struttura logica.** Il modello deve rendere leggibili i principali sottosistemi e le loro relazioni senza replicare l'intera documentazione architetturale.
6. **Descrizione e operatività restano separate.** La configurazione del progetto descrive il progetto; non deve diventare un catalogo di comandi, task, autorizzazioni o disponibilità dell'ambiente.

## Informazioni da rappresentare

Il modello dovrà essere valutato almeno rispetto a queste aree:

- **Identità:** identificatore stabile, nome del progetto, descrizione e ambito funzionale. Il nome non deve essere ricavato automaticamente dal nome di una repository.
- **Tecnologie:** linguaggi, framework, librerie e toolchain rilevanti, con la possibilità di distinguere uso principale e uso ausiliario.
- **Piattaforme e target:** sistemi e ambienti supportati, distinguendo supporto previsto, supporto implementato e stato di verifica quando tali informazioni risultano utili e sostenibili.
- **Componenti:** applicazioni, servizi, librerie e moduli principali, con responsabilità e relazioni essenziali.
- **Repository:** identificativo e indirizzo della repository, ruolo nel progetto, componenti contenuti e relazioni con le altre repository.
- **Relazioni:** collegamenti tra componenti, tecnologie, piattaforme, target e repository, evitando elenchi indipendenti che non descrivono come gli elementi si compongono.

L'elenco è un perimetro di analisi, non la definizione anticipata dei nomi o dei tipi dei campi.

## Confini con le altre configurazioni

È necessario mantenere distinti tre livelli:

| Livello | Responsabilità |
|---|---|
| Configurazione del progetto | Descrive identità, tecnologie, piattaforme, target, componenti e repository del progetto. |
| Configurazione operativa degli strumenti | Stabilisce quali operazioni e categorie sono supportate o abilitate per host e target; è il tema del catalogo centrale e del controllore Python già previsto nella roadmap. |
| Sistema documentale e istruzioni | Definisce come organizzare e mantenere documentazione, direttive, comportamento dell'assistente, trace, decisioni ed evidenze. È un obiettivo successivo e distinto. |

Il catalogo operativo degli strumenti non sostituisce la configurazione del progetto: risponde a una domanda diversa. Analogamente, le istruzioni dell'assistente non sono attributi descrittivi del prodotto.

## Sequenza di progettazione

### Fase 1 — Modello del progetto

- Definire i concetti e le relazioni che descrivono un progetto indipendentemente dalle sue repository.
- Verificare che il modello rappresenti linguaggi, tecnologie, piattaforme, host, target, componenti e repository senza sovrapposizioni.
- Applicare il modello a Ciao-GUI come caso concreto, usando le informazioni già documentate e verificando ogni dato contro le fonti canoniche.
- Identificare le informazioni che appartengono al progetto, quelle proprie di una repository e quelle condivise.

### Fase 2 — Rappresentazione concreta

- Solo dopo aver consolidato il modello concettuale, scegliere formato, schema e collocazione del file di configurazione.
- Valutare come rappresentare riferimenti e relazioni senza duplicare le fonti canoniche.
- Definire come validare la configurazione e come mantenerla coerente con le repository che descrive.

La scelta di un file come `project.json` è un'ipotesi di formato, non una decisione già assunta.

### Fase 3 — Sistema documentale

Dopo aver consolidato il modo di descrivere e organizzare un progetto concreto, affrontare separatamente l'astrazione del sistema documentale: organizzazione dei file, livelli di istruzioni, comportamento dell'assistente, documentazione, decisioni, trace, evidenze, regole di aggiornamento e ciclo di vita.

Questa fase non deve anticipare o condizionare la definizione del modello del progetto. Il modello documentale dovrà poter essere applicato a un progetto già descritto, senza confondersi con i suoi dati.

## Applicazione a Ciao-GUI

Ciao-GUI è il primo caso di verifica del modello. La configurazione dovrà descrivere il progetto Ciao-GUI come prodotto multipiattaforma, non limitarsi a ripetere il nome della repository `Dave2K/Ciao-GUI`.

Le informazioni concrete dovranno essere ricavate dalle fonti generali e dai manifest pertinenti. In particolare, la documentazione corrente descrive già applicazioni Native e Web, componenti Rust condivisi e target multipiattaforma: questi elementi costituiscono materiale di verifica, non uno schema da copiare senza analisi.

## Stato

- Impostazione concettuale: concordata come direzione di lavoro.
- Modello dei dati: da definire.
- Formato e schema: non definiti.
- Configurazione concreta di Ciao-GUI: non ancora creata.
- Astrazione del sistema documentale: fase successiva, non inclusa in questo primo obiettivo.

## Manutenzione

Aggiornare questo documento quando vengono prese decisioni sul modello concettuale. Quando il modello sarà consolidato, trasferire le decisioni stabili nella configurazione e nella documentazione canonica appropriate, evitando di mantenere qui copie discordanti.

**Ultimo aggiornamento:** 2026-12-26 — formalizzata la direzione di progettazione della configurazione astratta del progetto.
