# Workspace di sviluppo

## Kubuntu / Linux

**Percorso locale del repository Ciao-GUI:**

```text
/home/davide/My_Workspace/repos/Ciao-GUI/
```

Usare questo percorso nei comandi e nelle istruzioni operative destinate all'ambiente Kubuntu. Non sostituirlo con percorsi segnaposto.

Per aggiornare il checkout locale dopo il merge della PR #17 e passare a `main`:

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI/
git fetch origin
git switch main
git pull --ff-only origin main
```

Il percorso identifica il checkout locale Kubuntu; non implica che il comando Git sia già stato eseguito né che il checkout sia aggiornato.
