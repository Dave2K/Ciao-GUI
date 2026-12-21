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

## Suite

La suite locale è `scripts/test/test-suite.py`. I comandi per host/target sono riportati nelle guide specifiche. I comandi aggregati `--target` eseguono tutti gli step previsti; gli step singoli evitano prove non pertinenti.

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
- **Ultimo aggiornamento:** 2026-12-21 17:14.
