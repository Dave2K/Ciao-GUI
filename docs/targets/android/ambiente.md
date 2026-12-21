# Ambiente — Android

**Ruolo:** target mobile compilato e testato dall'host Kubuntu/Linux. Android non è un host di sviluppo indipendente.

L'AVD è l'ambiente UI prioritario. I dispositivi fisici possono essere usati per verifiche aggiuntive, ma non sostituiscono automaticamente il test su emulatore.

## Guide operative

- [Toolchain](toolchain.md)
- [Build e installazione](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)

## Regole

- Preparare l'SDK, NDK, JDK 17 e gli AVD su Kubuntu.
- Usare la directory locale `build/android/`.
- Registrare separatamente ABI, versione Android, AVD/dispositivo e profilo.
- Non trasferire a Windows/macOS gli esiti ottenuti su Android.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).