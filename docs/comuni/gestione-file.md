# Gestione dei file

Il repository Git coincide con la root `Ciao-GUI`; non esiste un repository annidato in `sources/`. La struttura dei sorgenti è descritta in [Architettura](../generali/architettura.md) e [Moduli](../generali/moduli.md). Le root dei cloni locali sono registrate esclusivamente in [Workspace e sincronizzazione Git](workspace-e-sincronizzazione.md).

## Regole

- Modificare i sorgenti nella loro posizione canonica; evitare copie parallele.
- Conservare i file `._*` (AppleDouble) se presenti: non cancellarli automaticamente.
- Usare terminatori di riga coerenti con il file e non convertire in massa file non interessati.
- Gli script devono usare percorsi relativi alla root del repository, non percorsi assoluti specifici dell'utente.
- Dati personali, credenziali, chiavi, profili, backup e dischi VM non appartengono al repository.
- La directory `build/` è locale e ignorata da Git: vedere [Artefatti build](artefatti-build.md).
- Le cache e i file bytecode Python non devono essere versionati: il `.gitignore` nella root esclude `__pycache__/` a qualsiasi livello e i file `*.py[cod]`. La regola si applica a tutti i cloni e a tutti i workspace del repository.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).
