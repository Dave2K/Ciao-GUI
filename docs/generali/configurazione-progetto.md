# Configurazione astratta del progetto

## Scopo

Definire un modello che descriva un progetto software come entità autonoma, senza identificarlo con una singola repository e senza confondere la sua struttura con quella degli strumenti usati per svilupparlo.

Il modello descrive che cosa realizza il progetto, come è organizzato, quali tecnologie impiega, su quali piattaforme opera, quali ambienti possono essere usati per svilupparlo e quali destinazioni di build o distribuzione sono previste.

Questo documento registra il modello concettuale in corso di validazione. **Non definisce ancora uno schema JSON definitivo né introduce una configurazione eseguibile.**

## Principi del modello

1. **Il progetto non coincide con una repository.** L'identità del progetto è indipendente dai nomi delle repository che ne ospitano sorgenti, configurazioni o artefatti.
2. **Il prodotto non coincide con il progetto.** Un progetto può realizzare uno o più prodotti; può anche contenere componenti riutilizzabili senza un prodotto distribuibile autonomo.
3. **I componenti descrivono la struttura logica.** Applicazioni, servizi e librerie hanno responsabilità identificabili e possono essere condivisi da più prodotti.
4. **Le repository descrivono la collocazione versionata.** Una repository può contenere più componenti e un componente può avere contenuti distribuiti su più repository; non si assume una corrispondenza uno-a-uno.
5. **Le tecnologie descrivono come è realizzato un componente.** Linguaggi, framework, librerie, runtime e strumenti di build devono essere distinguibili per tipologia e ruolo.
6. **Piattaforma, host e target sono concetti distinti.** La piattaforma identifica un ambiente tecnologico; l'host è l'ambiente sul quale si sviluppa o compila; il target è la destinazione per cui si costruisce o distribuisce un prodotto o componente.
7. **Il modello è descrittivo, non operativo.** Non deve contenere comandi, task, autorizzazioni, disponibilità momentanea degli strumenti o risultati dettagliati delle esecuzioni.
8. **Le informazioni devono avere una fonte canonica.** La configurazione conterrà identificatori e riferimenti essenziali, senza duplicare documentazione architetturale, istruzioni o registri di test.

## Entità concettuali

Le entità seguenti costituiscono la prima proposta del modello. I nomi sono concettuali e non sono ancora nomi di proprietà JSON.

### Project — Progetto

Rappresenta l'unità autonoma di identità e governo.

Informazioni concettuali:
- identificatore stabile;
- nome e descrizione;
- ambito e obiettivi;
- eventuali riferimenti esterni.

Il nome del progetto non deve essere dedotto dal nome di una repository o di un prodotto.

### Product — Prodotto

Rappresenta ciò che il progetto realizza e rende disponibile a utenti o sistemi.

Un progetto può avere più prodotti, oppure nessun prodotto distribuibile autonomamente se il suo risultato è costituito da librerie o componenti riutilizzabili.

### Component — Componente

Rappresenta un'unità logica con una responsabilità riconoscibile. Le tipologie iniziali da considerare sono:
- applicazione;
- servizio;
- libreria;
- componente condiviso;
- modulo o sottosistema significativo.

Il componente non deve diventare una copia dell'albero dei sorgenti: il livello di dettaglio deve restare architetturale e stabile.

### Repository — Repository

Rappresenta un contenitore versionato gestito da un sistema di controllo versione.

Informazioni concettuali:
- identificatore stabile nel progetto;
- provider e indirizzo remoto;
- ruolo della repository;
- componenti ospitati o mantenuti;
- eventuali relazioni con altre repository.

Il branch corrente, la working tree e lo stato di sincronizzazione sono dati operativi temporanei e non appartengono alla descrizione strutturale del progetto.

### Technology — Tecnologia

Rappresenta una tecnologia impiegata da uno o più componenti.

La tecnologia deve avere una tipologia, almeno distinguendo:
- linguaggio;
- framework;
- libreria;
- runtime;
- toolchain o sistema di build;
- tecnologia di persistenza o integrazione, quando rilevante.

La versione puntuale installata su un host è configurazione operativa; eventuali vincoli di versione richiesti dal progetto possono essere descritti come requisiti tecnologici.

### Platform — Piattaforma

Rappresenta una famiglia o un ambiente tecnologico sul quale un componente opera, viene eseguito o con cui si integra.

Esempi: Linux, Windows, macOS, Android, iOS e browser Web. Una piattaforma può richiedere ulteriori attributi, come architettura CPU, ABI o runtime, senza trasformare ogni combinazione in una nuova entità di primo livello.

### Host — Host di sviluppo/build

Rappresenta l'ambiente sul quale vengono svolte attività di sviluppo, configurazione, compilazione o test.

Esempi: Kubuntu su macchina fisica, Windows su macchina virtuale, macOS su host dedicato. L'host può essere descritto mediante una piattaforma e attributi ambientali pertinenti.

Il modello del progetto può elencare gli host di riferimento, ma non deve registrarne lo stato momentaneo, le directory locali, i pacchetti installati o le autorizzazioni operative.

### Target — Destinazione

Rappresenta un profilo di destinazione concreto per un prodotto o componente: ambiente di esecuzione o distribuzione e, quando pertinente, profilo di compilazione.

Esempi: Native Desktop, Android, iOS e Web Browser. Un target può corrispondere a più piattaforme (per esempio Native Desktop può comprendere Linux, Windows e macOS) e può specificare architettura, ABI, runtime, formato o profilo di distribuzione.

Il target logico del progetto non va confuso con il target triple di una toolchain, come `x86_64-unknown-linux-gnu` o `wasm32-unknown-unknown`: quest'ultimo è un dettaglio tecnico di compilazione, eventualmente associato al profilo di destinazione.

Un target non è un host: Kubuntu può essere host di sviluppo per target Native Linux, Android e Web.

## Relazioni e cardinalità

Le cardinalità seguenti sono regole concettuali iniziali. Le relazioni opzionali devono poter essere assenti senza rendere invalida la descrizione del progetto.

| Relazione | Cardinalità concettuale | Significato |
|---|---:|---|
| Project → Product | 1:N, anche zero prodotti | Il progetto può realizzare più prodotti |
| Project → Component | 1:N | Il progetto raccoglie i componenti che lo costituiscono |
| Project → Repository | 1:N | Il progetto può usare più repository |
| Product ↔ Component | N:M | Un prodotto è composto da componenti; un componente può essere condiviso |
| Repository ↔ Component | N:M | Una repository può ospitare più componenti; un componente può coinvolgere più repository |
| Component ↔ Technology | N:M | Un componente può usare più tecnologie e una tecnologia può essere condivisa |
| Component ↔ Component | N:M | I componenti possono dipendere o integrarsi tra loro |
| Component/Product ↔ Target | N:M | Più componenti o prodotti possono essere destinati a più target |
| Target ↔ Platform | N:M | Un profilo di destinazione può comprendere più piattaforme e una piattaforma può essere usata da più target |
| Host → Platform | N:1 (profilo principale) | Ogni host è descritto tramite la propria piattaforma principale |

Le relazioni tra componenti devono avere un tipo esplicito, per esempio dipendenza, integrazione o inclusione. Non basta un collegamento generico se il significato è rilevante per comprendere l'architettura.

La relazione operativa «questo host può compilare o verificare questo target» non è una relazione strutturale del progetto: appartiene alla configurazione operativa degli strumenti, che deve tenere conto anche di toolchain, prerequisiti e abilitazioni effettive.

Le cardinalità non impongono che ogni relazione sia dichiarata in entrambe le direzioni nel futuro formato: lo schema concreto dovrà evitare duplicazioni e definire una sola rappresentazione canonica per ciascun legame.

## Supporto, implementazione e verifica

Non confondere tre stati differenti:
- **previsto:** il progetto dichiara l'intenzione di supportare un target;
- **implementato:** esiste un'implementazione pertinente;
- **verificato:** esiste un'evidenza di verifica per uno specifico scenario e ambiente.

Questi stati descrivono la maturità del supporto, non la disponibilità momentanea di un host o di uno strumento. Le evidenze dettagliate restano nelle fonti di test e nei documenti dei target; la configurazione potrà contenere uno stato sintetico e un riferimento alla fonte canonica.

## Confini con le altre configurazioni

È necessario mantenere distinti tre livelli:

| Livello | Responsabilità |
|---|---|
| Configurazione del progetto | Descrive identità, prodotti, componenti, repository, tecnologie, piattaforme, host di riferimento e target. |
| Configurazione operativa degli strumenti | Stabilisce quali operazioni e categorie sono supportate o abilitate per host e target e quali prerequisiti operativi sono richiesti. |
| Sistema documentale e istruzioni | Definisce come organizzare e mantenere documentazione, direttive, comportamento dell'assistente, trace, decisioni ed evidenze. |

Il catalogo operativo degli strumenti non sostituisce la configurazione del progetto. Analogamente, le istruzioni dell'assistente non sono attributi descrittivi del prodotto. I percorsi locali dei cloni, le versioni installate e i risultati delle esecuzioni appartengono ai livelli operativi o documentali appropriati.

## Applicazione del modello a Ciao-GUI

Ciao-GUI è il primo caso di verifica. La seguente mappatura è ricavata dalla documentazione generale corrente e serve a verificare la capacità espressiva del modello; non è ancora una configurazione formale né sostituisce i manifest e le guide tecniche.

| Entità | Istanza concettuale | Osservazioni |
|---|---|---|
| Project | Ciao-GUI | Identità del progetto, distinta da `Dave2K/Ciao-GUI` |
| Product | Applicazione Ciao-GUI | Un prodotto con più modalità/interfacce di distribuzione |
| Component | `ciao-core` | Libreria Rust di dominio condivisa |
| Component | `ciao-i18n` | Libreria Rust di localizzazione condivisa |
| Component | Native | Applicazione Rust/Slint |
| Component | Web | Applicazione Rust/Leptos/WebAssembly |
| Component | Web Server | Servizio host locale per OAuth e trasferimenti Google Drive |
| Component | Asset condivisi | Risorse utilizzate dalle interfacce |
| Repository | `Dave2K/Ciao-GUI` | Repository attualmente documentata; contiene i componenti elencati |
| Technology | Rust, Slint, Leptos, WebAssembly, HTML/CSS, Cargo, Trunk | Tecnologie con ruoli differenti; non sono un elenco omogeneo |
| Platform | Linux, Windows, macOS, Android, iOS, Web Browser | Famiglie/ambienti di esecuzione documentati |
| Host | Kubuntu/Linux, Windows, macOS | Host di sviluppo distinti; il dettaglio operativo è mantenuto altrove |
| Target | Native Desktop, Android, iOS, Web | Destinazioni da associare ai componenti effettivamente pertinenti |

### Relazioni candidate tra i componenti

La documentazione architetturale consente di formulare questa prima mappa delle relazioni. È una vista concettuale, non un grafo di dipendenze completo né un dato già pronto per la configurazione.

| Elemento | Relazione | Elemento collegato |
|---|---|---|
| Prodotto Ciao-GUI | è realizzato tramite | Applicazione Native |
| Prodotto Ciao-GUI | è realizzato tramite | Applicazione Web |
| Applicazione Native | usa | `ciao-core` |
| Applicazione Native | usa | `ciao-i18n` |
| Applicazione Native | usa | Asset condivisi |
| Applicazione Web | usa | `ciao-core` |
| Applicazione Web | usa | `ciao-i18n` |
| Applicazione Web | usa | Asset condivisi |
| Web Server | usa | `ciao-core` |
| Applicazione Web | comunica a runtime con | Web Server |
| Repository `Dave2K/Ciao-GUI` | contiene | I componenti elencati in questa mappa |

Le tecnologie vanno associate ai componenti, non soltanto al progetto nel suo insieme: Rust è condiviso dai componenti applicativi e dalle librerie; Slint caratterizza Native; Leptos e WebAssembly caratterizzano Web; Cargo e Trunk sono strumenti della toolchain con ruoli differenti. La configurazione dovrà poter esprimere queste associazioni senza appiattirle in una lista indistinta.

### Associazione preliminare tra componenti e target

| Componente | Target da rappresentare | Nota |
|---|---|---|
| Applicazione Native | Linux Desktop, Windows Desktop, macOS Desktop, Android, iOS | La documentazione descrive questi target Native; lo stato di verifica va mantenuto nelle rispettive guide |
| Applicazione Web | Web Browser | Client CSR/WebAssembly eseguito nel browser |
| Web Server | Host Linux/Windows per lo sviluppo e l'integrazione documentati | È un servizio host separato dal bundle WebAssembly; non dedurre supporto macOS dalla sola presenza del codice |

Questa tabella non definisce la relazione host-target operativa: distingue i target applicativi dai sistemi sui quali i servizi di supporto vengono eseguiti. La disponibilità di build, test e avvio su ciascun host resta nella configurazione operativa e nelle evidenze specifiche.

La mappatura mette in evidenza che:
- il prodotto può essere unico anche se offre interfacce e pacchetti distinti;
- i componenti condivisi sono collegati a più applicazioni;
- una singola repository può contenere componenti con ruoli e tecnologie differenti;
- Kubuntu è un host, mentre Android e Web sono target raggiungibili da quell'host;
- la lista delle piattaforme non equivale automaticamente a una dichiarazione di supporto verificato per ogni combinazione.

Prima di trasformare questa mappatura in dati strutturati, verificare le associazioni puntuali tra componenti, target e tecnologie contro architettura, workspace Cargo e documentazione dei singoli target.

## Verifica di robustezza del modello

Il modello viene sottoposto a casi astratti diversi da Ciao-GUI per evitare che le entità siano modellate soltanto sulle caratteristiche del primo progetto.

| Caso | Struttura rappresentabile | Esito concettuale |
|---|---|---|
| Applicazione CLI semplice | Un progetto, un prodotto, un componente principale, una repository, un host e un target | Coperto; le entità non richiedono molteplicità artificiale |
| Progetto multi-prodotto | Più prodotti che condividono librerie e componenti, anche con target diversi | Coperto dalle relazioni N:M tra Product, Component e Target |
| Progetto multi-repository | Componenti distribuiti tra repository diverse e dipendenze tra componenti | Coperto dalle relazioni N:M e dai legami tipizzati tra componenti |
| Progetto di sole librerie | Nessun prodotto distribuibile autonomamente, componenti pubblicabili o riutilizzabili | Coperto consentendo zero Product; resta da chiarire in una fase successiva come descrivere pacchetti e canali di pubblicazione |

La verifica fa emergere due confini da preservare:
- il target è un profilo logico di destinazione, non necessariamente una singola piattaforma o un target triple di compilazione;
- la compatibilità operativa tra host e target non va codificata nella descrizione strutturale del progetto.

Pacchetti pubblicabili, artefatti prodotti e canali di distribuzione potrebbero richiedere un concetto aggiuntivo. Non vengono introdotti ora: prima occorre stabilire se siano parte del modello del prodotto oppure se debbano appartenere a una successiva estensione dedicata alla distribuzione.

## Sequenza di progettazione

### Fase 1 — Modello del progetto

- Validare le entità e le relazioni descritte in questo documento.
- Verificare che il modello rappresenti progetti piccoli, progetti multi-prodotto e progetti distribuiti su più repository.
- Applicare il modello a Ciao-GUI e correggere le ambiguità emerse.
- Identificare le informazioni che appartengono al progetto, quelle proprie di una repository e quelle condivise.

### Fase 2 — Rappresentazione concreta

- Solo dopo aver consolidato il modello concettuale, scegliere formato, schema e collocazione del file di configurazione.
- Valutare come rappresentare identificatori e relazioni senza duplicare le fonti canoniche.
- Definire validazione, compatibilità/versionamento e modalità di mantenimento coerenti con le repository descritte.

La scelta di un file come `project.json` è un'ipotesi di formato, non una decisione già assunta.

### Fase 3 — Sistema documentale

Dopo aver consolidato il modo di descrivere e organizzare un progetto concreto, affrontare separatamente l'astrazione del sistema documentale: organizzazione dei file, livelli di istruzioni, comportamento dell'assistente, documentazione, decisioni, trace, evidenze, regole di aggiornamento e ciclo di vita.

Questa fase non deve anticipare o condizionare la definizione del modello del progetto. Il modello documentale dovrà poter essere applicato a un progetto già descritto, senza confondersi con i suoi dati.

## Stato

- Impostazione concettuale: in validazione.
- Entità iniziali: Project, Product, Component, Repository, Technology, Platform, Host e Target.
- Relazioni e cardinalità: prima proposta documentata e verificata concettualmente su casi semplici, multi-prodotto, multi-repository e librerie.
- Formato e schema: non definiti.
- Configurazione concreta di Ciao-GUI: non ancora creata.
- Astrazione del sistema documentale: fase successiva, non inclusa in questo primo obiettivo.

## Manutenzione

Aggiornare questo documento quando vengono prese decisioni sul modello concettuale. Quando il modello sarà consolidato, trasferire le decisioni stabili nella configurazione e nella documentazione canonica appropriate, evitando di mantenere qui copie discordanti.

**Ultimo aggiornamento:** 2026-12-26 — esplicitate le entità Host e Target, le cardinalità iniziali e la prima mappatura concettuale di Ciao-GUI.
