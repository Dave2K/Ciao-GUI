# Backup e recupero dei dati locali

**Ambito:** ciò che non viene recuperato dal repository Git e deve essere esportato o salvato prima di formattare il PC o ricreare una VM.

Questa guida accompagna [Ripristino dell'ambiente da zero](../development/recovery-from-zero.md). Il repository Git contiene sorgenti, configurazioni e documentazione; non contiene automaticamente dati applicativi, credenziali, profili utente, dischi virtuali o cache locali.

## 1. Cosa salvare prima della formattazione

| Elemento | Dove si trova / come salvarlo | È ricreabile? |
|---|---|---|
| Sorgenti Ciao-GUI | Commit e push su GitHub; conservare anche una copia di sicurezza se ci sono modifiche non committate | Sì, se tutto è sul remote |
| Archivio To Do Native | Usare Esporta nell'app e conservare il JSON | No, non dal repository |
| Archivio To Do Web | Usare Esporta nel browser per ogni origine/profilo che contiene dati | No, non dal repository |
| Dischi e configurazioni delle VM | Backup separato delle immagini QEMU/REIMS e delle relative configurazioni | No, non dal repository |
| Chiave Android personalizzata | Copia cifrata del keystore se si usa una chiave diversa da quella di sviluppo | No, se si perde la chiave |
| Debug keystore Android | ~/.android/debug.keystore, solo se si desidera mantenere la continuità di firma delle installazioni locali | Si può ricreare, ma una chiave diversa non aggiorna un'installazione firmata con la precedente |
| Firma iOS | Certificati, chiavi private e provisioning profile da conservare tramite gli strumenti Apple e backup sicuro del Portachiavi | In genere si può rigenerare, ma può richiedere nuovo provisioning |
| Impostazioni utente VS Code | Settings JSON, keybindings e profili personalizzati, se necessari | Le estensioni consigliate sono reinstallabili dal repository |
| Configurazione shell | ~/.profile, ~/.bashrc o equivalenti, solo per le personalizzazioni non ricavabili dalla guida | In parte |
| AVD Android | Nome e configurazione dell'AVD; eseguire un backup dell'immagine solo se serve conservarne lo stato | L'AVD può essere ricreato; lo stato locale non si ricava dal repository |
| Configurazione Google Drive | Conservare Client ID e Client Secret OAuth fuori dal repository, preferibilmente in un backup cifrato; ripristinarli nei file di configurazione o nelle variabili d'ambiente | Si possono ricreare solo mantenendo accesso al progetto Google Cloud e al relativo client OAuth |

## 2. Salvare gli archivi To Do

Gli archivi sono locali e distinti:
- Native salva un file JSON nella directory dati dell'installazione;
- Web salva il contenuto in IndexedDB, associato all'origine e al profilo del browser.

Prima di formattare:
1. avviare ogni installazione Native che contiene dati;
2. aprire To Do e usare Esporta;
3. salvare il file JSON in una cartella di backup esterna al PC da formattare;
4. aprire ogni browser e profilo che contiene dati Ciao-GUI;
5. accedere alla stessa origine Web usata normalmente e usare Esporta;
6. identificare ogni file con sistema, profilo/origine e data, senza sovrascrivere gli altri archivi;
7. verificare che i JSON siano presenti e abbiano dimensione non nulla.

Dopo il ripristino, aprire To Do nell'installazione destinazione e usare Importa. L'importazione sostituisce l'archivio locale esistente: prima di importare, esportare anche l'eventuale archivio nuovo che si intende conservare.

Non assumere che il database IndexedDB venga ripristinato dalla sincronizzazione del browser. L'esportazione JSON è il metodo esplicito e verificabile per trasferire i dati.

## 3. Sorgenti e Git

Prima della formattazione:
1. controllare separatamente il clone locale di ciascun host;
2. verificare che il branch operativo sia `da-sistemare` e controllare lo stato Git;
3. salvare o scartare consapevolmente ogni modifica non committata;
4. committare e inviare su GitHub le modifiche che devono essere conservate;
5. controllare su GitHub che i commit siano presenti sul branch `da-sistemare`;
6. conservare separatamente i file locali intenzionalmente non versionati.

Comandi di sola lettura:

~~~bash
git -C /home/davide/My_Workspace/repos/Ciao-GUI branch --show-current
git -C /home/davide/My_Workspace/repos/Ciao-GUI status --short --branch
git -C /home/davide/My_Workspace/repos/Ciao-GUI log -1 --oneline
~~~

Non eseguire un reset o una pulizia generica per rendere pulito il working tree. Prima identificare ogni file modificato o non tracciato e decidere se conservarlo.

## 4. VM e infrastruttura

I dischi virtuali non sono parte del repository Ciao-GUI. Prima di ricreare o formattare il PC host, conservare separatamente:
- immagini disco delle VM;
- configurazioni QEMU/REIMS e parametri di avvio;
- eventuali firmware, NVRAM, TPM virtuale e dati di avvio richiesti dalla VM;
- ISO o installer necessari a una ricostruzione;
- configurazione delle reti virtuali e dei dispositivi condivisi, se non facilmente ricreabile.

Nel caso in cui le VM vengano ricostruite da zero invece che ripristinate da un backup, installare prima il sistema operativo guest e i relativi strumenti di integrazione. La guida Ciao-GUI non sostituisce la documentazione del sistema di virtualizzazione.

Dopo il ripristino:
1. riconnettere host e guest alla rete privata prevista, compreso Tailscale se usato;
2. ripristinare un clone Git locale indipendente nella VM Windows;
3. ripristinare un clone Git locale indipendente nella VM macOS;
4. verificare che ogni clone punti al remote `Dave2K/Ciao-GUI` e al branch `da-sistemare`;
5. sincronizzare i cloni tramite commit, push e pull Git, senza mount o working tree condivise.

Non copiare password, chiavi private o file di stato d'autenticazione Tailscale dentro il repository. Reinstallare il client e autenticare nuovamente il dispositivo secondo le regole del tailnet.

## 5. Android: chiavi e dispositivi

Lo script Android può creare ~/.android/debug.keystore quando esegue una build Release locale e non viene specificato CARGO_APK_RELEASE_KEYSTORE.

Questa chiave è destinata allo sviluppo, non alla distribuzione. Può essere rigenerata dopo la formattazione, ma un APK firmato con una nuova chiave non può aggiornare in-place un'app installata con la vecchia firma: disinstallare la precedente oppure ripristinare la medesima chiave di sviluppo.

Se si usa una chiave personalizzata:
- conservarla fuori dal repository;
- proteggerla con backup cifrato;
- conservare le password separatamente e in modo sicuro;
- ripristinare le variabili CARGO_APK_RELEASE_KEYSTORE e CARGO_APK_RELEASE_KEYSTORE_PASSWORD solo nella sessione o configurazione utente necessaria.

Gli AVD possono essere ricreati con Android Device Manager. Il nome previsto dallo script è Medium_Phone_API_37.0; se si sceglie un nome diverso, configurare ANDROID_AVD_NAME.

## 6. iOS: firma e profili

Il simulatore iOS non richiede un certificato personale. Un iPhone fisico richiede un Team Xcode e provisioning compatibile con l'app e il dispositivo.

Prima di formattare macOS:
- conservare in modo sicuro le identità di firma e le relative chiavi private, se si desidera riutilizzarle;
- annotare l'Apple ID/Team utilizzato nel progetto;
- verificare che i provisioning profile necessari possano essere rigenerati o scaricati;
- conservare eventuali impostazioni non versionate dell'account sviluppatore.

Non esportare certificati e chiavi private in cartelle non cifrate e non aggiungerli a Git. Se non si conserva la vecchia identità, sarà necessario configurare nuovamente la firma in Xcode.

## 7. Impostazioni VS Code e ambiente utente

Il repository versiona:
- estensioni raccomandate in .vscode/extensions.json;
- task in .vscode/tasks.json;
- configurazioni di debug in .vscode/launch.json.

Non versiona le impostazioni personali dell'utente né il file .vscode/settings.json. Dopo il ripristino:
- reinstallare VS Code;
- installare le estensioni raccomandate;
- ripristinare eventuali preferenze personali dal backup;
- ricreare rust-analyzer.cargo.targetDir per ciascun host come indicato in [Visual Studio Code](../development/vscode.md);
- ripristinare le variabili Android in ~/.profile o ~/.bashrc su Kubuntu.

Non ripristinare alla cieca un intero settings.json proveniente da una vecchia installazione: potrebbe contenere percorsi ormai errati. Aggiungere solo le proprietà che servono.

## 8. Cosa non occorre salvare per il ripristino del progetto

La directory build/Ciao-GUI-build contiene cache e output generati. Normalmente non serve copiarla in un backup destinato a ripristinare lo sviluppo: viene ricreata da setup-build e le build rigenerano i rispettivi artefatti.

Non è un backup di:
- sorgenti non committati;
- archivi To Do;
- VM e dischi virtuali;
- chiavi e certificati;
- profili VS Code e variabili d'ambiente;
- dati degli emulatori o dei simulatori.

Se si decide di conservarla per ridurre i tempi di ricompilazione, trattarla come una copia temporanea e non come l'unica copia dei dati. Non riutilizzare cache create da una piattaforma su un'altra.

## 9. Verifica del backup

Prima di iniziare la formattazione, controllare che:
- il commit da conservare sia presente su GitHub;
- ogni archivio To Do richiesto sia stato esportato e copiato fuori dal sistema da formattare;
- i dischi e le configurazioni delle VM siano inclusi nel backup o siano ricostruibili;
- le chiavi e i profili di firma necessari siano recuperabili;
- per Google Drive, il Client ID e il Client Secret siano recuperabili e l'archivio remoto `Ciao-GUI-ToDo.json` sia stato verificato;
- le impostazioni utente importanti siano state conservate;
- il backup sia leggibile da un altro percorso o dispositivo.

Non procedere basandosi soltanto sul fatto che una cartella di backup esista: verificare i file essenziali e, dove possibile, aprire o ripristinare una copia di prova.


## 10. Google Drive: credenziali e nuova autorizzazione

Questa procedura descrive l'integrazione Google Drive attualmente disponibile nell'applicazione Native su **Kubuntu/Linux, Windows e macOS**. Non si applica ancora ad Android, iOS o Web: il supporto per questi target deve essere implementato separatamente.

### Prima della formattazione

1. Da Ciao-GUI, eseguire un'esportazione su Google Drive e verificare il messaggio di completamento.
2. Accedere a Google Drive e controllare che nella root sia presente il file `Ciao-GUI-ToDo.json`.
3. Conservare il **Client ID** e il **Client Secret** del client OAuth configurato nel progetto Google Cloud. Sono dati di configurazione dell'applicazione: conservarli fuori dal repository, preferibilmente in un archivio di backup cifrato.
4. Annotare se l'applicazione usa i file di configurazione oppure le variabili d'ambiente `CIAO_GUI_GOOGLE_CLIENT_ID` e `CIAO_GUI_GOOGLE_CLIENT_SECRET`.

Non salvare nel repository Client ID, Client Secret, access token o refresh token. Il Client Secret di un'applicazione desktop è associato a un client OAuth pubblico e non può essere considerato un segreto confidenziale; mantenerlo comunque fuori dal repository evita di versionare configurazioni locali. Non è necessario esportare o copiare manualmente il refresh token.

### Dove ripristinare la configurazione

Dopo la reinstallazione, ricreare i due file con i nomi esatti:

| Sistema | Directory di configurazione | File |
|---|---|---|
| Kubuntu/Linux | `~/.config/ciao-gui/` | `google-drive-client-id` e `google-drive-client-secret` |
| Windows | `%APPDATA%\\Dave2K\\Ciao-GUI\\config\\` | `google-drive-client-id` e `google-drive-client-secret` |
| macOS | Directory restituita da `ProjectDirs` per `com.Dave2K.Ciao-GUI` | `google-drive-client-id` e `google-drive-client-secret` |

Ogni file deve contenere il valore corrispondente, senza intestazioni o virgolette aggiuntive. In alternativa, è possibile ripristinare le due variabili d'ambiente indicate sopra; quando sono valorizzate, hanno precedenza sui file.

Non copiare questi file nella cartella condivisa dei sorgenti e non aggiungerli a Git. Se si ripristinano le variabili d'ambiente, inserirle nella configurazione utente locale appropriata e non in script versionati.

### Dopo il ripristino

1. Avviare Ciao-GUI Native su Kubuntu/Linux, Windows o macOS.
2. Aprire To Do e avviare Importa da Google Drive.
3. Se il portachiavi del sistema conserva ancora il refresh token valido, l'applicazione può riutilizzarlo.
4. Se il token non è presente, è stato perso con la reinstallazione o Google richiede una nuova autorizzazione, seguire l'avviso mostrato da Ciao-GUI e completare l'accesso nel browser.
5. Tornare all'applicazione e completare l'importazione di `Ciao-GUI-ToDo.json`. L'archivio locale viene sostituito soltanto dopo la conferma e la validazione del JSON.

Il refresh token è conservato nel portachiavi del sistema: Secret Service su Linux, Windows Credential Manager su Windows e Portachiavi (Keychain Services) su macOS. La presente procedura non richiede un backup manuale del token. Se il portachiavi non è stato ripristinato o non contiene più una credenziale valida, effettuare una nuova autorizzazione Google dall'applicazione.

Per i dettagli del primo collegamento OAuth, del file remoto e del comportamento di importazione/esportazione vedere [Prima integrazione Google Drive](../development/google-drive-proof-of-concept.md).

Se Google Drive non è disponibile o non è ancora implementato sul target da ripristinare, usare l'esportazione JSON locale dell'applicazione e conservare il file su un supporto esterno.
