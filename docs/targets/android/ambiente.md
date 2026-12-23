# Ambiente — Android

**Ruolo:** target mobile compilato e testato dall'host Kubuntu/Linux. Android non è un host di sviluppo indipendente.

L'AVD è l'ambiente UI prioritario. I dispositivi fisici possono essere usati per verifiche aggiuntive, ma non sostituiscono automaticamente il test su emulatore.

## Guide operative

- [Toolchain](toolchain.md)
- [Build e installazione](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)

## Aggiornamento toolchain

La preparazione completa dell'ambiente Android è gestita dalla task 30 UPDATE sul target Kubuntu: JDK 17, SDK Command-line Tools, Platform-Tools/ADB, Emulator, Platform 37.0 Beta, Build-Tools 37.0.0, NDK r30, System Image richiesta dal profilo AVD, target Rust ARM64/x86_64 e Gradle 9.3.1. Il confronto delle versioni precede i download; i componenti già conformi vengono lasciati invariati. Vedere [Toolchain](toolchain.md).

## Regole

- Preparare l'SDK, NDK, JDK 17 e gli AVD su Kubuntu.
- Usare la directory locale `build/android/`.
- Registrare separatamente ABI, versione Android, AVD/dispositivo e profilo.
- Non trasferire a Windows/macOS gli esiti ottenuti su Android.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).