# Documentazione per target

Ogni target ha un contesto operativo separato. Consultare soltanto la cartella della destinazione su cui si sta lavorando, oltre alle sezioni pertinenti di [generali](../generali/README.md) e [comuni](../comuni/README.md).

| Target | Prefisso ID | Host di sviluppo | Cartella |
|---|---|---|---|
| Kubuntu / Linux desktop | `KUB` | Kubuntu | [kubuntu/](kubuntu/README.md) |
| Windows desktop | `WIN` | VM Windows | [windows/](windows/README.md) |
| macOS desktop | `MAC` | VM macOS | [macos/](macos/README.md) |
| Android | `AND` | Kubuntu/Linux | [android/](android/README.md) |
| iOS | `IOS` | macOS con Xcode | [ios/](ios/README.md) |
| Web | `WEB` | Kubuntu, Windows o macOS | [web/](web/README.md) |

## Guide omologhe

| Argomento | Kubuntu | Windows | macOS | Android | iOS | Web |
|---|---|---|---|---|---|---|
| Ambiente | [ambiente](kubuntu/ambiente.md) | [ambiente](windows/ambiente.md) | [ambiente](macos/ambiente.md) | [ambiente](android/ambiente.md) | [ambiente](ios/ambiente.md) | [ambiente](web/ambiente.md) |
| Build | [build](kubuntu/build.md) | [build](windows/build.md) | [build](macos/build.md) | [build](android/build.md) | [build](ios/build.md) | [build](web/build.md) |
| Toolchain | [toolchain](kubuntu/toolchain.md) | [toolchain](windows/toolchain.md) | [toolchain](macos/toolchain.md) | [toolchain](android/toolchain.md) | [toolchain](ios/toolchain.md) | [toolchain](web/toolchain.md) |
| Testing | [testing](kubuntu/testing.md) | [testing](windows/testing.md) | [testing](macos/testing.md) | [testing](android/testing.md) | [testing](ios/testing.md) | [testing](web/testing.md) |

## Problemi aperti

- [Problemi trasversali](../comuni/problemi-trasversali.md)
- [Android](android/problemi.md)
- [macOS](macos/problemi.md)
- [iOS](ios/problemi.md)
- [Web](web/problemi.md)

Kubuntu e Windows non hanno un file `problemi.md` perché non risultano problemi esclusivi aperti per questi target. Crearlo quando necessario.

## Regole di isolamento

- Un esito vale soltanto per target, host, configurazione e scenario effettivamente verificati.
- Un test comune può essere descritto in `comuni/`, ma ogni esecuzione è registrata nel target interessato.
- Gli ID esistenti non vengono rinominati; le nuove voci usano il prefisso del target.
- Le modifiche multi-target hanno esiti distinti per ciascun target.
- I nomi omologhi sono identici quando pertinenti; non creare file vuoti.
- Le cronologie restano nel documento del target finché le attività sono aperte; creare `cronologia.md` soltanto quando serve.

**Ultimo aggiornamento:** 2026-12-28 — aggiornato l'indice dei registri dei problemi aperti.