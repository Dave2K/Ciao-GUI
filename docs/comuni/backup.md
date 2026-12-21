# Backup dei dati locali

Git conserva sorgenti, configurazioni versionate e documentazione; non conserva automaticamente dati applicativi, credenziali, profili utente, chiavi di firma, dischi VM o impostazioni personali.

## Prima di formattare o ricreare una VM

Verificare e salvare, se presenti:

- archivi To Do e altri dati applicativi locali;
- credenziali Google OAuth e configurazioni locali, mantenendole segrete;
- chiavi Android, keystore e configurazioni di firma;
- certificati, provisioning profile e identità Apple;
- dischi e configurazioni delle VM, rete e impostazioni host necessarie;
- configurazioni VS Code e preferenze utente non versionate;
- dati e configurazioni che gli script non possono ricreare.

Non serve copiare cache e artefatti di `build/`, salvo che contengano dati locali non rigenerabili: vedere [Artefatti build](artefatti-build.md).

## Regole

1. Identificare i dati non recuperabili da Git prima di iniziare.
2. Creare una copia esterna al sistema da formattare.
3. Verificare che gli archivi siano leggibili e che i file necessari siano presenti.
4. Non salvare password o token in chiaro nella repository.
5. Dopo il ripristino, rigenerare o autorizzare nuovamente le credenziali quando necessario.

Le procedure di ripristino sono in [Ripristino](ripristino.md); i dettagli di firma restano nelle guide Android/iOS.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).