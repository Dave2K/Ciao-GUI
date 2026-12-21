# Problemi aperti

Registro canonico delle sole attività ancora utili. **Massimo indicativo: 50 voci**; non conservare qui cronologie, test conclusi o diagnosi superate. Le prove chiuse si archiviano in [Cronologia incidenti e correzioni](incident-history.md). La gestione delle date e delle cronologie segue lo [standard di tracciabilità](documentation-lifecycle.md).

## Standard

Ogni voce contiene: **creato**, **ultimo aggiornamento**, **stato**, **target**, **gravità/priorità**, **prossimo passo**. "Creato" indica quando l'utente ha segnalato il problema o dato il comando iniziale; "ultimo aggiornamento" cambia a ogni correzione significativa o cambio di stato. Per le voci storiche prive di evidenza usare "non registrato", senza stimare date.

Stati ammessi:
- **DA SISTEMARE**: correzione necessaria.
- **DA VERIFICARE**: manca una prova sufficiente; il difetto non è ancora confermato.
- **TESTATO**: test pertinente superato; manca la conferma manuale richiesta.
- **TESTATO E VERIFICATO**: test e conferma manuale completati.
- **SOSPESO**: non riprendere senza una nuova indicazione.

Gravità: S1 critica, S2 alta, S3 media, S4 bassa. Priorità: P1 immediata, P2 alta, P3 normale, P4 differibile. Ordinare prima per gravità, poi per priorità. Non creare voci per attività future generiche: usare la roadmap.

## Attività aperte

| ID | Problema | Creato | Ultimo aggiornamento | Stato | Target | S/P | Prossimo passo |
|---|---|---|---|---|---|---|---|
| K01 | Google Drive Android: bridge AuthorizationClient e rinnovo HTTP 401 | non registrato | non registrato | DA SISTEMARE | Android | S2/P2 | Eseguire i test JVM aggiunti; completare i casi Activity/PendingIntent, annullamento, errori Task e retry 401. Nessun token reale. |
| K02 | Google Drive Native macOS richiede la password di sistema | non registrato | non registrato | DA SISTEMARE | macOS | S3/P2 | Acquisire il testo completo del prompt e identificare la risorsa/processo; verificare separatamente Keychain e OAuth. Non salvare token in chiaro. |
| K03 | Helper OAuth Desktop Windows: errore ACL | non registrato | non registrato | DA SISTEMARE | Windows | S3/P2 | Ripetere il collaudo ACL con privilegi adeguati e verificare permessi effettivi. |
| K04 | Gestione Native degli errori e logging non verificata end-to-end | non registrato | non registrato | TESTATO | Linux, Android; estensione agli altri target | S3/P2 | Confermare visivamente il MessageBox su Kubuntu e provare un guasto filesystem controllato; poi verificare gli altri target. I test già superati non vanno ripetuti. |
| K05 | To Do: scrollbar non raggiunge sempre il fine corsa | non registrato | non registrato | DA SISTEMARE | Native/Web, target da riprodurre | S3/P2 | Riprodurre il difetto con gruppi e attività numerosi; verificare separatamente ogni target interessato. |
| K06 | Google Drive Web non avviato dallo script macOS | non registrato | non registrato | DA SISTEMARE | macOS/Web | S3/P2 | Integrare l'avvio del backend locale nello script macOS e provare OAuth/import/export. |
| K07 | Google Drive iOS: flusso end-to-end non collaudato | non registrato | non registrato | DA VERIFICARE | iOS | S2/P2 | Eseguire build e prova Cloud su iPhone con configurazione OAuth valida. |
| K08 | Dialoghi modali per errori Web assenti | non registrato | non registrato | DA SISTEMARE | Web | S3/P3 | Definire e implementare un dialogo accessibile per gli errori applicativi; aggiungere test. |
| K09 | Tastiera e focus non uniformi | non registrato | non registrato | DA VERIFICARE | Native/Web | S3/P3 | Verificare Tab/Shift+Tab, Invio/Spazio, Esc, focus iniziale e ripristino nelle modali. |
| K10 | Layout responsive Native incompleto | non registrato | non registrato | DA VERIFICARE | Windows, macOS, Android, iOS, Linux | S3/P3 | Completare la matrice di dimensioni/orientamenti e registrare i target realmente provati. |
| K11 | Importazione To Do senza conferma non verificata su tutti i target | non registrato | non registrato | DA VERIFICARE | Windows, macOS, Android, iOS, Web | S3/P3 | Verificare selezione file, sostituzione archivio e import Google Drive; Linux è già stato confermato. |
| K12 | Simulatore iOS: comportamento problematico | non registrato | non registrato | DA VERIFICARE | macOS/iOS Simulator | S3/P3 | Raccogliere sintomo riproducibile e log Xcode; non confondere con la build su iPhone reale. |
| K13 | Warning Android SDK XML versione 4 | non registrato | non registrato | DA SISTEMARE | Android | S4/P4 | Diagnosi differibile; non deve rallentare i test automatici Windows, macOS e iOS né richiedere nuove build già superate. |

## Regole

- Aggiornare data/ora dell'ultima modifica quando cambia lo stato o viene applicata una correzione significativa.
- Per ogni voce aperta mantenere gli eventi in [Cronologia attività](activity-history.md), senza duplicare qui la sequenza.
- Rimuovere le voci chiuse dopo aver consolidato soluzione ed evidenze nella documentazione canonica e trasferito la cronologia in [Cronologia incidenti e correzioni](incident-history.md).
- Non registrare qui output completi, commit di vecchie correzioni o test già superati.
- Una modifica pubblicata non equivale a un test; indicare solo esiti realmente osservati.
