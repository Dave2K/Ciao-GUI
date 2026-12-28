# Documentazione e cronologia

Regole documentali condivise tra i target di questa istanza per problemi, attività, decisioni, modifiche e verifiche. I prefissi ID, i percorsi e i nomi dei documenti qui indicati appartengono alla struttura concreta del progetto; non costituiscono uno standard universale da copiare senza adattamento.

## Timestamp

Formato obbligatorio: `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`, 24 ore.

Le voci operative riportano, quando pertinenti, **Creato** e **Ultimo aggiornamento**. La cronologia non è obbligatoria per ogni modifica: va mantenuta soltanto quando gli eventi servono a comprendere lo stato, una decisione, un problema o una regressione. Non inventare date originarie non ricostruibili.

## Informazioni da conservare

Mantenere nella fonte canonica:
- stato attuale, problema e prossimo passo per le attività aperte;
- decisioni approvate e motivazioni ancora rilevanti;
- soluzione e prove essenziali per problemi risolti, se utili a prevenire regressioni;
- baseline e risultati di test che servono a valutare la copertura o a prendere decisioni.

Non registrare ogni modifica a file, task o script come evento autonomo. Evitare output estesi, commit di routine, passaggi intermedi e verifiche procedurali concluse. Quando il lavoro è completato, consolidare soltanto il risultato utile e rimuovere la cronaca superata. Non eliminare evidenze necessarie a spiegare una regressione, una decisione o un problema ricorrente.

Non confondere correzione applicata, test superato e conferma manuale. Un esito vale soltanto per il target e lo scenario indicati.

## Identificativi

Prefissi per nuove voci:
- `GEN`: generale; `COM`: comune/trasversale.
- `LIN`: Linux; `WIN`: Windows; `MAC`: macOS.
- `AND`: Android; `IOS`: iOS; `WEB`: Web.

Gli ID già assegnati sono permanenti e non vengono rinominati durante la migrazione (compresi gli eventuali ID storici con prefisso `KUB`). Gli ID nuovi usano il prefisso dell'ambito e un progressivo, ad esempio `AND-001`. Non riutilizzare ID.

## Fonti canoniche dei trace

- **Trace generale unico:** `docs/generali/trace-generale.md`, riservato agli eventi conclusi che riguardano il progetto nel suo complesso.
- **Trace dedicati agli strumenti:** restano nella documentazione canonica dello strumento o nell'inventario dedicato, ad esempio `docs/comuni/stato-strumenti.md` per la conversione degli strumenti Python.
- **Evidenze per target:** restano nei documenti `docs/targets/{target}/testing.md` e nei registri del problema/attività del target. Non duplicarle nel trace generale.
- `docs/generali/stato-progetto.md` è una fotografia sintetica dello stato, non un registro cronologico.
- `docs/assistente/registro-operativo.md` è un archivio storico di baseline, non un trace operativo corrente.

Non creare altri registri generali paralleli. Gli indici devono rimandare alla fonte canonica senza copiarne il contenuto.

## Chiusura e consolidamento

Quando un'attività viene completata, mantenere lo stato finale, la soluzione e le prove essenziali nella fonte canonica. Rimuovere i dettagli operativi conclusi che non aggiungono valore. Trasferire altrove soltanto gli eventi storici che servono davvero a ricostruire decisioni, regressioni o problemi ancora rilevanti.

## Isolamento e nomi dei documenti

Consultare `generali/`, `comuni/` e soltanto `targets/{target}/` del target attivo. Non caricare automaticamente cronologie o risultati degli altri target. Un test eseguito su un target non certifica gli altri. Per un'attività trasversale, registrare separatamente gli esiti di ogni target coinvolto e collegarli con un riferimento comune.

I file omologhi mantengono lo stesso nome nei diversi target (ad esempio `ambiente.md`, `toolchain.md`, `build.md`, `testing.md`, `problemi.md`, `cronologia.md`) quando l'argomento è pertinente. Non creare file vuoti per uniformità. Ogni informazione ha una sola fonte canonica; gli altri documenti contengono soltanto collegamenti.

**Ultimo aggiornamento:** 2026-12-26 (Europe/Rome) — definita la separazione tra trace generale unico, trace dedicati e archivio storico.
