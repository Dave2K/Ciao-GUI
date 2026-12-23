# Gestione degli aggiornamenti dell'ambiente

Questa pagina è la fonte comune per la task `30 UPDATE - Verifica e aggiorna ambiente`. Gli script specifici per host applicano la procedura ai componenti previsti per la piattaforma corrente, secondo le rispettive guide di toolchain.

## Regola

La procedura deve **verificare le versioni installate e quelle richieste/disponibili prima di avviare download o installazioni**. Non deve usare installazioni forzate come sostituto del controllo di versione. Il confronto può essere eseguito dallo script oppure dal package manager ufficiale, purché il suo comportamento sia documentato e il risultato consenta di distinguere chiaramente tra aggiornamento necessario e componente già conforme.

- Installare i componenti mancanti quando sono prerequisiti previsti.
- Aggiornare soltanto componenti mancanti, obsoleti o non conformi ai vincoli del progetto; se la versione installata è già quella richiesta o una versione compatibile più recente, non avviare il download del componente.
- Per strumenti gestiti da package manager (per esempio winget, rustup, pip/cargo e Visual Studio Installer), usare le rispettive verifiche di aggiornamento e non forzare reinstallazioni quando il gestore conferma che la versione è già aggiornata.
- Per componenti ausiliari scaricati da un pacchetto principale, verificare anche la revisione specifica richiesta dal pacchetto principale. In particolare, per Playwright confrontare le revisioni dei browser e degli strumenti ausiliari previste dalla versione Playwright installata con quelle effettivamente presenti nella directory browser; la sola esistenza dell'eseguibile Chromium non dimostra che la revisione sia corretta. Installare soltanto gli elementi mancanti o con revisione non corrispondente.
- Per le estensioni VS Code, confrontare la versione installata con quella disponibile nella Marketplace e aggiornare soltanto quando necessario. Non usare `--force` indiscriminatamente: se non è possibile verificare la versione remota, dichiarare il limite senza forzare il download.
- Registrare chiaramente gli aggiornamenti non applicabili e gli errori. Un errore critico può interrompere le operazioni che dipendono dal componente non aggiornato; non presentare la procedura come completata se la verifica finale rileva errori.
- Eseguire i controlli diagnostici iniziali e finali già integrati negli script.
- Non estendere la procedura a componenti estranei al progetto né a un aggiornamento generale del sistema operativo.

## Vincoli del progetto

Gli aggiornamenti devono rispettare i vincoli dichiarati dai manifest e dalle guide:
- **Versioni e vincoli:** mantenere le versioni esatte quando richieste dai manifest o dalla configurazione; per i componenti con policy `latest`, seguire la release stabile più recente e rispettare il requisito minimo di compatibilità del progetto. In particolare Trunk usa `latest` con requisito minimo `>=0.22.2`; Gradle `9.3.1`, Android Gradle Plugin `9.1.1`, NDK `30.0.16248370`, Build-Tools `37.0.0`, SDK Platform Android `37` e JDK `17` restano vincolati alle versioni dichiarate.
- **Canali mobili:** per Rust usare il canale stable; per Python rispettare il requisito minimo dichiarato dal target; per Playwright mantenere il pacchetto e le revisioni browser/ausiliarie coerenti tra loro.
- **Dipendenze applicative:** non aggiornare in blocco le dipendenze del prodotto o i lockfile. Cargo, Gradle e gli altri gestori devono rispettare i lockfile e i vincoli già presenti.

## Ambito

Gli strumenti e i componenti specifici di ciascun host sono definiti nelle guide:
- [Kubuntu/Linux](../targets/kubuntu/toolchain.md) e [Android](../targets/android/toolchain.md)
- [Windows](../targets/windows/toolchain.md)
- [macOS](../targets/macos/toolchain.md) e [iOS](../targets/ios/toolchain.md)
- [Web](../targets/web/toolchain.md)

I pacchetti di sistema Linux restano limitati all'elenco esplicito dello script. Su macOS, Xcode e gli aggiornamenti di macOS restano gestiti dagli strumenti Apple; su Windows, gli aggiornamenti generali restano gestiti da Windows Update. Visual Studio viene gestito tramite Visual Studio Installer, che deve determinare se esistono aggiornamenti applicabili prima di scaricare i pacchetti. Questi limiti non impediscono di verificare gli aggiornamenti degli altri strumenti previsti.
