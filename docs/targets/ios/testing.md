# Testing — iOS

**Host:** macOS con Xcode. **Target:** Native iOS Simulator e/o iPhone reale.

## Verifiche

La suite Python non dispone attualmente di un target iOS automatico. Le verifiche seguono Xcode e gli script iOS del repository.

Registrare separatamente:
1. compilazione Debug/Release;
2. installazione su simulatore o dispositivo;
3. avvio dell'applicazione;
4. interazione UI e flusso funzionale;
5. versione iOS e modello del dispositivo, quando verificati.

Non equiparare una build riuscita a una verifica funzionale. Simulatore e iPhone reale sono ambienti distinti.

## Stato noto

Il riepilogo di progetto registra una build Debug riuscita su iPhone reale; non costituisce da sola un test E2E. Il simulatore ha una voce di problema separata.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti criteri iOS dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici sono in [problemi.md](problemi.md).
