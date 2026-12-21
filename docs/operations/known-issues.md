# Problemi noti e debito tecnico

## Scopo e perimetro del branch `feature/project-workspace-structure`

> **Direttiva di lavoro:** questo branch riguarda il completamento della struttura multipiattaforma del progetto. La modularizzazione del codice Cloud Native e Web è stata rilevata e annotata come possibile intervento architetturale nella sezione **DA SISTEMARE**; la sua inclusione tra gli obiettivi e i criteri di completamento del branch non è stata deliberata.

### Obiettivi del branch

1. **Struttura dei workspace e dell'ambiente di sviluppo**
   - Mantenere workspace VS Code distinti e versionati per Kubuntu/Linux, Windows e macOS, con impostazioni ed esclusioni coerenti con ciascuna piattaforma. L'autorizzazione di sicurezza alle attività automatiche è locale a ciascuna installazione/ambiente VS Code e va concessa separatamente; non è condivisa tramite Git.
   - Predisporre sotto `build/` le directory isolate per piattaforma: Linux/macOS/Windows con `native/` e `web/`; Android e iOS con strutture dedicate e directory `cargo/`, `logs/`, `artifacts/`, `cache/` e `temp/` secondo necessità. La task `Ciao-GUI: prepara directory build` è configurata per l'esecuzione automatica all'apertura (`folderOpen`); su Kubuntu è stata avviata e osservata dopo aver autorizzato le attività automatiche. Windows e macOS richiedono la stessa autorizzazione locale, mentre gli script e la configurazione sono già versionati e condivisi.
   - Limitare l'inizializzazione alla creazione delle directory mancanti: non ispezionare, modificare, spostare o cancellare i loro contenuti e non avviare build, run o installazioni.
   - Mantenere `build/` visibile nell'Explorer, esclusa dalla ricerca e non versionata da Git.

### Regole di lavoro

- Il perimetro operativo di questo branch è la struttura dei workspace e dell'ambiente multipiattaforma.
- La modularizzazione Cloud resta un rilievo architetturale **DA SISTEMARE**, con una proposta tecnica documentata separatamente; non è un requisito di completamento del branch in assenza di una decisione esplicita.
- Non dichiarare conclusa una fase senza le verifiche previste e senza registrare gli esiti effettivamente ottenuti.
- Nessun merge in `main` senza approvazione esplicita.

### Criteri di completamento

Il branch sarà pronto quando i workspace multipiattaforma e l'inizializzazione sicura di `build/` saranno coerenti e verificati sui rispettivi sistemi. La modularizzazione Cloud non rientra in questo criterio di completamento, salvo diversa decisione esplicita.

---

Questo documento raccoglie problemi osservati e aree che richiedono una revisione, ma che non bloccano il normale sviluppo. Le voci restano aperte finché il comportamento non è stato riprodotto, corretto e verificato sulle piattaforme interessate.

## Audit launcher VS Code — corretto

Durante l'audit statico è emersa una discrepanza: la guida richiedeva l'apertura del workspace versionato specifico per sistema operativo, mentre i launcher Linux/macOS e Windows aprivano la sola cartella del repository. I launcher ora aprono rispettivamente `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.macOS.code-workspace` e `Ciao-GUI.Windows.code-workspace`, mantenendo l'impostazione di `CARGO_TARGET_DIR`. La guida è stata allineata anche alla posizione effettiva della cache rust-analyzer (`build/target/rust-analyzer`), condivisa tra host.

**Stato:** correzione pubblicata sul branch; esecuzione dei launcher non ancora verificata su Windows e macOS.

## Audit statico workspace, task e configurazioni — esito documentale storico (schema precedente)

La revisione statica dei tre file workspace, delle configurazioni VS Code (settings.json, tasks.json, launch.json, extensions.json), di .cargo/config.toml, Cargo.toml, .gitignore e degli script di preparazione build e avvio VS Code/Desktop/Web ha rilevato quanto segue:

- i tre workspace puntano alla root del repository e mantengono le esclusioni coerenti con le piattaforme; build/ resta visibile nell'Explorer, esclusa dalla ricerca e da Git;
- le task Cargo e il debugger desktop usano build/target, coerente con .cargo/config.toml; le variabili dei log sono separate per host;
- gli script setup-build.sh e setup-build.ps1 predispongono le directory previste senza eseguire build o cancellare contenuti;
- i launcher VS Code aprono il workspace versionato corretto per il sistema operativo e impostano l'ambiente previsto;
- tutti i percorsi `scripts/*.sh` e `scripts/*.ps1` richiamati dalle task in `.vscode/tasks.json` corrispondono a file presenti nel repository;
- tutti i riferimenti `dependsOn` delle task e i `preLaunchTask` di `.vscode/launch.json` puntano a etichette esistenti; i percorsi dei binari del debugger desktop corrispondono a `build/target/debug` (con estensione `.exe` su Windows);
- il controllo di `scripts/run/run-webOS.sh` e `scripts/run/webOS-run.ps1` conferma la differenza di supporto del backend Cloud Web su macOS, già descritta nelle voci dedicate del registro (sezioni Applicazione Web su macOS e Google Drive Web);
- sono state corrette nella guida VS Code due incongruenze descrittive: il percorso Windows riportava un separatore duplicato e i percorsi del binario Debug non corrispondevano alla destinazione Cargo effettiva (build/target/debug).

Non sono emerse, in questa porzione dell'audit statico, incongruenze bloccanti nelle configurazioni esaminate. La revisione statica non sostituisce le prove di esecuzione dei launcher e delle task sui rispettivi sistemi.

**Stato:** verifiche statiche dei workspace/configurazioni e dei principali launcher completate; restano le verifiche pratiche dei launcher su Windows e macOS e il controllo operativo multipiattaforma previsto dal piano.

## Riorganizzazione multipiattaforma di build/ — implementata, test da eseguire

Il branch adotta una struttura per piattaforma e componente:

- Linux, macOS e Windows: `build/<host>/native/` e `build/<host>/web/`;
- Android: `build/android/`;
- iOS: `build/ios/`.

Gli entry point desktop, Web, Android e iOS, le task VS Code, il debugger, Rust Analyzer e gli script di preparazione sono stati aggiornati per usare directory Cargo indipendenti. I log sono separati per profilo Debug/Release; Trunk, Gradle e Xcode hanno destinazioni dedicate. Il fallback Cargo manuale è `build/cargo`; per le build operative usare gli script/task, che impostano `CARGO_TARGET_DIR` specifico.

**Verifica disponibile:** revisione statica dei file e dei riferimenti su GitHub. **Non sono ancora stati eseguiti test di shell, PowerShell, Cargo, Trunk, Gradle o Xcode dopo la modifica.** Le prove pratiche sui sistemi interessati sono quindi ancora necessarie. Non considerare la riorganizzazione runtime verificata finché tali prove non saranno completate.

Le voci storiche più sotto che citano `build/target`, `Ciao-GUI-build` o la vecchia struttura piatta descrivono gli incidenti e le configurazioni precedenti alla riorganizzazione; non sono percorsi operativi attuali.

## Convenzioni e stati di avanzamento

Gli stati sono distinti e si applicano sia alla sezione **Tutte** sia alle singole sezioni dei target. Non sono sinonimi e non vanno usati in modo intercambiabile.

- **DA SISTEMARE**: problema presente o intervento ancora da implementare/correggere.
- **TESTATO**: modifica o soluzione sottoposta ai test pertinenti, che sono passati. Manca ancora la conferma visiva/manuale dell'utente quando questa è necessaria. Può restare in questo stato mentre il target viene parcheggiato e la verifica manuale viene rimandata.
- **TESTATO E VERIFICATO**: test pertinenti superati e successiva conferma visiva/manuale dell'utente che la soluzione funziona sul target interessato.
- **VERIFICATO**: controllo iniziale eseguito senza rilevare il problema; non è stato necessario correggere il comportamento né creare un test correttivo.

### Regole di transizione

1. Un problema rilevato entra in **DA SISTEMARE**.
2. Dopo la correzione, si eseguono o si aggiornano i test che riproducono il problema. Quando passano, la voce diventa **TESTATO**.
3. Quando l'utente riprende il target e conferma visivamente/manualmente la soluzione, la voce passa a **TESTATO E VERIFICATO**.
4. Se al primo controllo il comportamento è già corretto e non serve alcuna correzione o test correttivo, la voce può essere direttamente **VERIFICATO**.
5. Se una modifica riguarda più target, lo stato va registrato separatamente per ogni target. Un PASS su un target non certifica gli altri.
6. Non promuovere una voce in base alla sola presenza del codice, alla pubblicazione di un commit o a un test non eseguito. Registrare comando, ambiente, data, risultato e report quando disponibili.

Una voce **TESTATO** può quindi rimanere parcheggiata fino alla successiva sessione sul relativo target, senza perdere i test già preparati e superati.

## Applicazione Web su macOS

| Campo | Valore |
|---|---|
| Stato | Aperto – differito dopo la Fase 1 dell'audit |
| Priorità | **Bassa / non bloccante per la prosecuzione dell'audit** |
| Ambito | Applicazione Web eseguita su macOS |
| Segnalazione | 17 dicembre 2026 |
| Riferimento | Fase 1 – stabilizzazione e baseline |

### Contesto

Durante la verifica della baseline, l'unica anomalia residua segnalata riguarda l'applicazione Web su macOS. La Fase 1 viene considerata conclusa; questo caso viene escluso temporaneamente dai blocchi e mantenuto nel registro dei problemi noti.

La segnalazione disponibile non contiene ancora dettagli sufficienti per descrivere in modo affidabile il sintomo, le condizioni di riproduzione, il browser coinvolto o la causa. Non viene quindi formulata alcuna diagnosi e non si considera il problema risolto.

È inoltre emerso dal controllo degli script che `scripts/run/run-webOS.sh` e `scripts/run/webOS-run.ps1` avviano il backend Google Drive locale, mentre lo script macOS avvia soltanto Trunk. Il frontend Web usa `http://127.0.0.1:8081`: su macOS il solo avvio documentato non rende quindi disponibile il backend Cloud. Questo è un limite operativo certo, distinto dall'anomalia Web originariamente segnalata, la cui causa resta sconosciuta.

### Decisione

Rinviare l'analisi e la correzione. Il problema non blocca l'avvio della Fase 2 dell'audit del codice. La voce rimane aperta fino a una riproduzione controllata e a una verifica della correzione.

### Informazioni da raccogliere quando verrà ripreso

- versione di macOS e browser;
- passaggi minimi per riprodurre il problema;
- comportamento effettivo e comportamento atteso;
- eventuali messaggi della console del browser;
- esito di una nuova prova dopo l'eventuale correzione.

## Interazione da tastiera dell'interfaccia

| Campo | Valore |
|---|---|
| Stato | Aperto – revisione complessiva da pianificare |
| Priorità | **Bassa / non urgente** |
| Ambito | To Do, dialoghi e controlli dell'interfaccia Native e Web |
| Segnalazione | 17 dicembre 2026 |
| Riferimento iniziale | Commit `4321586` – scorciatoie tastiera To Do |

### Contesto e sintomi osservati

La gestione da tastiera è cresciuta per correzioni puntuali, senza una definizione unica e verificata del comportamento atteso per tutti i controlli. Sono stati segnalati i seguenti casi:

1. **Completamento delle attività:** il controllo di spunta non risultava attivabile in modo affidabile da tastiera. È stata aggiunta una gestione di Invio e Spazio al testo dell'attività nelle viste Web e un'attivazione tramite il componente di navigazione da tastiera nella UI nativa. Queste modifiche sono un tentativo da verificare, non una conferma di risoluzione.
2. **Finestre di dialogo To Do:** focus, Invio e annullamento con Esc non hanno avuto un comportamento uniforme. Il codice gestisce Invio/Esc per le modali applicative di avviso duplicato e conferma eliminazione; la conferma di importazione è stata rimossa e non rientra più tra le modali da verificare. La gestione Web è collegata al contenitore principale dell'applicazione. Anche il comportamento residuo richiede una prova end-to-end.
3. **Primo avviso di gruppo duplicato:** è stato segnalato un caso intermittente che si presenta entrando per la prima volta in To Do e inserendo subito un gruppo già esistente. Premendo Invio, il testo dell'avviso cambia da «Esiste già un gruppo con questo nome.» a «Inserisci il testo dell'attività.». È stata introdotta una modifica per evitare che il campo Nuova attività riceva il focus automaticamente al primo montaggio, ma la segnalazione deve rimanere aperta finché non viene riprodotta o esclusa con una verifica mirata.
4. **Importazione ed esportazione:** occorre distinguere le modali disegnate dall'applicazione dai selettori di file. La conferma applicativa dell'importazione è stata rimossa; il selettore del file è invece gestito dal browser o dal sistema operativo. L'esportazione Web avvia un download, mentre l'esportazione nativa apre il selettore di salvataggio del sistema. La navigazione e i comandi interni di queste finestre esterne non sono controllati dai gestori di tastiera dell'applicazione.

### Decisione

Non estendere ora le scorciatoie in modo indiscriminato. La gestione completa della tastiera va riesaminata in un'attività dedicata, con priorità bassa, decidendo controllo per controllo se un comando da tastiera sia realmente utile e coerente con la piattaforma.

Le modifiche già presenti nel commit `4321586` sono da considerare **in attesa di validazione**. Non costituiscono ancora una specifica definitiva né una certificazione di parità tra Native e Web.

### Perimetro della futura revisione

La revisione dovrà inventariare almeno:

- ordine di navigazione con Tab e Shift+Tab e indicazione visibile del focus;
- semantica e attivazione di pulsanti, checkbox, righe di attività e gruppi;
- uso coerente di Invio e Spazio, evitando che un tasto attivi anche controlli sottostanti o invii involontariamente un campo;
- navigazione con frecce, dove utile, senza interferire con input e scorrimento;
- comportamento di Esc e Invio nelle modali, inclusi focus iniziale, contenimento del focus e ripristino del focus alla chiusura;
- differenze tra layout Web desktop/mobile e UI nativa sulle piattaforme supportate;
- etichette accessibili e feedback visivo per i controlli raggiunti da tastiera;
- confine tra modali applicative e finestre di dialogo esterne del browser/sistema operativo.

### Criteri per considerare chiusa la voce

La voce potrà essere chiusa dopo aver definito una piccola specifica per i controlli, implementato soltanto i comportamenti ritenuti sensati e verificato almeno:

- che ogni controllo dichiarato raggiungibile da tastiera abbia un focus visibile;
- che Invio e Spazio eseguano una sola azione coerente con il controllo;
- che le modali non lascino arrivare i tasti ai campi sottostanti e che Esc annulli senza eseguire l'azione primaria;
- che la chiusura di una modale non lasci il focus perso o in una posizione inattesa;
- che i campi di testo mantengano il proprio comportamento di digitazione e invio;
- che le prove distinguano chiaramente Web, Native e finestre esterne del sistema.

### Nota di manutenzione

Quando la revisione verrà pianificata, aggiornare questa voce con i casi riprodotti, le decisioni prese, le piattaforme effettivamente provate e i commit che risolvono ciascun problema. Non rimuovere la voce sulla sola base della presenza di gestori `keydown` nel sorgente.


## Google Drive Native su macOS — richiesta password durante importazione/esportazione Cloud

| Campo | Valore |
|---|---|
| Stato | Aperto — da sistemare; causa non identificata |
| Priorità | Da valutare dopo la diagnosi |
| Ambito | **Solo** importazione/esportazione tramite Google Drive (Cloud), Native macOS; esclusi import/export di file locali e altre funzioni |
| Segnalazione | 17 dicembre 2026 |
| Riferimento | [Prima integrazione Google Drive](../development/google-drive-proof-of-concept.md), sezione 7 |

### Contesto e sintomo

Durante l'importazione o l'esportazione **Google Drive (Cloud)**, sia la build **Debug** sia la build **Release** mostrano una finestra di sistema macOS che richiede la password dell'utente. Il problema riguarda esclusivamente questi trasferimenti Cloud: non si riferisce all'importazione/esportazione di file locali né ad altre funzioni dell'app. La password è stata inserita a ogni richiesta e l'operazione è proseguita.

### Stato della diagnosi

Il progetto prevede la conservazione del refresh token nel Portachiavi macOS tramite Keychain Services. Questo rende il Portachiavi un possibile elemento da esaminare, ma non dimostra che sia l'origine esatta della finestra: non sono stati acquisiti il testo completo del prompt né altri elementi sufficienti a identificare il processo o la risorsa protetta.

Non classificare la richiesta come errore OAuth Google e non considerare il problema risolto soltanto perché la password viene accettata.

### Verifiche da eseguire

- acquisire il testo completo della finestra macOS e identificare l'elemento per cui viene richiesta l'autorizzazione;
- confrontare l'accesso al Portachiavi tra Debug e Release;
- verificare separatamente il flusso browser/callback OAuth e il salvataggio/recupero del refresh token;
- registrare l'esito effettivo di esportazione e importazione, inclusa la verifica del contenuto remoto e locale.

Non disabilitare le protezioni del Portachiavi e non introdurre un salvataggio in chiaro del token come workaround.

## To Do — dimensioni di MessageBox e TextEdit

| Campo | Valore |
|---|---|
| Stato | **Completata per il dimensionamento e la verifica grafica** |
| Priorità | Risolta per il perimetro grafico; attività di logging separate |
| Ambito | Applicazione Ciao-GUI Native, finestre di dialogo di errore e TextEdit |
| Segnalazione | 18 dicembre 2026 |
| Integrazione | PR #13, merge in `main` il 19 dicembre 2026 |

### Implementazione

- Per i MessageBox di errore, l'altezza viene misurata usando un TextEdit di misura invisibile con la stessa larghezza, font e wrapping del campo visibile.
- Il dialogo cresce in funzione dell'altezza effettiva del testo, tenendo conto dell'area verticale realmente disponibile.
- L'area complessiva dedicata ai testi può crescere fino a un massimo di **560 px**; quando sono presenti sia messaggio sia dettaglio, lo spazio viene ripartito in proporzione alle rispettive altezze misurate.
- Raggiunto il limite, il TextEdit visibile conserva il contenuto completo e usa la scrollbar verticale per consultare le parti non visibili.
- Il dimensionamento dei dialoghi non di errore non viene modificato da questa implementazione.

### Verifiche grafiche effettuate

- **Linux desktop/Kubuntu:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Credenziali originali ripristinate.
- **macOS:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Credenziali originali ripristinate.
- **Windows desktop:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Client ID e Client Secret originali ripristinati e verificati tramite hash. Durante la configurazione lo script ha segnalato un errore `Set-Acl` relativo a `SeSecurityPrivilege`; il problema è descritto nella voce separata relativa all'helper OAuth Desktop Windows.
- **iOS/iPhone:** MessageBox di configurazione mancante verificato temporaneamente senza Client ID OAuth iOS. Client ID originale ripristinato sul Mac e build Release normale reinstallata.
- **Android/emulatore:** build Release e installazione APK completate con successo; l'utente ha confermato l'esito positivo del MessageBox.
- **Selezione e copia:** verificate e confermate dall'utente sui target Native.
### Stato della verifica grafica

La verifica grafica del MessageBox, inclusa selezione e copia del testo, è completata su Linux, Windows, macOS, iOS e Android. Il lavoro residuo sulla gestione centralizzata degli errori, sul logging e sui test d'integrazione è tracciato separatamente nella voce **Native — gestione centralizzata degli errori, logging e test d'integrazione**.


## Linux — helper OAuth Desktop — verificato

| Campo | Valore |
|---|---|
| Stato | **Verificato su Kubuntu il 20 dicembre 2026** |
| Priorità | Completata per l'helper locale |
| Ambito | `scripts/configure/google-drive/configure-google-drive-linux.sh` e relativo test isolato |
| Evidenza | Test ripetibile: **30 PASS, 0 FAIL** |

### Verifiche eseguite su Kubuntu

L'utente ha eseguito dalla root del repository lo script temporaneo `test-configure-google-drive-linux.sh`. Tutti i 30 controlli sono passati:

- sintassi Bash dell'helper;
- creazione di Client ID e Client Secret in una directory XDG isolata, verifica dei contenuti e permessi directory `700` / file `600`;
- assenza del Client Secret nell'output;
- mantenimento di entrambe le credenziali esistenti quando si preme Invio;
- sostituzione di entrambe le credenziali e conservazione dei permessi;
- percorso predefinito `~/.config/ciao-gui` quando `XDG_CONFIG_HOME` non è impostata;
- rifiuto di Client ID vuoto e di valori contenenti spazi per entrambi i campi, senza creare file finali;
- conservazione delle credenziali preesistenti dopo input non valido;
- assenza di file temporanei residui e di esposizione del Secret nell'output dei test.

Una prima esecuzione del test aveva segnalato un falso negativo sul mantenimento del Secret: la causa era l'input `dummy` inviato dal test, che chiedeva correttamente la sostituzione. Lo script di test è stato corretto per inviare Invio anche al prompt del Secret; la successiva esecuzione su Kubuntu ha restituito `PASS=30 FAIL=0`.

### Limiti della verifica

La prova valida l'helper locale e la gestione dei file/permessi in directory temporanee. **Non verifica l'autenticazione OAuth effettiva con Google né i trasferimenti Google Drive**, che restano un collaudo separato. Non è stato dichiarato un test live verso Google.

Questa voce chiude la verifica dell'helper Linux; non modifica lo stato delle attività Google Drive Web o Native.

## Windows — helper OAuth Desktop e applicazione delle ACL
| Campo | Valore |
|---|---|
| Stato | **Aperto — errore ACL osservato; verifica e correzione da completare** |
| Priorità | Da valutare |
| Ambito | scripts/configure/google-drive/configure-google-drive-windows.ps1, configurazione locale credenziali OAuth Desktop |
| Segnalazione | 18 dicembre 2026 |

### Contesto

Durante l'esecuzione dell'helper Desktop Windows è stato osservato un errore PowerShell `Set-Acl` relativo a `SeSecurityPrivilege`. Lo script non può essere considerato pienamente verificato solo perché il prompt delle credenziali si avvia o perché i file vengono scritti: va dimostrata l'applicazione delle ACL previste senza richiedere privilegi non necessari.

Le guide precedenti riportavano stati discordanti sul collaudo Windows. La descrizione viene quindi mantenuta prudente fino a una prova ripetibile sulla versione corrente dello script.

### Verifiche da eseguire

- ripetere l'helper sulla VM Windows con un account utente standard previsto;
- acquisire il messaggio completo di errore e individuare quale chiamata ACL lo genera;
- verificare con `Get-Acl` le autorizzazioni finali della directory e di entrambi i file;
- verificare che l'accesso sia limitato all'utente previsto, a SYSTEM e agli amministratori locali, senza aggiungere diritti di audit non richiesti;
- verificare mantenimento dei valori esistenti, sostituzione dei valori e gestione di input vuoti;
- aggiornare `scripts.md` e la guida Google Drive solo dopo aver osservato l'esito reale.

Non disattivare la protezione ACL e non eseguire PowerShell come amministratore come workaround automatico: prima identificare il requisito di autorizzazione effettivo.

## Native — gestione centralizzata degli errori, logging e test d'integrazione

| Campo | Valore |
|---|---|
| Stato | **Aperto — da progettare e sistemare** |
| Priorità | Da definire |
| Ambito | Errori applicativi Native su Linux, Windows, macOS, iOS e Android |
| Segnalazione | 19 dicembre 2026 |

### Problema

Il logger Native esiste e scrive su stderr e su un file distinto per avvio; il callback dei MessageBox in `sources/apps/native/src/lib.rs` registra inoltre il testo del dialogo quando viene emesso. È presente anche una funzione Android dedicata a Logcat. Questi elementi non dimostrano ancora un percorso centralizzato e uniforme end-to-end: occorre verificare che ogni errore significativo venga registrato con contesto e dettaglio originale **prima** della presentazione del MessageBox, senza duplicazioni e su tutti i target.

Sono assenti test d'integrazione dedicati al flusso completo. I test automatizzati presenti sono principalmente unitari e non verificano ordine, contenuto, unicità e comportamento in caso di guasto del logging.

### Evidenze rilevate nell'audit del codice

- `sources/apps/native/src/todo/cloud_transfer.rs`: la registrazione esplicita in `show_cloud_error` è stata rimossa nel commit `2a6163b`, lasciando al callback generale del MessageBox la registrazione. Lo script controlla staticamente che la duplicazione non venga reintrodotta.
- `sources/apps/native/src/logging.rs` scrive su `stderr` e, quando disponibile, su un file per avvio. La nuova implementazione controlla `write_all` e `flush`: se uno dei due fallisce, segnala il problema su `stderr` e disabilita il sink persistente guasto, evitando di ripetere errori a ogni messaggio. Tre test unitari dedicati coprono write fallita, flush fallito e sink funzionante; l'esecuzione su Kubuntu è ancora da raccogliere.
- **Android — difetto riprodotto e correzione pubblicata il 21 dicembre 2026:** `android_main` è l'entry point effettivo e non esegue `main.rs`, quindi non inizializzava `logging::init()` né il panic hook comune. Inoltre `logging.rs` scriveva soltanto su stderr; la funzione separata in `android.rs` inoltrava a Logcat soltanto alcuni messaggi e sempre come ERROR. Gli eventi INFO/WARN/ERROR generati dal logger comune non avevano quindi un instradamento esplicito a Logcat. Correzione: inizializzazione del logger e del panic hook all'inizio di `android_main`; inoltro del logger comune a `__android_log_write` con priorità coerenti ERROR=6, WARN=5, INFO=4, DEBUG=3; gli errori Android specifici passano ora dal logger comune. Aggiunti test di dispatch/severità/sanitizzazione NUL e controlli di regressione nello script `scripts/test/test-native-logging.sh`. **Stato: codice e test pubblicati, esecuzione Kubuntu e conferma runtime Logcat ancora da raccogliere.**

Queste sono osservazioni statiche del codice, non risultati di test runtime.

### Verifica runtime delle destinazioni dei log — Kubuntu

**Esito del controllo del 20 dicembre 2026: destinazioni Debug e Release verificate.**

L'utente ha eseguito un controllo sul checkout Kubuntu (`/home/davide/My_Workspace/repos/Ciao-GUI`) e ha fornito i contenuti dei due log runtime:

- Debug: il logger dichiara il file `/home/davide/My_Workspace/repos/Ciao-GUI/build/linux/native/logs/debug/ciao-gui-1797762114817-854604.log`; il file è presente nella stessa directory. Il log registra avvio, creazione finestra, profilo `DEBUG` e terminazione regolare.
- Release: il logger dichiara il file `/home/davide/My_Workspace/repos/Ciao-GUI/build/linux/native/logs/release/ciao-gui-1797763738445-877897.log`; il file è presente nella stessa directory. Il log registra avvio, creazione finestra, profilo `RELEASE` e terminazione regolare.
- La ricerca ricorsiva di `ciao-gui-*.log` nel repository ha restituito sei file: due Linux, due Windows e due macOS, tutti nelle rispettive directory `build/<piattaforma>/native/logs/{debug,release}`. Non sono emersi altri file con questo schema di nome fuori da tali directory.
- Gli orari di ultima modifica dei due file Linux corrispondono alle terminazioni registrate nei rispettivi log.

**Conclusione limitata:** è verificata la corretta destinazione runtime dei log Native Linux Debug e Release e, nel checkout esaminato, la collocazione dei sei file elencati. I file Windows e macOS sono stati soltanto individuati, non aperti né confrontati con i percorsi dichiarati dal logger; la loro correttezza runtime resta da verificare sulle rispettive piattaforme. Questa prova non dimostra ancora la centralizzazione end-to-end degli errori, l'assenza di duplicazioni o la gestione dei guasti di scrittura.

Nei log storici Linux compare il warning `Impostazione dell'XDG application ID fallita: No default Slint platform was selected, and no Slint platform was initialized`. Un successivo avvio Debug fornito dall'utente il 20 dicembre 2026 registra invece `INFO Wayland/XDG application ID impostato: ciao-gui`; anche il log Release fornito nella stessa sessione registra `INFO Wayland/XDG application ID impostato: ciao-gui`. Il warning è quindi storico e non riprodotto negli ultimi avvii mostrati.
### Collaudo Linux predisposto

Lo script `scripts/test/test-native-logging.sh` esegue con un solo comando:
- tutti i test Rust dei package `ciao-core`, `ciao-i18n` e `ciao-gui-native`;
- controlli statici del collegamento `AppDialog.presented` → callback Rust → logger;
- test unitari del logger che simulano write fallita, flush fallito e sink funzionante;
- una prova runtime isolata del logger reale, verificando scrittura su file e stderr, ordine, assenza di duplicazioni e fallback quando il file non può essere aperto.

**Comando Kubuntu:** `bash scripts/test/test-native-logging.sh`

**Esecuzione Kubuntu del 20 dicembre 2026: PASS.** L'utente ha eseguito lo script sul branch `da-sistemare` dopo il pull del commit `d2a292c`:
- test Rust: 35 superati, 0 falliti (21 `ciao-core`, 10 `ciao-gui-native`, 4 `ciao-i18n`);
- controlli statici: callback Rust, inoltro `AppDialog.presented`, classificazione error/info e assenza di doppia registrazione Google Drive tutti superati;
- prova runtime del logger: INFO/ERROR scritti una sola volta su file e stderr, nell'ordine corretto;
- directory di log non utilizzabile: fallback su stderr verificato.

La prova del 20 dicembre ha confermato il logger runtime e il cablaggio nel sorgente. La nuova modifica a `logging.rs` gestisce esplicitamente gli errori di write/flush e aggiunge tre test unitari mirati, ma questi test non sono ancora stati eseguiti su Kubuntu. Il callback Slint è collegato al cambio sincrono della proprietà `opened`; il controllo statico non dimostra da solo l'ordine rispetto al rendering effettivo. Restano quindi da eseguire lo script aggiornato su Kubuntu e la verifica visiva del dialogo.

### Interventi da eseguire

- definire un unico percorso di segnalazione degli errori, con contesto e dettaglio originale;
- verificare sul runtime grafico Kubuntu che il callback di logging venga completato prima che il MessageBox sia effettivamente presentato;
- eliminare le registrazioni duplicate dello stesso errore;
- eseguire il test di regressione aggiornato su Kubuntu e verificare su emulatore/dispositivo che INFO, WARN ed ERROR compaiano in Logcat con tag `Ciao-GUI`;
- eseguire su Kubuntu lo script aggiornato, inclusi i test write/flush simulati, e completare la prova UI end-to-end;
- verificare gli adattatori di logging sulle piattaforme Native supportate.

La verifica grafica del MessageBox, inclusa selezione e copia del testo, è già stata completata su tutte le piattaforme Native e non rientra in questa voce.

## To Do — scrollbar di Gruppi e Attività

| Campo | Valore |
|---|---|
| Stato | **Parzialmente risolto — resta aperto il problema del fine corsa** |
| Priorità | Da sistemare |
| Ambito | Elenco dei Gruppi nella schermata To Do; scrollbar verticale su tutti i target: Native desktop (Linux, Windows, macOS), Native mobile (Android, iOS) e Web |
| Segnalazione iniziale | 19 dicembre 2026 |
| Correzione parziale | PR #15, merge in `main` il 19 dicembre 2026 |
| Aggiornamento | 20 dicembre 2026 |

### Problema e correzione già integrata

La prima riproduzione documentata era stata eseguita su iPhone con due o più gruppi. L'utente ha poi chiarito esplicitamente che il problema della scrollbar To Do riguarda tutti i target e tutte le piattaforme, non soltanto iPhone. È stata ipotizzata una causa comune, ma non è ancora dimostrata.

La PR #15 modifica il calcolo dell'altezza della scrollbar mobile usando esclusivamente i gruppi e le attività del gruppo espanso, mantenendo invariati il modello piatto completo e gli indici delle righe. Questa correzione parziale non dimostra la risoluzione del problema su tutti i target.

### Stato residuo: fine corsa

Resta da sistemare il comportamento della scrollbar in prossimità del **fine corsa**. La correzione della PR #15 e la prova positiva precedentemente eseguita non devono essere interpretate come risoluzione completa di questo ulteriore problema.

Il comportamento preciso del fine corsa e le condizioni di riproduzione devono essere verificati prima di formulare una diagnosi o scegliere una correzione.

### Verifica ed evidenza

- L'utente aveva provato manualmente la correzione della PR #15 e ne aveva confermato l'esito positivo per il caso iniziale.
- La correzione è stata integrata in `main` tramite [PR #15](https://github.com/Dave2K/Ciao-GUI/pull/15).
- Il problema residuo del fine corsa è segnalato dall'utente il 20 dicembre 2026 ed è **ancora da sistemare**.
- La build automatica non è stata verificata nella sessione della PR: non viene dichiarata superata.

La PR #15 resta una correzione parziale verificata per il problema iniziale; non chiude la segnalazione relativa al fine corsa.

## To Do — conferma prima della sovrascrittura durante l'esportazione su file

| Campo | Valore |
|---|---|
| Stato | **Aperto — da sistemare** |
| Priorità | Da valutare |
| Ambito | Schermata To Do; esportazione dell'archivio su file locale |
| Segnalazione | 20 dicembre 2026 |

### Problema

Durante l'esportazione dei dati To Do verso un file, manca una richiesta esplicita di conferma quando il file di destinazione esiste già e l'operazione sta per sovrascriverlo.

### Comportamento atteso

Prima di sovrascrivere un file esistente, l'applicazione deve mostrare una conferma chiara. L'esportazione deve procedere solo dopo l'accettazione dell'utente; in caso di annullamento, il file esistente deve rimanere invariato.

### Stato della verifica

La mancanza della conferma è stata segnalata dall'utente. La causa tecnica, l'estensione esatta del comportamento sulle diverse piattaforme e la correzione non sono ancora state verificate. Non dichiarare il problema risolto prima di una prova pratica dell'esportazione verso un file già esistente.

## Applicazione Web — valutare pubblicazione con GitHub Pages

| Campo | Valore |
|---|---|
| Stato | Aperto — da valutare; non pianificato |
| Priorità | Da valutare |
| Ambito | Distribuzione del client Web |
| Segnalazione | 18 dicembre 2026 |

### Situazione attuale

Attualmente il client Web viene utilizzato tramite il server locale eseguito su Kubuntu. Non è prevista, in questa fase, una pubblicazione pubblica.

### Obiettivo futuro

Valutare GitHub Pages come possibile hosting gratuito e HTTPS per il frontend statico di Ciao-GUI, ad esempio tramite un indirizzo del tipo `https://dave2k.github.io/Ciao-GUI/`.

### Aspetti da verificare

- verificare se il frontend Web può essere pubblicato come contenuto statico;
- distinguere il frontend dal backend Rust e individuare dove dovrà essere eseguito il backend, se necessario;
- il client Web usa ora un backend OAuth/Google Drive locale su Kubuntu (`127.0.0.1:8081`); per GitHub Pages servirà un backend remoto HTTPS separato, non raggiungibile tramite loopback e con credenziali mantenute lato server;
- verificare routing, risorse e percorsi compatibili con la pubblicazione sotto il percorso del repository;
- definire il dominio/origine definitivo prima di creare o configurare il client OAuth Google Web;
- aggiornare origini JavaScript autorizzate e URI di reindirizzamento OAuth solo dopo aver definito il flusso effettivo;
- valutare una pubblicazione automatica tramite GitHub Actions.

La valutazione di GitHub Pages è un'attività futura: non sostituisce il server locale Kubuntu attualmente utilizzato e non comporta una migrazione immediata.

## Applicazione Web — trasformazione in PWA

| Campo | Valore |
|---|---|
| Stato | Aperto — da progettare |
| Priorità | Da valutare |
| Ambito | Applicazione Web |
| Segnalazione | 18 dicembre 2026 |

### Obiettivo

Valutare e documentare gli interventi necessari per rendere installabile la versione Web di Ciao-GUI come Progressive Web App (PWA).

### Aspetti da analizzare

- manifest Web App: nome, icone, colori e modalità di visualizzazione;
- service worker e strategia di caching delle risorse;
- comportamento offline e limiti delle funzionalità che richiedono rete;
- installazione e aggiornamento su browser desktop e dispositivi mobili;
- gestione degli aggiornamenti della PWA senza lasciare l'utente su una versione incoerente;
- verifica del funzionamento delle funzionalità esistenti, inclusi importazione/esportazione e OAuth Google Drive.

La voce è una richiesta di analisi e progettazione: non implica che la PWA sia già supportata né stabilisce in anticipo una strategia tecnica.

## Google Drive Web — backend locale e flusso OAuth da collaudare

| Campo | Valore |
|---|---|
| Stato | In revisione — Windows verificato; Kubuntu da ricollaudare; macOS non avviato dallo script |
| Priorità | Media — completare il collaudo Linux e chiarire il supporto macOS |
| Ambito | Client Web su Kubuntu/Linux e Windows; macOS ha un limite di avvio backend |
| Segnalazione | 18 dicembre 2026 |

### Intervento presente

Il client Web espone i comandi per collegare Google Drive, importare il backup e esportare l'archivio To Do. Il flusso usa Google Identity Services Code Model in popup e un backend Rust locale su loopback. Il backend conserva il Client Secret in un file di configurazione protetto e il refresh token nel portachiavi Linux; il browser non riceve segreti o token.

Gli script di avvio avviano Trunk su `127.0.0.1:8080`. Su Kubuntu/Linux `run-webOS.sh` compila e avvia anche il backend su `127.0.0.1:8081`; su Windows `webOS-run.ps1` esegue la stessa operazione. Lo script macOS non avvia il backend, mentre il client Web usa comunque l'endpoint loopback: il flusso Cloud non è quindi pronto su macOS con il solo script ufficiale.

### Verifiche da eseguire

- **Windows:** configurazione OAuth Web, avvio del backend e client Web sono stati provati con esito positivo il 18 dicembre 2026; mantenere questa evidenza circoscritta al setup e ai casi effettivamente provati.
- **Kubuntu/Linux:** ripetere sullo stato corrente build del package `ciao-gui-web-server`, avvio, popup OAuth, scambio del codice, salvataggio/refresh token, export, aggiornamento dello stesso backup e import.
- verificare che un backup non valido o un errore di rete non alterino l'archivio IndexedDB;
- verificare arresto e gestione del processo backend tramite `scripts/run/run-webOS.sh` e `scripts/run/webOS-run.ps1`;
- decidere se aggiungere il supporto macOS al backend oppure dichiarare esplicitamente non supportato il Cloud Web su quel target.

Non dichiarare il supporto Web Cloud multipiattaforma sulla sola base del successo Windows.

## Applicazione Web — dialoghi modali per gli errori

| Campo | Valore |
|---|---|
| Stato | **Aperto — da progettare e implementare** |
| Priorità | Da valutare |
| Ambito | Applicazione Web, in particolare To Do e operazioni Google Drive/OAuth |
| Segnalazione | 19 dicembre 2026 |

### Problema
Nell'interfaccia Web gli errori delle operazioni Google Drive vengono attualmente riportati nella riga di stato della pagina To Do (`todo-status`). Non viene aperto un vero dialogo modale di errore come avviene nell'interfaccia Native.

La riga di stato è utile per gli aggiornamenti non bloccanti, ma non offre sufficiente evidenza e spazio per errori che richiedono l'attenzione dell'utente o che includono dettagli tecnici lunghi.

### Obiettivo

Progettare e implementare un componente Web riutilizzabile per i messaggi di errore, separando gli errori significativi dagli aggiornamenti ordinari di stato. Il componente dovrà essere una base coerente per le future funzioni Web, incluso il futuro Cloud Browser.

### Requisiti e verifiche

- mostrare gli errori significativi in un vero dialogo modale, non soltanto nella riga di stato;
- distinguere titolo, messaggio comprensibile e dettaglio tecnico originale, quando disponibile;
- gestire testo lungo con wrapping e area di dettaglio scorrevole, senza tagliare il contenuto;
- gestire correttamente focus iniziale, contenimento e ripristino del focus, chiusura da tastiera ed etichette accessibili;
- mantenere la riga di stato per operazioni in corso, conferme non bloccanti e messaggi informativi;
- evitare dialoghi ripetuti o sovrapposti per lo stesso errore;
- verificare almeno gli errori OAuth, indisponibilità del backend locale, errori HTTP Google Drive e backup remoto assente o non valido;
- conservare e mostrare il dettaglio originale senza esporre Client Secret, access token o refresh token.
La voce non modifica il comportamento Native già in revisione: riguarda il client Web e dovrà essere collaudata separatamente su browser desktop e mobile.


## Android — rinnovo del token Google Drive dopo HTTP 401

| Campo | Valore |
|---|---|
| Stato | **TESTATO** — test automatici superati; verifica runtime del rinnovo 401 su AVD ancora pendente |
| Priorità | Da verificare |
| Ambito | Importazione/esportazione Google Drive su Android |
| Segnalazione | 18 dicembre 2026 |

### Intervento

Quando una richiesta a Google Drive restituisce HTTP 401 Unauthorized, l'app elimina dalla cache di Google Play Services il token rifiutato, richiede un nuovo token per l'account Google già selezionato e ripete l'operazione una sola volta.

La selezione dell'account è già stata verificata separatamente in Debug e Release. Questa voce riguarda esclusivamente il recupero automatico dopo un HTTP 401.

### Verifiche residue

La build Android Release e l'installazione APK sono già state completate: non ripeterle per chiudere questa voce. I tre test automatici host sono PASS (invalidazione del token rifiutato, refresh e retry singolo; nessun loop se il nuovo token è rifiutato; nessuna invalidazione per errori diversi da HTTP 401). Resta il collaudo funzionale su AVD: eseguire importazione/esportazione Google Drive in Release in una condizione in cui il token venga rifiutato con HTTP 401, verificando rinnovo, singolo retry e restituzione dell'errore al secondo 401. Non forzare né alterare credenziali reali per simulare artificialmente la scadenza; usare una condizione di token scaduto/rifiutato già disponibile e autorizzata.

## Icona applicazione Native desktop — verificata

| Campo | Valore |
|---|---|
| Stato | **Completata — icona desktop verificata su Linux, Windows e macOS** |
| Priorità | Risolta |
| Ambito | Finestre Native Linux/Windows e bundle macOS; icone launcher Android/iOS preesistenti mantenute |
| Segnalazione | 18 dicembre 2026 |
| Verifica finale desktop | 18 dicembre 2026 |

### Implementazione

La grafica unica è il PNG canonico `sources/assets/branding/Robot italiano sorridente in primo piano ritagliato.png`. Tutti i target usano la stessa illustrazione; i sistemi mobili mantengono i cataloghi e i ritagli nativi già configurati.

- **Linux/X11 e Windows:** la finestra Slint usa la proprietà `Window.icon`.
- **Linux/Wayland/KDE:** Rust imposta l'XDG app ID `ciao-gui` prima di creare la finestra; `scripts/run/run-linuxOS.sh` crea o aggiorna `$XDG_DATA_HOME/applications/ciao-gui.desktop` con `Icon` collegata al PNG canonico. Il nome della desktop entry coincide con l'app ID, così KDE associa l'icona corretta alla finestra.
- **macOS:** `scripts/run/run-macOS.sh` genera il bundle `Ciao-GUI.app` sul disco locale, crea `Ciao-GUI.icns` dal PNG canonico, dichiara `CFBundleIconFile` e `PkgInfo`, valida il bundle e lo registra con LaunchServices prima dell'avvio. L'icona corretta è stata verificata in Finder e Dock.

### Verifiche completate

- **Linux/Kubuntu:** icona corretta verificata dall'utente.
- **Windows:** icona corretta verificata dall'utente.
- **macOS:** dopo la correzione del packaging, icona corretta verificata dall'utente in Finder e Dock.
- **Android e iOS:** cataloghi icona nativi esistenti mantenuti invariati; questa attività non ne modifica il packaging.

La voce è completata per i target desktop verificati: non sono necessari altri interventi sull'icona Linux, Windows o macOS.



## Layout responsive Native — allineamento al riferimento Web

| Campo | Valore |
|---|---|
| Stato | Aperto — prima tranche integrata in `main`; copertura responsive completa non ancora dimostrata |
| Priorità | Media — completare le verifiche per target |
| Ambito | UI Native Linux, Windows, macOS, Android e iOS |
| Segnalazione | 18 dicembre 2026 |
| Integrazione | PR #11, merge in `main` il 18 dicembre 2026 |

### Obiettivo

Portare Desktop e Mobile verso il comportamento adattivo già raggiunto dal client Web: pannelli elastici, layout che si riorganizzano in base allo spazio disponibile, breakpoint coerenti, contenuti scorrevoli e gestione corretta di safe area e tastiera virtuale.

Il Web resta il riferimento e non viene ridisegnato nell'ambito di questa attività. La UI Native continua a usare Slint; non si tenta di replicare CSS Grid/Flexbox con coordinate fisse.

### Prima tranche implementata

- Creato il global `AppResponsive` per centralizzare soglie e vincoli Native.
- Allineata la sidebar persistente alla soglia Web di 860 px.
- La modalità compatta To Do è determinata dalla larghezza della finestra principale e comprende la fascia desktop 860–955 px prevista dal Web.
- La sidebar si adatta a 198 px nella fascia 860–1120 px e 232 px oltre 1120 px.
- Ciao e Indovinello mantengono il titolo visibile a tutte le larghezze; cambiano dimensione e allineamento.
- La testata To Do organizza titolo e comandi su una o più righe, mantenendo icone e diciture.
- Sui target Android e iOS i quattro comandi To Do sono configurati come sole icone su un'unica riga, per contenere l'ingombro sugli smartphone.
- Sugli altri target Native, i comandi To Do si dispongono in due colonne sui display fino a 700 px e mantengono la larghezza naturale nella fascia desktop intermedia.
- Ciao e Indovinello usano vincoli di larghezza massima e centratura invece di formule che sottraggono manualmente sidebar e margini.
- To Do usa la larghezza dell'area contenuto.

### Da completare e verificare

- rivedere le geometrie relative nelle righe To Do e nelle relative hit-area;
- adattare i dialoghi a finestre basse e contenuti lunghi;
- verificare safe area, orientamento e tastiera virtuale su Android/iOS;
- verificare resize e larghezze intermedie su desktop;
- **iOS:** build Release e prova su iPhone completate con esito positivo il 18 dicembre 2026; verificata la disposizione dei quattro comandi To Do come sole icone su un'unica riga.
- completare build e prove pratiche su Linux, Windows, macOS e Android;
- completare sugli altri target la verifica di geometrie, hit-area, dialoghi, resize, safe area e tastiera virtuale.

Non considerare la voce risolta finché ogni target non è stato compilato e verificato nelle condizioni indicate in [Layout responsive multi-target](../development/responsive-layout.md).

## Build Native — directory degli artefatti e log non separati per piattaforma

**Aggiornamento del 20 dicembre 2026:** l'utente conferma che attualmente non esiste una directory `target` nella root del repository. La precedente presenza di `target/logs` resta un'evidenza storica dell'incidente, non descrive lo stato attuale del checkout. La riorganizzazione della struttura `build/` e la sua predisposizione sono state completate. Non richiedere nuovamente la verifica della semplice assenza della directory `target`. Restano da considerare separatamente soltanto eventuali anomalie documentate sui percorsi runtime di log o artefatti.


| Campo | Valore |
|---|---|
| Stato | **Aperto — riorganizzazione implementata sulla branch `fix/log-directory-structure`; verifica multi-target ancora da eseguire** |
| Priorità | Alta — rischio di contaminazione degli output e diagnosi errata |
| Ambito | Build e logging Native su Kubuntu/Linux, Windows, macOS, Android e iOS |
| Segnalazione | 19 dicembre 2026 |

### Problema osservato

I file di log non venivano sempre scritti nella struttura esterna `build/Ciao-GUI-build`, separata per target e operazione. È stato individuato un log di un'esecuzione **Windows x86_64** nella directory interna al repository:

```text
W:\repos\Ciao-GUI\target\logs\ciao-gui-1797528026233-1456.log
```

Il contenuto del log conferma `sistema=windows | architettura=x86_64`. La destinazione attesa per quell'esecuzione, secondo la struttura documentata, è:

```text
build/Ciao-GUI-build/windows/native/logs/
```

La presenza del file in `Ciao-GUI/target/logs` indica che quella build/esecuzione ha utilizzato il target directory Cargo predefinito del repository, anziché la directory esterna prevista. La branch `fix/log-directory-structure` aggiorna script, task e configurazioni di build per usare esclusivamente `build/Ciao-GUI-build`. La verifica pratica deve ancora dimostrare che nessun entry point ricada nel `target` interno al repository.

### Causa tecnica da verificare

Il logger in `sources/apps/native/src/logging.rs` deve usare la directory `logs` dell'operazione/target corrente. Gli script desktop e le configurazioni VS Code impostano `CIAO_GUI_LOG_DIR`; il fallback ricava `native/logs` dalla posizione dell'eseguibile Cargo. Per Android e iOS i log runtime del dispositivo restano nei rispettivi sistemi nativi (Logcat e console Xcode); eventuali log esportati per l'analisi vanno conservati in `android/logs` e `ios/logs`.

Gli script e le configurazioni desktop impostano `CIAO_GUI_LOG_DIR`; il logger usa inoltre la directory `native/logs` come fallback per gli eseguibili desktop Cargo e per il bundle macOS. Gli script Web salvano i log backend in `{host}/web/logs`. Android salva i logcat diagnostici esportati in `android/logs`; iOS salva il log di build Xcode e i file diagnostici temporanei in `ios/logs`. La propagazione e la scrivibilità devono essere provate sui rispettivi host.

### Interventi da eseguire

- censire tutti i punti d'ingresso che compilano o avviano l'app: script per piattaforma, task VS Code, configurazioni debugger, helper Android/iOS e comandi Cargo documentati;
- configurare e verificare rust-analyzer/Flycheck: il launcher VS Code deve impostare `CARGO_TARGET_DIR` per l'host e `rust-analyzer.cargo.targetDir: true` deve confinare controlli, build script e proc-macro in `{host}/native/cargo/rust-analyzer`, senza ricreare `Ciao-GUI/target`;
- garantire che ogni build usi la directory esterna corretta, senza ricadere silenziosamente in `<repository>/target`; la struttura definitiva è `linux/`, `windows/`, `macos/`, `android/`, `ios/`, con `web/` sotto l'host compilatore;
- definire una regola unica e verificabile per la directory dei log, distinta per host e target, senza dedurla in modo fragile dal percorso dell'eseguibile;
- passare esplicitamente la directory prevista al processo (ad esempio tramite `CIAO_GUI_LOG_DIR`) e verificare che sia effettivamente applicata;
- separare Linux, Windows, macOS, Android e iOS, mantenendo distinti anche i componenti quando condividono lo stesso host; Android non deve stare sotto Linux e iOS non deve stare sotto macOS;
- verificare i permessi e la scrivibilità delle directory, in particolare per bundle e sandbox iOS, senza tentare di scrivere in directory di sola lettura;
- aggiornare documentazione e task in modo che percorsi dichiarati, output reali e log coincidano;
- verificare gli eseguibili desktop, il bundle macOS, gli APK Android e gli output Xcode iOS; per iPhone Release verificare anche `.xcarchive` e `.ipa` nelle rispettive directory esterne;
- avviare VS Code tramite il launcher su Linux, Windows e macOS, verificare la destinazione effettiva di rust-analyzer/Flycheck e accertare che `Ciao-GUI/target` non venga ricreato;
- decidere come gestire i vecchi file già presenti in `Ciao-GUI/target/logs`, senza cancellarli automaticamente.

### Criteri di chiusura

La voce potrà essere chiusa solo dopo aver eseguito almeno una build e un avvio per ciascun target supportato, verificando il percorso effettivo riportato dal logger e la presenza del file nella directory prevista. Va inoltre verificato che due target diversi non scrivano nella stessa cartella e che nessun avvio ufficiale ricrei output nel `target` interno al repository.



## Linux Native — inizializzazione XDG application ID prima della piattaforma Slint

| Campo | Valore |
|---|---|
| Stato | **Completata — Debug, Release, icona e raggruppamento KDE verificati su Kubuntu il 20 dicembre 2026** |
| Priorità | Bassa — non blocca l'avvio dell'applicazione |
| Ambito | Avvio Native Linux, in particolare KDE/Wayland e impostazione dell'XDG application ID |
| Segnalazione | 19 dicembre 2026 |

### Problema osservato

Durante l'avvio dell'applicazione su Kubuntu, sia in Debug sia in Release, il log registra il warning:

```text
Impostazione dell'XDG application ID fallita: No default Slint platform was selected, and no Slint platform was initialized
```

La finestra Slint viene comunque creata, l'applicazione funziona e il ciclo eventi termina regolarmente. Il warning non ha quindi impedito l'esecuzione nei test effettuati, ma indica che il tentativo di impostare l'XDG application ID avviene quando la piattaforma Slint non risulta ancora inizializzata o selezionata.

### Diagnosi dal codice

Nel commit precedente, `slint::set_xdg_app_id("ciao-gui")` veniva chiamato prima di `MainWindow::new()`. L'API Slint recupera l'identificativo attraverso il contesto globale della piattaforma; in quel punto il contesto non era ancora disponibile e restituiva `PlatformError::NoPlatform`.

La documentazione dell'API precisa inoltre che l'ID deve essere impostato prima che la finestra venga mostrata. La correzione sposta quindi la chiamata immediatamente dopo `MainWindow::new()` e prima di `window.run()`: la creazione del componente inizializza il contesto Slint, mentre l'identificativo viene impostato prima dell'avvio del ciclo eventi e della visualizzazione della finestra.

### Correzione pubblicata

- File: `sources/apps/native/src/lib.rs`
- Commit: `787a5258948e761dbe5fe1e90f5091283081787d`
- Modifica: spostamento della chiamata XDG dopo la creazione di `MainWindow`; mantenuti ID `ciao-gui`, logging di successo/errore e compilazione condizionale Linux.
- La desktop entry `ciao-gui.desktop` e il launcher non sono stati modificati.

La diagnosi è supportata dall'ordine effettivo delle chiamate nel sorgente e dal contratto dell'API Slint. **Verifica runtime completata su Kubuntu il 20 dicembre 2026:** Debug e Release registrano il successo; icona Ciao-GUI e raggruppamento di una finestra Debug e una Release nella stessa icona sono stati confermati dall'utente.

### Verifiche richieste su Kubuntu

- compilare e avviare Native Debug e Release;
- controllare che in entrambi i log compaia `Wayland/XDG application ID impostato: ciao-gui` e non compaia più il warning `No default Slint platform was selected...`;
- verificare che la finestra sia associata alla desktop entry `ciao-gui.desktop` e che icona e raggruppamento nella taskbar KDE siano corretti — **verificato su Kubuntu il 20 dicembre 2026**;
- ripetere almeno una prova nella sessione grafica effettivamente usata (Wayland o X11), annotando il backend.

### Ulteriori verifiche

- esaminare l'ordine di inizializzazione della piattaforma Slint e del codice che imposta l'XDG application ID;
- verificare il comportamento con i backend grafici effettivamente supportati e con KDE/Wayland;
- individuare il punto corretto in cui impostare l'identificativo senza richiedere una piattaforma Slint non ancora inizializzata;
- verificare che l'icona e l'associazione della finestra con la desktop entry continuino a funzionare;
- ripetere le prove in Debug e Release e accertare che il warning non venga più emesso.

## Linux Web — conservazione dei log Trunk e artefatti interni

| Campo | Valore ||---|---|
| Stato | **Completata — Debug e Release verificate il 19 dicembre 2026** |
| Priorità | Risolta |
| Ambito | `scripts/run/run-webOS.sh`, Web Debug e Release su Kubuntu/Linux |
| Segnalazione | 19 dicembre 2026 |
| Verifica finale | 19 dicembre 2026 |

### Intervento presente

Lo script `scripts/run/run-webOS.sh` crea la directory esterna dei log e conserva l'output combinato stdout/stderr di Trunk, mantenendolo visibile nel terminale, in due file distinti:

- `build/Ciao-GUI-build/linux/web/logs/trunk-debug.log`
- `build/Ciao-GUI-build/linux/web/logs/trunk-release.log`

Ogni avvio azzera il solo log del profilo avviato. Il backend Google Drive continua a usare il proprio file di log.

### Verifiche completate

Il 19 dicembre 2026 sono state completate con esito positivo le prove Web Debug e Release su Kubuntu/Linux:

- Trunk Debug e Release sono terminati con successo;
- i log `trunk-debug.log` e `trunk-release.log` sono stati conservati e controllati;
- i log non hanno evidenziato errori nelle verifiche effettuate;
- gli artefatti sono stati prodotti nella directory esterna `build/Ciao-GUI-build/linux/web/dist`;
- il backend Google Drive è stato avviato su `127.0.0.1:8081` e il relativo log è stato conservato;
- la directory `Ciao-GUI/dist` non è stata creata.

Questa verifica chiude esclusivamente la voce Linux Web. Non chiude le attività di logging Web Windows o Native desktop, che restano tracciate separatamente nella sezione [Logging build](#logging-build--lacune-individuate-nella-verifica-multipiattaforma).

## Logging build — lacune individuate nella verifica multipiattaforma

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE** |
| Priorità | Alta — completare la tracciabilità delle build |
| Ambito | Web Windows e build Native desktop Linux/Windows/macOS; verifica dei log su entrambi |
| Segnalazione | 19 dicembre 2026 |
| Branch di riferimento | `fix/log-directory-structure` |

### Attività ancora DA SISTEMARE

1. **DA SISTEMARE — Web Windows:** modificare `scripts/run/webOS-run.ps1` affinché conservi stdout e stderr di Trunk in log distinti per Debug e Release, nella directory esterna `windows/web/logs`, mantenendo contemporaneamente l'output visibile nel terminale e preservando il codice di uscita del processo.
2. **DA SISTEMARE — Native desktop Linux, Windows e macOS:** implementare la conservazione dell'output delle compilazioni Cargo in log distinti Debug e Release, nelle rispettive directory esterne `{host}/native/logs`. L'output deve restare visibile nel terminale e stdout/stderr devono essere registrati nei file.
3. **DA SISTEMARE — verifica multipiattaforma dei log:** dopo l'implementazione, esaminare i log Debug e Release di Web Windows e Native desktop Linux/Windows/macOS. Controllare il contenuto effettivo, gli errori, il percorso di destinazione e la corrispondenza tra esito del comando e log; non è sufficiente verificare che i file esistano.
4. **DA SISTEMARE — rotazione e limite dei log:** introdurre un parametro configurabile per limitare il numero di file di log conservati e farli ruotare al raggiungimento del limite, evitando che ogni esecuzione aggiunga file senza fine. Definire un criterio coerente per ciascun gruppo di log (piattaforma/componente e profilo), applicare la rotazione ai soli log gestiti dal progetto e non eliminare mai il file ancora in uso. Il limite deve essere documentato e verificato; il valore predefinito resta da decidere in fase di implementazione.

### Componenti già verificati — non da ripetere

- **Linux Web:** Debug e Release concluse con successo. I log `linux/web/logs/trunk-debug.log` e `trunk-release.log` riportano il completamento positivo di Trunk; la distribuzione è stata verificata in `linux/web/dist`. Queste prove sono concluse e non devono essere ripetute per chiudere questa voce.- **Android:** logging complessivo e logging separato per fase verificati il 19 dicembre 2026. Il launcher conserva l'esecuzione in `android/logs/run-<timestamp>-<pid>.log` e le fasi nei file `rust-debug.log`, `gradle-debug.log`, `rust-release.log` e `gradle-release.log`. Sono stati controllati contenuto e dimensioni di tutti e quattro: Rust Debug e Release riportano rispettivamente `Finished dev profile` e `Finished release profile`; Gradle Debug e Release riportano `BUILD SUCCESSFUL`. Le installazioni APK Debug/Release risultano riuscite. Il warning SDK XML resta tracciato separatamente e non ha bloccato le build. Non sono necessarie altre build Android per questa voce.

### Criteri di chiusura

La voce potrà essere chiusa soltanto dopo aver completato tutte e quattro le attività ancora DA SISTEMARE e verificato i log Debug e Release di Web Windows e Native desktop Linux/Windows/macOS, controllandone contenuto, errori, percorso effettivo e comportamento della rotazione (rispetto del limite configurato, conservazione del log attivo e assenza di crescita illimitata). **Android e Linux Web sono già verificati: le relative prove non devono essere ripetute.**

## Android — warning SDK XML e libreria nativa non strip-ata

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — diagnosi ripresa su richiesta il 21 dicembre 2026** |
| Priorità | Bassa — non bloccante per la build |
| Ambito | Build Android Debug e Release su Kubuntu/Linux |
| Segnalazione | 19 dicembre 2026 |

### Avvisi osservati

Durante le build Android Debug e Release entrambe concluse con successo e APK installato sull'emulatore, sono comparsi due avvisi che non hanno impedito compilazione, packaging o installazione:

1. **Incompatibilità nella lettura SDK XML:** gli strumenti di build dichiarano di supportare SDK XML fino alla versione 3, ma hanno incontrato un file di versione 4. Il messaggio suggerisce un disallineamento tra le versioni di Android Studio, command-line tools e/o componenti SDK installati.
2. **Libreria nativa non strip-ata:** durante il packaging Gradle non è riuscito a eseguire lo strip di `libciao_gui_native.so` e ha incluso la libreria così com'era nell'APK. La build è proseguita regolarmente.

### Decisione e stato

L'utente ha richiesto esplicitamente di riprendere la diagnosi il 21 dicembre 2026. Le verifiche già eseguite restano valide: `llvm-strip` dell'NDK 30 ha strip-ato correttamente una copia temporanea della libreria; il task Gradle diagnostico è risultato `NO-SOURCE`, quindi non ha chiarito la causa. Non ripetere build e installazioni già riuscite: proseguire con verifiche mirate e raccogliere soltanto le evidenze strettamente necessarie.

### Interventi da eseguire alla ripresa

- confrontare le versioni di progetto già fissate (AGP 9.1.1, Gradle 9.3.1, compileSdk/targetSdk 37, Build-Tools 37.0.0, NDK r30 e JDK 17) con le versioni effettivamente installate, in particolare Android SDK Command-line Tools e Android Studio;
- identificare quale componente emette il warning SDK XML versione 4: il repository non registra ancora la versione effettiva dei Command-line Tools né il componente che stampa il messaggio;
- individuare quale componente SDK produce o legge il file XML versione 4 e verificare la compatibilità delle versioni installate;
- diagnosticare perché lo strip di `libciao_gui_native.so` non riesce, acquisendo il dettaglio con l'output Gradle diagnostico;
- verificare se la libreria richiede una configurazione specifica di strip o se l'inclusione non strip-ata è intenzionale e accettabile;
- dopo eventuali correzioni, ripetere Debug e Release e verificare che gli avvisi siano eliminati oppure documentati con una motivazione tecnica.

Non classificare questi avvisi come errori bloccanti: le build Android Debug e Release del 19 dicembre 2026 sono terminate con successo e gli APK sono stati installati sull'emulatore. La voce resta aperta fino alla diagnosi e alla decisione documentata.

## Verifica delle task Rust singole su Kubuntu

| Campo | Valore |
|---|---|
| Stato | **VERIFICATO — tutte le attività eseguite singolarmente hanno avuto esito positivo** |
| Sistema | Kubuntu/Linux |
| Data | 20 dicembre 2026 |

### Risultati registrati

Le seguenti attività sono state eseguite singolarmente da VS Code e il relativo output è stato controllato:

| Comando | Risultato |
|---|---:|
| `cargo test --locked -p ciao-core` | 21 test superati, 0 falliti |
| `cargo test --locked -p ciao-gui-native` | 10 test superati, 0 falliti |
| `cargo test --locked -p ciao-gui-web-server` | 7 test superati, 0 falliti |
| `cargo check --locked -p ciao-gui-native` | Completato correttamente |

Totale: **38 test superati e 0 falliti**; anche il controllo di compilazione Native è terminato correttamente.

Questa registrazione riguarda esclusivamente gli esiti delle quattro attività eseguite singolarmente. Non attribuisce risultati a esecuzioni diverse da quelle riportate.





## Verifica pratica Windows — preparazione di build all'apertura workspace

| Campo | Valore |
|---|---|
| Stato | **Preparazione osservata; meccanismo di attivazione da non dedurre dal prompt** |
| Sistema | Windows |
| Data | 20 dicembre 2026 |
| Workspace | `Ciao-GUI.Windows.code-workspace` |

### Esito osservato

All'apertura del file `Ciao-GUI.Windows.code-workspace` è comparsa la richiesta di autorizzazione per le attività automatiche di VS Code. L'utente ha risposto **No** e ha comunque osservato la preparazione della directory `build/`.

L'esito pratico da registrare è quindi che `build/` viene preparata all'apertura del workspace anche in questa circostanza. Il rifiuto del prompt, da solo, non consente di concludere che la preparazione non sia avvenuta né di attribuirne con certezza l'esecuzione a un componente diverso.

### Configurazione rilevante

In `.vscode/tasks.json` è presente la task `Ciao-GUI: prepara directory build`, configurata con `runOn: folderOpen`; su Windows richiama `scripts/setup/setup-build.ps1`. Il launcher `scripts/vscodeOS-run.ps1` invece controlla che `build/target` e `build/target/rust-analyzer` esistano già e interrompe l'avvio se mancano: non le crea.

La verifica statica identifica quindi la task di apertura come il meccanismo configurato per la preparazione; l'osservazione pratica conferma che la directory è stata preparata nonostante la risposta negativa al prompt. Non classificare la prova come fallita.

### Verifica della struttura condivisa — decisione

I sorgenti e la directory `build/` sono centralizzati in un'unica posizione condivisa tra Kubuntu e Windows. L'utente ha chiarito che VS Code è già stato avviato su Kubuntu e che, in tale contesto, la preparazione della build è stata eseguita correttamente. Poiché Windows accede alla stessa struttura condivisa, questo esito verifica anche la disponibilità della medesima struttura per Windows: non esiste una seconda build indipendente da inizializzare e non va richiesto di ripetere il controllo su Windows.

**Decisione:** considerare verificata la preparazione della struttura `build/` condivisa tramite la prova eseguita su Kubuntu. Non richiedere ulteriori prove di semplice creazione o inizializzazione su Windows. La precedente indicazione di verificare separatamente su Windows il contenuto delle directory predisposte non si applica alla struttura centralizzata condivisa.

## Percorso repository Windows — correzione

Il percorso locale corretto del repository Ciao-GUI su Windows è `W:\\repos\\Ciao-GUI`. Questo percorso sostituisce ogni precedente riferimento a `W:\\Ciao-GUI`. I comandi PowerShell relativi al repository devono prima pulire la console con `cls` e poi posizionarsi nella directory corretta.

## Windows — Git rileva falsamente modifiche ai bit eseguibili degli script

| Campo | Valore |
|---|---|
| Stato | **Diagnosi completata — correzione della configurazione locale necessaria** |
| Sistema | Windows / PowerShell |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

### Sintomo e diagnosi

Nel working tree Windows Git segnala cinque soli cambiamenti di modalità, da `100755` a `100644`, senza differenze nel contenuto:

- `scripts/configure/google-drive/configure-google-drive-ios-macos.sh`
- `scripts/configure/google-drive/configure-google-drive-linux.sh`
- `scripts/configure/google-drive/configure-google-drive-macos.sh`
- `scripts/run/run-iOS.sh`
- `sources/apps/native/ios/build_for_ios_with_cargo.bash`

L'indice Git conferma per tutti i cinque file la modalità versionata `100755`. `git diff --cached` è vuoto. La configurazione locale del clone restituisce `core.filemode=true`, perciò Git considera le differenze dei permessi eseguibili come modifiche del working tree.

### Decisione e correzione

Queste modifiche sono spurie: non devono essere committate né pubblicate. La correzione consiste nell'impostare `core.filemode=false` nella configurazione **locale del clone Windows**.

Questa impostazione risiede in `.git/config`, che non è versionato e non viene trasferito con pull. Non è quindi possibile correggere la configurazione locale del clone modificando un file del repository su GitHub. Dopo aver applicato la configurazione locale, verificare che `git status --short` non mostri più i cinque cambiamenti e che le modalità versionate restino `100755`.

Non ripristinare i file dal working tree e non creare commit per questi cambiamenti di modalità.



## Windows — task 20 CONTROL: test ciao-core

| Campo | Valore |
|---|---|
| Stato | **Eseguita — 21 test superati, 0 falliti** |
| Sistema | Windows |
| Data | 20 dicembre 2026 |
| Task | `20 CONTROL - Test ciao-core` |

### Evidenza comunicata

L'utente ha eseguito da VS Code la task, che ha invocato `cargo test --locked -p ciao-core`. Cargo ha terminato correttamente e tutti i 21 test unitari sono passati; 0 falliti, 0 ignorati. Anche i doc-test sono terminati correttamente (0 test presenti).

L'output mostra gli artefatti sotto `build/target\\debug`. Questo dato viene registrato come percorso effettivamente mostrato dal terminale, senza dedurne da solo un problema o una scrittura fuori dalla directory condivisa. La prova attesta il test del crate `ciao-core` su Windows, non il check Native, il test degli altri crate o una verifica runtime dell'applicazione.

## Windows — task 21 CONTROL: check ciao-gui-native

| Campo | Valore |
|---|---|
| Stato | **Eseguita — check completato correttamente** |
| Sistema | Windows |
| Data | 20 dicembre 2026 |
| Task | `21 CONTROL - Check ciao-gui-native` |

### Evidenza comunicata

L'utente ha eseguito da VS Code il comando `cargo check --locked -p ciao-gui-native`. Cargo ha compilato/verificato le dipendenze necessarie e i crate del progetto, quindi ha terminato con `Finished dev profile` senza errori.

La prova attesta il controllo di compilazione del crate Native su Windows. Non attesta l'esecuzione dell'applicazione, né sostituisce test o verifiche runtime.

## Windows — task 22 CONTROL: verifica test e check Rust
| Campo | Valore |
|---|---|
| Stato | **Eseguita — 38 test superati, 0 falliti; check Native riuscito** |
| Sistema | Windows |
| Data | 20 dicembre 2026 |
| Task | `22 CONTROL - Verifica test e check Rust` |

### Evidenza comunicata

L'utente ha eseguito da VS Code tutte e quattro le verifiche previste dalla task aggregata:

| Comando | Risultato |
|---|---:|
| `cargo test --locked -p ciao-core` | 21 test superati, 0 falliti |
| `cargo test --locked -p ciao-gui-native` | 10 test superati, 0 falliti |
| `cargo test --locked -p ciao-gui-web-server` | 7 test superati, 0 falliti |
| `cargo check --locked -p ciao-gui-native` | Completato correttamente |

Totale: **38 test superati e 0 falliti**. I doc-test dei tre crate si sono conclusi correttamente senza test presenti. Il controllo di compilazione Native è terminato con `Finished dev profile`.

Gli output indicano gli artefatti sotto `build/target\\debug`. La prova attesta i test e il check dei crate elencati su Windows; non attesta l'avvio o il comportamento runtime dell'applicazione.


## Windows — task 23 CONTROL: controllo ambiente

| Campo | Valore |
|---|---|
| Stato | **Eseguita — 19 controlli OK, 0 errori, 2 avvisi** |
| Sistema | Windows / PowerShell |
| Data | 20 dicembre 2026 |
| Task | `23 CONTROL - Controllo ambiente` |
| Repository | `W:\\repos\\Ciao-GUI` |

### Evidenza comunicata

L'utente ha eseguito da VS Code lo script `scripts/check/check-environment.ps1`. Il controllo ha confermato la root Git corretta e ha terminato con **19 OK, 2 avvisi e 0 errori**. La task è non distruttiva e dichiara di non installare, aggiornare, riparare o rimuovere componenti.

Sono risultati OK: disponibilità di Git, rustup, rustc e Cargo; toolchain `stable-x86_64-pc-windows-msvc`; rustfmt e Clippy; target WebAssembly; coerenza di workspace Cargo e `Cargo.lock`; Trunk 0.22.2; presenza di MSVC C++ e Windows SDK; estensioni VS Code `openai.chatgpt`, `rust-lang.rust-analyzer`, `slint.slint`, `vadimcn.vscode-lldb` e `ms-vscode.wasm-dwarf-debugging`.

### Avvisi — non classificati come errori

1. **Integrità di Windows:** per eseguire DISM `ScanHealth` e SFC `verifyonly` occorre aprire PowerShell come amministratore. Il controllo ha proseguito senza eseguire tali verifiche privilegiate.
2. **PATH MSVC:** `cl.exe` e `link.exe` non risultano nel PATH della sessione corrente. Lo script suggerisce di avviare VS Code da Developer PowerShell for VS. La presenza dei componenti MSVC e del Windows SDK è stata comunque confermata.

Il controllo segnala inoltre che è disponibile `rustup 1.29.4` rispetto alla versione installata `1.29.3`; non è stato eseguito alcun aggiornamento, coerentemente con la natura di sola verifica della task. La toolchain Rust `1.100.1` risulta aggiornata.

### Valutazione

La task è **completata con avvisi non bloccanti**: nessun errore è stato rilevato. Gli avvisi descrivono verifiche privilegiate non eseguite e una configurazione del PATH della sessione, non un'assenza dei componenti MSVC. Non avviare installazioni o aggiornamenti in questa fase CONTROLLO.


## Windows — aggiornamento Rust e controlli di integrità con ripristino

| Campo | Valore |
|---|---|
| Stato | **Completata — tutti i comandi terminati correttamente; nessuna violazione di integrità rilevata** |
| Sistema | Windows 11 / PowerShell 7.7.1, sessione elevata |
| Data | 20 dicembre 2026 |
| Contesto | Avvisi della task `23 CONTROL - Controllo ambiente` |

### Classificazione corretta della procedura

Questa sequenza **non era un semplice controllo**: comprendeva aggiornamenti (`rustup self update`, `rustup update`), verifiche (`DISM ... /ScanHealth`) e interventi di ripristino (`DISM ... /RestoreHealth`). Anche `sfc /scannow` esegue una scansione che può riparare automaticamente eventuali file di sistema danneggiati. La precedente descrizione come procedura di sola verifica sarebbe quindi imprecisa.

Se l'obiettivo è esclusivamente controllare lo stato senza aggiornare o riparare, occorre predisporre una sequenza separata composta da comandi di sola lettura/verifica. Non attribuire a questa esecuzione tale caratteristica.

### Procedura eseguita

L'utente ha eseguito in sequenza, in PowerShell come amministratore, tutti i comandi previsti:

```powershell
rustup self update
rustup update
DISM /Online /Cleanup-Image /ScanHealth
DISM /Online /Cleanup-Image /RestoreHealth
sfc /scannow
```

### Risultati effettivi

| Comando | Esito osservato |
|---|---|
| `rustup self update` | Aggiornamento riuscito: rustup da **1.29.3** a **1.29.4** |
| `rustup update` | Toolchain `stable-x86_64-pc-windows-msvc` invariata e aggiornata: **rustc 1.100.1** |
| `DISM /Online /Cleanup-Image /ScanHealth` | Nessun danneggiamento dell'archivio dei componenti rilevato; operazione completata |
| `DISM /Online /Cleanup-Image /RestoreHealth` | Operazione di ripristino riuscita; operazione completata |
| `sfc /scannow` | Verifica completata al 100%; **nessuna violazione di integrità trovata** |

DISM ha riportato versione strumento **10.0.26100.10068** e versione immagine **10.0.26300.10253**.

### Valutazione conclusiva

Tutti e cinque i comandi sono terminati senza errori riportati nell'output. Il gestore rustup è stato aggiornato; la toolchain Rust era già aggiornata e non ha richiesto modifiche. La scansione DISM non ha rilevato danneggiamenti dell'archivio componenti; `RestoreHealth` ha comunque eseguito il proprio passaggio di ripristino con esito positivo. SFC non ha trovato violazioni di integrità.

La voce è quindi **completata**. La sequenza ha incluso un comando di ripristino, ma l'output non mostra danni da correggere né violazioni di integrità. Per le prossime verifiche ordinarie, non proporre `RestoreHealth` o comandi di aggiornamento se l'utente chiede soltanto un controllo. Non è stato eseguito alcun comando di build o run Ciao-GUI e nessun file del repository è stato modificato localmente.


## Windows — falsi cambiamenti di modalità nei tre script Google Drive Unix

| Campo | Valore |
|---|---|
| Stato | **Diagnosi confermata — correzione locale da applicare/verificare** |
| Sistema | Windows / repository su unità `W:` |
| Data | 20 dicembre 2026 |
| File interessati | `scripts/configure/google-drive/configure-google-drive-ios-macos.sh`, `scripts/configure/google-drive/configure-google-drive-linux.sh`, `scripts/configure/google-drive/configure-google-drive-macos.sh` |

### Sintomo e diagnosi

VS Code mostrava i tre script come modificati. L'utente ha eseguito `git status --short`, `git diff --summary` e `git diff` sui file.

L'output conferma che **non risultano modifiche al contenuto**: l'unica differenza rilevata da Git è la modalità, da `100755` (eseguibile nel repository) a `100644` (non eseguibile nella working tree). È quindi una variazione del bit eseguibile rilevata su Windows, non una modifica ai tre script.

GitHub continua a registrare correttamente tutti e tre i file come `100755`. Questa modalità deve essere preservata per l'esecuzione diretta degli script su Linux/macOS.

### Correzione prevista su Windows

La configurazione Git `core.filemode=false` a livello del solo repository indica a Git di ignorare le differenze del bit eseguibile rilevate nella working tree. Non modifica i contenuti né la modalità versionata su GitHub.

Comando previsto dalla root del repository:

```powershell
git config core.filemode false
```

Dopo averlo applicato, verificare con `git status --short` che i tre file non siano più segnalati come modificati. Controllare inoltre con `git config --show-origin --get core.filemode` che l'impostazione sia locale al repository. Non eseguire `git add` o commit dei tre file per risolvere il problema.

### Stato della verifica

La diagnosi è confermata dall'output fornito dall'utente. La correzione `core.filemode=false` è documentata come intervento previsto, ma resta da applicare e verificare su questa installazione Windows. Non è ancora dimostrato se la variazione del bit sia causata specificamente dal filesystem/condivisione sottostante; il test VirtioFS resta tracciato separatamente.

## Windows — test del repository su VirtioFS

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — test da eseguire** |
| Sistema | Windows |
| Ambito | Accesso e utilizzo del repository Ciao-GUI tramite VirtioFS |

### Attività

- Verificare che Windows acceda correttamente al repository tramite VirtioFS.
- Provare le operazioni Git e l'accesso ai file del progetto.
- Verificare apertura del workspace VS Code, task operative e build/run previste.
- Registrare eventuali problemi di permessi, locking, prestazioni o compatibilità dei filesystem.

### Criterio di completamento

La voce potrà essere chiusa dopo aver eseguito e registrato le verifiche operative su Windows usando il repository esposto tramite VirtioFS. Fino ad allora non considerare verificata la compatibilità.

## Windows — verifiche runtime Desktop e Web

| Campo | Valore |
|---|---|
| Stato | **Completata secondo il criterio concordato — build e avvio confermati da console** |
| Sistema | Windows |
| Data registrazione | 20 dicembre 2026 |
| Task previste | `01 RUN - Desktop Debug`; `02 RUN - Desktop Release`; `03 RUN - Web Debug`; `04 RUN - Web Release` |

### Stato delle verifiche

Le verifiche di controllo già documentate su Windows (task 22, 23, 24 e 25, oltre alla task 30 UPDATE) non equivalgono all'avvio runtime delle applicazioni Desktop e Web.

Alla data di questa registrazione non è disponibile nel registro un'evidenza di esecuzione Windows per le seguenti quattro prove:

- `01 RUN - Desktop Debug`: da eseguire e registrare;
- `02 RUN - Desktop Release`: da eseguire e registrare;
- `03 RUN - Web Debug`: da eseguire e registrare;
- `04 RUN - Web Release`: da eseguire e registrare.

### Criterio di completamento

Per ciascuna task registrare l'esito effettivamente osservato e, quando disponibile, l'output del terminale. Non considerare superata una prova sulla base dei soli test unitari, del controllo ambiente o della configurazione statica delle task. Le prove vanno eseguite dal workspace Windows versionato, senza dedurre il risultato da quanto verificato su Linux/Kubuntu.

### Aggiornamento successivo — esiti comunicati dall'utente

Le quattro prove sono state successivamente eseguite dall'utente e considerate **OK** sulla base degli output console:

- `01 RUN - Desktop Debug`: OK;
- `02 RUN - Desktop Release`: OK;
- `03 RUN - Web Debug`: compilazione iniziale completata, distribuzione Trunk applicata (`success`) e server in ascolto su `127.0.0.1:8080`; backend locale avviato su `127.0.0.1:8081`;
- `04 RUN - Web Release`: compilazione Cargo `release` completata, distribuzione Trunk applicata (`success`) e server in ascolto su `127.0.0.1:8080`.

L'utente ha esplicitamente confermato che, per questa verifica Windows, gli esiti console di build e avvio server sono sufficienti. Il controllo funzionale nel browser non fa parte del criterio concordato e non è attestato; non è quindi un'attività bloccante.


## Windows — task 24 CONTROL: test Cloud Native

| Campo | Valore |
|---|---|
| Stato | **Eseguita — 10 test superati, 0 falliti** |
| Sistema | Windows / PowerShell |
| Data | 20 dicembre 2026 |
| Task | `24 CONTROL - Test Cloud Native` |

### Evidenza comunicata

L'utente ha eseguito da VS Code il comando:

```powershell
cargo test --locked -p ciao-gui-native
```

Cargo ha terminato correttamente. I test unitari del crate `ciao-gui-native` hanno riportato **10 passed, 0 failed, 0 ignored**. I test comprendono i casi Cloud/Google Drive, query e escaping, gestione errori OAuth, PKCE, callback OAuth Desktop e casi di storage To Do.

I test del binario `main.rs` e i doc-test non contengono test da eseguire e si sono conclusi senza errori. Il tempo riportato per i test unitari è 0,11 secondi; Cargo ha indicato gli artefatti sotto `build/target\\debug`.

Questa evidenza attesta il superamento dei test del crate Native su Windows. Non attesta l'avvio runtime dell'applicazione né sostituisce le verifiche degli altri crate.


## Windows — task 25 CONTROL: test Cloud Web

| Campo | Valore |
|---|---|
| Stato | **Eseguita — 7 test superati, 0 falliti** |
| Sistema | Windows / VS Code |
| Data | 20 dicembre 2026 |
| Task | `25 CONTROL - Test Cloud Web` |

### Evidenza comunicata

L'utente ha eseguito da VS Code il comando:

```powershell
cargo test --locked -p ciao-gui-web-server
```

Cargo ha terminato correttamente. I test unitari del crate `ciao-gui-web-server` hanno riportato **7 passed, 0 failed, 0 ignored**. I casi verificati riguardano la selezione dei file Drive (zero, uno e duplicati), disponibilità dell'endpoint health prima della validazione dell'origine, risposta 404 con header no-store e CORS, protezione anti-CSRF dell'endpoint OAuth code, rifiuto dei body oltre 1 MiB prima della lettura, rifiuto delle origini non attendibili sugli endpoint protetti e accettazione del preflight soltanto per l'origine configurata.

I test unitari si sono conclusi in 0,01 secondi. La fase di compilazione/test profile era già completata; gli artefatti sono stati indicati sotto `build/target\\debug`. La prova attesta il superamento dei test del server Web su Windows: non attesta l'avvio runtime dell'applicazione né una verifica end-to-end con Google Drive.


## Windows — nuova esecuzione della task 25 CONTROL: test Cloud Web

| Campo | Valore |
|---|---|
| Stato | **Eseguita nuovamente — 7 test superati, 0 falliti** |
| Sistema | Windows / VS Code |
| Data | 20 dicembre 2026 |
| Task | `25 CONTROL - Test Cloud Web` |

L'utente ha fornito un'ulteriore esecuzione della task con il comando `cargo test --locked -p ciao-gui-web-server`. Anche questa esecuzione ha terminato correttamente: **7 passed, 0 failed, 0 ignored**, in 0,01 secondi. I sette casi sono gli stessi già elencati nella registrazione precedente della task 25. Cargo ha indicato gli artefatti sotto `build/target\\debug`; il profilo test risultava già compilato. Nessuna build o esecuzione runtime dell'applicazione è stata effettuata.

Questa voce registra la nuova conferma senza duplicare o alterare il risultato della prima esecuzione.


## Windows — task 30 UPDATE: aggiornamento ambiente

| Campo | Valore |
|---|---|
| Stato | **Eseguita — aggiornamenti Rust/Trunk ed estensioni verificati; Git e Visual Studio Build Tools da ricontrollare** |
| Sistema | Windows / PowerShell |
| Data | 20 dicembre 2026 |
| Task | `30 UPDATE - Aggiorna ambiente` |

### Evidenza comunicata

L'utente ha eseguito da VS Code lo script `scripts/setup/update-environment.ps1`. Le operazioni osservate hanno prodotto i seguenti risultati:

| Componente | Esito |
|---|---|
| rustup | Già aggiornato, versione **1.29.4** |
| Rust stable | Già aggiornata, **rustc 1.100.1** |
| rustfmt e Clippy | Componenti già aggiornati |
| Target `wasm32-unknown-unknown` | Già installato e aggiornato |
| Trunk | Reinstallazione forzata completata con successo, versione **0.22.2** |
| Estensioni VS Code raccomandate | Tutte già installate: `openai.chatgpt`, `rust-lang.rust-analyzer`, `slint.slint`, `vadimcn.vscode-lldb`, `ms-vscode.wasm-dwarf-debugging` |

La compilazione di Trunk è terminata con `Finished release profile` e la sostituzione di `trunk.exe` è riuscita. Durante l'installazione Cargo ha segnalato quattro dipendenze presenti nel lockfile di Trunk come *yanked* su crates.io (`pin-project-lite 0.2.17`, `serde_derive 1.0.229`, `serde_core 1.0.229`, `serde 1.0.229`). Nonostante gli avvisi, l'installazione di Trunk è terminata correttamente; non sono stati modificati i file Cargo del repository.

### Avvisi e attività non completate

1. **Git for Windows:** winget ha comunicato che non è disponibile alcun aggiornamento e che non esistono versioni più recenti nelle sorgenti configurate. Lo script ha comunque riportato un avviso con codice `-1978335189`. Non risulta quindi installata una nuova versione di Git; l'output non dimostra un malfunzionamento di Git.
2. **Visual Studio Build Tools / Windows SDK:** lo script ha segnalato che Visual Studio Installer richiede una sessione amministratore. L'aggiornamento di MSVC e Windows SDK non è pertanto attestato come eseguito. L'output disponibile non chiarisce se la sessione che ha avviato la task fosse elevata; registra soltanto il requisito segnalato dall'Installer.

### Avvisi secondari

La CLI di VS Code/Node ha emesso il warning `DEP0169` relativo a `url.parse()` durante i comandi di installazione delle estensioni. Tutte le estensioni risultavano già installate e il warning non ne ha impedito la verifica.

Nel testo mostrato dal terminale compare inoltre una sequenza di caratteri anomala nella parola accentata del titolo (`Ã¨`): è un possibile problema di codifica dell'output visualizzato, non sufficiente da solo a identificare un errore nello script.

### Valutazione

La task è terminata con il messaggio **«Aggiornamento componenti Ciao-GUI completato»**, ma l'esito va qualificato: Rust, target WASM, Trunk ed estensioni VS Code risultano aggiornati o già allo stato richiesto; Git non aveva aggiornamenti disponibili; l'aggiornamento di Visual Studio Build Tools/Windows SDK resta da verificare in una sessione amministrativa. Non sono stati eseguiti Windows Update, SFC, DISM, pulizie o rimozioni, come dichiarato dallo script.

Lo script indica come passaggio successivo l'esecuzione di `scripts/check/check-environment.ps1`. La task UPDATE non costituisce una build o un avvio dell'applicazione e non attesta test runtime.


### Nota operativa — eseguire la task UPDATE con privilegi amministrativi

Dopo la prima esecuzione della task 30, l'utente ha completato manualmente i due passaggi amministrativi in un'unica sessione PowerShell:

- `winget upgrade --id Git.Git --exact --source winget --accept-source-agreements --accept-package-agreements`: verifica/aggiornamento Git; non è stato trovato un aggiornamento disponibile.
- Avvio di Visual Studio Installer tramite `Start-Process` con `-Verb RunAs -Wait`, quindi aggiornamento dei componenti MSVC e Windows SDK dall'interfaccia dell'Installer.

**Decisione operativa:** per evitare che gli aggiornamenti di componenti che richiedono elevazione restino incompleti, è preferibile eseguire `scripts/setup/update-environment.ps1` da una sessione PowerShell avviata come amministratore. Lo script deve comunque gestire esplicitamente eventuali componenti che richiedono un'interazione separata con Visual Studio Installer; l'elevazione dello script, da sola, non dimostra che MSVC e Windows SDK siano stati aggiornati. Non considerare attestato l'aggiornamento di tali componenti senza il relativo esito dell'Installer.

## Windows — ricognizione dei dati locali residui Ciao-GUI

| Campo | Valore |
|---|---|
| Stato | **Ricognizione completata — eliminazione non autorizzata né eseguita** |
| Sistema | Windows |
| Data | 20 dicembre 2026 |
| Ambito | Dati applicativi sotto `%APPDATA%\\Dave2K\\Ciao-GUI` e `%LOCALAPPDATA%\\Dave2K\\Ciao-GUI` |

### Evidenza comunicata

La ricerca delle directory locali denominate `Ciao-GUI` ha individuato:

- `C:\\Users\\Davide\\AppData\\Local\\Dave2K\\Ciao-GUI`: directory risultata vuota nell'ispezione effettuata.
- `C:\\Users\\Davide\\AppData\\Roaming\\Dave2K\\Ciao-GUI`: contiene le directory `data`, `config` e `oauth-before-msgbox-test-desktop`.

L'ispezione ricorsiva dei soli nomi, dimensioni e date dei file sotto Roaming ha rilevato quattro file, tutti in `config`:

- `google-drive-client-id` — 74 byte, ultima modifica 18/12/2026 12:05:11;
- `google-drive-client-secret` — 37 byte, ultima modifica 18/12/2026 12:05:11;
- `google-drive-web-client-id` — 74 byte, ultima modifica 18/12/2026 22:27:54;
- `google-drive-web-client-secret` — 37 byte, ultima modifica 18/12/2026 22:27:54.

La ricerca ricorsiva non ha mostrato file nelle directory `data` e `oauth-before-msgbox-test-desktop`. Non sono stati letti né divulgati i contenuti dei file: i due file `client-secret` contengono materiale riservato e non devono essere incollati in chat o pubblicati.

### Valutazione e decisione

I quattro file sono configurazioni OAuth locali per Google Drive Desktop e Web. Non è ancora stato stabilito se siano ancora necessari a eventuali esecuzioni dell'applicazione o se possano essere considerati residui. La directory `oauth-before-msgbox-test-desktop` non va rimossa finché non ne è chiarita la funzione e non è stata verificata l'eventuale necessità di conservare il backup.

**Non è stata eseguita alcuna cancellazione o modifica locale.** Prima di un'eventuale pulizia occorre decidere se mantenere le configurazioni OAuth per futuri test e verificare separatamente il contenuto/ruolo delle directory senza esporre segreti.

## VS Code — controllo Cargo Debug automatico all'apertura — corretto

| Campo | Valore |
|---|---|
| Stato | **Correzione pubblicata — verifica pratica dopo riapertura da eseguire** |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

### Sintomo e diagnosi

All'apertura del workspace VS Code veniva segnalata una compilazione/attività Cargo in profilo Debug. La task versionata con `runOn: folderOpen` è `Ciao-GUI: prepara directory build` e richiama soltanto lo script di creazione delle directory: non è la build. La configurazione CodeLLDB esegue invece la build Debug tramite `preLaunchTask` solo quando viene avviato esplicitamente il debug desktop.

La causa individuata è il controllo automatico dell'estensione Cargo di VS Code, configurabile con `cargo.automaticCheck`. La soluzione documentata per questa impostazione è impostarla a `false`.

### Correzione

In `.vscode/settings.json` è stata aggiunta l'impostazione:

```json
"cargo.automaticCheck": false```

Non sono stati rimossi task, configurazioni CodeLLDB, task di test o build manuali. La build Debug desktop resta disponibile quando si avvia esplicitamente il debug; i controlli Cargo restano disponibili tramite le task CONTROL.

**Verifica residua:** riaprire il workspace in VS Code e controllare che l'estensione Cargo non avvii più il controllo automatico. La sola modifica statica su GitHub non dimostra il comportamento runtime.

## VS Code — preparazione directory build non avviata automaticamente

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — task automatica ancora non avviata dopo riapertura del workspace** |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |
| Task coinvolta | `Ciao-GUI: prepara directory build` |

### Sintomo osservato

L'utente ha avviato `03 RUN - Web Debug` e lo script `scripts/run/run-webOS.sh` ha interrotto l'esecuzione perché mancavano `build/linux/web/cargo` e `build/linux/web/artifacts/dist`. Il runner verifica queste directory prima di avviare backend o Trunk. Lo script `scripts/setup/setup-build.sh` è progettato per crearle senza compilare, avviare applicazioni o cancellare contenuti.

### Verifica della configurazione

In `.vscode/tasks.json` la task `Ciao-GUI: prepara directory build` era già definita con `runOptions.runOn: folderOpen`, comando `bash scripts/setup/setup-build.sh` su Linux/macOS e PowerShell su Windows. Quindi la task era configurata per l'apertura del workspace; non era necessario trasformarla in un'operazione manuale.

La causa individuata è la policy di VS Code per i task automatici: dalla versione 1.109 il valore predefinito di `task.allowAutomaticTasks` è `off`. In assenza di un'autorizzazione esplicita, una task con `runOn: folderOpen` può quindi non partire anche se la definizione in `tasks.json` è corretta. VS Code non esegue task automatici quando il workspace non è attendibile.

### Correzione pubblicata

In `.vscode/settings.json` è stata aggiunta l'impostazione:

```json
"task.allowAutomaticTasks": "on"
```

La configurazione abilita i task automatici per il workspace attendibile, senza cambiare la task, senza avviare build e senza alterare i contenuti di `build/`. La guida `docs/development/vscode.md` è stata aggiornata per documentare il comportamento e il requisito di attendibilità.

### Esito della verifica runtime

Dopo il pull del commit `7743a66f8a02acdac9feeadae0009aa5d677fd85`, l'utente ha chiuso completamente VS Code e ha riaperto il workspace versionato `Ciao-GUI.Kubuntu.code-workspace`, senza avviare manualmente alcuna task. **La task `Ciao-GUI: prepara directory build` non è partita automaticamente.**

La verifica su GitHub conferma che:
- `.vscode/settings.json` contiene `"task.allowAutomaticTasks": "on"`;
- `.vscode/tasks.json` mantiene `runOptions.runOn: "folderOpen"` per `Ciao-GUI: prepara directory build`;
- il comando Linux della task resta `bash scripts/setup/setup-build.sh`.

Questi controlli confermano la configurazione versionata, ma non identificano la causa per cui VS Code non esegue la task. Non è stato verificato se il workspace risulti attendibile, né sono disponibili log o messaggi diagnostici di VS Code sufficienti a distinguere tra problema di Workspace Trust, caricamento delle impostazioni, contesto di apertura o altro.

### Verifica successiva — Web Debug

Dopo la prova di riapertura di VS Code, l'utente ha successivamente comunicato **«web OK»**, confermando l'esito positivo di `03 RUN - Web Debug`. Non sono stati forniti ulteriori dettagli di output: questa registrazione attesta soltanto l'esito comunicato dall'utente e non deduce come fossero disponibili le directory richieste dal runner. Non attesta `04 RUN - Web Release`.

La verifica positiva di Web Debug è distinta dal problema di inizializzazione automatica: non dimostra che `Ciao-GUI: prepara directory build` sia partita tramite `folderOpen`.

### Attività DA SISTEMARE

1. Raccogliere lo stato di Workspace Trust del workspace effettivamente aperto in VS Code e verificare che il file `Ciao-GUI.Kubuntu.code-workspace` sia quello caricato.
2. Acquisire le informazioni diagnostiche di VS Code relative ai task automatici/`folderOpen` e alle impostazioni effettive applicate al workspace.
3. Identificare la causa specifica e correggere la configurazione o il meccanismo di inizializzazione, mantenendo la preparazione automatica all'apertura e senza trasformarla in un passaggio manuale richiesto all'utente.
4. Ripetere la prova chiudendo e riaprendo VS Code sul workspace versionato: la task deve partire da sola e terminare con `Struttura build pronta`.
5. La prova `03 RUN - Web Debug` è stata successivamente riferita dall'utente come **OK**; non ripeterla come prerequisito per chiudere questa voce. Resta da risolvere e verificare separatamente l'avvio automatico di `Ciao-GUI: prepara directory build`.

**Impatto sul piano di verifica:** le prove Desktop/Web/Android Debug e Release su Linux/Kubuntu risultano completate con esito OK comunicato dall'utente. Questa anomalia riguarda esclusivamente l'avvio automatico della task `folderOpen`: resta aperta e non invalida gli esiti delle prove runtime già completate.

**Decisione:** la precedente modifica `task.allowAutomaticTasks: on` non è sufficiente a risolvere il problema nel caso reale osservato. La voce resta aperta; non dichiarare la correzione riuscita e non chiedere all'utente di lanciare manualmente la task come soluzione definitiva. Non attribuire una causa finché non è supportata da evidenze.

## Linux/Kubuntu — task 02 Desktop Release e task 04 Web Release

| Campo | Valore |
|---|---|
| Stato | **Eseguite — esito OK comunicato dall'utente** |
| Sistema | Linux/Kubuntu |
| Data | 20 dicembre 2026 |
| Task | `02 RUN - Desktop Release`; `04 RUN - Web Release` |

### Evidenza comunicata

L'utente ha riferito **«release: desktop e web in linux OK»**, confermando l'esito positivo di entrambe le prove Release:

- `02 RUN - Desktop Release`: esito OK;
- `04 RUN - Web Release`: esito OK.

Non sono stati forniti output, log, versioni, dettagli del browser o ulteriori passaggi di verifica. La registrazione attesta quindi l'esito comunicato, senza aggiungere dettagli non osservati. Non implica test Android, iOS o build su altri sistemi operativi.


## Android/Kubuntu — task 05 RUN: Debug e Release

| Campo | Valore |
|---|---|
| Stato | **Eseguite — esito OK comunicato dall'utente** |
| Sistema | Android, con task avviata da Kubuntu |
| Data | 20 dicembre 2026 |
| Task | `05 RUN - Android (Kubuntu)` |

### Evidenza comunicata

L'utente ha riferito che le prove Android **Debug e Release** sono entrambe terminate con esito OK.

- Profilo Debug: OK, secondo comunicazione dell'utente.
- Profilo Release: OK, secondo comunicazione dell'utente.

Non sono stati forniti output, log, modello di dispositivo/emulatore o dettagli delle verifiche. La registrazione attesta esclusivamente gli esiti comunicati e non aggiunge dettagli non osservati. Non implica verifiche iOS né build Android su altri sistemi host.


## Windows — falsi cambiamenti di modalità nei tre script Google Drive Unix — correzione verificata

| Campo | Valore |
|---|---|
| Stato | **Correzione locale applicata e verificata — working tree pulita** |
| Sistema | Windows / PowerShell |
| Data | 20 dicembre 2026 |
| Repository | `W:\\repos\\Ciao-GUI` |

### Esito

Dopo aver applicato dalla root del repository:

```powershell
git config core.filemode false
```

l'utente ha rieseguito `git status --short`, che non ha restituito alcuna riga. I tre falsi cambiamenti di modalità sono quindi scomparsi dalla working tree.

La verifica precedente aveva mostrato esclusivamente variazioni del bit eseguibile (`100755 → 100644`) per:

- `scripts/configure/google-drive/configure-google-drive-ios-macos.sh`;
- `scripts/configure/google-drive/configure-google-drive-linux.sh`;
- `scripts/configure/google-drive/configure-google-drive-macos.sh`.

Il diff non conteneva modifiche ai file. La configurazione `core.filemode=false` è stata impostata senza modificare o aggiungere i tre script; GitHub conserva le modalità eseguibili originali.

**Esito verificato:** `git status --short` pulito dopo la correzione. La causa sottostante della variazione del bit eseguibile non è stata identificata; il test del repository su VirtioFS resta una verifica separata.


## Windows — prime prove runtime Desktop e Web

| Campo | Valore |
|---|---|
| Stato | **Desktop Debug/Release OK comunicati; Web Debug avviato, esito ancora da confermare** |
| Sistema | Windows / VS Code |
| Data | 20 dicembre 2026 |

### Desktop

L'utente ha comunicato esito **OK** per entrambe le task:

- `01 RUN - Desktop Debug`: OK;
- `02 RUN - Desktop Release`: OK.

La registrazione attesta gli esiti comunicati, senza aggiungere dettagli di output non forniti.

### Web Debug

L'utente ha avviato `03 RUN - Web Debug`. L'output fornito conferma:

- compilazione del backend Google Drive locale completata;
- backend avviato e disponibile all'indirizzo `http://127.0.0.1:8081`;
- avvio di Trunk 0.22.2 e inizio della build Web Debug;
- Trunk ha stampato `starting build`.

Al momento della registrazione non è ancora disponibile l'output successivo di Trunk né la conferma che l'applicazione Web sia stata servita e verificata nel browser. La prova resta quindi **in corso / esito non ancora confermato**.

La task è intenzionalmente configurata come processo in background (`isBackground: true`) e usa un problem matcher che considera raggiunto lo stato pronto quando compare l'indirizzo `127.0.0.1:8080`. Lo script esegue `trunk serve` in primo piano: è quindi normale che il terminale della task resti attivo mentre il server Web è in esecuzione. Non chiudere il terminale per il solo fatto che rimane aperto.

### Da completare

- Confermare che Trunk termini la build iniziale e segnali il servizio su `http://127.0.0.1:8080`; quindi verificare l'applicazione nel browser.
- Eseguire `04 RUN - Web Release` e registrare l'esito separatamente.

Questa registrazione non dichiara superata la prova Web Debug sulla base del solo messaggio `starting build`.


## Windows — Web Debug interrotto da NativeCommandError durante la compilazione Trunk

| Campo | Valore |
|---|---|
| Stato | **Correzione pubblicata — verifica runtime Windows ancora da eseguire** |
| Sistema | Windows / Windows PowerShell 5.1 |
| Data | 20 dicembre 2026 |
| Task | `03 RUN - Web Debug` |
| Script | `scripts/run/webOS-run.ps1` |

### Evidenza osservata

L'esecuzione precedente di `03 RUN - Web Debug` aveva compilato correttamente il backend Google Drive locale e lo aveva avviato su `http://127.0.0.1:8081`. Trunk 0.22.2 aveva iniziato la build Web e stampato `Compiling web-sys v0.3.107`; subito dopo PowerShell aveva segnalato `NativeCommandError` sulla pipeline `2>&1 | Tee-Object`, terminando con codice 1. Il backend era stato arrestato dal blocco `finally`. Non era stato verificato il servizio Web sulla porta 8080.

### Correzione pubblicata

In `scripts/run/webOS-run.ps1` la pipeline di Trunk ora imposta temporaneamente `$ErrorActionPreference = 'Continue'` e ripristina il valore precedente in un blocco `finally`. La modifica è limitata all'esecuzione di Trunk e consente a Windows PowerShell 5.1 di inoltrare a `Tee-Object` i messaggi provenienti da stderr dei processi nativi senza trasformare ogni `NativeCommandError` in un'interruzione terminante.

Gli argomenti Debug/Release vengono preparati separatamente e il valore di `$LASTEXITCODE` viene acquisito subito dopo la pipeline, mantenendo la propagazione del codice di uscita effettivo di Trunk. Il log continua a essere scritto in `trunk.log`; il blocco `finally` continua ad arrestare il backend avviato dallo script quando Trunk termina.

**La modifica è stata verificata staticamente su GitHub, ma non è ancora stata eseguita su Windows.** Non è quindi dimostrato che la build Web termini correttamente né che l'applicazione si avvii.

### Verifica residua

1. Eseguire nuovamente `03 RUN - Web Debug` su Windows.
2. Verificare che Trunk completi la compilazione e renda disponibile `http://127.0.0.1:8080`.
3. Aprire l'applicazione nel browser e verificarne il funzionamento.
4. Se la task termina con errore, acquisire il nuovo output completo e il contenuto di `build/windows/web/logs/debug/trunk.log`; distinguere il codice di uscita di Trunk da eventuali errori PowerShell.
5. Eseguire e registrare separatamente `04 RUN - Web Release`.

**Decisione:** la causa sospettata nella gestione stderr di Windows PowerShell è stata affrontata nello script. La voce resta aperta fino alla prova runtime; Web Debug Windows non è ancora dichiarato superato.

### Seconda verifica runtime — Trunk completa la build ma PowerShell segnala ancora NativeCommandError

Dopo il pull della correzione precedente, l'utente ha rieseguito `03 RUN - Web Debug` su Windows. L'output fornito il 20 dicembre 2026 mostra:

- backend Google Drive locale compilato e avviato su `http://127.0.0.1:8081`;
- Trunk 0.22.2 avviato e build Web Debug iniziata;
- messaggio Cargo `Finished dev profile [unoptimized + debuginfo] target(s) in 11.50s`;
- successivi messaggi Trunk `applying new distribution`, `success`, `serving static assets at -> /` e server in ascolto su `http://127.0.0.1:8080/` e `http://localhost.:8080/`.

La pipeline PowerShell continua tuttavia a visualizzare un `NativeCommandError` associato alla riga `& trunk @TrunkArguments 2>&1 | Tee-Object`, questa volta sul normale messaggio Cargo `Finished dev profile`. A differenza della prova precedente, l'output prosegue dopo il messaggio e Trunk conferma esplicitamente il completamento della distribuzione e l'avvio del server. Questo dimostra che il messaggio non ha interrotto la build in questa esecuzione; non dimostra però che la segnalazione PowerShell sia stata eliminata.

**Stato aggiornato:** build iniziale Web Debug completata e server HTTP 8080 avviato secondo l'output comunicato dall'utente. Verifica funzionale dell'applicazione nel browser ancora da eseguire. La gestione/visualizzazione del messaggio `NativeCommandError` resta da chiarire; non confonderlo con un errore effettivo di compilazione quando l'output successivo conferma `success` e `server listening`.

**Verifica residua:** aprire `http://127.0.0.1:8080/` nel browser e controllare che l'applicazione si carichi e funzioni. Acquisire inoltre l'esito finale della task e l'eventuale codice di uscita quando il server viene arrestato, per verificare la propagazione del codice di Trunk.



## Windows — task VS Code migrate a PowerShell 7 e directory Android/iOS visibili

| Campo | Valore |
|---|---|
| Stato | **Correzione pubblicata su GitHub — verifica runtime Windows ancora da eseguire** |
| Sistema | Windows / VS Code / PowerShell 7.7.1 |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

### Evidenze

L'output fornito dall'utente per `03 RUN - Web Debug` mostrava che VS Code avviava:

```text
C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe
```

Quindi la task non stava usando PowerShell 7.7.1 installato dall'utente. La causa verificabile era la definizione esplicita di `powershell.exe` nelle sezioni Windows di `.vscode/tasks.json`, non il profilo del terminale integrato.

Inoltre `Ciao-GUI.Windows.code-workspace` usava i pattern generici `**/android/**` e `**/ios/**` in `files.exclude` e `search.exclude`. Questi pattern includevano anche `build/android/` e `build/ios/`, rendendole invisibili nell'Explorer e nella ricerca. Le esclusioni non cancellavano le directory.

### Correzioni pubblicate

- Tutte le otto invocazioni Windows di `powershell.exe` nelle task VS Code sono state sostituite con `pwsh.exe`, incluse le task Web Debug/Release, setup build e controlli/aggiornamenti.
- Le esclusioni del workspace sono state ristrette a `android/**` e `ios/**`, sia in `files.exclude` sia in `search.exclude`. Le directory omonime sotto `build/` non sono più escluse.
- Il messaggio di istruzioni in `scripts/run/webOS-run.ps1` ora indica `pwsh.exe` per l'esecuzione di setup.

### Verifica residua

Dopo aver aggiornato il repository su Windows e riaperto il workspace:
1. Verificare che le directory `build/android/` e `build/ios/` siano visibili nell'Explorer. La modifica corregge le esclusioni; non attesta che le directory siano già state create sul disco.
2. Eseguire `03 RUN - Web Debug`: il comando avviato da VS Code deve essere `pwsh.exe`, quindi verificare la versione con `$PSVersionTable.PSVersion` se necessario.
3. Controllare se il messaggio `NativeCommandError` si ripresenta e verificare separatamente il completamento Trunk e il servizio Web nel browser.

**Esito:** correzioni di configurazione pubblicate e da verificare nell'ambiente Windows. Non si dichiara ancora risolto il comportamento runtime di Web Debug né confermata la creazione fisica delle directory Android/iOS.


## Audit di allineamento — script di preparazione directory build Linux/macOS e Windows

| Campo | Valore |
|---|---|
| Stato | **Confronto statico GitHub completato — struttura directory allineata** |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

Sono stati confrontati direttamente su GitHub `scripts/setup/setup-build.sh` e `scripts/setup/setup-build.ps1`.

### Confronto delle directory

- Script Bash Linux/macOS: 70 percorsi distinti.
- Script PowerShell Windows: 70 percorsi distinti.
- Percorsi presenti soltanto nel Bash: nessuno.
- Percorsi presenti soltanto in PowerShell: nessuno.
- Duplicati in entrambi gli elenchi: nessuno.

I due script predispongono quindi esattamente la stessa struttura per le cinque piattaforme `linux`, `macos`, `windows`, `android` e `ios`, inclusi i rispettivi output Native/Web, profili, log, cache, artefatti e directory temporanee.

### Confronto del comportamento

Entrambi gli script:
- individuano e validano la root del repository `Ciao-GUI`;
- richiedono `Cargo.toml` e `Cargo.lock`;
- rifiutano percorsi di build che siano collegamenti/reparse point o file invece di directory;
- creano ricorsivamente le directory mancanti senza compilare, avviare applicazioni, cancellare o spostare file;
- controllano i componenti del percorso durante la creazione, evitando di attraversare collegamenti non previsti.

Le verifiche della root Git sono implementate con comandi diversi ma equivalenti per lo scopo: Bash risolve la top-level Git; PowerShell verifica che `git rev-parse --show-prefix` dalla root individuata restituisca un prefisso vuoto.

### Decisione

**Non riscrivere `scripts/setup/setup-build.ps1`: non è emersa alcuna divergenza nell'elenco delle directory né una differenza funzionale che giustifichi una riscrittura.** Il confronto statico conferma l'allineamento della struttura. Non prova che le directory siano state effettivamente create sul computer Windows: questo richiede l'esecuzione runtime della task con `pwsh.exe`.


## Proposta — modulo Guida TV italiana per Ciao-GUI

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — proposta funzionale da analizzare; non implementata** |
| Priorità | Da pianificare; nessuna scadenza definita |
| Ambito | Ciao-GUI — possibile modulo informativo Guida TV / palinsesto italiano |
| Data della proposta | 20 dicembre 2026 |
| Destinazione | Applicazione personale e didattica ("progetto scuola") |

### Obiettivo

Valutare l'introduzione in Ciao-GUI di una guida TV unificata per consultare i palinsesti dei canali televisivi italiani, includendo, ove i dati siano reperibili e il loro utilizzo sia consentito, Rai, Mediaset, Sky, Warner Bros. Discovery/Discovery, La7, TV8 e altri operatori.

La funzionalità è concepita come strumento personale e didattico, non come servizio commerciale. Non è previsto, come requisito del progetto, sottoscrivere abbonamenti o dipendere da API a pagamento.

### Funzionalità ipotizzate

- elenco dei canali, organizzabile per emittente e categoria;
- programma attualmente in onda e successivo;
- palinsesto giornaliero e, se disponibile, dei giorni successivi;
- ricerca per titolo e filtri per genere (film, serie, sport, documentari e altro);
- scheda informativa del programma, quando i metadati sono disponibili;
- canali preferiti;
- promemoria locali prima dell'inizio di un programma, se compatibili con le piattaforme supportate;
- memorizzazione locale dell'ultimo palinsesto scaricato, per consultazione offline.

Le funzioni elencate sono una proposta iniziale, non requisiti approvati né implementazioni esistenti.

### Fonti dati da valutare

1. **XMLTV e feed EPG pubblici:** formato e possibili fonti da esaminare per importare palinsesti. XMLTV è un formato, non garantisce di per sé che un feed sia gratuito, completo, aggiornato o liberamente riutilizzabile.
2. **TvIt:** progetto/feed XMLTV individuato come possibile fonte comunitaria. Prima di integrarlo occorre verificare repository ufficiale, licenza, provenienza dei dati, copertura effettiva dei canali italiani e modalità/affidabilità degli aggiornamenti.
3. **Tivù la Guida:** possibile riferimento per confrontare la copertura e la qualità dei palinsesti; non presumere che i contenuti possano essere estratti o riutilizzati nell'applicazione. Consultare e rispettare i termini applicabili.
4. **GuidaTV.uno API:** possibile alternativa tecnica; prezzo, limiti del piano, condizioni della chiave API e diritti di riutilizzo devono essere verificati prima di qualsiasi integrazione.
5. **TvProfil:** servizio commerciale da considerare soltanto come riferimento comparativo; non introdurre dipendenze a pagamento nel progetto senza una decisione esplicita.

### Vincoli e cautele

- La natura personale e didattica del progetto non equivale automaticamente a una licenza di riutilizzo dei dati di terzi. Verificare termini, licenze e condizioni di ogni fonte prima di scaricare, conservare o redistribuire i palinsesti.
- Non effettuare scraping o aggirare protezioni, autenticazioni o limitazioni tecniche dei siti.
- Non inserire chiavi API, credenziali o token nel repository.
- Non dichiarare copertura Rai, Mediaset o Sky finché non è stata verificata concretamente per singolo canale e per un intervallo temporale definito.
- Separare la gratuità dell'accesso alla fonte dai diritti di utilizzo dei dati e dalla possibilità tecnica di automatizzarne il recupero.
- Evitare che l'applicazione dipenda da un unico fornitore o da un endpoint non documentato.

### Proposta architetturale da valutare

Prevedere un livello di importazione indipendente dal fornitore, con adattatori separati per ciascuna fonte compatibile. Normalizzare i dati in un modello comune (canale, identificativo, titolo, descrizione, categoria, inizio, fine, fuso orario e metadati disponibili), quindi salvarli in un archivio locale, ad esempio SQLite.

L'interfaccia della Guida TV dovrebbe leggere il modello normalizzato e non conoscere i dettagli dei singoli provider. In questo modo una fonte può essere sostituita senza riscrivere la UI. L'aggiornamento periodico e la cache offline andranno progettati in modo da non cancellare l'ultimo palinsesto valido in caso di errore di rete o feed incompleto.

### Attività DA SISTEMARE

1. Verificare direttamente le fonti candidate e le relative licenze/condizioni d'uso, senza assumere che la finalità personale autorizzi qualsiasi riutilizzo.
2. Preparare una matrice canale-per-canale con emittente, fonte, copertura temporale, frequenza di aggiornamento, completezza dei metadati e condizioni d'uso.
3. Verificare in particolare la disponibilità lecita e affidabile dei canali Sky; non presumere che siano inclusi nei feed gratuiti.
4. Selezionare una o più fonti gratuite utilizzabili e documentare eventuali lacune; non rendere un servizio commerciale necessario per l'avvio dell'app.
5. Definire il modello dati comune, gli adattatori, la strategia di aggiornamento e la cache locale/offline.
6. Solo dopo le verifiche precedenti, definire UI, ricerca, preferiti e promemoria e pianificare l'implementazione.

### Criteri per chiudere la voce

La fase di analisi potrà essere chiusa quando saranno documentate le fonti effettivamente utilizzabili, le relative condizioni, la copertura reale dei canali e una proposta architetturale verificabile. La voce di implementazione dovrà restare distinta: questa annotazione non attesta che il modulo esista o che i dati EPG siano già disponibili.

**Decisione attuale:** mantenere la Guida TV come proposta personale/didattica DA SISTEMARE. Preferire fonti gratuite e lecite; nessun abbonamento o provider a pagamento è approvato o richiesto.

## Timestamp di compilazione — visualizzazione in ora italiana

| Campo | Valore |
|---|---|
| Stato | **Correzione pubblicata — verifica runtime Native e Web ancora da eseguire** |
| Ambito | Schermata Ciao, etichetta `Build:`, target Native e Web |
| Segnalazione | 20 dicembre 2026 |

### Problema osservato

Il timestamp veniva generato dai build script in UTC e mostrato direttamente nell'interfaccia nel formato ISO `YYYY-MM-DD HH:mm:ss UTC`. Questo rendeva poco immediata la lettura dell'ora di compilazione in Italia.

### Correzione pubblicata

I build script `sources/apps/native/build.rs` e `sources/apps/web/build.rs` ora convertono il momento Unix della compilazione nel fuso civile italiano:
- CET (UTC+1) nel periodo di ora solare;
- CEST (UTC+2) nel periodo di ora legale, applicando le transizioni europee dell'ultima domenica di marzo e ottobre alle 01:00 UTC.

Il valore incorporato viene formattato come `GG/MM/AAAA HH:mm:ss`, senza suffisso UTC. La conversione è esplicita e non dipende dal fuso orario impostato sul computer che esegue la build.

### Verifica residua

La modifica è stata controllata staticamente su GitHub. Eseguire una nuova build Native e Web per verificare il valore mostrato nella schermata Ciao; controllare anche una data in periodo CET e una in periodo CEST prima di considerare la gestione del cambio d'ora completamente verificata.

## Verifica Windows — visibilità delle cinque directory di piattaforma in VS Code

| Campo | Valore |
|---|---|
| Stato | **Visibilità confermata dall'utente** |
| Sistema | Windows / VS Code |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

L'utente riferisce che, aprendo il progetto in VS Code su Windows, risultano visibili tutte e cinque le directory di piattaforma previste sotto `build/` (`linux`, `macos`, `windows`, `android` e `ios`). L'utente precisa di non aver dovuto lanciare manualmente lo script di preparazione delle directory.

Questa evidenza conferma la visibilità delle cinque directory nell'Explorer di VS Code nell'ambiente Windows. Non identifica, da sola, quando o da quale procedura le directory siano state create, né dimostra che lo script `setup-build.ps1` sia stato eseguito automaticamente. Non viene quindi attribuita l'inizializzazione a una task o a uno script senza un'ulteriore evidenza.



## Windows — Web Debug e Web Release: build e server avviati

| Campo | Valore |
|---|---|
| Stato | **Build iniziali e avvio server confermati da console — criterio Windows accettato dall'utente** |
| Sistema | Windows / VS Code / PowerShell 7 (pwsh.exe) |
| Data | 20 dicembre 2026 |
| Script | scripts/run/webOS-run.ps1 |

### Web Debug

L'output fornito dall'utente conferma che la compilazione iniziale Trunk/Cargo è terminata, che Trunk ha pubblicato la distribuzione e che il server Web è rimasto in ascolto su http://127.0.0.1:8080/. Il backend Google Drive locale è stato compilato in profilo dev e avviato su http://127.0.0.1:8081. Non è stata ancora fornita una verifica funzionale dell'applicazione nel browser.

### Web Release

L'utente ha eseguito scripts/run/webOS-run.ps1 -Profile Release. L'output conferma:
- avvio dello script tramite pwsh.exe;
- compilazione Cargo del frontend Web completata con Finished release profile [optimized];
- Trunk ha applicato la nuova distribuzione e segnalato success;
- server Web in ascolto su http://127.0.0.1:8080/.

Il backend Google Drive locale risulta invece compilato con profilo dev e i relativi log sono collocati nella directory logs/debug; questo non modifica il profilo Release del frontend Web.

### Esito e criterio concordato

Le evidenze console confermano per entrambi i profili la build iniziale completata, la distribuzione Trunk applicata e il server in ascolto. L'utente ha confermato che questi risultati sono sufficienti per considerare **Web Debug e Web Release Windows OK**. Il caricamento e il funzionamento nel browser non sono stati attestati e non fanno parte del criterio di completamento concordato per questa verifica.


## macOS — controllo ambiente: aggiornamento Rustup e anomalia Cargo metadata

| Campo | Valore |
|---|---|
| Stato | **Controllo ambiente già eseguito; anomalia iniziale documentata e non riprodotta manualmente** |
| Sistema | macOS |
| Data aggiornamento | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |
| Controllo | `scripts/check/check-environment.sh` |

### Evidenze raccolte

- Il controllo ambiente iniziale aveva riportato un avviso perché `rustup check` terminava con codice **100**.
- La toolchain `stable-x86_64-apple-darwin` alla versione **1.100.1** risultava già aggiornata; il programma Rustup era invece alla versione **1.29.3**, con aggiornamento disponibile alla **1.29.4**.
- Eseguito `rustup self update`: aggiornamento completato correttamente da **1.29.3** a **1.29.4**.
- Verificata la versione installata: `rustup 1.29.4`; il compilatore attivo resta `rustc 1.100.1`.
- Ripetuto `rustup check`: toolchain e programma Rustup risultano entrambi **up to date**; il comando non segnala più aggiornamenti disponibili.
- Il comando Cargo esatto usato dallo script, `cargo metadata --locked --no-deps --format-version 1`, aveva già restituito manualmente **EXIT CODE: 0**. Anche la variante senza `--no-deps` aveva restituito **EXIT CODE: 0**.
- Dopo l'aggiornamento Rustup, l'utente ha nuovamente confermato **EXIT CODE: 0** per Cargo metadata e ha verificato che `rustup check` non segnala più aggiornamenti (Rustup 1.29.4, toolchain 1.100.1).

### Stato e attività residue

1. **Rustup — RISOLTO:** aggiornamento a 1.29.4 completato e verifica `rustup check` senza aggiornamenti disponibili.
2. **Cargo metadata — anomalia non riprodotta:** il controllo ambiente iniziale lo aveva segnalato come fallito, ma le esecuzioni manuali del comando esatto restituiscono codice 0. La causa della discrepanza iniziale non è stata identificata.
3. **Controllo ambiente complessivo — GIÀ ESEGUITO:** non riproporre `scripts/check/check-environment.sh` come prossimo comando. Il controllo iniziale ha prodotto 23 OK, 1 avviso e 1 errore (exit code 1); l'avviso Rustup è stato successivamente risolto con l'aggiornamento a 1.29.4 e le esecuzioni manuali di Cargo metadata hanno restituito codice 0. Registrare un altro riepilogo soltanto se viene fornito un nuovo output.
4. **Cargo metadata — DA CHIARIRE solo se ricompare:** se un nuovo controllo integrato segnala ancora un errore, acquisire comando effettivo, stderr e codice di uscita senza sopprimere l'output, confrontandoli con l'esecuzione manuale.

**Nota:** non è richiesto aggiornare la toolchain Rust: la versione 1.100.1 risulta aggiornata. La voce Rustup è chiusa; la voce Cargo metadata e il controllo ambiente complessivo restano aperti fino alla ripetizione del controllo integrato.

## macOS — giro di verifica piattaforma e task

| Campo | Valore |
|---|---|
| Stato | **Verifiche parziali documentate; giro macOS non ancora dichiarato concluso** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

### Verifiche eseguite con esito positivo

- **Task 21 — Cargo check Native:** `cargo check --locked -p ciao-gui-native` completato correttamente in profilo dev; durata riportata **5m28s**.
- **Task di preparazione build:** `bash scripts/setup/setup-build.sh` completato correttamente. Lo script ha predisposto le directory previste per Linux, macOS, Windows, Android e iOS. La prova non ha eseguito build o avvii e non ha cancellato o spostato contenuti.
- **Controlli preliminari ambiente:** filesystem APFS verificato; Xcode completo selezionato in `/Applications/Xcode.app/Contents/Developer`; XcodeGen, Python, OpenSSL, ios-deploy, target iOS fisico e target simulatore x86_64-apple-ios rilevati; Git, Rust/Cargo, rustfmt, clippy, target WASM, Trunk ed estensioni VS Code controllati.
- **Rustup:** anomalia iniziale risolta con aggiornamento a 1.29.4, come registrato nella sezione precedente.

### Problemi e attività DA SISTEMARE

1. **Task di controllo ambiente:** GIÀ ESEGUITA. L'esito iniziale documentato è **23 OK, 1 avviso e 1 errore** (exit code 1). L'avviso Rustup è stato risolto aggiornando Rustup a 1.29.4. Non è corretto indicare il controllo come comando ancora da lanciare soltanto perché lo script di aggiornamento lo elenca come passaggio successivo.
2. **Cargo metadata:** la causa dell'esito negativo iniziale all'interno del controllo ambiente resta sconosciuta; le esecuzioni manuali del comando metadata hanno restituito codice 0. Non è documentata una riproduzione successiva dell'errore.
3. **Applicazione Web macOS:** resta aperta la voce specifica già documentata nella sezione “Applicazione Web su macOS”. È inoltre già stata rilevata una differenza certa negli script: su macOS viene avviato Trunk, ma non il backend locale Google Drive atteso sulla porta 8081. Questo limite operativo è distinto dal sintomo originario Web, la cui causa non è ancora nota.
4. **Google Drive Native macOS:** resta aperta la voce già documentata relativa alla richiesta di password durante importazione/esportazione Cloud; la diagnosi e le verifiche indicate in quella sezione non risultano chiuse.
5. **Launcher e task VS Code macOS:** l'audit statico dei riferimenti è stato eseguito, ma l'esecuzione pratica dei launcher e delle singole task macOS deve essere registrata con i rispettivi output. Non dedurre il loro esito dalla sola validazione statica.

### Criterio di chiusura del giro macOS

Non dichiarare completato il collaudo macOS sulla base del solo `cargo check` e dello script di preparazione directory. Registrare separatamente gli esiti effettivi delle task e dei target previsti per macOS (Desktop Native e Web, oltre alle prove iOS previste), distinguendo build, avvio e verifica funzionale. Le anomalie elencate restano aperte fino alla riproduzione, correzione e verifica documentata.

## macOS — task test Rust Native

| Campo | Valore |
|---|---|
| Stato | **OK — test unitari superati** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando | `cargo test --locked -p ciao-gui-native` |
| Branch | `feature/project-workspace-structure` |

### Evidenza fornita

L'output della task conferma:

- compilazione del profilo test completata correttamente in **5m05s**;
- **10 test superati, 0 falliti, 0 ignorati** per `ciao_gui_native`;- test del binario `main.rs`: **0 test, nessun errore**;
- Doc-tests: **0 test, nessun errore**;
- risultato complessivo del comando: esecuzione terminata senza errori.

I dieci test della libreria comprendono verifiche Cloud/Google Drive (escaping dei valori di query, selezione file, PKCE, risposta callback, messaggi di errore OAuth, parsing dei parametri e validazione dello state) e verifiche dello storage Todo (archivio assente e archivio non valido).

### Valutazione

**Task `cargo test --locked -p ciao-gui-native`: OK.** Questo risultato certifica i test automatici del package Native su macOS; non certifica da solo l'avvio dell'applicazione desktop, il funzionamento manuale dell'interfaccia o i target Web/iOS.

La verifica viene aggiunta al giro macOS già in corso. Il collaudo complessivo della piattaforma resta parziale fino alla registrazione delle altre task e dei target previsti.


## macOS — task test Rust Web Server

| Campo | Valore |
|---|---|
| Stato | **OK — test unitari superati** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando | `cargo test --locked -p ciao-gui-web-server` |
| Branch | `feature/project-workspace-structure` |

### Evidenza fornita

L'output della task conferma:

- compilazione del profilo test completata correttamente in **1m50s**;
- **7 test superati, 0 falliti, 0 ignorati** per `ciao-gui-web-server`;
- esecuzione dei test unitari da `src/main.rs` terminata senza errori.

I test verificano la selezione dei file Drive nei casi zero/uno/duplicati, la protezione anti-CSRF dell'endpoint OAuth, la disponibilità dell'endpoint health prima della validazione dell'origine, il rifiuto dei body oltre 1 MiB prima della lettura, il rifiuto delle origini non attendibili sugli endpoint protetti, la risposta 404 con header no-store e CORS e l'accettazione delle richieste preflight soltanto per l'origine configurata.

### Valutazione

**Task `cargo test --locked -p ciao-gui-web-server`: OK.** Il risultato certifica i sette test automatici del package Web Server su macOS. Non certifica da solo l'avvio operativo del servizio, il collegamento al frontend Trunk o il funzionamento end-to-end di Google Drive.

La verifica viene aggiunta al giro macOS già in corso. Il collaudo complessivo della piattaforma resta parziale fino alla registrazione delle altre task e dei target previsti.


## macOS — aggiornamento componenti ambiente Ciao-GUI

| Campo | Valore |
|---|---|
| Stato | **Aggiornamento completato; controllo ambiente successivo da eseguire** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando | `bash scripts/setup/update-environment.sh` |
| Branch | `feature/project-workspace-structure` |

### Evidenze fornite

L'output della task conferma il completamento dello script di aggiornamento dei componenti gestiti da Ciao-GUI:

- **Homebrew:** aggiornamento già allineato; XcodeGen **2.49.1** e ios-deploy **1.12.2** risultano già installati.
- **Rustup:** resta alla versione **1.29.4**, senza aggiornamenti disponibili.
- **Rust stable:** toolchain `stable-x86_64-apple-darwin` invariata a **rustc 1.100.1**.
- **Componenti Rust:** rustfmt, clippy e target `wasm32-unknown-unknown` risultano aggiornati.
- **Trunk:** versione **0.22.2** reinstallata/aggiornata correttamente in profilo release; compilazione completata in **9m03s** e binario `~/.cargo/bin/trunk` sostituito.
- **Estensioni VS Code:** tutte le estensioni raccomandate risultano già installate: `openai.chatgpt`, `rust-lang.rust-analyzer`, `Slint.slint`, `vadimcn.vscode-lldb` e `ms-vscode.wasm-dwarf-debugging`.
- **Target Rust iOS:** `x86_64-apple-ios` e `aarch64-apple-ios` risultano già aggiornati.

### Avvisi osservati

Durante l'installazione di Trunk Cargo ha segnalato che alcune versioni presenti in un `Cargo.lock` risultano *yanked* nel registry crates.io: `serde_derive 1.0.229`, `pin-project-lite 0.2.17`, `serde_core 1.0.229` e `serde 1.0.229`. Nonostante gli avvisi, la compilazione di Trunk è terminata correttamente e il binario è stato sostituito. L'output non dimostra che il `Cargo.lock` del progetto sia stato modificato; non va quindi dedotta alcuna modifica al lockfile del repository.

### Valutazione e attività residua

**Task `bash scripts/setup/update-environment.sh`: completata secondo l'output fornito.** Non risultano aggiornamenti effettivi necessari per Homebrew, Rust, componenti Rust, estensioni VS Code o target iOS; Trunk è stato ricompilato e sostituito.

Il controllo integrato dell'ambiente macOS era già stato eseguito e il suo esito è registrato nella sezione precedente. Lo script di aggiornamento lo indicava come passaggio successivo, ma questo non significa che sia ancora da lanciare: non riproporlo come attività mancante senza una nuova evidenza che richieda una ripetizione. Gli avvisi *yanked* di Cargo sono registrati come avvisi non bloccanti, senza modifiche autonome alle dipendenze del progetto.


## macOS — controllo ambiente ripetuto dopo aggiornamento Rustup

| Campo | Valore |
|---|---|
| Stato | **OK — controllo ambiente superato** |
| Sistema | macOS |
| Data | 20 dicembre 2026, 08:30:41 PST |
| Comando | `bash scripts/check/check-environment.sh` |
| Branch | `feature/project-workspace-structure` |

### Evidenze fornite

Prima del controllo integrato è stato aggiornato Rustup da **1.29.3** a **1.29.4**. La versione attiva del compilatore è rimasta **rustc 1.100.1**; sia la toolchain `stable-x86_64-apple-darwin` sia Rustup risultano `up to date`.

Il nuovo controllo integrato ha restituito:

- **24 verifiche OK**
- **0 avvisi**
- **0 errori**

Sono risultati positivi, tra gli altri, la verifica APFS (fsck exit code 0), la selezione dell'installazione completa di Xcode, XcodeGen, Python, OpenSSL, ios-deploy, target iOS fisico e simulatore, aggiornamenti macOS/Apple, configurazione del repository SMB, Git, Rust/Cargo, rustfmt, clippy, target WebAssembly, coerenza Workspace/Cargo.lock, Trunk ed estensioni VS Code.

### Valutazione

Il controllo integrato dell'ambiente macOS è ora **superato**. L'avviso Rustup precedente è risolto e l'errore Cargo metadata inizialmente osservato non si è ripresentato: il controllo segnala workspace Cargo/Cargo.lock coerenti. Non occorre ripetere questo controllo come attività residua.

Questo esito riguarda la preparazione dell'ambiente e non certifica le build o l'esecuzione delle applicazioni. Prosegue quindi il giro pratico dei run macOS: Desktop Native Debug/Release, Web Debug/Release e iOS Debug/Release, con registrazione separata degli output e degli eventuali problemi.


## macOS — collaudo Desktop Native Debug e Release

| Campo | Valore |
|---|---|
| Stato | **OK — entrambi i run completati** |
| Sistema / architettura | macOS / x86_64 |
| Data | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

### Desktop Debug

Comando eseguito dalla task VS Code:

`cargo run --locked --package ciao-gui-native --bin ciao-gui`

- Compilazione completata correttamente in **13,58 s**.
- Eseguibile avviato da `build/macos/native/cargo/debug/ciao-gui`.
- Log: `build/macos/native/logs/debug/ciao-gui-1797784348676-10649.log`.
- La finestra Slint è stata creata; lingua selezionata: italiano (`it`).
- Profilo rilevato: **DEBUG**.
- Il ciclo eventi è terminato regolarmente e l'applicazione si è chiusa regolarmente.

### Desktop Release

Comando eseguito dalla task VS Code:

`cargo run --locked --release --package ciao-gui-native --bin ciao-gui`

- Compilazione release completata correttamente in **6m44s**.
- Eseguibile avviato da `build/macos/native/cargo/release/ciao-gui`.
- Log: `build/macos/native/logs/release/ciao-gui-1797784783694-10695.log`.
- La finestra Slint è stata creata; lingua selezionata: italiano (`it`).
- Profilo rilevato: **RELEASE**.
- Il ciclo eventi è terminato regolarmente e l'applicazione si è chiusa regolarmente.

### Avvisi runtime

In entrambi i run il backend grafico ha emesso i messaggi:

- `RGFX: ... the guest's Metal has the MTLArchitecture class`
- `UNSUPPORTED (log once): setProvokingVertexMode: unsupported!`

Questi messaggi non hanno impedito l'avvio, la creazione della finestra o la chiusura regolare dell'applicazione. Sono registrati come avvisi runtime dell'ambiente grafico virtualizzato, non come errori bloccanti. L'output mostra inoltre l'apertura dei messaggi di conferma per eliminazione e importazione; non costituisce da solo una verifica completa di tutte le funzioni applicative.

### Valutazione e stato del giro macOS

**Desktop Native Debug: OK. Desktop Native Release: OK.** Entrambi i profili sono stati compilati ed eseguiti con terminazione regolare.

Restano da collaudare: **Web Debug, Web Release, iOS Debug e iOS Release**. Le prove pratiche di launcher e task VS Code restano da registrare separatamente.


## macOS — run Web Release interrotto da incompatibilità Bash

| Campo | Valore |
|---|---|
| Stato | **Fallito — run non completato; causa tecnica individuata** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando | `bash scripts/run/run-webOS.sh --release` |
| Script / riga | `scripts/run/run-webOS.sh:116` |
| Branch | `feature/project-workspace-structure` |

### Output fornito

La task VS Code ha eseguito:

`bash scripts/run/run-webOS.sh --release`

L'output ha segnalato che il backend Google Drive locale automatico è disponibile, al momento, soltanto su Kubuntu/Linux. L'esecuzione si è quindi interrotta con:

`scripts/run/run-webOS.sh: line 116: Avvio Web ${PROFILE_NAME^} su http://127.0.0.1:8080: bad substitution`

### Diagnosi

L'espansione Bash `${variabile^}`, usata per convertire in maiuscolo il primo carattere di una variabile, non è supportata dal Bash 3.2 fornito di default da macOS; è una funzionalità introdotta in Bash 4. La shell non riesce quindi a valutare l'espressione nella riga 116.

La causa è un'incompatibilità dello script con la versione di Bash disponibile nell'ambiente macOS, non un errore Rust o una prova di malfunzionamento del frontend Web.

### Valutazione e attività residue

- **Web Release macOS: NON SUPERATO.** Il run si è interrotto con errore di shell alla riga 116.
- L'output disponibile non dimostra il completamento della build, l'avvio del server Web sulla porta 8080 o il funzionamento del frontend; questi risultati non vanno dichiarati.
- Il backend Google Drive locale automatico resta non disponibile su macOS secondo il messaggio dello script; il supporto automatico è attualmente limitato a Kubuntu/Linux.
- **DA SISTEMARE:** rendere compatibile la formattazione del nome profilo con Bash 3.2, oppure dichiarare e verificare esplicitamente l'uso di una versione Bash più recente su macOS. Non è stata apportata alcuna modifica al codice in questa registrazione.
- Dopo la correzione, ripetere il run Web Release su macOS e registrare separatamente build, avvio del server e disponibilità del backend Cloud.
- Web Debug macOS resta da provare.



## macOS — run iOS Debug interrotto da incompatibilità Bash

| Campo | Valore |
|---|---|
| Stato | **Fallito — processo non avviato; build non raggiunta** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando | `bash scripts/run/run-iOS.sh` |
| Profilo richiesto | Debug |
| Script / riga | `scripts/run/run-iOS.sh:54` |
| Branch | `feature/project-workspace-structure` |

### Output fornito

La task VS Code ha impostato il profilo Debug e ha tentato di eseguire:

`bash scripts/run/run-iOS.sh`

L'avvio dello script è stato interrotto dal seguente errore:

`scripts/run/run-iOS.sh: line 54: $BUILD_ROOT/ios/logs/${CONFIGURATION,,}: bad substitution`

VS Code ha quindi riportato che non è stato possibile avviare il processo del terminale, con codice di uscita 1.

### Diagnosi

L'espansione Bash `${variabile,,}`, usata per convertire in minuscolo il valore di una variabile, non è supportata dal Bash 3.2 fornito di default da macOS; è una funzionalità introdotta in Bash 4.

L'errore è coerente con quello già rilevato nel run Web Release macOS: entrambi gli script usano espansioni di maiuscole/minuscole non compatibili con Bash 3.2. Si tratta di due punti distinti (`run-webOS.sh:116` e `run-iOS.sh:54`) che evidenziano una possibile incompatibilità comune degli script shell con il Bash predefinito di macOS.

### Valutazione e attività residue

- **iOS Debug macOS: NON SUPERATO.** Lo script è terminato prima di raggiungere le operazioni di build o avvio.
- L'output non dimostra l'esito della compilazione Rust, della generazione del progetto Xcode, della firma o dell'installazione sul dispositivo; nessuna di queste fasi può essere considerata verificata.
- **DA SISTEMARE:** rendere compatibile con Bash 3.2 la conversione di `CONFIGURATION` in minuscolo, oppure richiedere e verificare esplicitamente una versione Bash 4 o successiva.
- Coordinare la correzione con l'incompatibilità analoga registrata per `run-webOS.sh`, senza considerare risolti i due casi finché entrambi i run non saranno ripetuti.
- iOS Release macOS resta da provare.



## macOS — tentativo installazione Bash tramite MacPorts

| Campo | Valore |
|---|---|
| Stato | **Installazione non eseguita — MacPorts non raggiungibile dal terminale** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Comando tentato | `sudo port install bash` |
| Branch | `feature/project-workspace-structure` |

### Output fornito

Dopo il controllo ambiente macOS (24 OK, 0 avvisi, 0 errori), è stato tentato:

```bash
sudo port install bash
/opt/local/bin/bash --version
```
Il terminale ha restituito:

- `sudo: port: command not found`
- `zsh: no such file or directory: /opt/local/bin/bash`

### Valutazione

L'installazione di Bash non è iniziata: il comando `port` non è disponibile nel PATH della sessione e il percorso previsto per il Bash MacPorts non esiste. L'output non dimostra se MacPorts sia assente o semplicemente installato in un percorso diverso/non inizializzato nella shell.

Non è stato modificato il Bash di sistema né alcuno script del progetto. I due run macOS già interrotti per sintassi non supportata da Bash 3.2 (Web Release e iOS Debug) restano aperti.

### Prossimo accertamento

Verificare la presenza di MacPorts e il percorso del suo eseguibile prima di ripetere l'installazione; non presumere che `/opt/local/bin/port` sia presente.


### Esito verifica MacPorts

La verifica successiva ha mostrato che MacPorts non è presente in questo ambiente macOS:

- `command -v port` non restituisce alcun percorso;
- `/opt/local` e `/opt/local/bin` non esistono;
- `/opt/local/bin/port` e `/opt/local/bin/bash` non esistono;
- il PATH della sessione non contiene `/opt/local/bin`.

**Conclusione aggiornata:** non si tratta soltanto di un PATH non configurato; MacPorts non risulta installato nel filesystem verificato. Il precedente contesto che indicava MacPorts installato non corrisponde allo stato attuale di questa VM. Per installare Bash 5 tramite MacPorts occorre prima installare MacPorts per la versione/architettura macOS effettiva; in alternativa va valutato un altro gestore compatibile. Nessuna installazione è stata eseguita.


### Identificazione precisa del sistema macOS

L'utente ha fornito:
- ProductVersion: **macOS 26.7.3**
- BuildVersion: **25G342**
- Architettura: **x86_64**
- PATH corrente privo di `/opt/local/bin`; `/opt/local` assente.

Il sistema è quindi macOS 26 Tahoe su Intel. La pagina ufficiale MacPorts pubblica un installer specifico per macOS 26; la comunicazione MacPorts conferma che gli installer 2.12.x per macOS 26 sono universal (arm64/x86_64). L'eventuale installazione va effettuata con il pacchetto ufficiale Tahoe, non con quello Sequoia. Prima di procedere va tenuto presente che su Intel Tahoe la disponibilità di pacchetti binari MacPorts non è completa e alcune porte possono richiedere compilazione da sorgente. Nessun installer è stato scaricato o eseguito in questa fase.


### Nuova ripetizione del run — conferma del problema

L'utente ha ripetuto la task VS Code `bash scripts/run/run-iOS.sh` con profilo Debug. L'output è identico alla segnalazione precedente: `scripts/run/run-iOS.sh: line 54: $BUILD_ROOT/ios/logs/${CONFIGURATION,,}: bad substitution`, con codice di uscita 1. La ripetizione conferma che il problema è ancora presente; non aggiunge evidenze sulla build iOS, che non viene raggiunta. La voce resta aperta e non è stata modificata alcuna parte del codice.


## macOS — gestione esplicita di Bash moderno per le task Web e iOS

| Campo | Valore |
|---|---|
| Stato | **Modifiche pubblicate; installazione e verifica runtime ancora da eseguire** |
| Sistema | macOS |
| Data | 20 dicembre 2026 |
| Architettura verificata | Intel x86_64 |
| Branch | `feature/project-workspace-structure` |

### Modifiche pubblicate

Le incompatibilità Bash rilevate in `run-webOS.sh` e `run-iOS.sh` sono state affrontate a livello di ambiente e di avvio delle task, senza sostituire il Bash Apple in `/bin/bash` e senza modificare gli script applicativi:

- `scripts/setup/update-environment.sh` installa/aggiorna anche la formula Homebrew `bash` e verifica che il binario installato sia Bash 4 o successivo.
- `scripts/check/check-environment.sh` verifica il Bash fornito da Homebrew e segnala come errore la sua assenza o una versione inferiore alla 4.
- Il nuovo `scripts/lib/with-modern-bash.sh`, compatibile con il Bash 3.2 di sistema, individua il Bash Homebrew, ne verifica la versione e poi esegue lo script richiesto con quel binario.
- Le task VS Code macOS Web Debug, Web Release, iOS Debug e iOS Release passano ora attraverso il wrapper. Le task di controllo e aggiornamento restano eseguibili con il Bash di sistema perché mantengono sintassi compatibile.

Su macOS Intel Homebrew usa normalmente il prefisso `/usr/local`; il wrapper non codifica tale percorso e ricava il prefisso effettivo con `brew --prefix bash`.

### Procedura operativa e stato della verifica

1. Eseguire la task VS Code **30 UPDATE - Aggiorna ambiente**: aggiorna Homebrew e installa/aggiorna Bash, insieme agli altri componenti già gestiti.
2. Eseguire **23 CONTROL - Controllo ambiente**: deve riportare Bash Homebrew >= 4.
3. Ripetere i run Web e iOS. Il wrapper deve mostrare eventuali errori di prerequisito oppure trasferire l'esecuzione al Bash moderno.

Le modifiche sono state pubblicate su GitHub, ma non sono ancora state eseguite nella VM macOS. Non dichiarare risolti i run Web Release e iOS Debug finché l'installazione di Bash, il controllo ambiente e le rispettive ripetizioni non avranno prodotto output positivi. Il Bash Apple resta invariato.


### Nota specifica per macOS Intel Tahoe

Homebrew classifica macOS Intel come Tier 3 e ha cessato la produzione di nuove bottle Intel: l'installazione/aggiornamento di Bash può quindi richiedere una compilazione da sorgente, potenzialmente lunga. Per questo lo script usa esplicitamente `--build-from-source` per la formula Bash su `x86_64`. La disponibilità di Homebrew non equivale a supporto ufficiale Tier 1/2 per questa architettura. MacPorts resta un'alternativa per Intel, ma in questa VM non è installato e la copertura di pacchetti binari per Tahoe Intel non è completa. Se la compilazione Homebrew non riesce, registrare l'output prima di cambiare gestore o tentare installazioni alternative.

## Kubuntu — ripetere i test dopo le modifiche Bash specifiche per macOS

| Campo | Valore |
|---|---|
| Stato | **Da ritestare — nessuna nuova prova Kubuntu ancora registrata** |
| Sistema | Kubuntu / Linux |
| Data annotazione | 20 dicembre 2026 |
| Branch | `feature/project-workspace-structure` |

Le modifiche recenti introducono un percorso Bash moderno specifico per macOS: le task Web e iOS macOS passano dal wrapper `scripts/lib/with-modern-bash.sh` e dal Bash installato tramite Homebrew. Il percorso Linux/Kubuntu deve continuare a utilizzare il Bash di sistema e le proprie procedure Linux, senza dipendere da Homebrew o dal wrapper macOS.

**Attività residua:** ripetere su Kubuntu i test pertinenti dopo queste modifiche e verificare che la separazione tra Linux e macOS sia effettiva. Registrare gli output delle task eseguite, eventuali avvisi/errori e l'esito di ciascun target. In particolare, verificare il controllo e l'aggiornamento dell'ambiente e il giro di test/build/run previsto per Kubuntu.

Fino a quando le prove non saranno ripetute e documentate, la compatibilità operativa di Kubuntu con la configurazione aggiornata resta **da verificare**. Non considerare il percorso Linux già ritestato sulla sola base della revisione statica delle configurazioni GitHub.

## macOS — Web Debug bloccato per Bash Homebrew assente

| Campo | Valore |
|---|---|
| Stato | **Prerequisito mancante — run Web non avviato** |
| Sistema | macOS Intel |
| Data | 20 dicembre 2026 |
| Task | Web Debug |
| Comando | `bash scripts/lib/with-modern-bash.sh scripts/run/run-webOS.sh --debug` |
| Branch | `feature/project-workspace-structure` |

### Output fornito

La task ha invocato il wrapper `scripts/lib/with-modern-bash.sh`, che ha restituito:

`Bash Homebrew non installato. Eseguire la task 30 UPDATE - Aggiorna ambiente.`

VS Code ha riportato codice di uscita **1** e non è riuscito ad avviare il processo della task.

### Valutazione

Il wrapper è stato raggiunto e ha rilevato l'assenza del prerequisito Bash installato tramite Homebrew. Lo script applicativo `scripts/run/run-webOS.sh` non è stato eseguito: questo tentativo non fornisce alcuna evidenza sull'esito della build Web, sull'avvio del server o sul frontend. **Web Debug macOS resta da verificare**, non è un errore della build.

### Attività residua

1. Eseguire la task **30 UPDATE - Aggiorna ambiente** per installare/aggiornare Bash tramite Homebrew.
2. Eseguire la task **23 CONTROL - Controllo ambiente** e verificare che Bash Homebrew sia rilevato e abbia versione >= 4.
3. Ripetere **Web Debug macOS** e registrare il nuovo output. Solo dopo l'avvio effettivo di `run-webOS.sh` sarà possibile valutare la build e il run.

Non considerare risolto il problema finché il prerequisito non risulta installato e la task Web Debug non viene ripetuta con esito documentato.


## macOS — task 30 UPDATE completata: Bash Homebrew, Rust e Trunk

| Campo | Valore |
|---|---|
| Stato | **Aggiornamento completato — output finale senza errori** |
| Sistema | macOS Intel x86_64 |
| Data | 20 dicembre 2026 |
| Task | `30 UPDATE - Aggiorna ambiente` |
| Comando | `bash scripts/setup/update-environment.sh` |
| Branch | `feature/project-workspace-structure` |

### Evidenze fornite

L'utente ha fornito l'output completo della task. Homebrew ha compilato e installato correttamente la dipendenza `gettext 1.0` dai sorgenti (**10 minuti**) e successivamente Bash **5.3.20** (**1 minuto e 25 secondi**). Il wrapper Bash moderno è stato rilevato in `/usr/local/opt/bash/bin/bash`. Il Bash Apple di sistema non è stato sostituito.

Gli altri componenti gestiti dallo script risultano:

- **Homebrew:** indice già aggiornato.
- **XcodeGen:** versione **2.49.1**, già installata.
- **ios-deploy:** versione **1.12.2**, già installata.
- **Rustup:** versione **1.29.4**, invariata.
- **Rust stable:** `rustc 1.100.1`, toolchain `stable-x86_64-apple-darwin` invariata.
- **Componenti Rust:** `rustfmt`, `clippy` e target `wasm32-unknown-unknown` aggiornati/verificati.
- **Trunk:** versione **0.22.2** compilata e installata correttamente; Cargo ha riportato `Finished release profile` e sostituito l'eseguibile `~/.cargo/bin/trunk`. Tempo di compilazione: **7m19s**.
- **Estensioni VS Code:** tutte già installate: `openai.chatgpt`, `rust-lang.rust-analyzer`, `Slint.slint`, `vadimcn.vscode-lldb`, `ms-vscode.wasm-dwarf-debugging`.
- **Target Rust iOS:** `x86_64-apple-ios` e `aarch64-apple-ios` già aggiornati.

### Avvisi e valutazione

Homebrew ha avvisato che macOS Intel x86_64 è una configurazione **Tier 3** e che non produce più nuove bottle per questa piattaforma. La compilazione dai sorgenti è quindi il comportamento osservato e ha avuto esito positivo. Durante l'installazione di Trunk Cargo ha segnalato alcune dipendenze *yanked* presenti nel lockfile usato per installare Trunk; nonostante gli avvisi, la compilazione e la sostituzione del binario sono terminate correttamente. Non risulta alcuna modifica al `Cargo.lock` del progetto.

La task ha terminato con il messaggio **«Aggiornamento dei componenti gestiti da Ciao-GUI completato»**. Non sono stati segnalati errori. Questo risultato attesta l'aggiornamento dell'ambiente, non build o run delle applicazioni.

### Attività successiva

Lo script indica di eseguire `bash scripts/check/check-environment.sh`. Il controllo ambiente è quindi il prossimo accertamento da registrare; non considerare ancora verificato il suo esito sulla base della sola task UPDATE.

## macOS — task 23 CONTROL completata: controllo ambiente

| Campo | Valore |
|---|---|
| Stato | **Superato — 25 verifiche OK, 0 avvisi, 0 errori** |
| Sistema / architettura | macOS Intel x86_64 |
| Data | 20 dicembre 2026 |
| Ora riportata | 09:28:21 PST |
| Task | `23 CONTROL - Controllo ambiente` |
| Comando | `bash scripts/check/check-environment.sh` |
| Repository | `/Volumes/My_Workspace/repos/Ciao-GUI` |
| Branch | `feature/project-workspace-structure` |

### Evidenze fornite

L'utente ha fornito l'output completo del controllo integrato. Il riepilogo finale riporta **25 OK, 0 avvisi e 0 errori**. In particolare:

- **Filesystem APFS:** `diskutil verifyVolume /` completato; il volume risulta OK e `fsck_apfs` restituisce exit code 0.
- **Xcode:** selezionata l'installazione completa in `/Applications/Xcode.app/Contents/Developer`.
- **Bash:** Bash Homebrew **5.3.20(1)-release**, conforme al requisito >= 4.
- **Strumenti Apple e supporto iOS:** XcodeGen **2.49.1**, Python **3.9.6**, OpenSSL **4.1.1**, ios-deploy presente; rilevati il target iOS fisico e il target simulatore `x86_64-apple-ios`.
- **Aggiornamenti Apple:** nessun nuovo software disponibile.
- **Repository SMB:** `core.filemode=false` configurato.
- **Git:** versione **2.50.1 (Apple Git-155)**.
- **Rust:** `rustc 1.100.1`, Cargo **1.100.1**, toolchain attiva `stable-x86_64-apple-darwin`; Rustup **1.29.4** e toolchain stable risultano aggiornati.
- **Componenti Rust:** rustfmt, clippy e target `wasm32-unknown-unknown` presenti.
- **Workspace:** coerenza Cargo/Cargo.lock verificata.
- **Trunk:** versione **0.22.2**.
- **VS Code:** presenti tutte le estensioni controllate: `openai.chatgpt`, `rust-lang.rust-analyzer`, `Slint.slint`, `vadimcn.vscode-lldb` e `ms-vscode.wasm-dwarf-debugging`.

### Valutazione

Il controllo ambiente macOS è **superato**. Il Bash Homebrew installato dalla task UPDATE precedente viene ora rilevato correttamente e soddisfa il requisito minimo. Anche il controllo del filesystem, dei target iOS e della coerenza Cargo/Cargo.lock ha esito positivo.

La task è dichiarata non distruttiva: non installa, aggiorna, ripara o rimuove componenti. L'esito attesta la disponibilità e la coerenza dei prerequisiti controllati; **non certifica** la compilazione o l'esecuzione delle applicazioni Web/iOS, né risolve automaticamente gli esiti negativi dei run precedenti.

### Attività residue

Ripetere i run macOS Web Debug, Web Release, iOS Debug e iOS Release tramite il wrapper Bash moderno e registrare separatamente gli output. In particolare, i precedenti run Web Release e iOS Debug erano stati interrotti prima della build per incompatibilità Bash; il controllo ambiente positivo verifica ora il prerequisito Bash, ma la risoluzione operativa deve essere confermata ripetendo i rispettivi run.

## macOS — Web Debug: compilazione completata, errore Trunk su ._assets

| Campo | Valore |
|---|---|
| Stato | **Parziale — compilazione riuscita e server avviato; errore durante l'applicazione della distribuzione** |
| Sistema / architettura | macOS Intel x86_64 |
| Data | 20 dicembre 2026 |
| Task / comando | `bash scripts/lib/with-modern-bash.sh scripts/run/run-webOS.sh --debug` |
| Branch | `feature/project-workspace-structure` |
| Log Trunk | `build/macos/web/logs/debug/trunk.log` |
| URL dichiarato dal server | `http://127.0.0.1:8080/` |

### Output fornito

Il wrapper ha eseguito lo script Web con Bash moderno. Lo script ha segnalato che il backend Google Drive locale automatico è disponibile per ora soltanto su Kubuntu/Linux e ha avviato il profilo Web Debug.

Trunk **0.22.2** ha avviato la build. Cargo ha compilato le dipendenze e i crate del progetto, inclusi `ciao-core`, `ciao-gui-web` e `ciao-i18n`. La compilazione si è conclusa con:

`Finished dev profile [unoptimized + debuginfo] target(s) in 2m 15s`

Subito dopo, durante `applying new distribution`, Trunk ha restituito:

`error moving ".../dist/.stage/._assets" to ".../dist/._assets"`

con causa:

`No such file or directory (os error 2)`

Nonostante l'errore di applicazione della distribuzione, Trunk ha proseguito e ha dichiarato:

- `serving static assets at -> /`;
- server in ascolto su `http://127.0.0.1:8080/`;
- URL aggiuntivo `http://localhost.:8080/`.

### Valutazione tecnica

- **Prerequisito Bash moderno:** verificato indirettamente dal fatto che il wrapper ha trasferito l'esecuzione allo script e il run è proseguito oltre il precedente errore di sintassi.
- **Compilazione Web Debug Rust/WASM:** completata con successo in 2m 15s.
- **Applicazione della distribuzione Trunk:** segnalato errore durante lo spostamento dell'elemento `._assets` dalla directory temporanea `.stage` alla destinazione `dist`.
- **Avvio del server HTTP:** Trunk dichiara il server in ascolto sulla porta 8080 nonostante l'errore precedente.
- **Funzionamento effettivo del frontend:** non verificato; l'output non include una prova di caricamento nel browser né conferma che tutti gli asset siano serviti correttamente.
- **Backend Google Drive locale:** non avviato automaticamente su macOS, secondo il messaggio esplicito dello script.

Il nome `._assets` è compatibile con un file AppleDouble/sidecar di metadati macOS. Questa è un'indicazione utile per la diagnosi, non una causa dimostrata: l'output non chiarisce perché Trunk lo abbia incluso nella fase di spostamento né perché non fosse presente nella posizione temporanea al momento del rename. Non cancellare directory o file di build come tentativo di correzione senza aver prima identificato la causa.

### Esito rispetto al precedente problema Bash

Questo run supera il precedente blocco di sintassi Bash: lo script Web è stato eseguito, la compilazione è terminata e il server è stato avviato. Il problema Bash che impediva il run Web Debug non descrive più l'esito di questo tentativo. Rimane invece aperta l'anomalia Trunk relativa a `._assets`.
### Verifica ancora necessaria

Aprire `http://127.0.0.1:8080/` nel browser e verificare caricamento dell'interfaccia, console e richieste degli asset. Registrare se l'applicazione è utilizzabile e se sono presenti risorse mancanti. Solo questa prova potrà chiarire se l'errore di applicazione della distribuzione ha compromesso il frontend servito.



## macOS — Web Debug: HTTP 404 alla radice del server Trunk

| Campo | Valore |
|---|---|
| Stato | **Frontend non raggiungibile alla radice — causa non ancora identificata** |
| Sistema / architettura | macOS Intel x86_64 |
| Data | 20 dicembre 2026 |
| URL verificato | `http://127.0.0.1:8080/` |
| Branch | `feature/project-workspace-structure` |

### Esito della verifica browser

Dopo il precedente run Web Debug, nel quale Trunk aveva dichiarato il server in ascolto sulla porta 8080 pur segnalando un errore durante l'applicazione della distribuzione relativo a `dist/.stage/._assets`, l'utente ha aperto l'URL dichiarato dal server nel browser.

Il browser ha restituito:

- «Impossibile trovare la pagina 127.0.0.1»;
- «Nessuna pagina web trovata per l'indirizzo web: http://127.0.0.1:8080/»;
- **HTTP ERROR 404**.

### Valutazione

La risposta HTTP 404 dimostra che la richiesta alla radice dell'host/porta raggiunge un servizio HTTP, ma che il percorso `/` non restituisce una pagina trovata. Il frontend Ciao-GUI **non è verificato e, alla URL provata, non è raggiungibile**.

La compilazione Rust/WASM completata in precedenza resta un esito positivo distinto. Non dimostra che la distribuzione statica sia stata applicata correttamente né che il server stia servendo l'index e gli asset dell'applicazione.

L'errore Trunk relativo a `._assets` precede questa verifica e potrebbe essere correlato al problema di distribuzione, ma il solo 404 non prova un nesso causale. Non è ancora noto se la radice sia assente dalla distribuzione, se Trunk stia servendo una directory diversa o se intervenga un'altra configurazione del server.

### Stato e prossima diagnosi

- **Build Rust/WASM:** completata.
- **Applicazione della distribuzione Trunk:** errore segnalato su `._assets`.
- **Server HTTP:** Trunk ne ha dichiarato l'avvio; il browser riceve una risposta 404 alla radice.
- **Interfaccia Ciao-GUI:** non caricata/verificata.
- **Backend Google Drive locale:** lo script dichiara che l'avvio automatico è disponibile soltanto su Kubuntu/Linux.

Prima di qualsiasi pulizia o modifica, occorre esaminare il contenuto effettivo della directory di distribuzione e il log Trunk completo, mantenendo il server disponibile finché la verifica non è terminata. Non cancellare `build/`, `dist/`, `.stage/` o file `._*` come tentativo esplorativo.


## macOS — Web Debug: distribuzione incompleta e HTTP 404 confermato

| Campo | Valore |
|---|---|
| Stato | **Build completata; pubblicazione della distribuzione fallita; frontend non raggiungibile alla radice** |
| Sistema / architettura | macOS Intel x86_64 |
| Data | 20 dicembre 2026 |
| URL verificato | `http://127.0.0.1:8080/` |
| Branch | `feature/project-workspace-structure` |

### Evidenze filesystem

L'ispezione di `build/macos/web/artifacts/dist` ha mostrato:

- `dist/index.html` **assente**;
- `dist/.stage/index.html` **presente**;
- `dist/.stage/style-7f87bfea85ee0c38.css` e `dist/.stage/ciao-gui-web-7e547aa377a8a6ad.js` presenti;
- il file WASM `dist/ciao-gui-web-26a9db942617e757_bg.wasm` presente alla radice;
- numerosi elementi AppleDouble con prefisso `._`, tra cui `dist/._assets`, `dist/._snippets`, `dist/._ciao-gui-web-7e547aa377a8a6ad.js` e `dist/.stage/._index.html`.

Il contenuto mostra quindi una distribuzione incompleta: l'index generato è rimasto nella directory temporanea `.stage` e non è stato pubblicato alla radice di `dist`.

### Evidenze Trunk e HTTP

Il log `build/macos/web/logs/debug/trunk.log` riporta che, durante `applying new distribution`, Trunk non è riuscito a spostare:

```text
dist/.stage/._assets
    -> dist/._assets
No such file or directory (os error 2)
```

Subito dopo Trunk ha dichiarato il server in ascolto su `127.0.0.1:8080`. La richiesta HTTP eseguita con `curl` ha però restituito:

```text
HTTP/1.1 404 Not Found
content-length: 0
```

Questa risposta conferma in modo riproducibile il 404 già visto nel browser.

### Valutazione

La compilazione Rust/WASM era terminata con successo, ma l'applicazione della distribuzione Trunk non è stata completata. L'assenza di `dist/index.html` spiega direttamente il 404 alla radice: il server non trova la pagina iniziale nella directory di distribuzione.

La presenza di numerosi file `._*` è compatibile con file AppleDouble/sidecar di metadati macOS, plausibilmente introdotti o gestiti dal filesystem condiviso SMB. La correlazione con l'errore di rename è concreta, ma non è ancora dimostrato se l'origine sia il filesystem SMB, il modo in cui Trunk enumera/copia gli elementi o un'interazione tra i due. Non attribuire ancora una causa definitiva.

### Precauzioni e prossimo accertamento

Non cancellare `dist/`, `.stage/` o i file `._*`, e non terminare processi o rimuovere lock senza una diagnosi. Prima di intervenire, occorre accertare come il volume condiviso espone gli elementi AppleDouble e verificare se Trunk sta operando su un percorso SMB. Il processo Ruby di Homebrew mostrato separatamente dall'utente detiene lock di formule Homebrew; non è stata fornita evidenza che sia collegato al server Trunk o all'errore di distribuzione.

**Esito attuale:** build Rust/WASM riuscita; distribuzione Trunk incompleta; server avviato ma HTTP 404 confermato; frontend non raggiungibile e causa filesystem/Trunk ancora da isolare.


### Verifica del filesystem: repository macOS su SMB 3.1.1

L'utente ha eseguito `mount | grep 'My_Workspace'` e `smbutil statshares -a`. L'output conferma:

- share `//davide@100.97.176.67/My_Workspace`;
- mount point `/Volumes/My_Workspace`;
- filesystem `smbfs`;
- protocollo SMB negoziato **3.1.1**;
- share di tipo `DISK`;
- sessione montata dall'utente macOS `davide`.

Il percorso del repository usato da Trunk (`/Volumes/My_Workspace/repos/Ciao-GUI`) è quindi effettivamente collocato sul volume SMB. Questo conferma il contesto filesystem condiviso nel quale sono stati osservati i file AppleDouble `._*` e l'errore di spostamento di `dist/.stage/._assets`.

**Valutazione aggiornata:** l'ipotesi di un'interazione tra Trunk e il filesystem SMB è ora supportata dal contesto operativo verificato, ma non è ancora dimostrata come causa dell'errore. Non è stato eseguito alcun test comparativo su filesystem locale e non si deve ancora concludere che SMB sia l'unico responsabile.

**Prossimo accertamento:** verificare in modo non distruttivo le opzioni di mount SMB e il comportamento dei file AppleDouble, quindi pianificare un test comparativo isolato senza cancellare o spostare l'attuale distribuzione e senza modificare il repository condiviso.


### Verifica non distruttiva SMB/AppleDouble — 20 dicembre 2026

L'utente ha confermato che non intende spostare il repository o i file di build su un filesystem locale. La diagnosi e la prosecuzione del lavoro devono quindi mantenere il progetto sul volume SMB, senza usare una copia locale come workaround.

Nel controllo successivo, il mount è risultato ancora:

`//davide@100.97.176.67/My_Workspace on /Volumes/My_Workspace (smbfs, nodev, nosuid, mounted by davide)`

Nella directory `build/macos/web/artifacts/dist/.stage` sono stati osservati i sidecar AppleDouble `._ciao-gui-web-26a9db942617e757_bg.wasm`, `._index.html` e `._style-7f87bfea85ee0c38.css`, accanto ai corrispondenti file ordinari. Sono inoltre presenti gli attributi estesi `com.apple.provenance` su alcuni file e sulla directory `assets`.

Il controllo puntuale di `dist/.stage/._assets` ha restituito «No such file or directory» sia con `file` sia con `stat`. Pertanto, il sidecar `._assets` citato nell'errore Trunk precedente non era presente al momento di questa ispezione. La directory `assets` ordinaria esiste.

**Valutazione aggiornata:** la presenza di sidecar AppleDouble sul volume SMB è confermata; resta plausibile un'interazione tra la gestione di tali elementi, il filesystem SMB e la fase di applicazione della distribuzione di Trunk. Non è però provato che SMB sia da solo la causa, né che l'elemento `._assets` sia stato effettivamente creato e poi perso durante il medesimo tentativo. Il test di ispezione non ha modificato né spostato file.

**Decisione operativa:** non spostare file, non creare una copia locale e non cancellare `dist`, `.stage`, directory `assets` o sidecar `._*`. Il problema resta aperto e non bloccante per le altre attività. Si prosegue con le verifiche indipendenti su macOS; il run Web Debug resta non valido come prova funzionale finché Trunk non pubblica `index.html` alla radice e il browser non carica l'interfaccia.

## Build iOS macOS — calcolo errato della root nel build helper

| Campo | Valore |
|---|---|
| Stato | Correzione pubblicata; nuova build iPhone necessaria per la verifica runtime |
| Ambito | Fase Xcode `Build Rust application` |
| Segnalazione | 20 dicembre 2026 |

### Evidenza

La build Debug su iPhone termina nella fase `Build Rust application` con:

```
Root repository inattesa: /Volumes/My_Workspace/repos/Ciao-GUI/sources
```

La revisione della versione precedente di `sources/apps/native/ios/build_for_ios_with_cargo.bash` mostra che lo script calcolava:

```bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
```

Poiché il file si trova in `sources/apps/native/ios`, risalire di tre livelli porta a `sources`, non alla root `Ciao-GUI`. Il controllo sul basename fallisce correttamente e interrompe la fase Xcode prima di `cargo build`.

### Diagnosi e correzione pubblicata

Il percorso relativo deve risalire di quattro livelli (`../../../../`) per raggiungere la root del repository. Il 20 dicembre 2026 la correzione è stata applicata direttamente al file `sources/apps/native/ios/build_for_ios_with_cargo.bash` sul branch `feature/project-workspace-structure` (commit `4b2ec738ef2adf3b46c016206e85a64aa7e77afb`). La nuova esecuzione Xcode su iPhone è ancora necessaria: fino al superamento della fase `Build Rust application` e al completamento della build, la correzione è pubblicata ma non verificata runtime.

## Build iOS su iPhone — root del repository nel build helper

**Segnalazione:** 20 dicembre 2026. La task iOS Debug su macOS genera correttamente il progetto Xcode, rileva l'iPhone iDave con iOS 15.8.8 e individua il profilo di provisioning e il Team ID. La compilazione si arresta però nella fase Xcode **Build Rust application** con:

`Root repository inattesa: /Volumes/My_Workspace/repos/Ciao-GUI/sources`.

La fase Xcode richiama il file `sources/apps/native/ios/build_for_ios_with_cargo.bash`, non un generico helper sotto `scripts/ios/`. Sul branch GitHub corrente, il file ha SHA `b867fbb2ab04de9e9d661e636cc4849ec9d84b2c` e calcola la root con quattro livelli (`../../../..`) dalla directory `sources/apps/native/ios`, ottenendo la root `Ciao-GUI`. Il percorso nel log indica quindi che il helper effettivamente eseguito sul Mac non coincide con il contenuto attuale verificato su GitHub, oppure che Xcode sta usando un percorso helper diverso da quello atteso.

**Stato:** build iOS ancora fallita; nessuna correzione ulteriore applicata. Prima di modificare il codice occorre confrontare il contenuto del helper sul Mac e il percorso assoluto incorporato nello script di build Xcode con il file e la configurazione presenti sul branch. Non sono stati cancellati DerivedData né altri artefatti.


## macOS — build helper iOS locale non aggiornato rispetto a GitHub

**Verifica:** 20 dicembre 2026. L'utente ha eseguito sul Mac i controlli del contenuto locale e dello script di fase Xcode generato.

### Evidenze locali

Il file locale `sources/apps/native/ios/build_for_ios_with_cargo.bash` riporta:

```bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../" && pwd)"
```

La risoluzione di tre livelli da `sources/apps/native/ios` produce `sources`, coerentemente con il precedente errore Xcode:

`Root repository inattesa: /Volumes/My_Workspace/repos/Ciao-GUI/sources`.

Lo script generato da Xcode, `build/ios/xcode/DerivedData/Build/Intermediates.noindex/Ciao-GUI.build/Debug-iphoneos/Ciao-GUI.build/Script-16F234E16BF10EA261AE1C98.sh`, richiama invece il percorso assoluto atteso:

`/Volumes/My_Workspace/repos/Ciao-GUI/sources/apps/native/ios/build_for_ios_with_cargo.bash`.

### Confronto con GitHub e diagnosi

Sul branch `feature/project-workspace-structure`, il file GitHub ha SHA `b867fbb2ab04de9e9d661e636cc4849ec9d84b2c` e contiene il calcolo corretto:

```bash
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"
```

Il confronto dimostra che il Mac esegue il file dal percorso previsto, ma il contenuto presente sul volume SMB non è aggiornato rispetto alla versione GitHub. La differenza di un livello spiega esattamente il percorso `.../Ciao-GUI/sources` stampato dall'helper locale.

**Conclusione:** causa identificata come copia locale obsoleta del build helper; non è necessario cambiare il codice GitHub né la configurazione Xcode. La build iOS resta da ripetere dopo l'allineamento del file sul volume condiviso. Nessun file è stato modificato o cancellato sul Mac durante questa diagnosi.

### Prossimo passo

Allineare esclusivamente il file locale `sources/apps/native/ios/build_for_ios_with_cargo.bash` al contenuto GitHub del branch corrente, quindi verificare che la riga `REPO_ROOT` contenga quattro livelli (`../../../..`) prima di rilanciare la build iOS Debug.


## macOS — launcher iOS avviato con Bash di sistema invece del wrapper moderno

**Verifica:** 20 dicembre 2026. Dopo il pull fast-forward del branch da `fbe3074` a `f866ba3`, l'utente ha avviato manualmente:

```bash
bash scripts/run/run-iOS.sh
```

Dopo aver selezionato Debug, lo script si è arrestato alla riga 54 con:

```text
scripts/run/run-iOS.sh: line 54: ${CONFIGURATION,,}: bad substitution
```

### Diagnosi

La sintassi Bash `${variabile,,}` richiede Bash 4 o successivo e non è supportata dal Bash 3.2 fornito da macOS. Il repository contiene già `scripts/lib/with-modern-bash.sh`, wrapper compatibile con il Bash di sistema che individua Bash Homebrew, ne verifica la versione maggiore (>= 4) e avvia lo script richiesto con quella versione.

La task VS Code `06 RUN - iOS Debug (macOS)` richiama già il wrapper `scripts/lib/with-modern-bash.sh`. L'esecuzione manuale diretta con `bash scripts/run/run-iOS.sh` ha invece aggirato il wrapper. Il controllo ambiente macOS registrato in precedenza aveva rilevato Bash Homebrew 5.3.20; non c'è quindi evidenza che occorra installare o aggiornare Bash.

### Decisione e prossimo passo

Non modificare il launcher iOS né introdurre una seconda implementazione della conversione in minuscolo. Ripetere l'avvio manuale passando dal wrapper:

```bash
CIAO_IOS_PROFILE=Debug bash scripts/lib/with-modern-bash.sh scripts/run/run-iOS.sh
```

Questa invocazione imposta direttamente il profilo Debug e lascia allo script la scelta del dispositivo. L'esito della build iOS resta **non verificato** fino al completamento della successiva esecuzione Xcode. L'errore corrente è attribuito all'invocazione con Bash 3.2, non a una compilazione Rust fallita.


## macOS — `setup-build` funziona all'apertura di VS Code

**Verifica segnalata dall'utente:** 20 dicembre 2026. Su macOS, lo script/task `setup-build` viene eseguito correttamente all'avvio del workspace.

**Esito:** inizializzazione automatica di `build/` all'apertura su macOS segnalata come funzionante. Non è stato segnalato un errore durante l'avvio.

**Limiti della verifica:** la conferma riguarda il funzionamento di `setup-build` all'avvio; non costituisce una verifica delle build Web o iOS, né delle rispettive task di run. Non sono disponibili in questa segnalazione output dettagliati o una verifica indipendente dei contenuti creati.
**Stato:** funzionamento all'avvio su macOS confermato dall'utente; mantenere distinte le successive verifiche di compilazione ed esecuzione.


### macOS — conferma pratica di setup-build all'apertura del workspace VS Code

**Verifica:** 20 dicembre 2026. Dopo aver disabilitato la voce di avvio macOS visualizzata come “Microsoft Corporation” in Elementi login, l'utente ha avviato VS Code e aperto il workspace Ciao-GUI. VS Code ha eseguito automaticamente:

```text
Esecuzione dell'attività nella cartella Ciao-GUI: bash scripts/setup/setup-build.sh

Struttura build pronta.
Repository: /Volumes/My_Workspace/repos/Ciao-GUI
Piattaforme: linux, macos, windows, android, ios
Solo directory predisposte: nessuna build, nessun run, nessun file rimosso o spostato.
```

**Esito:** esecuzione di `scripts/setup/setup-build.sh` all'apertura del workspace VS Code macOS confermata dall'output fornito dall'utente. L'inizializzazione dichiara di predisporre soltanto le directory, senza build/run e senza rimozioni o spostamenti.

**Distinzione importante:** la voce “Microsoft Corporation” disabilitata negli Elementi login macOS è separata dall'attività VS Code mostrata nell'output. Non è stata dimostrata alcuna relazione tra quella voce e `setup-build`; l'esecuzione osservata è avvenuta all'apertura del workspace in VS Code, come previsto.

**Limiti:** questa prova non verifica le build o i run Web/iOS, né dimostra che la voce Microsoft fosse stata creata dal progetto.

## macOS — build iOS Debug su iPhone reale riuscita

**Verifica:** 20 dicembre 2026. L'utente segnala l'esito «iPhone real debug OK» e fornisce il log della task iOS Debug eseguita da Xcode sul dispositivo collegato.

### Evidenze del log

- Dispositivo selezionato: **iPhone8,2**, iOS **15.8.8**.
- Destinazione: iphoneos, architettura Rust aarch64-apple-ios (arm64).
- Target minimo iOS: **15.0**.
- SDK usato dalla sessione Xcode: **iPhoneOS 26.5**.
- Compilazione Rust completata: Finished dev profile [unoptimized + debuginfo] target(s) in 13m 24s.
- Eseguibile prodotto in build/ios/xcode/DerivedData/Build/Products/Debug-iphoneos/Ciao-GUI.app/Ciao-GUI.
- Asset catalog e Info.plist elaborati; firma Apple Development applicata con il provisioning profile per com.dave2k.ciaogui.
- Fasi CodeSign, Validate e Touch completate.
- Esito finale Xcode: **BUILD SUCCEEDED**.
- Log: build/ios/logs/debug/xcodebuild-20261220-100328-2142.log.

### Avviso non bloccante

Durante la compilazione è apparso:

Compiler family detection failed due to error: IOError: Operation not supported (os error 45)

L'avviso non ha interrotto Cargo né Xcode: la compilazione Rust è terminata e Xcode ha completato la build e la firma dell'app. L'origine dell'avviso non è ancora diagnosticata; conservarlo come elemento da approfondire se dovesse produrre effetti in altre build.

### Esito e perimetro della prova

La build iOS Debug per il dispositivo reale è riuscita sul repository ospitato nel volume SMB /Volumes/My_Workspace. L'utente ha inoltre indicato «iPhone real debug OK». Il log allegato dimostra in modo indipendente compilazione, generazione dell'app, firma e validazione Xcode; non contiene invece un transcript LLDB o dettagli dell'interazione runtime nell'app.

**Stato:** build iOS Debug su iPhone reale confermata; avviso di rilevamento della famiglia del compilatore non bloccante, da diagnosticare separatamente se necessario.


## iOS Simulator Xcode — comportamento problematico da sistemare

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — segnalazione da approfondire** |
| Ambito | Simulatore iPhone avviato tramite Xcode su macOS |
| Segnalazione | 20 dicembre 2026 |

### Segnalazione

L'utente segnala che il simulatore iPhone in Xcode presenta un comportamento insoddisfacente/problematico («iphone simulatore bad in xcode»).

### Stato delle evidenze

La segnalazione non specifica ancora il sintomo concreto: non è noto se il problema riguardi l'avvio del Simulator, il dispositivo simulato, la compatibilità della versione iOS, la visualizzazione/prestazioni oppure l'esecuzione di Ciao-GUI. Non sono disponibili in questa segnalazione messaggi di errore, modello di iPhone simulato o versione runtime del Simulator.

La build iOS Debug su iPhone fisico è stata registrata separatamente come riuscita. Questo risultato **non** dimostra il corretto funzionamento del simulatore Xcode: dispositivo fisico e simulatore sono percorsi di test distinti.

### Decisione

Mantenere il problema aperto come **DA SISTEMARE**. Non attribuire una causa e non modificare configurazioni Xcode o codice sulla base della sola segnalazione.

### Dati da raccogliere alla ripresa

- modello di iPhone selezionato nel Simulator e versione iOS simulata;
- comportamento osservato e risultato atteso;
- eventuale messaggio di errore Xcode/Simulator;
- indicazione se il problema si presenta avviando il simulatore, installando l'app o eseguendola.

**Esito:** problema registrato; diagnosi e correzione non ancora eseguite.


## macOS — task 23 CONTROL - Controllo ambiente superata

**Verifica segnalata dall'utente:** 20 dicembre 2026. L'utente conferma che la task VS Code **23 CONTROL - Controllo ambiente** su macOS è OK.

**Esito:** controllo ambiente macOS segnalato come superato. Non è stato fornito in questa conferma l'output dettagliato; non vengono quindi attribuiti al test singoli prerequisiti o controlli specifici oltre all'esito positivo riferito.


## Kubuntu — aggiornamento del checkout dopo il merge in main

**Verifica segnalata:** 20 dicembre 2026. L'utente ha eseguito il recupero degli aggiornamenti dal repository GitHub nel checkout locale `/home/davide/My_Workspace/repos/Ciao-GUI/`.

### Output osservato

- Il fetch ha aggiornato il riferimento remoto `origin/feature/project-workspace-structure` da `02edf9c` a `c52adea`.
- Il successivo comando `git switch main` è terminato con `fatal: riferimento non valido: main`: nel checkout locale non era disponibile un branch locale `main`.
- Il comando successivo `git pull --ff-only origin main` ha recuperato `main` come `FETCH_HEAD` e ha eseguito un fast-forward da `02edf9c` a `4fe6055`, aggiornando tre file: `docs/operations/development-workspaces.md`, `docs/operations/known-issues.md` e `docs/roadmap.md`.

### Valutazione

I contenuti del commit `4fe6055` sono stati applicati al checkout locale, ma il log non dimostra che il branch locale attivo sia `main`. Poiché `git switch main` è fallito, il pull ha aggiornato il branch che era attivo in quel momento. Non è stato verificato se tale branch fosse `feature/project-workspace-structure` o un altro riferimento.

### Prossimo controllo

Verificare senza modifiche il branch attivo e il commit corrente con `git status -sb` e `git branch --show-current`. Solo dopo averne letto l'esito decidere come creare/allineare il branch locale `main`. Non eseguire reset, checkout forzati o altre operazioni che possano alterare il lavoro locale.

**Stato:** aggiornamento dei file al commit `4fe6055` confermato dall'output; branch locale attivo da identificare.


## Kubuntu — branch locale dopo il pull di main

**Verifica segnalata dall'utente:** 20 dicembre 2026. Dopo il controllo non modificante del checkout `/home/davide/My_Workspace/repos/Ciao-GUI/`, l'utente ha fornito:

```text
## feature/project-workspace-structure...origin/feature/project-workspace-structure [avanti 2]
feature/project-workspace-structure
4fe6055 (HEAD -> feature/project-workspace-structure) docs(kubuntu): registra percorso workspace locale
```

### Diagnosi

- Il branch locale attivo è `feature/project-workspace-structure`, non `main`.
- Il checkout risulta pulito: `git status -sb` non mostra modifiche o file non tracciati.
- `HEAD` è il commit `4fe6055`.
- Il branch locale è avanti di due commit rispetto a `origin/feature/project-workspace-structure`.
- Il branch remoto `main` esiste su GitHub. Il commit corrente verificato su GitHub è `f81934b0c27826ca5cac0521b7e48d28ee934e2f`; il checkout Kubuntu è quindi ancora al precedente commit `4fe6055` e non contiene l'ultimo aggiornamento documentale registrato su `main`.

### Decisione operativa

Non spostare né eliminare il branch feature e non effettuare push. Creare il branch locale `main` a partire da `origin/main`, dopo aver aggiornato i riferimenti remoti. Il branch feature deve rimanere intatto, così da conservare i due commit locali che lo rendono avanti rispetto al remoto.

**Stato:** branch e commit locali identificati; checkout pulito; creazione/allineamento del branch locale `main` ancora da eseguire.



## Kubuntu — branch locale `main` creato e allineato a GitHub

**Verifica segnalata dall'utente:** 20 dicembre 2026. Dopo aver identificato che `remote.origin.fetch` era limitato al solo branch `feature/project-workspace-structure`, la configurazione è stata estesa a tutti i branch remoti:

```text
+refs/heads/*:refs/remotes/origin/*
```

L'utente ha quindi eseguito `git fetch origin` e `git switch --track -c main origin/main`.

### Evidenze dell'output

- Fetch riuscito: nuovo riferimento `origin/main` creato.
- Branch locale `main` creato e configurato per tracciare `origin/main`.
- Cambio branch completato: «Si è passati a un nuovo branch 'main'».
- `git status -sb`: `## main...origin/main`, senza divergenze o modifiche segnalate.
- `git log -1 --oneline`: `a319851 (HEAD -> main, origin/main, origin/HEAD) docs(kubuntu): identifica branch locale dopo pull main`.

Il commit coincide con l'HEAD di `main` verificato direttamente su GitHub (`a31985137372226797e8af3b02aaa7b3db1b4b11`).

### Diagnosi conclusiva

Il problema non era l'assenza del branch `main` su GitHub: la configurazione di fetch locale includeva esclusivamente `feature/project-workspace-structure`, quindi Git non aggiornava né creava `origin/main`. Estendendo il refspec a tutti i branch, il fetch ha acquisito `main` e la creazione del branch locale con tracking è riuscita.

**Stato:** branch locale Kubuntu `main` creato, collegato a `origin/main` e allineato all'HEAD GitHub `a319851`. Il branch locale `feature/project-workspace-structure` non è stato cancellato né sovrascritto; resta disponibile.


## Kubuntu — eliminazione del branch feature locale e remoto

**Verifica segnalata dall'utente:** 20 dicembre 2026. Dal checkout Kubuntu `/home/davide/My_Workspace/repos/Ciao-GUI`, l'utente ha eseguito l'eliminazione del branch remoto e poi del branch locale `feature/project-workspace-structure`.

### Output confermato

- Push di eliminazione: GitHub ha risposto `[deleted] feature/project-workspace-structure`.
- Eliminazione locale: Git ha confermato `Branch feature/project-workspace-structure eliminato (era 4fe6055)`.
- `git branch -a` mostra soltanto `main`, `remotes/origin/HEAD -> origin/main` e `remotes/origin/main`.
- `git status -sb` mostra `## main...origin/main`, senza modifiche o divergenze segnalate.

### Verifica GitHub

La consultazione diretta dei branch del repository conferma che esiste soltanto `main`, all'HEAD `f6e7b84a88a2fd722863fabf3606a717570e2e38`. Il branch `feature/project-workspace-structure` non compare più nell'elenco remoto.

**Esito:** eliminazione del branch feature completata sia su GitHub sia nel checkout Kubuntu. Il branch `main` è rimasto intatto e il checkout locale risulta allineato al riferimento remoto secondo l'output fornito dall'utente.


## Kubuntu — checkout del branch `da-sistemare`

**Verifica segnalata dall'utente:** 20 dicembre 2026. Dal checkout `/home/davide/My_Workspace/repos/Ciao-GUI`, l'utente ha eseguito il fetch e il passaggio al branch remoto `da-sistemare`.

### Output confermato

- Il fetch ha aggiornato `origin/main` da `a319851` a `995e98a`.
- Git ha acquisito il nuovo riferimento remoto `origin/da-sistemare`.
- Il branch locale `da-sistemare` è stato creato e configurato per tracciare `origin/da-sistemare`.
- Il cambio branch è riuscito: «Si è passati a un nuovo branch 'da-sistemare'».
- `git status -sb` mostra `## da-sistemare...origin/da-sistemare`, senza modifiche locali o divergenze segnalate.

### Verifica GitHub

Al momento della registrazione, i branch remoti `main` e `da-sistemare` puntano entrambi al commit `995e98aa1299c6a08b4a456f8e7c0fbdf0e0f859`.

**Esito:** checkout locale Kubuntu sul branch `da-sistemare`, con tracking di `origin/da-sistemare`; branch remoto creato a partire dall'HEAD corrente di `main`. Nessuna modifica applicativa o build è stata eseguita in questa attività.



### Verifica runtime delle destinazioni dei log — Windows e macOS

**Verifica:** 20 dicembre 2026, controllo eseguito da Kubuntu sul repository condiviso. Sono stati letti i file già presenti in `build/`; non è stato necessario avviare Windows o macOS né eseguire nuove build.

| Target | Profilo | File verificato | Percorso dichiarato dal logger | Esito |
|---|---|---|---|---|
| Windows | Debug | `build/windows/native/logs/debug/ciao-gui-1797772026288-4988.log` | `W:\\repos/Ciao-GUI/build/windows/native/logs/debug\\ciao-gui-1797772026288-4988.log` | Coerente |
| Windows | Release | `build/windows/native/logs/release/ciao-gui-1797772846520-13284.log` | `W:\\repos/Ciao-GUI/build/windows/native/logs/release\\ciao-gui-1797772846520-13284.log` | Coerente |
| macOS | Debug | `build/macos/native/logs/debug/ciao-gui-1797784348676-10649.log` | `/Volumes/My_Workspace/repos/Ciao-GUI/build/macos/native/logs/debug/ciao-gui-1797784348676-10649.log` | Coerente |
| macOS | Release | `build/macos/native/logs/release/ciao-gui-1797784783694-10695.log` | `/Volumes/My_Workspace/repos/Ciao-GUI/build/macos/native/logs/release/ciao-gui-1797784783694-10695.log` | Coerente |

Per tutti e quattro i file:
- il file dichiarato dal logger corrisponde al file trovato nella directory del profilo;
- il sistema e il profilo registrati corrispondono rispettivamente a Windows/macOS e Debug/Release;
- il log contiene la registrazione di avvio e la terminazione regolare del ciclo eventi Slint;
- le ultime modifiche (Windows Debug 14:07:36, Windows Release 14:21:13, macOS Debug 17:32:54, macOS Release 17:40:19, ora locale CET) sono successive ai rispettivi avvii e terminazioni registrati.

**Esito complessivo desktop:** insieme alla verifica Kubuntu già registrata, risultano controllati i percorsi runtime dei log Native Linux, Windows e macOS, per entrambi i profili Debug e Release. La verifica riguarda la destinazione dei file e la coerenza dei metadati; non dimostra da sola l'assenza di duplicazioni nella gestione centralizzata degli errori, la gestione dei guasti di scrittura/flush o la copertura dei test d'integrazione.

**Limite:** i percorsi Windows sono registrati dal processo con la lettera di unità `W:` e separatori misti, mentre la verifica da Kubuntu individua gli stessi file tramite il percorso relativo sul volume condiviso. Non emerge una discrepanza di destinazione: nome file, directory del profilo e contenuto coincidono.

## To Do — rimozione delle conferme di importazione

**Decisione dell'utente:** rimuovere le conferme prima dell'importazione locale e da Google Drive; non introdurre una nuova conferma prima dell'esportazione.

**Modifica presente nel codice, da verificare su ogni target:**

- **Native:** i comandi di importazione locale e da Google Drive avviano direttamente le rispettive operazioni; l'importazione locale apre direttamente il selettore file.
- **Web:** l'importazione locale apre direttamente il selettore file; l'importazione da Google Drive parte direttamente.
- **Esportazione:** il comportamento esistente resta invariato: selettore di salvataggio Native e download Web, senza una nuova conferma applicativa.
- L'importazione sostituisce l'archivio locale senza una conferma intermedia.

**Target e verifiche richieste:**

- **Linux Native:** **VERIFICATA il 20 dicembre 2026 in Debug e Release**. L'utente ha confermato l'esito positivo dell'importazione senza conferma; gli altri target restano da verificare.
- **Windows Native:** stessi controlli per importazione locale, Google Drive ed esportazione.
- **macOS Native:** stessi controlli per importazione locale, Google Drive ed esportazione.
- **Android Native:** verificare importazione locale e Google Drive senza conferma, selezione del file, sostituzione dell'archivio e comportamento dell'esportazione.
- **iOS Native:** verificare importazione locale e Google Drive senza conferma, selezione del file, sostituzione dell'archivio e comportamento dell'esportazione.
- **Web:** verificare importazione locale e Google Drive senza conferma, selezione del file, sostituzione dell'archivio IndexedDB e download di esportazione invariato.

**Stato:** modifica pubblicata su `da-sistemare`; tutte le verifiche sopra elencate sono **DA VERIFICARE**. Non risultano ancora build o prove funzionali eseguite dopo la modifica.

## Classificazione preliminare dei problemi per piattaforma

**Aggiornamento:** 20 dicembre 2026  
**Branch:** `da-sistemare`  
**Stato:** classificazione iniziale da rivedere insieme; non modifica lo stato delle singole segnalazioni e non dichiara risolto alcun problema.

La classificazione segue gli stati ufficiali descritti nelle **Convenzioni e stati di avanzamento**. In particolare, una voce trasversale ancora da implementare resta in **Tutte** come DA SISTEMARE; dopo l'implementazione viene tracciata separatamente nei target interessati. Per ogni target il ciclo può proseguire da DA SISTEMARE a TESTATO e poi a TESTATO E VERIFICATO. Se il primo controllo non rileva alcun difetto e non serve un intervento, usare direttamente VERIFICATO.

Non confondere il completamento dei test automatici con la conferma visiva/manuale dell'utente. Non mantenere la stessa attività in **Tutte** e nei target con stati contraddittori: indicare sempre il perimetro e lo stato effettivo di ciascun target.

### Tutte

- **Collaudo toolchain su ambienti puliti dedicati — pianificato dopo il completamento dell'applicazione:** al termine dello sviluppo verranno create VM dedicate allo scopo di verificare da zero gli strumenti necessari sulle tre piattaforme host (Kubuntu/Linux, Windows e macOS). In ciascuna VM si partirà da un'installazione pulita, si seguiranno le guide di prerequisiti e ripristino, si eseguiranno gli script di controllo e aggiornamento e si verificheranno build, avvio e test pertinenti al sistema. La VM macOS includerà anche la verifica del flusso iOS tramite Xcode e simulatore; Kubuntu includerà Android tramite AVD. Fino a quel collaudo, la documentazione delle toolchain è una base operativa verificata rispetto agli script e ai manifest, ma non una certificazione di installazione pulita completa. Non anticipare questa attività durante il completamento delle funzionalità dell'app.


- **Avvio automatico della preparazione workspace — Kubuntu/Linux, Windows e macOS; iOS Simulator su macOS:** **TESTATO su Kubuntu; autorizzazione da impostare sulle altre piattaforme**. La task `Ciao-GUI: prepara directory build` è configurata con `runOn: folderOpen` e avvia in sequenza `cleanup-macos-metadata` → `setup-build`. Su Kubuntu l'utente ha autorizzato le attività automatiche tramite la Command Palette (`Attività: Gestisci attività automatiche` → `Consenti attività automatiche nella cartella`), ha riaperto/ricaricato VS Code e ha osservato nel terminale i messaggi di entrambi gli script: esito **TESTATO** per l'avvio automatico su Kubuntu. L'autorizzazione di sicurezza delle attività automatiche è una preferenza di VS Code locale all'ambiente/istanza e non viene trasferita dal repository insieme ai sorgenti: va concessa anche nelle installazioni VS Code usate su Windows e macOS, aprendo il workspace su ciascuna piattaforma e autorizzando la cartella quando richiesto o dalla Command Palette. La configurazione e gli script, invece, sono versionati e condivisi nel repository; non occorre duplicarli né modificarli per piattaforma. La directory `build/` è condivisa dove lo è il workspace, ma l'autorizzazione di VS Code non lo è. Cargo e Rust Analyzer possono creare autonomamente directory di target prima o indipendentemente dalla task: la loro comparsa non dimostra che `setup-build` sia partito. La prova corretta è vedere nel terminale i marker `CIAO-GUI WORKSPACE STARTUP | STEP 1/2` e `STEP 2/2`, seguiti dai rispettivi marker di completamento. `setup-build` prepara anche le directory iOS quando eseguito sul workspace macOS; il simulatore iPhone non è un host separato e richiede Xcode sul Mac. Questa voce resta esclusivamente in **Tutte**, non è un problema specifico di Kubuntu. Per Windows e macOS lo stato dell'autorizzazione e l'avvio automatico restano da verificare sulle rispettive installazioni VS Code.

- **Gestione multilingua:** **DA IMPLEMENTARE** per tutti i target: Native desktop (Linux, Windows, macOS), Native mobile (Android e iOS) e Web. Definire e implementare una gestione centralizzata delle lingue e delle traduzioni, evitando testi applicativi duplicati o codificati direttamente nelle singole interfacce. Prevedere la selezione della lingua nell'applicazione, una lingua predefinita e un fallback per le traduzioni mancanti; mantenere coerenti tutte le sezioni, i messaggi, i dialoghi e le notifiche. Gestire correttamente anche i formati locali di date, orari e numeri dove pertinenti. La soluzione deve essere condivisa tra i target ove possibile e consentire l'aggiunta di nuove lingue senza modifiche sparse al codice. Dopo l'implementazione, spostare la voce nelle sezioni dei singoli target come DA VERIFICARE secondo le regole di classificazione qui sopra.

- **Audit dipendenze Cargo e modularità del workspace:** **DA IMPLEMENTARE**. Analizzare il `Cargo.lock` e gli alberi delle dipendenze effettive per ciascun target, distinguendo dipendenze dirette e transitive, build/dev/feature-specific e target-specific; individuare versioni duplicate e dipendenze introdotte dai framework. Valutare se la suddivisione attuale dei crate e delle applicazioni mantiene responsabilità e dipendenze ben isolate. Documentare i risultati e proporre eventuali semplificazioni soltanto quando motivate da evidenze; non eliminare o sostituire librerie in base al solo numero di righe o pacchetti del lockfile.

- **Rotazione ciclica dei file di log:** **DA IMPLEMENTARE** per tutti i target. Definire un limite `N` di file conservati per ciascuna directory di log (separando almeno piattaforma e profilo Debug/Release); quando la creazione di un nuovo log supera il limite, eliminare automaticamente il file più datato fino a rientrare nel limite. Non cancellare mai il file attualmente aperto dal logger. Stabilire e documentare il valore predefinito di `N` e, se previsto, renderlo configurabile.

- **Scrollbar To Do — fine corsa:** **DA IMPLEMENTARE** per tutti i target: Linux Native, Windows Native, macOS Native, Android Native, iOS Native e Web (desktop e mobile). Verificare il comportamento della scrollbar dell'elenco Gruppi e Attività, in particolare in prossimità del fine corsa e con più gruppi. La correzione parziale della PR #15 non vale come verifica sugli altri target; la possibile causa comune resta da dimostrare.
- **Tastiera e gestione del focus:** **DA IMPLEMENTARE** per tutti i target: Native desktop (Linux, Windows, macOS), Native mobile (Android e iOS) e Web, includendo la modalità mobile/responsive. Definire e realizzare un comportamento coerente per navigazione, focus visibile, attivazione dei controlli, dialoghi e tastiere virtuali/fisiche. Su mobile non basta verificare il supporto esistente: occorre implementare i comportamenti mancanti, considerando touch, apertura/chiusura della tastiera virtuale, spostamento del focus e visibilità dei campi. Verificare inoltre Tab/Shift+Tab, Invio/Spazio ed Esc dove applicabili, focus iniziale e ripristino alla chiusura; riprodurre o escludere il problema intermittente del primo avviso di gruppo duplicato.

### Linux / Kubuntu

#### DA SISTEMARE
_Nessun problema Linux specifico è attualmente aperto._

#### TESTATO
- **Backend Web server — test unitari:** **TESTATO su Kubuntu il 21 dicembre 2026**. Eseguito `cargo test --locked -p ciao-gui-web-server`: 36 test PASS, 0 FAIL, exit 0. Inclusi i controlli di rifiuto di intestazioni HTTP duplicate (`Content-Length`, `Origin`) e di righe header malformate. Non ripetere senza modifiche o regressioni.
- **UI E2E Web Playwright:** **TESTATO su Kubuntu il 21 dicembre 2026**. Eseguito `python3 scripts/test/test-suite.py --step web-e2e`; tutti i 15 controlli sono PASS: apertura UI e titolo applicazione, navigazione Ciao/Indovinello/To Do, invio Ciao, creazione gruppo e attività, completamento e persistenza IndexedDB dopo reload, import JSON valido/non valido, export JSON, eliminazioni persistenti e assenza di errori JavaScript runtime. Esito suite: `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`; test browser `exit=0` in 3.653 s. Report: `build/linux/test-reports/web-e2e-latest.json` e `build/linux/test-reports/test-suite-web-e2e.json`. Non ripetere il test già superato. La prova Playwright automatizza l'interazione e verifica il DOM; non è registrata una distinta conferma visiva/manuale dell'utente, quindi resta TESTATO.
- **UI E2E Native Desktop Slint:** **TESTATO su Kubuntu il 21 dicembre 2026**. Eseguito il flusso interattivo completo tramite interfaccia: navigazione Ciao/Indovinello/To Do e invio moduli; vittoria dell'Indovinello in 7 tentativi con verifica del messaggio e del conteggio; creazione di gruppo e attività; completamento e riapertura; persistenza dopo riavvio; eliminazione di attività e gruppo con verifica della persistenza. Esito riportato: `ESITO: UI E2E desktop superato`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. Non ripetere il test già superato.
- **Helper OAuth Desktop:** verificato su Kubuntu il 20 dicembre 2026; test isolato `PASS=30 FAIL=0`. Coperti input, mantenimento/sostituzione credenziali, file, permessi, input non validi e pulizia. OAuth live e trasferimenti Google Drive esclusi.
- **Native desktop — log di compilazione Cargo:** Debug e Release verificati su Kubuntu il 20 dicembre 2026. Output visibile nel terminale e registrato nei rispettivi `cargo-build.log`; verificata anche la propagazione degli esiti di errore.

#### TESTATO E VERIFICATO
- **Build e run multipiattaforma Linux — Native:** **VERIFICATA su Kubuntu il 21 dicembre 2026** con le task `01 RUN - Desktop Debug` e `02 RUN - Desktop Release`, tramite `scripts/build/linux-native-cargo.sh`. Entrambi i profili hanno compilato ed eseguito `ciao-gui` dalle destinazioni dedicate `build/linux/native/cargo/debug/ciao-gui` e `build/linux/native/cargo/release/ciao-gui`; nei log runtime risultano creazione della finestra Slint, avvio e terminazione regolare del ciclo eventi e terminazione regolare dell'applicazione. In entrambi i casi `Esito Cargo: OK`. Le verifiche Web sono già completate: Web Debug con Trunk, asset in `build/linux/web/artifacts/dist`, server su `127.0.0.1:8080` e conferma dell'utente di apertura/navigazione/To Do; Web Release e destinazioni Cargo Native/Web già verificate. Non ripetere queste prove.
- **To Do — importazione senza conferma:** Linux Native Debug e Release verificati il 20 dicembre 2026. L'importazione procede senza conferma applicativa.
- **Native — XDG application ID:** Debug e Release verificati su Kubuntu il 20 dicembre 2026; log runtime con `Wayland/XDG application ID impostato: ciao-gui`. Icona e raggruppamento KDE verificati.
- **Native — logging runtime:** verificato su Kubuntu il 20 dicembre 2026. 38 test Rust PASS, controlli del cablaggio MessageBox/logger e test write/flush PASS; prova runtime con scrittura singola su file/stderr e fallback stderr. L'utente ha confermato anche la comparsa del MessageBox dopo la registrazione dell'errore.
- **Google Drive Web:** verificato su Kubuntu il 20 dicembre 2026: test backend 7/7, helper OAuth e controlli statici PASS; l'utente ha confermato OAuth reale, esportazione su Drive e successiva importazione.

#### VERIFICATO
- **`23 CONTROL - Controllo ambiente`: VERIFICATA** su Kubuntu il 21 dicembre 2026. Esito: 30 controlli OK, 0 avvisi, 0 errori. Verificati integrità dpkg/APT/systemd/journal, pacchetti richiesti e assenza di aggiornamenti APT per tali pacchetti; Android SDK, NDK r30, JDK 17, platform/build-tools 37, ADB, Emulator, AVD `Medium_Phone_API_37.0` e target Rust Android; Git, Rust 1.100.1, toolchain stable aggiornata, rustfmt, clippy, target WASM, workspace Cargo/Cargo.lock, Trunk 0.22.2 ed estensioni VS Code richieste. Controllo non distruttivo: nessuna installazione, modifica, riparazione o rimozione. Gradle 9.3.1 viene scaricato e verificato da `androidOS-run.sh` al primo avvio, quindi non è stato richiesto come prerequisito già presente.

**Decisioni che non costituiscono attività aperte**
- Le conferme applicative prima dell'importazione sono state rimosse per decisione. L'importazione senza conferma è verificata su Linux Native Debug e Release.
- Non introdurre una nuova conferma prima dell'esportazione: la conferma di sovrascrittura è stata rimossa intenzionalmente. Non va ripristinata né proposta come test da eseguire.


### Android

- **UI E2E Native Android (AVD):** **TESTATO E VERIFICATO il 21 dicembre 2026** sull'emulatore `Medium_Phone_API_37.0`. Eseguito il flusso interattivo completo tramite UI: navigazione Ciao/Indovinello/To Do e invio moduli; vittoria dell'Indovinello in 7 tentativi con verifica del messaggio e del conteggio; creazione di gruppo e attività; completamento e riapertura; persistenza dopo riavvio; eliminazione di attività e gruppo con verifica della persistenza. Esito riportato: `ESITO: UI E2E android superato`, `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`; successivamente l'utente ha confermato la verifica visiva/manuale. Non ripetere il test già superato.

- **Google Drive — rinnovo token dopo HTTP 401:** **TESTATO su Kubuntu il 21 dicembre 2026**. Eseguito `python3 scripts/test/test-suite.py --step android-cloud-auth`: 3 test Rust PASS, 0 FAIL; suite `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`, exit 0. Coperti invalidazione del token rifiutato, richiesta di un nuovo token, un solo retry, rifiuto del token rinnovato senza loop e mancata invalidazione per errori diversi da HTTP 401. Test deterministici, senza chiamate reali a Google Play Services. Resta da verificare il flusso Release reale su AVD con un token scaduto/rifiutato.
- **To Do — importazione senza conferma:** **VERIFICATO** su Android Native, secondo conferma dell'utente; non è stato necessario un test correttivo. Importazione senza dialogo intermedio considerata OK. Non introdurre conferme prima dell'esportazione.
- **Warning SDK XML:** **DA SISTEMARE — diagnosi ripresa su richiesta il 21 dicembre 2026**. Le build Debug e Release e le installazioni APK sono già riuscite; non ripeterle soltanto per questo warning. La diagnosi era stata sospesa su richiesta dell'utente, che il 21 dicembre 2026 ne ha chiesto esplicitamente la ripresa. Procedere con controlli mirati, senza richiedere report completi se non indispensabili.
- **Libreria nativa non strip-ata:** **DA SISTEMARE — diagnosi ripresa su richiesta il 21 dicembre 2026**. L'avviso non ha bloccato packaging o installazione. `llvm-strip` dell'NDK 30 funziona su una copia temporanea; il task Gradle diagnostico è risultato `NO-SOURCE`, quindi la causa resta irrisolta. L'utente ha chiesto di riprendere la diagnosi il 21 dicembre 2026. Non disabilitare controlli Gradle alla cieca.
- **Native — logging runtime Android:** **TESTATO su AVD il 21 dicembre 2026**. Dopo la build/installazione Debug su `Medium_Phone_API_37.0`, Logcat ha mostrato i messaggi INFO di avvio Ciao-GUI e inizializzazione finestra con tag `Ciao-GUI`, confermando il sink Android a runtime. I test host e i controlli statici del percorso `android_main` → logger comune → Logcat sono anch'essi PASS. Non ripetere la verifica del logger né le build/installazioni Debug/Release già completate. La prova su dispositivo USB reale e la verifica grafica/funzionale dell'interfaccia sono attività distinte.

### macOS

- **To Do — importazione senza conferma:** **DA VERIFICARE** su macOS Native. Provare importazione locale e Google Drive, sostituzione dell'archivio e assenza di regressioni nell'esportazione.
- **Google Drive Native — richiesta password:** identificare la risorsa/processo che provoca il prompt durante importazione/esportazione Cloud.
- **Web Debug — distribuzione Trunk incompleta e HTTP 404:** diagnosticare l'errore sul trasferimento degli elementi AppleDouble e l'assenza di `dist/index.html`; l'interazione con SMB è un'ipotesi supportata dal contesto, non una causa definitivamente provata.
- **Google Drive Web — backend locale:** lo script macOS non avvia il backend richiesto dal client sulla porta 8081; decidere e verificare il supporto.
- **Applicazione Web macOS — anomalia originaria:** raccogliere un sintomo riproducibile, ancora non descritto con precisione.
- **Compiler family detection:** approfondire il warning non bloccante osservato durante la build iOS su Mac, se necessario.
- **Launcher e task VS Code:** completare le verifiche pratiche residue, distinguendole dai controlli statici e dalle prove già riuscite.
- **Native — logging runtime macOS:** verificare l'adattatore e il flusso centralizzato degli errori (ordine prima del MessageBox, contesto, assenza di duplicazioni e gestione degli errori di scrittura/flush); le destinazioni dei log Debug/Release sono già verificate.
- **Native desktop — log di compilazione Cargo:** implementare e verificare la conservazione di stdout/stderr per Debug e Release in `build/macos/native/logs`, mantenendo l'output nel terminale.

### iOS

- **To Do — importazione senza conferma:** **DA VERIFICARE** su iOS Native. Provare importazione locale e Google Drive, sostituzione dell'archivio e assenza di regressioni nell'esportazione.
- **iOS Simulator Xcode:** raccogliere il sintomo preciso e diagnosticare il comportamento segnalato; la build su iPhone fisico riuscita non costituisce una verifica del simulatore.
- **Build iOS Release e artefatti:** completare le prove Release e verificare la produzione/conservazione di `.xcarchive`, `.ipa` e log nelle directory previste; la build Debug su iPhone fisico è già riuscita.
- **Native — logging runtime iOS:** verificare l'adattatore verso la console dispositivo/Xcode e il flusso centralizzato degli errori, inclusi contesto, ordine prima del MessageBox e assenza di duplicazioni.

### Windows

- **To Do — importazione senza conferma:** **DA VERIFICARE** su Windows Native. Provare importazione locale e Google Drive, sostituzione dell'archivio e assenza di regressioni nell'esportazione.
- **Helper OAuth Desktop — ACL:** diagnosticare l'errore `Set-Acl` relativo a `SeSecurityPrivilege` e verificare i permessi effettivi senza richiedere privilegi non necessari.
- **Repository su VirtioFS:** eseguire e registrare il test ancora mancante.
- **Web Debug — NativeCommandError:** chiarire la segnalazione PowerShell su stderr, completare la verifica funzionale nel browser e verificare separatamente Debug e Release.
- **Logging Web:** implementare e verificare su Windows la conservazione separata di stdout/stderr di Trunk per Debug e Release in `build/windows/web/logs`, mantenendo l'output nel terminale e il codice di uscita.
- **Native — logging runtime Windows:** verificare l'adattatore e il flusso centralizzato degli errori (ordine prima del MessageBox, contesto, assenza di duplicazioni e gestione degli errori di scrittura/flush); le destinazioni dei log Debug/Release sono già verificate.
- **Native desktop — log di compilazione Cargo:** implementare e verificare la conservazione di stdout/stderr per Debug e Release in `build/windows/native/logs`, mantenendo l'output nel terminale.
- **Launcher e task VS Code:** verificare a runtime le correzioni pubblicate, incluso l'uso effettivo di PowerShell 7.7.1.

### Web

- **To Do — importazione senza conferma:** **DA VERIFICARE** sul target Web. Provare importazione locale e Google Drive, sostituzione dell'archivio IndexedDB e download di esportazione invariato.
- **Dialoghi modali degli errori:** progettare e implementare un componente riutilizzabile per gli errori significativi, con accessibilità, focus e dettagli tecnici.
- **Google Drive Web:** completare il collaudo end-to-end su Linux e chiarire il supporto backend su macOS; Windows ha una verifica positiva limitata ai casi già documentati.
- **Pubblicazione GitHub Pages:** valutare hosting statico, backend remoto HTTPS, routing e configurazione OAuth.
- **Progressive Web App:** valutare manifest, service worker, caching, installazione, aggiornamento e comportamento offline.

### Criterio di utilizzo della classificazione

Questa sezione è un indice organizzativo preliminare, non sostituisce le descrizioni, le evidenze e i criteri di chiusura delle singole voci nel resto del documento. Durante la revisione le voci potranno essere accorpate, riclassificate o rimosse; prima di chiuderle occorre aggiornare anche la rispettiva sezione dettagliata. Le attività di valutazione (ad esempio GitHub Pages e PWA) sono mantenute distinte dai malfunzionamenti riproducibili.