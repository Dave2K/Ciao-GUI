# Traduzioni dei widget Slint

**Ambito:** traduzioni dei widget standard Slint usati dall'interfaccia Native.
**Stato:** implementazione del catalogo italiano introdotta; verifica visiva e compilazione multipiattaforma da completare.

## Perché esiste questa integrazione

Il catalogo `ciao-i18n` contiene i messaggi applicativi di Ciao-GUI, ma non viene applicato automaticamente alle stringhe interne dei widget standard Slint. Per esempio, il menu contestuale di `TextEdit` (clic destro) contiene azioni come Copy, Paste e Select All.

Slint 1.19.1 supporta le traduzioni incorporate nel binario tramite cataloghi Gettext `.po`. Questa modalità evita di richiedere Gettext o file di traduzione esterni sul computer dell'utente.

## Configurazione implementata

Il catalogo è:

```text
apps/native/translations/it/LC_MESSAGES/ciao-gui-native.po
```

La gerarchia usa:
- lingua: `it`;
- dominio: `ciao-gui-native`, uguale al nome del package Cargo in `apps/native/Cargo.toml`;
- contesti: `TextEditBase` per gli stili desktop basati sul widget comune e `TextEdit` per lo stile Cupertino.

`apps/native/build.rs` configura `CompilerConfiguration::with_bundled_translations("translations")` e passa la configurazione a `compile_with_config`. Il catalogo viene quindi incorporato nel codice generato durante la build.

Dopo la creazione del primo componente Slint, `apps/native/src/lib.rs` seleziona esplicitamente `it` tramite `slint::select_bundled_translation("it")`. La scelta rende italiano il menu indipendentemente dalla lingua configurata in Windows o nel sistema ospite. Se la selezione fallisce, l'errore viene registrato nel log.

## Voci del menu contestuale

| Testo Slint | Italiano |
|---|---|
| Undo | Annulla |
| Redo | Ripeti |
| Cut | Taglia |
| Copy | Copia |
| Paste | Incolla |
| Select All | Seleziona tutto |

Le azioni restano quelle native del widget Slint: la traduzione non sostituisce né modifica il comportamento di selezione e clipboard. I controlli `TextEdit` in sola lettura consentono di selezionare e copiare il testo; le azioni non applicabili in sola lettura restano escluse o disabilitate secondo lo stile del widget.

Questa integrazione riguarda le stringhe dei widget standard marcate da Slint con `@tr`. Non sostituisce il catalogo `ciao-i18n` e non traduce automaticamente i normali testi applicativi.

## MessageBox: testo copiabile solo per errori e logging

I dialoghi di errore usano `TextEdit` in sola lettura per il messaggio e per l'eventuale dettaglio tecnico. L'utente può selezionare e copiare queste informazioni con il menu contestuale italiano oppure con `Ctrl+C`, senza poterle modificare.

I dialoghi informativi, le notifiche e le conferme usano invece normali elementi `Text`: il loro contenuto non deve essere selezionabile né copiabile. La distinzione è centralizzata nella proprietà `is_error` di `AppDialog`.

Ogni apertura di un `AppDialog` attiva il callback centralizzato `presented` in `apps/native/ui/main.slint`. `apps/native/src/lib.rs` registra titolo, messaggio e dettaglio nel log: livello `ERROR` per i dialoghi di errore e `INFO` per gli altri. Il logging resta indipendente dalla possibilità di selezionare o copiare il testo.

## Dialoghi di attesa e animazione

`AppBusyDialog` è il componente condiviso per le attese di esportazione e importazione. L'indicatore usa `apps/shared/assets/icons/gears-animation.svg`, un unico foglio SVG con 96 fotogrammi: due ingranaggi intrecciati, uno grande a 12 denti e uno piccolo a 8, disegnati con contorni blu e forme semplici coerenti con le icone dell'app. Ruotano in direzioni opposte con un ciclo di 1,6 secondi (due giri del grande e tre del piccolo), tre volte più veloce della versione precedente. I 96 fotogrammi vengono aggiornati a intervalli di circa 16,67 ms. `Image.source-clip-x/y` seleziona il fotogramma, così l'animazione resta compatibile con il renderer software di Windows e Android, senza dipendere da `transform-rotation` o da GIF animate. I fotogrammi restano vettoriali e senza sfumature per evitare l'aspetto sfocato o eccessivamente dettagliato.

Su Windows è stata verificata la registrazione effettiva dell'errore Google Drive relativo al Client ID mancante: il file di sessione conteneva titolo del MessageBox, messaggio e dettaglio tecnico completo. La guida [Build e avvio](build-and-run.md) descrive i percorsi dei log.

## Estendere le traduzioni

Per aggiungere una lingua:
1. creare il relativo percorso `translations/<codice-lingua>/LC_MESSAGES/ciao-gui-native.po`;
2. includere i contesti effettivamente usati dai widget Slint interessati;
3. tradurre i messaggi senza cambiare gli identificatori sorgente;
4. aggiungere la lingua alla selezione applicativa o alle future preferenze di lingua;
5. aggiornare questa guida e verificare ogni stile/piattaforma supportata.

Quando si aggiornano Slint o i suoi widget standard, controllare che le stringhe e i contesti del catalogo siano ancora corretti.

## Verifica manuale Windows

- Eseguire `cargo check -p ciao-gui-native` e avviare il target desktop.
- Aprire un campo `TextEdit` e fare clic destro.
- Verificare che le voci disponibili siano in italiano: Copia e Seleziona tutto nei campi in sola lettura; le altre azioni dove il campo è modificabile.
- Selezionare una parte del testo con il mouse e copiarla con il menu contestuale e con `Ctrl+C`.
- Incollare il contenuto in un'altra applicazione e verificare che la clipboard contenga il testo selezionato.

La verifica statica del catalogo e della configurazione non sostituisce il test visuale su Windows, né dimostra la copertura di tutti gli stili Slint e delle altre piattaforme.
