# Gestione degli aggiornamenti dell'ambiente

Questa pagina è la fonte comune per la task `30 UPDATE - Verifica e aggiorna ambiente`. Gli script specifici per host applicano la procedura ai componenti previsti per la piattaforma corrente, secondo le rispettive guide di toolchain. La gestione latest-stable è implementata per Linux (desktop, Web e Android) e per l'host macOS (Native desktop, Web e toolchain iOS); Windows resta fuori da questa migrazione.

## Fonti canoniche delle dichiarazioni

- `project.json` è la fonte delle liste di pacchetti/formule, dei comandi di installazione/aggiornamento, delle versioni minime e delle policy specifiche per componente.
- `Cargo.toml` è la fonte del requisito `workspace.package.rust-version` (MSRV).
- `.vscode/extensions.json` è l'unica fonte degli ID delle estensioni raccomandate; gli updater Linux e macOS la leggono tramite `tools.common.project_config.load_vscode_extensions()`.

Gli updater devono consumare queste dichiarazioni, senza duplicare inventari o introdurre policy specifiche non dichiarate. Le regole generali di aggiornamento del package manager restano quelle descritte qui sotto e non costituiscono pin di versione aggiuntivi.

## Regola

La regola generale è **non fissare release puntuali quando non sono un requisito tecnico**. Per ogni componente, dichiarare soltanto la versione minima realmente necessaria e accettare quella corrente e tutte le successive compatibili. Se il componente espone un catalogo o un canale stabile aggiornabile, installare/aggiornare alla release stabile più recente e verificare l'esito. Se non è possibile verificare in modo affidabile una versione o la compatibilità, preferire l'aggiornamento all'ultima release stabile disponibile e lasciare che i test di build/runtime ne verifichino il funzionamento. Non selezionare automaticamente Beta/Canary/preview.

- Installare i componenti mancanti quando sono prerequisiti previsti.
- Non effettuare downgrade: se una versione installata è successiva al minimo richiesto, mantenerla; per componenti configurati `latest`, aggiornarla alla release stabile corrente.
- Per strumenti gestiti da package manager (per esempio apt, Homebrew, winget, rustup, pip/cargo e Visual Studio Installer), usare i comandi ufficiali di aggiornamento alla release stabile corrente, senza imporre un numero di versione nel progetto.
- Per componenti ausiliari scaricati da un pacchetto principale, verificare anche la revisione specifica richiesta dal pacchetto principale. In particolare, per Playwright confrontare le revisioni dei browser e degli strumenti ausiliari previste dalla versione Playwright installata con quelle effettivamente presenti nella directory browser; la sola esistenza dell'eseguibile Chromium non dimostra che la revisione sia corretta. Installare soltanto gli elementi mancanti o con revisione non corrispondente.
- Per le estensioni VS Code, aggiornare alla release corrente disponibile nella Marketplace; se il servizio non è raggiungibile, dichiarare il limite.
- Registrare chiaramente gli aggiornamenti non applicabili e gli errori. Un errore critico può interrompere le operazioni che dipendono dal componente non aggiornato; non presentare la procedura come completata se la verifica finale rileva errori.
- Eseguire i controlli diagnostici iniziali e finali già integrati negli script.
- Non estendere la procedura a componenti estranei al progetto né a un aggiornamento generale del sistema operativo.

## Vincoli del progetto

Gli aggiornamenti devono rispettare i vincoli dichiarati dai manifest e dalle guide:
- **Versioni e vincoli:** usare versioni minime soltanto quando necessarie per compatibilità (per esempio Python updater Linux >=3.11, dichiarato in `execution.environment.platform.linux.targets.common.modules.executables.python.minimum_version`; JDK Android >=17, dichiarato nel modulo SDK; Android `minSdk=26`, Rust MSRV e Trunk minimum). Gradle, Android Gradle Plugin, NDK, Build-Tools e SDK Platform su Linux/Android seguono le release stabili correnti; Gradle mantiene il controllo SHA-256 ufficiale. Le versioni storiche riportate nei log non costituiscono requisiti correnti.
- **Canali mobili:** per Rust usare il canale stable; per Python rispettare il requisito minimo dichiarato dal target; per Playwright mantenere il pacchetto e le revisioni browser/ausiliarie coerenti tra loro.
- **Dipendenze applicative:** non aggiornare in blocco le dipendenze del prodotto o i lockfile. Cargo, Gradle e gli altri gestori devono rispettare i lockfile e i vincoli già presenti.

## Ambito

Gli strumenti e i componenti specifici di ciascun host sono definiti nelle guide:
- [Linux](../targets/linux/toolchain.md) e [Android](../targets/android/toolchain.md)
- [Windows](../targets/windows/toolchain.md)
- [macOS](../targets/macos/toolchain.md) e [iOS](../targets/ios/toolchain.md)
- [Web](../targets/web/toolchain.md)

I pacchetti di sistema Linux restano limitati all'elenco esplicito dello script. Su macOS, Xcode e gli aggiornamenti di macOS restano gestiti dagli strumenti Apple; su Windows, gli aggiornamenti generali restano gestiti da Windows Update. Visual Studio viene gestito tramite Visual Studio Installer, che deve determinare se esistono aggiornamenti applicabili prima di scaricare i pacchetti. Questi limiti non impediscono di verificare gli aggiornamenti degli altri strumenti previsti.
