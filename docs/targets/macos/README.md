# Target macOS

**ID nuovi:** `MAC-###`  
**Host:** VM macOS. **Destinazioni:** Native macOS desktop, host di build iOS e Web.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)
- [Cronologia](cronologia.md)

## Fase corrente — allineamento e verifica macOS

**Stato: APERTO.** La fase non consiste soltanto nel convertire in Python gli script Bash specifici di macOS. Comprende tre filoni coordinati:

1. **Conversione degli script macOS/iOS:** procedere uno script alla volta, usando il Bash come riferimento comportamentale, scrivendo o aggiornando prima i test e verificando poi l'implementazione Python. Mantenere distinti i comportamenti specifici del sistema operativo.
2. **Compatibilità del Python già presente su Linux:** censire gli strumenti, i moduli condivisi, i runner e gli script Python nati o già utilizzati nel flusso Linux che servono anche al workspace macOS. Allinearli nei contratti e nei comportamenti comuni, introdurre adattatori per le differenze reali di host e verificarli su macOS. Non trasferire indiscriminatamente gli strumenti esclusivamente Linux (per esempio APT, ADB/AVD o integrazioni desktop Linux): classificarli come specifici quando non hanno un uso macOS.
3. **Verifica dell'host macOS:** eseguire su macOS i test pertinenti delle componenti condivise, oltre alle verifiche d'integrazione e runtime richieste dall'host. Un PASS ottenuto soltanto su Linux non certifica la compatibilità macOS.

La fase comprende anche la revisione delle task VS Code del workspace macOS: copertura, comandi, dipendenze, etichette e coerenza con gli obiettivi condivisi, mantenendo soltanto le differenze tecniche necessarie per macOS. Aggiornare contestualmente procedure e trace.

L'allineamento dei test funzionali Native Android/iOS è coordinato con la guida [Testing iOS](../ios/testing.md): gli scenari applicativi Android pertinenti costituiscono la matrice di riferimento da realizzare anche su iPhone con strumenti nativi iOS. Non significa riutilizzare su iPhone ADB, AVD o gli altri strumenti esclusivi Android.

Distinguere sempre macOS Native desktop, iOS Simulator e iPhone reale.

**Ultimo aggiornamento:** 2026-12-29.
## Perimetro non implementato — installazione iniziale macOS

Nel progetto non è stata finora presa in considerazione la realizzazione di un installer o di una procedura automatizzata per predisporre da zero l'ambiente macOS, equivalente a quella disponibile per Ubuntu VM. **Questa funzionalità non esiste:** non sono presenti task o script Ciao-GUI per l'installazione iniziale completa dell'host.

L'unico flusso di gestione dell'ambiente macOS attualmente implementato è la task VS Code **30 UPDATE - Verifica e aggiorna ambiente**, che aggiorna e completa i componenti dichiarati in `project.json` quando i prerequisiti di base sono già disponibili.

L'installazione iniziale automatizzata non è un'attività pianificata né un TODO operativo. Verrà presa in considerazione soltanto su richiesta esplicita.

**Ultimo aggiornamento:** 2026-12-29.
