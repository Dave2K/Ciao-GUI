# Riprendere Ciao-GUI da zero

Questa pagina è la procedura di ingresso per ogni nuova sessione o nuovo collaboratore. Ciao-GUI è il **Progetto ZERO**, quindi le decisioni e gli apprendimenti devono essere riutilizzabili nei progetti futuri.

## 1. Prima di toccare il codice

1. Leggere il [README principale](../README.md), questo documento e l'[indice documentazione](README.md).
2. Leggere le pagine specifiche dell'attività: [architettura](architecture.md), [setup](setup/README.md), [CI locale](testing/local-ci.md), [decisioni](decisions/README.md) e [problemi noti](troubleshooting/README.md).
3. Verificare lo stato effettivo del checkout: branch, commit, modifiche locali, upstream e directory di build. Non presumere che il checkout sia aggiornato.
4. Verificare su GitHub lo stato corrente della PR, il branch base e il diff. Gli SHA riportati in documenti storici sono riferimenti, non lo stato corrente.
5. Leggere il diff prima di proporre modifiche. Non riscrivere o semplificare codice senza comprenderne i contratti e i test.

## 2. Regole operative

- Non modificare `main`, non integrare PR e non creare release/tag senza approvazione esplicita.
- Usare SMB per repository e build root condivisi.
- Non proporre né utilizzare VirtIOFS: è stato disabilitato dopo problemi con accessi concorrenti a più file.
- Usare una sola radice `Ciao-GUI-build`, sorella del repository, con directory distinte per target.
- Non eseguire build concorrenti nella stessa sottodirectory target.
- Non eseguire `cargo clean`, cancellare cache o eliminare output senza una diagnosi precisa.
- Non assumere che un target sia disponibile solo perché il codice è condiviso: toolchain, SDK, firma e runtime sono specifici.
- Non dichiarare una verifica superata se non è stata eseguita.

## 3. Ciclo di lavoro raccomandato

1. Definire obiettivo, confini e criteri di accettazione.
2. Ispezionare implementazione, test, task, script e documentazione esistenti.
3. Proporre la modifica minima coerente con l'architettura.
4. Implementare e aggiornare test/documentazione.
5. Eseguire i controlli locali pertinenti, poi la [matrice CI locale](testing/local-ci.md).
6. Registrare esiti, ambiente, versioni e limiti rimasti.
7. Rivedere il diff completo e verificare che nessun file estraneo sia stato modificato.
8. Chiedere approvazione prima di modificare `main` o integrare una PR.

## 4. Come registrare un problema

Usare la struttura della pagina [Problemi noti](troubleshooting/README.md):

- **ID/titolo e data**
- **Ambiente e versioni**
- **Sintomo riproducibile**
- **Diagnosi:** separare fatti e ipotesi
- **Tentativi:** indicare quelli inefficaci per non ripeterli
- **Workaround/soluzione**
- **Stato:** aperto, workaround, risolto, da verificare
- **Verifica di chiusura**

## 5. Cosa significa “verificato”

- `cargo test` verde non prova che l'interfaccia funzioni.
- Una build Release non prova il corretto avvio o l'interazione.
- Un target compilato su un sistema non certifica gli altri sistemi.
- Il debug che raggiunge un breakpoint non prova che l'ispezione delle variabili funzioni.
- Una procedura documentata ma mai eseguita deve essere marcata **non verificata**.

La documentazione deve essere aggiornata con il risultato reale, non con quello atteso.
