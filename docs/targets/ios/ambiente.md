# Ambiente — iOS

**Ruolo:** target mobile compilato e verificato da macOS con Xcode. Distinguere iOS Simulator e iPhone reale.

La root del clone macOS è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build e installazione](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)

## Regole

- Usare Xcode completo e il progetto generato da XcodeGen.
- La firma su dispositivo reale richiede Team e provisioning profile validi.
- Registrare separatamente Simulator e dispositivo fisico, versione iOS e profilo Debug/Release.
- Non considerare una build riuscita come test funzionale.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).