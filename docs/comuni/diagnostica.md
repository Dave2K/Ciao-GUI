# Diagnostica

Prima di intervenire su un problema raccogliere evidenze riproducibili. Il problema e la cronologia restano nel registro canonico del target; questa guida definisce soltanto i dati minimi da acquisire.

## Dati da raccogliere

- host e target (ad esempio Kubuntu → Android);
- versione OS, toolchain, SDK e runtime;
- branch e commit;
- profilo Debug/Release;
- comando o task eseguita;
- passaggi minimi per riprodurre;
- output completo e codice di uscita;
- log pertinenti, con segreti e dati personali rimossi;
- frequenza e condizioni del problema;
- differenza rispetto al comportamento atteso.

## Regole

- Separare sintomo osservato, diagnosi dimostrata e ipotesi.
- Non cancellare log prima di averli acquisiti.
- Per errori Native usare i log della directory locale `build/` e i log applicativi del target.
- Per Google Drive distinguere configurazione credenziali, avvio backend, OAuth, HTTP e file remoto.
- Dopo una correzione, ripetere il test più piccolo che riproduceva il problema e registrare il risultato.
- Aggiornare il documento del target interessato; non aggiungere problemi specifici in questa pagina.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).