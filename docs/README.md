# Documentazione Ciao-GUI

Questa directory raccoglie la documentazione tecnica e operativa del progetto. L'obiettivo è rendere il repository comprensibile e manutenibile anche senza accesso alle conversazioni precedenti.

Il [README principale](../README.md) presenta l'applicazione e i suoi componenti. Questo file è l'indice della documentazione specialistica.

## Documenti disponibili

| Documento | Ambito | Stato |
|---|---|---|
| [Stato del progetto e roadmap](project-status.md) | Fotografia del progetto, funzionalità, copertura per piattaforma, attività da sistemare e obiettivi futuri | Sintesi del progetto; per le attività aperte consultare il registro canonico |

### Architettura

| Documento | Ambito | Stato |
|---|---|---|
| [Panoramica architetturale](architecture/overview.md) | Livelli, applicazioni, flussi, persistenza e confini | Verificata sul codice |
| [Workspace Cargo e dipendenze](architecture/workspace.md) | Membri Cargo, package, dipendenze interne e patch locale Android | Verificata sui manifest |
| [Moduli e responsabilità](architecture/modules.md) | Mappa dei moduli Rust e dei componenti UI | Verificata sulla struttura e sui sorgenti |

### Sviluppo e manutenzione

| Documento | Ambito | Stato |
|---|---|---|
| [Ripristino completo dell'ambiente](development/recovery-from-zero.md) | Runbook per host, VM, cloni Git locali, toolchain, build, verifiche e dati | Procedura ricavata da script e configurazioni; non collaudata da zero su tutte le macchine |
| [Toolchain e dipendenze](development/toolchains.md) | Rust, Slint, Leptos, Trunk, SDK/NDK/JDK, Xcode e requisiti per host | Verifica documentale; test reali ancora da eseguire |
| [Gestione dei file](development/file-management.md) | Tre cloni locali, directory build e sincronizzazione Git | Documentato |
| [Artefatti di build](development/build-artifacts.md) | Directory Cargo, Trunk, Android e Xcode separate per host | Documentato |
| [Script del repository](development/scripts.md) | Script Native, Web, Android, iOS, controllo ambiente e helper OAuth Desktop/Web | Helper Desktop Linux verificato su Kubuntu (30 PASS); helper Desktop Windows con verifica ACL aperta; helper Web Windows eseguito; flussi funzionali distinti per piattaforma |
| [Ambienti di sviluppo](development/environments.md) | Ruolo dei tre host, repository locali indipendenti e sincronizzazione Git | Configurazione documentata; sincronizzazione Git da verificare separatamente su ciascun host |
| [Struttura canonica del progetto](development/project-layout.md) | Gerarchia di sources, build e workspace VS Code | Nuova struttura di riferimento |
| [Visual Studio Code](development/vscode.md) | Estensioni, cache rust-analyzer, task, launch e debug | Configurazioni verificate nei file versionati; esecuzione reale non verificata |
| [Prima integrazione Google Drive](development/google-drive-proof-of-concept.md) | Importazione/esportazione To Do tramite un singolo JSON nella root di Drive; OAuth Native, Android e Web | Web Windows verificato; Web Kubuntu verificato per il flusso OAuth/export/import provato il 20 dicembre 2026; backend Web non avviato dallo script macOS; prompt Portachiavi macOS aperto; OAuth iOS end-to-end da verificare |
| [Traduzioni dei widget Slint](development/slint-translations.md) | Localizzazione italiana dei menu contestuali dei widget standard, con traduzioni incorporate | Implementazione introdotta; test visivo Windows da completare |
| [Build e avvio](development/build-and-run.md) | Procedure Native desktop, Web, Android e iOS; profili, destinazioni e output | Procedure descritte dal codice degli script; prove multipiattaforma non certificate |
| [Test e verifiche locali](development/testing.md) | Test presenti, controlli Cargo, verifiche manuali e matrice piattaforme | Test e task inventariati; inventario dei test e delle verifiche; gli esiti per target sono nel registro operativo |
| [Layout responsive multi-target](development/responsive-layout.md) | Breakpoint, composizione e stato responsive Native/Web | Prima tranche integrata tramite PR #11; matrice multipiattaforma ancora da completare |

I documenti distinguono la verifica statica del codice dalle prove operative sui sistemi. La presenza di una guida non significa che la procedura sia stata provata su tutte le piattaforme.

### Backup, problemi noti e continuità

| Documento | Ambito | Stato |
|---|---|---|
| [Backup e recupero dei dati locali](operations/backup-and-recovery.md) | Dati To Do, sorgenti non committati, VM, chiavi e impostazioni da salvare prima della formattazione | Inventario documentato; ripristino completo non collaudato |
| [Problemi noti e debito tecnico](operations/known-issues.md) | Problemi aperti, sintomi osservati, priorità e verifiche future | Registro operativo corrente; attività aperte, verifiche concluse ed evidenze |

## Documenti di sintesi e copertura per area

| Documento | Ambito | Stato |
|---|---|---|
| [Stato del progetto](project-status.md) | Fotografia generale, copertura, problemi prioritari e vincoli operativi | Sintesi da mantenere allineata al branch operativo; attività aperte in known-issues.md |
| [Panoramica applicativa](application/README.md) | Funzionalità Ciao, Indovinello e To Do, dati, persistenza, localizzazione e UI | Ricostruita da codice e documenti correnti |
| [Guida alle piattaforme](platforms/README.md) | Host e target Linux, Windows, macOS, Android, iOS e Web | Mappa operativa; procedure dettagliate nelle guide di sviluppo |

### Decisioni, manutenzione e obiettivi

| Documento | Ambito | Stato |
|---|---|---|
| [Problemi noti e debito tecnico](operations/known-issues.md) | Registro canonico delle attività aperte, sintomi ed evidenze | Fonte unica per DA SISTEMARE |
| [Roadmap e obiettivi futuri](roadmap.md) | Obiettivi di prodotto e manutenzione non ancora implementati | Sintesi; non sostituisce le attività operative |
| [Registro delle decisioni](decisions/decisions.md) | Decisioni architetturali e operative correnti con evidenze | Ricostruito da codice e guide; non attribuisce motivazioni non documentate |
| [Cronologia del progetto e delle correzioni](operations/incident-history.md) | Tappe e correzioni con PR effettivamente integrate | Basata sulla cronologia GitHub disponibile |
| [Troubleshooting](operations/troubleshooting.md) | Raccolta iniziale della diagnostica, log e rinvii alle procedure | Procedura di triage; non sostituisce il registro problemi |

## Limiti della ricostruzione

Questa documentazione mira a rendere il repository comprensibile senza dipendere dalle chat. Non è però una trascrizione integrale delle conversazioni: le decisioni non rintracciabili nel codice, nei commit, nelle PR o nel contesto disponibile non possono essere certificate come recuperate. Le procedure descritte come non verificate restano tali finché non viene registrata una prova pratica.

## Principi di manutenzione

- **Descrivere lo stato reale:** verificare codice, manifest, script, task e configurazioni prima di scrivere una procedura.
- **Separare fatti e ipotesi:** usare esplicitamente le etichette *verificato*, *osservato*, *ipotesi*, *pianificato* e *non verificato*.
- **Registrare il contesto operativo:** indicare sistema, percorso, comando, profilo, target e prerequisiti quando influenzano il risultato.
- **Non nascondere le limitazioni:** una build riuscita su una piattaforma non prova il funzionamento sulle altre.
- **Documentare le cause con evidenze:** non trasformare una correlazione o un sospetto in una causa certa.
- **Aggiornare insieme al codice:** modifiche a moduli, API, dipendenze, task, script, directory, dati o flussi applicativi richiedono l'aggiornamento delle guide interessate.
- **Evitare duplicazioni:** il README principale offre la panoramica; ogni guida specialistica ha un ambito preciso e rimanda agli argomenti correlati.

## Manutenzione dell'indice

Aggiornare questo indice quando vengono aggiunti, spostati o rimossi documenti. Mantenere `project-status.md` come sintesi generale, `known-issues.md` come unica fonte operativa delle attività aperte e `roadmap.md` come riepilogo degli obiettivi futuri. Le guide specialistiche devono documentare la procedura e il suo reale stato di verifica senza duplicare i registri.
