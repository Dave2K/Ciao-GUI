# Gestione degli aggiornamenti dell'ambiente

Questa pagina è la fonte comune per la task `30 UPDATE - Verifica e aggiorna ambiente`. Gli script specifici per host applicano la procedura ai componenti previsti per la piattaforma corrente, secondo le rispettive guide di toolchain.

## Regola

La procedura deve **tentare di aggiornare tutti i moduli e gli strumenti gestiti e necessari per l'host corrente**, usando il package manager o il canale ufficiale di ciascun componente. Non è obbligatorio interrogare e confrontare preventivamente, uno per uno, le versioni installate e disponibili: si può invocare direttamente il comando di aggiornamento e lasciare che il gestore non faccia nulla quando il componente è già aggiornato.

- Installare i componenti mancanti quando sono prerequisiti previsti.
- Tentare l'aggiornamento dei componenti già gestiti, anche quando il gestore segnalerà che non c'è nulla da fare.
- Registrare chiaramente gli aggiornamenti non applicabili e gli errori. Un errore critico può interrompere le operazioni che dipendono dal componente non aggiornato; non presentare la procedura come completata se la verifica finale rileva errori.
- Eseguire i controlli diagnostici iniziali e finali già integrati negli script.
- Non estendere la procedura a componenti estranei al progetto né a un aggiornamento generale del sistema operativo.

## Vincoli del progetto

I tentativi di aggiornamento devono rispettare i vincoli dichiarati dai manifest e dalle guide:
- **Versioni fissate:** mantenere la versione richiesta, senza sostituirla con una versione più recente non compatibile. In particolare Trunk `0.22.2`, Gradle `9.3.1`, Android Gradle Plugin `9.1.1`, NDK `30.0.16248370`, Build-Tools `37.0.0`, SDK Platform Android `37` e JDK `17`.
- **Canali mobili:** per Rust usare il canale stable; per Python rispettare il requisito minimo dichiarato dal target; per Playwright installare/aggiornare il pacchetto e il browser Chromium coerente tramite gli strumenti Playwright.
- **Dipendenze applicative:** non aggiornare in blocco le dipendenze del prodotto o i lockfile. Cargo, Gradle e gli altri gestori devono rispettare i lockfile e i vincoli già presenti.

## Ambito

Gli strumenti e i componenti specifici di ciascun host sono definiti nelle guide:
- [Kubuntu/Linux](../targets/kubuntu/toolchain.md) e [Android](../targets/android/toolchain.md)
- [Windows](../targets/windows/toolchain.md)
- [macOS](../targets/macos/toolchain.md) e [iOS](../targets/ios/toolchain.md)
- [Web](../targets/web/toolchain.md)

I pacchetti di sistema Linux restano limitati all'elenco esplicito dello script. Su macOS, Xcode e gli aggiornamenti di macOS restano gestiti dagli strumenti Apple; su Windows, gli aggiornamenti generali restano gestiti da Windows Update. Visual Studio viene gestito tramite Visual Studio Installer. Questi limiti non impediscono di tentare gli aggiornamenti degli altri strumenti previsti.

