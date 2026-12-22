# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Avvio

```bash
bash scripts/run/run-androidOS.sh
```

La task VS Code `05 RUN - Android (Kubuntu)` è definita nel workspace Kubuntu.

La procedura:
1. propone Release o Debug (predefinito Release);
2. individua Android SDK/NDK e richiede JDK 17;
3. verifica Gradle 9.3.1 già predisposto dalla task 30 UPDATE; la build non scarica né installa la toolchain;
4. chiede emulatore o dispositivo USB;
5. avvia l'AVD configurato se non ne trova uno attivo;
6. legge l'ABI e seleziona il target Rust;
7. compila la libreria Rust con NDK e genera l'APK tramite Gradle;
8. installa e avvia `com.dave2k.ciaogui`, verifica il processo e raccoglie logcat in caso di errore.

La modalità ordinaria lascia l'app aperta. Con `CIAO_GUI_UI_TESTING=1`, prima della build e dell'installazione il preflight controlla se l'Activity Ciao-GUI è effettivamente in primo piano: se è già uscita, prosegue anche quando Android mantiene vivo il solo processo in background. Se l'Activity è aperta, la chiude tramite la voce UI Slint **Esci**, usando il server MCP sulla porta locale inoltrata da ADB. Non riavvia un'Activity in background per tentare di collegarsi a MCP: una build ordinaria non espone quel server. Se un'istanza è realmente in primo piano ma non espone MCP, la procedura si interrompe e richiede di chiuderla manualmente dalla voce **Esci**, senza usare `force-stop` o altri ripieghi. La nuova istanza viene poi avviata in modalità UI-testing. La suite chiude tramite **Esci** anche nei riavvii interni usati per verificare la persistenza e al termine; rimuove il port forwarding ADB e lascia acceso l'AVD.

## AVD e dispositivo

Il nome AVD predefinito è `Medium_Phone_API_37.0`; cambiarlo con `ANDROID_AVD_NAME`. La task 30 UPDATE installa/aggiorna la System Image API 37 associata al profilo AVD selezionato (Google APIs x86_64 come fallback) e verifica la presenza dell'AVD. Lo script non crea né ricrea AVD: il profilo va creato una volta in Android Studio Device Manager, così da preservare le impostazioni personali. Se è già attivo un emulatore ADB, lo script lo riutilizza; con più dispositivi propone una scelta.

Un dispositivo fisico USB deve essere autorizzato in ADB e avere un'ABI supportata.

## Profili e firma

Debug usa il profilo Cargo predefinito; Release usa `--release`. Se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa `build/android/cache/signing/debug.keystore` per installazioni locali di test. Non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Variabili principali: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_NDK_ROOT`, `NDK_HOME`, `ANDROID_JAVA_HOME`, `ANDROID_AVD_NAME`, `CARGO_APK_RELEASE_KEYSTORE`.

## Output

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/` nel clone Kubuntu.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Android separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-22 — Gradle e la System Image Android sono gestiti dalla task UPDATE; lo script di build verifica i prerequisiti senza scaricare la toolchain.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).
