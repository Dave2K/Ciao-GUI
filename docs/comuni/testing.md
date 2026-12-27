# Regole comuni di testing

Questa guida definisce il metodo e i criteri comuni. I comandi e gli esiti di ciascuna piattaforma sono nei documenti `testing.md` del relativo target.

## Principi

- Scegliere prima il target applicativo, poi l'host compatibile.
- Usare `--step <nome>` per una verifica circoscritta; `--target <nome>` esegue l'intero gruppo del target e può ripetere prove già superate.
- I test dei crate condivisi non certificano la UI o il runtime di ogni piattaforma.
- Un PASS vale soltanto per host, target, ambiente, versione e scenario effettivamente provati.
- Non ripetere prove già verificate senza una modifica pertinente.
- Registrare test automatici, build, avvio e conferme manuali come eventi distinti.
- I report sono separati per host sotto `build/<host>/test-reports/`.

## Stati

Per una voce nel registro problemi usare:
- **DA SISTEMARE:** correzione necessaria.
- **DA VERIFICARE:** mancano prove sufficienti; il difetto non è confermato.
- **TESTATO:** test pertinente superato; manca una conferma manuale richiesta.
- **TESTATO E VERIFICATO:** test e conferma manuale completati sul target.
- **SOSPESO:** non riprendere senza nuova indicazione.

**VERIFICATO** è un esito di controllo, non uno stato di problema: significa che il controllo non ha rilevato anomalie e non è stata necessaria una correzione. Non sostituisce TESTATO E VERIFICATO.

## Suite e messaggistica

La suite locale è `scripts/test/test-suite.py`. La modalità predefinita è **essenziale**: all'avvio di ogni step mostra timestamp, un punto e il nome del controllo; alla fine mostra il timestamp senza un secondo punto e la riga di esito (`[PASS]`, `[FAIL]`, `[BLOCKED]`, `[SKIP]`). stdout e stderr dei processi figli vengono inoltrati in tempo reale, riga per riga, e conservati nei log. Per `FAIL` e `BLOCKED` viene mostrata anche una motivazione diagnostica sintetica.

Per aggiungere intestazioni e dettagli dei comandi usare `--verbose`, per esempio `python3 scripts/test/test-suite.py --step native-tests --verbose` oppure `python3 scripts/test/test-suite.py --target linux-desktop --verbose`. stdout e stderr dei processi figli sono già mostrati in tempo reale anche in modalità essenziale. I task VS Code usano la modalità essenziale; per una diagnosi più strutturata si rilancia lo stesso step aggiungendo `--verbose`.

Entrambe le modalità eseguono gli stessi controlli e producono gli stessi codici di uscita e report JSON. stdout e stderr vengono acquisiti separatamente, inoltrati al terminale riga per riga e conservati nei file `.log` sotto `build/<host>/test-reports/`. `--verbose` aggiunge intestazioni e dettagli di comando, senza riprodurre una seconda volta l'output dei figli. I timeout interrompono il processo figlio e conservano l'output già ricevuto.

I comandi per host/target sono riportati nelle guide specifiche. I comandi aggregati `--target` eseguono tutti gli step previsti; gli step singoli evitano prove non pertinenti.

Il target trasversale `python-unit-tests` esegue tutti i gruppi di test unitari Python censiti, inclusi quelli relativi a Windows e macOS che usano dipendenze simulate. Non esegue build, UI E2E, test con dispositivi, account o servizi esterni. Questi scenari restano nei target/step specifici dell'host e non sono sostituiti dalla discovery unitaria.

## Registrazione obbligatoria

Per ogni esecuzione annotare:
- target e host;
- comando/task eseguita;
- data e ora, fuso Europe/Rome;
- commit testato;
- OS/toolchain, profilo Debug/Release, AVD/browser e dispositivo quando pertinenti;
- esito PASS/FAIL/BLOCKED;
- percorso del report o altra evidenza.

Non dichiarare un test superato senza output o altra evidenza. Non trasferire un PASS da un target a un altro.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — criteri comuni estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-27 — documentato l'inoltro in tempo reale di stdout/stderr della suite.
