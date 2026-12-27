# Build e avvio — Web

**Target:** Leptos CSR / WebAssembly tramite Trunk.

## Kubuntu e macOS

Su Kubuntu/Linux:

\`\`\`bash
python3 scripts/run/run-webOS.py --debug
python3 scripts/run/run-webOS.py --release
python3 scripts/run/run-webOS.py -c project-test.json --debug
\`\`\`

Senza profilo, il launcher propone Debug/Release. Debug usa \`Trunk.debug.toml\`; Release usa \`Trunk.toml\`. Il launcher Python Linux avvia Trunk e, su Linux, il backend locale Google Drive. Su macOS resta il launcher dedicato \`scripts/run/run-webOS-macos.sh\`.

Il launcher legge la versione minima di Trunk dalla sezione dell'host in \`project.json\` e risolve Cargo target, distribuzione e log da \`execution.build_layout\`. Non mantiene copie locali dei percorsi \`build/<host>/web/...\`. \`-c FILE\` seleziona la configurazione alternativa.

Gli endpoint locali di sviluppo sono un contratto fisso:
- Trunk: \`http://127.0.0.1:8080\`;
- backend: \`http://127.0.0.1:8081\`.

Il launcher non apre automaticamente il browser. Interrompere il processo con Ctrl+C al termine; non avviare due server contemporaneamente sulla porta 8080.

## Windows

\`\`\`powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Debug
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Release
\`\`\`

Senza \`-Profile\`, lo script usa Release.

## Web E2E con Playwright

\`scripts/test/test-web-e2e.py\` risolve da \`project.json\`:
- \`web/cargo\` per il target Cargo;
- \`web/artifacts/e2e-dist\` per la distribuzione E2E separata dalla build di sviluppo;
- \`web/logs/e2e\` per il log Trunk;
- la directory host \`test-reports\` per il report JSON.

Su Linux l'interprete Playwright è il virtualenv dichiarato in \`execution.environment.platform.linux.targets.web.modules.python.playwright.virtualenv\`; la suite non ripiega su un Python globale se il virtualenv configurato manca. Il test usa Chromium headless e non interagisce con il browser personale.

La CI Linux installa Trunk e Playwright/Chromium sul runner GitHub-hosted e lancia \`python3 scripts/test/test-suite.py --step web-e2e\`. La CI esegue inoltre i test backend e il check di compilazione WASM. Questi risultati non certificano l'avvio del launcher interattivo nella sessione Kubuntu o macOS.

## VS Code e debug WebAssembly

Le task \`03 RUN - Web Debug\` e \`04 RUN - Web Release\` usano \`scripts/run/run-webOS.py\`. Le task \`Ciao-GUI: serve Web Debug\` e \`Ciao-GUI: serve Web Release\` mantengono il server in background. Per i breakpoint selezionare \`Ciao-GUI: Debug Web (Chrome + DWARF)\` e premere F5; la configurazione usa \`sources/apps/web\` come \`webRoot\`.

I percorsi di build e log sono configurati centralmente. Le porte restano fisse per il contratto locale e per la configurazione di debug VS Code.

Prerequisiti e test sono descritti in [toolchain.md](toolchain.md) e [testing.md](testing.md).

**Ultimo aggiornamento:** 2026-12-27 — launcher, Web E2E, virtualenv e directory di artefatti allineati a project.json; CI Ubuntu esegue backend, WASM e Playwright E2E.
