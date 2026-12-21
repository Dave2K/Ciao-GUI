# Tracciabilità delle attività e delle modifiche

Standard operativo generale per problemi, richieste, attività, decisioni e modifiche di Ciao-GUI.

## Timestamp obbligatori

Ogni elemento operativo deve riportare:

- **Creato:** data e ora della segnalazione o del comando iniziale dell'utente.
- **Ultimo aggiornamento:** data e ora dell'ultima correzione significativa o del cambio di stato.

Formato: `AAAA-MM-GG HH:MM`, fuso orario `Europe/Rome` (ora locale italiana, con gestione dell'ora legale).

La data di creazione non è la data in cui l'assistente trascrive la richiesta nel documento: è il momento in cui l'utente l'ha formulata. Se il timestamp storico non è ricavabile da una fonte attendibile, scrivere **non registrato**. Non ricostruire né inventare orari.

## Cronologia mentre l'attività è aperta

Mantenere una sequenza sintetica degli eventi in [Cronologia attività](activity-history.md), collegando ogni evento all'ID del problema o dell'attività. Registrare quando pertinente:

1. richiesta/comando o segnalazione dell'utente;
2. diagnosi, distinguendo fatti e ipotesi;
3. modifica o correzione applicata, con file e commit;
4. test eseguito, comando e risultato osservato;
5. verifica o conferma manuale dell'utente;
6. cambio di stato e prossimo passo.

Ogni evento ha il proprio timestamp. Non confondere una modifica applicata con un test superato, né un test superato con una conferma manuale.

## Chiusura e consolidamento

Quando un'attività è conclusa:

1. verificare la correzione e raccogliere le evidenze disponibili;
2. aggiornare il documento canonico del tema con stato finale, soluzione e prove essenziali;
3. trasferire la cronologia dell'attività in [Cronologia incidenti e correzioni](incident-history.md), mantenendo gli eventi e i timestamp utili;
4. rimuovere l'elemento dal registro delle attività aperte.

La documentazione corrente deve restare sintetica; la cronologia archiviata conserva la tracciabilità senza duplicare la guida tecnica.

## Ambito

Applicare questo standard a problemi, attività, decisioni, modifiche a codice/script/configurazioni e verifiche. Non aggiungere timestamp a ogni paragrafo descrittivo o a contenuti statici che non rappresentano un evento operativo.
