# Roadmap e obiettivi futuri

**Scopo:** offrire una vista sintetica delle direzioni di lavoro conosciute. La roadmap non sostituisce il registro operativo: per sintomi, criteri di chiusura e verifiche da eseguire, la fonte canonica è [Problemi noti e debito tecnico](operations/known-issues.md).

Le priorità qui riportate sono un ordinamento indicativo ricavato dalle attività già registrate, non una promessa di rilascio o una scadenza.

## Stato attuale del progetto

Ciao-GUI è una applicazione multipiattaforma con interfaccia Native Slint e interfaccia Web Leptos/WASM. Le funzionalità di dominio Ciao, Indovinello e To Do sono condivise nei crate Rust. La persistenza locale è distinta per installazione Native e origine Web; Google Drive fornisce un trasferimento manuale del backup, non una sincronizzazione automatica.

La prima tranche del layout responsive Native, l'icona desktop comune e il miglioramento del dimensionamento dei MessageBox sono integrati in main. Le verifiche grafiche del MessageBox risultano completate sui cinque target Native. Le integrazioni Google Drive e le verifiche responsive hanno ancora differenze di copertura tra piattaforme: consultare le rispettive guide e il registro problemi. La regressione della scrollbar To Do su iPhone con due o più gruppi è stata corretta nella PR #15, integrata in `main` e provata manualmente dall'utente.

## Priorità operative successive

| Priorità indicativa | Area | Obiettivo | Riferimento canonico |
|---|---|---|---|
| Alta | Gestione errori Native | Completare il percorso centralizzato di segnalazione degli errori e il logging, eliminando le registrazioni duplicate | [DA SISTEMARE](operations/known-issues.md) |
| Alta | Google Drive macOS | Identificare e risolvere il prompt del Portachiavi durante Import/Export Cloud | [DA SISTEMARE](operations/known-issues.md) |
| Alta | OAuth Windows Desktop | Rendere stabile e verificabile l'applicazione delle ACL nell'helper | [DA SISTEMARE](operations/known-issues.md) |
| Alta | Google Drive Web Linux | Completare build, collegamento OAuth, importazione ed esportazione su Kubuntu | [DA SISTEMARE](operations/known-issues.md) |
| Media | Google Drive Android/iOS | Completare la copertura del rinnovo token Android e il flusso end-to-end iOS | [DA SISTEMARE](operations/known-issues.md) e [guida Google Drive](development/google-drive-proof-of-concept.md) |
| Media | UI Web | Progettare e realizzare dialoghi modali riutilizzabili per errori significativi | [DA SISTEMARE](operations/known-issues.md) |
| Media | Responsive Native | Completare verifiche e correzioni su Linux, Windows, macOS e Android; verificare resize, dialoghi, safe area e tastiera virtuale | [DA SISTEMARE](operations/known-issues.md) |
| Media | Tastiera e accessibilità | Definire e verificare focus, navigazione e semantica dei controlli Native/Web | [DA SISTEMARE](operations/known-issues.md) |


## Obiettivi di prodotto e valutazioni future

Queste iniziative sono idee o valutazioni già annotate nel repository. Non sono funzionalità implementate né decisioni tecniche definitive.

### Opzioni e impostazioni applicative

Valutare una schermata generale Opzioni/Impostazioni per preferenze applicative e configurazione del logging. L'idea già registrata include abilitazione/disabilitazione, file distinti per sessione, conservazione e rotazione dei file precedenti. Il comportamento dovrà essere progettato prima di modificare il logger attuale.

### Progressive Web App

Valutare la trasformazione della UI Web in PWA: manifest, icone, service worker, caching, comportamento offline, installazione e aggiornamenti. L'eventuale offline mode deve distinguere le funzioni locali da quelle che richiedono backend o Google Drive.

### Pubblicazione Web

Valutare GitHub Pages per il solo frontend statico. Il backend Google Drive attuale ascolta su loopback: non è utilizzabile da un frontend pubblico. La pubblicazione richiede quindi un backend remoto HTTPS, protezione delle credenziali, CORS/origini OAuth coerenti, routing e percorso base. Non pubblicare il Client Secret nel frontend.

### Cloud Browser e provider aggiuntivi

La prova Google Drive attuale è limitata a un singolo archivio JSON gestito nella root del Drive. Dopo il completamento dei flussi OAuth/trasferimento e la stabilizzazione delle integrazioni, valutare un Cloud Browser e un'interfaccia comune per più provider. Non anticipare la navigazione del Drive, il supporto multi-provider o la sincronizzazione automatica come funzionalità già disponibili.

## Obiettivi di qualità e manutenzione

- Mantenere README, guide architetturali, script e manifest allineati.
- Aggiornare il registro problemi quando emerge un comportamento non verificato o una regressione.
- Registrare incidenti e correzioni con evidenze e PR.
- Mantenere la separazione tra sorgenti e directory build esterna per host.
- Non dichiarare una piattaforma supportata o verificata sulla sola base della compilazione.
- Valutare in futuro una CI multipiattaforma: al momento non esiste una pipeline GitHub Actions nel repository.

## Come aggiornare la roadmap

Quando un obiettivo viene implementato, non rimuoverlo semplicemente: aggiornare lo stato con PR/commit e prova effettuata. Quando diventa un problema operativo concreto, registrarne sintomo e verifiche in operations/known-issues.md. Mantenere una sola fonte canonica per i dettagli e usare questa roadmap come riepilogo.
