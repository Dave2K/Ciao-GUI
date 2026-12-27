# Configurazione astratta del progetto

## Scopo

Definire un modello che descriva un progetto software come entità autonoma, senza identificarlo con una singola repository e senza confondere la sua struttura con quella degli strumenti usati per svilupparlo.

Il modello descrive che cosa realizza il progetto, come è organizzato, quali tecnologie impiega, su quali piattaforme opera, quali ambienti possono essere usati per svilupparlo e quali destinazioni di build o distribuzione sono previste.

Il modello strutturale originario v1 è stato esteso al contratto v2, che aggiunge la configurazione operativa condivisa. Lo schema v2 e il validatore semantico definiscono il contratto corrente; `project.json` contiene la configurazione concreta dell'istanza. La documentazione specifica dell'istanza continua a descrivere motivazioni, procedure e dettagli non adatti a una rappresentazione strutturata.

## Principi del modello

1. **Il progetto non coincide con una repository.** L'identità del progetto è indipendente dai nomi delle repository che ne ospitano sorgenti, configurazioni o artefatti.
2. **Il prodotto non coincide con il progetto.** Un progetto può realizzare uno o più prodotti; può anche contenere componenti riutilizzabili senza un prodotto distribuibile autonomo.
3. **I componenti descrivono la struttura logica.** Applicazioni, servizi e librerie hanno responsabilità identificabili e possono essere condivisi da più prodotti.
4. **Le repository descrivono la collocazione versionata.** Una repository può contenere più componenti e un componente può avere contenuti distribuiti su più repository; non si assume una corrispondenza uno-a-uno.
5. **Le tecnologie descrivono come è realizzato un componente.** Linguaggi, framework, librerie, runtime e strumenti di build devono essere distinguibili per tipologia e ruolo.
6. **Piattaforma, host e target sono concetti distinti.** La piattaforma identifica un ambiente tecnologico; l'host è l'ambiente sul quale si sviluppa o compila; il target è la destinazione per cui si costruisce o distribuisce un prodotto o componente.
7. **La configurazione separa progetto e stato runtime.** Può contenere abilitazioni, capacità implementate, requisiti, associazioni host-target e parametri operativi condivisi; non contiene disponibilità momentanea degli strumenti, credenziali, percorsi assoluti locali o risultati volatili delle esecuzioni.
8. **Le informazioni devono avere una fonte canonica.** La configurazione contiene i dati strutturati consumati dagli strumenti, senza duplicare spiegazioni architetturali, istruzioni procedurali o registri di test.

## Entità concettuali

Le entità seguenti costituiscono il modello concettuale strutturale. I nomi identificano i tipi del dominio; la loro rappresentazione JSON è definita nella specifica dei dati.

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

Esempi: una distribuzione Linux su macchina fisica, Windows su macchina virtuale, macOS su host dedicato. L'host può essere descritto mediante una piattaforma e attributi ambientali pertinenti.

Il modello del progetto può elencare gli host di riferimento, ma non deve registrarne lo stato momentaneo, le directory locali, i pacchetti installati o le autorizzazioni operative.

### Target — Destinazione

Rappresenta un profilo di destinazione concreto per un prodotto o componente: ambiente di esecuzione o distribuzione e, quando pertinente, profilo di compilazione.

Esempi: Native Desktop, Android, iOS e Web Browser. Un target può corrispondere a più piattaforme (per esempio Native Desktop può comprendere Linux, Windows e macOS) e può specificare architettura, ABI, runtime, formato o profilo di distribuzione.

Il target logico del progetto non va confuso con il target triple di una toolchain, come `x86_64-unknown-linux-gnu` o `wasm32-unknown-unknown`: quest'ultimo è un dettaglio tecnico di compilazione, eventualmente associato al profilo di destinazione.

Un target non è un host: una distribuzione Linux può essere host di sviluppo per target desktop Linux, Android e Web.

### Artifact — Artefatto logico

Rappresenta un tipo di risultato producibile da un prodotto o da un componente, identificato per forma e ruolo, non una singola istanza generata da una build.

Esempi concettuali: eseguibile desktop, APK, pacchetto applicativo iOS, bundle statico Web e binario del servizio Web Server. L'artefatto può essere associato ai prodotti o componenti che lo producono e ai target per i quali è previsto.

Non sono Artifact le singole copie generate: file concreto, percorso sotto `build/`, hash, timestamp, log, report e risultato di una specifica esecuzione appartengono al livello operativo e alle evidenze di build/test. La distinzione evita che la configurazione statica cambi a ogni compilazione.

### Distribution Channel — Canale di distribuzione (estensione futura)

Descrive un canale attraverso il quale un artefatto viene pubblicato o reso disponibile, per esempio uno store, un sito Web o un registry. È distinto sia dal prodotto sia dall'artefatto. Il concetto è riconosciuto come possibile estensione, ma non entra tra le entità iniziali da implementare: va introdotto soltanto quando requisiti concreti di pubblicazione richiederanno di modellare canali, destinazioni e relative relazioni.

## Identificatori stabili

Le entità del modello devono poter essere riferite senza dipendere da nomi visualizzati, directory, nomi dei package, URL Git o altri dettagli che possono cambiare indipendentemente dalla loro identità concettuale.

Regole concettuali:
- ogni entità identificabile dispone di un ID stabile e univoco almeno nell'ambito del progetto;
- rinominare un'entità o spostarne l'implementazione non comporta, da solo, la modifica del suo ID;
- le relazioni fanno riferimento agli ID, non a nomi o percorsi;
- un ID ritirato non viene riassegnato a un'entità diversa;
- eventuali riferimenti tra progetti distinti dovranno qualificare anche l'identità del progetto.

La forma v1 è `prefisso.slug`: prefisso tipizzato per entità e slug minuscolo ASCII composto da lettere, numeri e trattini, senza trattino iniziale o finale. I prefissi sono `project.`, `product.`, `component.`, `repository.`, `technology.`, `platform.`, `host.`, `target.` e `artifact.`. L'unicità è globale nel documento. Gli ID assegnati a una specifica istanza sono riportati nel relativo `project.json`.

## Specifica dei dati — modello strutturale ereditato da v1 (invariato nel contratto v2)

Questa sezione definisce il contratto dati v2 implementato dallo schema canonico `schemas/project.schema.json` e dal validatore semantico dedicato. La collocazione e le caratteristiche implementative del validatore appartengono alla documentazione specifica dell'istanza; la configurazione concreta è mantenuta nel relativo `project.json`.

### Documento radice

Il documento JSON contiene esattamente queste proprietà:

| Proprietà | Tipo | Obbligatoria | Regola |
|---|---|---:|---|
| schema_version | integer | Sì | Valore esatto 2 |
| project | object | Sì | Un solo Project |
| products | array | Sì | Può essere vuoto |
| components | array | Sì | Può essere vuoto |
| repositories | array | Sì | Può essere vuoto |
| technologies | array | Sì | Può essere vuoto |
| platforms | array | Sì | Può essere vuoto |
| hosts | array | Sì | Può essere vuoto |
| targets | array | Sì | Può essere vuoto |
| artifacts | array | Sì | Può essere vuoto |
| relations | array | Sì | Può essere vuoto |
| execution | object | Sì | Configurazione operativa v2 |

Le entità sono dichiarate una sola volta nelle rispettive collezioni. Le relazioni sono centralizzate in relations. L'appartenenza al Project è implicita nel documento: non si introducono relazioni ridondanti project_product, project_component o project_repository.

Tutte le proprietà non dichiarate sono vietate, per evitare che errori di battitura o campi non supportati vengano ignorati silenziosamente.

### Proprietà delle entità

Tutte le entità hanno:
- id: stringa obbligatoria, non vuota e stabile;
- name: stringa obbligatoria e non vuota;
- description: stringa facoltativa, non vuota se presente.

Le proprietà specifiche sono:

| Entità | Proprietà specifiche obbligatorie | Proprietà specifiche facoltative |
|---|---|---|
| Project | — | homepage (URI assoluto) |
| Product | — | — |
| Component | kind | — |
| Repository | — | url (URI assoluto), vcs |
| Technology | kind | — |
| Platform | kind | — |
| Host | roles | — |
| Target | kind | — |
| Artifact | kind | — |

Enumerazioni v1:

| Proprietà | Valori ammessi |
|---|---|
| Component.kind | application, service, library, module, other |
| Repository.vcs | git, other |
| Technology.kind | language, framework, library, runtime, build_tool, toolchain, database, integration, other |
| Platform.kind | operating_system, mobile_os, browser, runtime_environment, other |
| Host.roles | Array non vuoto di development, build, test, general; valori senza duplicati |
| Target.kind | desktop, mobile, web, server, embedded, other |
| Artifact.kind | executable, package, application_bundle, static_bundle, source_package, library_package, other |

Host.roles è un array perché lo stesso host può essere usato per sviluppo, build e test: un singolo valore enum perderebbe questa informazione.

Non si introducono proprietà generiche come metadata, attributes o extra: diventerebbero contenitori non governati e renderebbero il contratto difficile da validare. Nuovi dati richiedono una proprietà esplicita e una revisione dello schema.

### Identificatori: sintassi v1

La sintassi v1 è:

    <tipo>.<slug>

Lo slug:
- usa esclusivamente lettere ASCII minuscole, cifre e trattini;
- inizia con una lettera o una cifra;
- non termina con un trattino;
- non contiene spazi, underscore o separatori aggiuntivi.

Pattern complessivo:

    ^(project|product|component|repository|technology|platform|host|target|artifact)\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$

Il prefisso deve corrispondere al tipo dell'entità. L'ID del Project usa il prefisso project.; le entità nelle collezioni usano il rispettivo prefisso. L'unicità è globale nel documento, non soltanto all'interno della singola collezione.

Lo schema può verificare forma e prefisso; il validatore semantico verifica unicità globale e riferimenti. Il mancato riuso degli ID ritirati richiede uno storico esterno: non è dimostrabile esaminando un singolo documento.

### Relazioni v1

Ogni relazione contiene type, from e to. Gli endpoint sono ID stabili. Le coppie ammesse sono:

| Tipo | from | to | Proprietà specifiche |
|---|---|---|---|
| product_component | Product | Component | — |
| repository_component | Repository | Component | — |
| component_technology | Component | Technology | role obbligatoria; version_constraint facoltativa |
| component_dependency | Component | Component | dependency_kind obbligatoria |
| component_communication | Component | Component | mechanism obbligatoria; direction facoltativa |
| product_target | Product | Target | support obbligatoria; evidence_refs facoltativa |
| component_target | Component | Target | support obbligatoria; evidence_refs facoltativa |
| target_platform | Target | Platform | — |
| host_platform | Host | Platform | — |
| artifact_producer | Product o Component | Artifact | — |
| artifact_target | Artifact | Target | — |

Valori ammessi:

| Proprietà | Valori |
|---|---|
| Technology.role | implementation, build, test, runtime, integration, other |
| Dependency.dependency_kind | build, runtime, development, optional, other |
| Communication.direction | unidirectional, bidirectional |
| Support.support | planned, implemented, verified |

Per component_communication, from identifica l'estremo iniziale e to quello finale; direction indica se il flusso è unidirezionale o bidirezionale. Se omesso, il valore predefinito è unidirectional. mechanism è una stringa non vuota, ad esempio http, ipc o ffi.

Per component_dependency, la direzione è sempre dipendente → dipendenza. Non si aggiunge la relazione inversa. La dipendenza e la comunicazione sono concetti distinti: una comunicazione a runtime non implica una dipendenza di build.

Per component_technology, version_constraint esprime un vincolo richiesto dal progetto, non la versione installata sull'host.

Per product_target e component_target, evidence_refs contiene riferimenti non vuoti a fonti canoniche, come percorsi relativi alla root della repository o URI assoluti. Se support è verified, deve essere presente almeno un riferimento. La presenza del riferimento non prova da sola che l'evidenza sia valida o aggiornata: questo controllo richiede una verifica esterna.

### Cardinalità e vincoli semantici

Il validatore semantico applica almeno queste regole:

1. Ogni ID è unico nell'intero documento e il prefisso corrisponde al tipo dell'entità.
2. Ogni endpoint di relazione esiste e ha il tipo previsto dalla tabella.
3. Non esistono due relazioni con la stessa tripla (type, from, to); se un legame richiede più dettagli, questi vanno rappresentati nella relazione unica o richiedono un'evoluzione esplicita del modello.
4. Una relazione component_dependency o component_communication non può collegare un componente a sé stesso.
5. Ogni Target è associato ad almeno una Platform.
6. Ogni Host è associato a una sola Platform tramite host_platform; la relazione indica la piattaforma principale del profilo host, non una matrice di compatibilità operativa.
7. Ogni Artifact ha almeno un produttore tramite artifact_producer. Non è obbligatorio associarlo a un Product: un Component può produrre un artefatto anche in un progetto senza prodotti.
8. support = verified richiede almeno un evidence_refs.
9. Le collezioni possono essere vuote; non è obbligatorio dichiarare Product, Host, Target o Artifact se il progetto non ne ha bisogno.
10. La relazione Host–Target non appartiene al grafo strutturale delle entità v1; la compatibilità operativa è dichiarata in `execution.host_targets` nel contratto v2.

La validazione è divisa in due livelli:
- JSON Schema Draft 2020-12: struttura, proprietà obbligatorie, tipi, pattern, enumerazioni, formati URI e vincoli locali agli oggetti;
- validatore semantico: unicità globale, integrità referenziale, compatibilità dei tipi agli endpoint, cardinalità, duplicati e vincoli tra più oggetti.

Lo JSON Schema eseguibile è [schemas/project.schema.json](../../schemas/project.schema.json). Il validatore semantico è [scripts/project-config/validate-project.py](../../scripts/project-config/validate-project.py); usa la dipendenza dichiarata in [requirements.txt](../../scripts/project-config/requirements.txt). Gli esempi di riferimento sono in [schemas/examples/](../../schemas/examples/). Lo JSON Schema non deve fingere di garantire vincoli globali che il formato non può esprimere in modo portabile. I formati URI sono dichiarati nello schema e verificati dal validatore tramite FormatChecker.

### Evoluzione e compatibilità

- schema_version identifica la versione del contratto dati, non la versione del prodotto.
- La versione 1 è il primo contratto formalizzato.
- Una modifica incompatibile della struttura o della semantica richiede una nuova versione principale dello schema.
- L'aggiunta di valori enum non è automaticamente compatibile: i consumer devono rifiutare o gestire esplicitamente valori sconosciuti.
- I documenti v2 non possono contenere proprietà sconosciute; non si applica una tolleranza silenziosa.
- Distribution Channel resta fuori dal contratto v2 e richiederà un'estensione versionata quando esisterà un requisito concreto.

## Configurazione operativa v2

Il contratto v2 aggiunge la sezione obbligatoria `execution`, suddivisa in:

- **`build_layout`**: directory relative degli artefatti/cache per ogni coppia host-target. I percorsi sono relativi alla directory locale `build/`; non possono contenere traversal o percorsi assoluti.
- **`host_targets`**: matrice esplicita di compatibilità operativa, con i soli campi `host`, `target`, `implementation` e `verification`. Non contiene `enabled`: l'abilitazione è dichiarata separatamente nelle funzionalità, operazioni e moduli ambiente.
- **`features`**: funzionalità di prodotto, relativa abilitazione, stato di implementazione e componenti coinvolti.
- **`operations`**: catalogo delle operazioni condivise, loro abilitazione, stato di implementazione e host previsti.
- **`toolchains`**: catalogo degli strumenti e degli host sui quali sono previsti; i valori di versione sono mantenuti nelle sezioni operative condivise che li consumano.
- **`environment`**: configurazione dei moduli di preparazione ambiente per piattaforma/target, con ordine, abilitazioni, pacchetti, versioni, URL e checksum necessari agli updater.
- **`tools`**: configurazioni specifiche dei tool, mantenute sotto identificatori stabili. `tools.android` contiene lifecycle, builder e profili del runner Android; `tools.native_ui_e2e` centralizza la porta MCP condivisa da orchestratore, suite E2E e Activity Android.

Il contratto distingue esplicitamente:
1. supporto previsto dal modello prodotto-target;
2. compatibilità host-target;
3. abilitazione della funzionalità o dell'operazione;
4. disponibilità del codice/strumento che implementa l'operazione;
5. verifica effettivamente eseguita, con evidenza nella documentazione canonica.

La presenza di una voce in configurazione non prova che sia implementata o verificata. Lo stato runtime (tool installati, dispositivi collegati, SDK disponibili) deve essere rilevato dagli strumenti e non scritto nel file centrale.

La CLI comune usa `-c FILE`; se omesso, il lettore individua `project.json` nella root della repository indipendentemente dalla directory corrente. Le fixture di test possono usare un `project-test.json` separato.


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
| Product/Component ↔ Artifact | N:M | Prodotti e componenti possono produrre o concorrere a più tipi di artefatto; un artefatto può essere associato ai relativi produttori |
| Artifact ↔ Target | N:M | Un tipo di artefatto può essere previsto per più target e un target può produrre più tipi di artefatto |

Le relazioni tra componenti devono avere un tipo esplicito, per esempio dipendenza, integrazione o inclusione. Non basta un collegamento generico se il significato è rilevante per comprendere l'architettura.

La relazione operativa «questo host può compilare o verificare questo target» non è una relazione strutturale del progetto: appartiene alla configurazione operativa degli strumenti, che deve tenere conto anche di toolchain, prerequisiti e abilitazioni effettive.

Le cardinalità non impongono che ogni relazione sia dichiarata in entrambe le direzioni: lo schema v2 usa una sola rappresentazione canonica per ciascun legame e il validatore rifiuta i duplicati.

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
| Configurazione del progetto | Descrive identità, prodotti, componenti, repository, tecnologie, piattaforme, host di riferimento, target e tipi logici di artefatto. |
| Configurazione operativa degli strumenti | Stabilisce quali operazioni e categorie sono supportate o abilitate per host e target e quali prerequisiti operativi sono richiesti. |
| Sistema documentale e istruzioni | Definisce come organizzare e mantenere documentazione, direttive, comportamento dell'assistente, trace, decisioni ed evidenze. |

Il catalogo operativo degli strumenti non sostituisce la configurazione del progetto. Analogamente, le istruzioni dell'assistente non sono attributi descrittivi del prodotto. I percorsi locali dei cloni, le versioni installate e i risultati delle esecuzioni appartengono ai livelli operativi o documentali appropriati.

## Applicazione a una specifica istanza

Il modello è indipendente dalle singole istanze. Ogni progetto concreto deve mantenere la propria configurazione nel file canonico `project.json`, validato rispetto allo schema v2, e documentare separatamente le scelte di mappatura che richiedono spiegazioni.

La documentazione astratta definisce il modello, le entità, il contratto dati, le relazioni e i criteri di validazione. La documentazione specifica dell'istanza descrive invece i valori effettivi, le associazioni reali, le fonti di verifica e le decisioni locali. Non incorporare nel presente documento nomi di progetto, repository, package, host effettivi o risultati di test appartenenti a una singola istanza.

Per questa struttura documentale, la mappatura concreta è mantenuta in [Mappatura del progetto](mappatura-progetto.md).

## Verifica di robustezza del modello

Il modello viene sottoposto a casi astratti diversi dall'istanza concreta descritta nella documentazione specifica per evitare che le entità siano modellate soltanto sulle caratteristiche del primo progetto.

| Caso | Struttura rappresentabile | Esito concettuale |
|---|---|---|
| Applicazione CLI semplice | Un progetto, un prodotto, un componente principale, una repository, un host e un target | Coperto; le entità non richiedono molteplicità artificiale |
| Progetto multi-prodotto | Più prodotti che condividono librerie e componenti, anche con target diversi | Coperto dalle relazioni N:M tra Product, Component e Target |
| Progetto multi-repository | Componenti distribuiti tra repository diverse e dipendenze tra componenti | Coperto dalle relazioni N:M e dai legami tipizzati tra componenti |
| Progetto di sole librerie | Nessun prodotto distribuibile autonomamente, componenti pubblicabili o riutilizzabili | Coperto consentendo zero Product; i tipi di artefatto possono essere associati ai componenti anche senza un Product; i canali di pubblicazione restano un'estensione separata |

La verifica fa emergere i seguenti confini da preservare:
- il target è un profilo logico di destinazione, non necessariamente una singola piattaforma o un target triple di compilazione;
- la compatibilità operativa tra host e target non va codificata nella descrizione strutturale del progetto;
- Artifact descrive un tipo logico producibile, non il file generato da una singola build;
- Distribution Channel descrive la pubblicazione e resta separato da Product, Target e Artifact;
- gli identificatori stabili non dipendono da nomi, percorsi o package tecnici.

## Manutenzione

Aggiornare questo documento quando cambiano il modello concettuale, il contratto dati, le regole di validazione o i criteri generali di evoluzione. La specifica v2 descrive il contratto attualmente implementato, inclusa la configurazione operativa condivisa. Non aggiornare questo documento per registrare i valori o lo stato di una singola istanza: tali informazioni appartengono al relativo `project.json` e alla documentazione specifica di mappatura.

**Ultimo aggiornamento:** 2026-12-27 — contratto v2 implementato: configurazione operativa, matrice host-target, build layout, tool Android e parametri condivisi.
