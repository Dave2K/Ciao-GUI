# Documentazione e cronologia

Standard comune per problemi, attività, decisioni, modifiche e verifiche.

## Timestamp

Formato obbligatorio: `AAAA-MM-GG HH:MM`, fuso `Europe/Rome`, 24 ore.

Ogni voce operativa riporta:
- **Creato:** quando l'utente ha formulato la richiesta o segnalato il problema, se ricostruibile.
- **Ultimo aggiornamento:** ultima modifica significativa o cambio di stato.
- **Cronologia:** eventi significativi, con data/ora, autore, azione ed esito.

Se la data originaria non è ricostruibile, non inventarla. Quando si modifica una voce storica priva di timestamp, registrare il momento corrente come **Cronologia introdotta** e come **Ultimo aggiornamento**. Esempio: `Creato: non ricostruibile; Cronologia introdotta: 2026-12-21 17:14`. Il timestamp introdotto documenta la registrazione, non l'evento originario.

## Eventi da registrare

Mentre una voce è aperta, aggiungere in ordine cronologico gli eventi significativi:
1. richiesta o segnalazione dell'utente;
2. diagnosi, distinguendo fatti e ipotesi;
3. modifica applicata, con file e commit;
4. test realmente eseguito, comando e risultato;
5. verifica o conferma manuale dell'utente;
6. cambio di stato e prossimo passo.

Non confondere correzione applicata, test superato e conferma manuale. Un esito vale soltanto per il target e lo scenario indicati.

## Identificativi

Prefissi per nuove voci:
- `GEN`: generale; `COM`: comune/trasversale.
- `KUB`: Kubuntu/Linux; `WIN`: Windows; `MAC`: macOS.
- `AND`: Android; `IOS`: iOS; `WEB`: Web.

Gli ID già assegnati sono permanenti e non vengono rinominati durante la migrazione (ad esempio `K01`–`K13`). Gli ID nuovi usano il prefisso dell'ambito e un progressivo, ad esempio `AND-001`. Non riutilizzare ID.

## Chiusura e consolidamento

Finché la voce è aperta, mantenere la cronologia completa degli eventi significativi. Quando l'utente chiede di consolidare, accorpare o eliminare la cronologia:
- mantenere nel documento operativo stato finale, soluzione e prove essenziali;
- trasferire nello storico gli eventi che servono a ricostruire il lavoro;
- eliminare i dettagli intermedi ridondanti solo secondo l'indicazione ricevuta.

Non eliminare o comprimere autonomamente la cronologia di una voce ancora aperta.

## Isolamento dei target

Consultare `generali/`, `comuni/` e soltanto il target attivo. Un test eseguito su un target non certifica gli altri. Per un'attività trasversale, registrare separatamente gli esiti di ogni target coinvolto e collegarli con un riferimento comune.

**Cronologia introdotta:** 2026-12-21 17:14 (Europe/Rome).
