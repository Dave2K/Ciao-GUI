# Documentazione per target

Ogni target ha un contesto operativo separato. Aprire soltanto la cartella della destinazione su cui si sta lavorando, oltre alle sezioni pertinenti di [generali](../generali/README.md) e [comuni](../comuni/README.md).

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
| Build | [build](kubuntu/build.md) | [build](windows/build.md) | [build](macos/build.md) | [build](android/build.md) | [build](ios/build.md) | [build](web/build.md) |
| Toolchain | [toolchain](kubuntu/toolchain.md) | [toolchain](windows/toolchain.md) | [toolchain](macos/toolchain.md) | [toolchain](android/toolchain.md) | [toolchain](ios/toolchain.md) | [toolchain](web/toolchain.md) |
| Testing | [testing](kubuntu/testing.md) | [testing](windows/testing.md) | [testing](macos/testing.md) | [testing](android/testing.md) | [testing](ios/testing.md) | [testing](web/testing.md) |

## Problemi aperti

- [Problemi trasversali](../comuni/problemi-trasversali.md)
- [Android](android/problemi.md)
- [Windows](windows/problemi.md)
- [macOS](macos/problemi.md)
- [iOS](ios/problemi.md)
- [Web](web/problemi.md)

Kubuntu non ha un file `problemi.md` perché il registro precedente non conteneva una voce esclusiva di quel target. Il file verrà creato quando emergerà un problema pertinente.

## Regole di isolamento

- Un esito è valido soltanto per il target, host, configurazione e scenario effettivamente verificati.
- Un test condiviso può essere descritto in `comuni/`, ma ogni esecuzione è registrata nella cronologia del target interessato.
- Le attività e i problemi hanno ID con il prefisso del target; non riutilizzare lo stesso ID per target diversi.
- Le modifiche che coinvolgono più target hanno eventi distinti per ciascun target e un riferimento comune alla modifica trasversale.
- Ogni target usa gli stessi nomi di file per gli argomenti pertinenti (ad esempio `ambiente.md`, `toolchain.md`, `build.md`, `testing.md`, `problemi.md`, `cronologia.md`). Non creare file vuoti o non pertinenti.
