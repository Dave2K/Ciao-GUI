# Ciao-GUI

Ciao-GUI è un'applicazione multipiattaforma sviluppata in Rust. Offre un'interfaccia Native basata su Slint e un'interfaccia Web basata su Leptos/WebAssembly. Dominio, modelli e catalogo dei messaggi sono condivisi.

## Target

| Target | Host di sviluppo | Tecnologia |
| --- | --- | --- |
| Kubuntu / Linux desktop | Kubuntu | Native / Slint |
| Windows desktop | VM Windows | Native / Slint |
| macOS desktop | VM macOS | Native / Slint |
| Android | Kubuntu/Linux | Native / Slint, Android SDK/NDK |
| iOS | macOS | Native / Slint, Xcode |
| Web | Kubuntu, Windows o macOS | Leptos / WebAssembly |

## Funzionalità

- Ciao e Indovinello.
- To Do con gruppi, attività, completamento e import/export JSON.
- Trasferimento manuale del backup To Do tramite Google Drive; non è sincronizzazione automatica.
- Localizzazione tramite catalogo condiviso.

## Repository

La root Git contiene il workspace Cargo, `sources/`, `scripts/`, `docs/` e le configurazioni VS Code. Ogni piattaforma mantiene il proprio clone Git locale indipendente. La sincronizzazione avviene tramite commit, push e pull; la directory `build/` è locale a ogni clone ed esclusa da Git.

I workspace VS Code versionati sono `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` e `Ciao-GUI.macOS.code-workspace`.

## Documentazione

La documentazione è organizzata per ambito, per limitare il contesto consultato:

- [Generali](docs/generali/README.md): prodotto, architettura e decisioni.
- [Comuni](docs/comuni/README.md): regole e procedure condivise.
- [Target](docs/targets/README.md): guide separate per Kubuntu, Windows, macOS, Android, iOS e Web.
- [Indice completo e regole di consultazione](docs/README.md).

Quando si lavora su un target, consultare le informazioni generali necessarie, le sole regole comuni pertinenti e i documenti del target attivo. Non trasferire risultati o verifiche da una piattaforma all'altra senza evidenze specifiche.

## Regole di lavoro

- Branch operativo: `main`; usare `da-sistemare` soltanto su richiesta esplicita.
- Usare gli script e le task documentati; registrare i test solo dopo averli eseguiti.
- Distinguere modifica applicata, test superato e conferma manuale.
- Il trace generale del progetto è unico e si trova in [trace-generale.md](docs/generali/trace-generale.md); le evidenze di test e i trace dedicati restano nelle rispettive guide.

Prima di formattare un host o ricreare una VM, consultare le guide di backup e ripristino indicate nell'[indice della documentazione](docs/README.md).
