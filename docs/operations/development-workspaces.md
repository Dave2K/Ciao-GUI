# Workspace di sviluppo

Ogni sistema usa il proprio clone Git locale indipendente. Le root correnti sono:

| Host | Root locale |
|---|---|
| Kubuntu | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS | `/Volumes/My_Workspace/repos/Ciao-GUI` |

Tutti i cloni usano il remote `https://github.com/Dave2K/Ciao-GUI.git` e il branch operativo `da-sistemare`. Non passare a `main` come parte della normale sincronizzazione.

Per aggiornare il clone Kubuntu:

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI || exit 1
git status --short --branch
git pull --ff-only origin da-sistemare
```

Per Windows e macOS eseguire le operazioni Git dalla rispettiva root locale. Prima di ogni pull verificare e salvaguardare eventuali modifiche locali.

Le regole complete sono in [Ambienti di sviluppo](../development/environments.md); questa pagina mantiene soltanto i percorsi e il comando essenziale.
