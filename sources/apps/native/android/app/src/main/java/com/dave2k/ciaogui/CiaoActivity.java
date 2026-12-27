package com.dave2k.ciaogui;

import android.accounts.Account;
import android.app.NativeActivity;
import android.content.Intent;
import android.content.IntentSender;
import android.content.SharedPreferences;
import android.os.Bundle;
import android.system.ErrnoException;
import android.system.Os;

import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationClient;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.Scope;

import java.util.Collections;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import com.google.android.gms.tasks.Tasks;
import java.util.concurrent.atomic.AtomicReference;

/**
 * NativeActivity Slint con bridge per Google AuthorizationClient.
 * Il metodo pubblico è invocato da un worker Rust e attende senza bloccare Slint.
 */
public class CiaoActivity extends NativeActivity {
    private static final int REQUEST_GOOGLE_DRIVE_AUTH = 0xCA10;
    private static final String DRIVE_FILE_SCOPE =
            "https://www.googleapis.com/auth/drive.file";
    private static final String GOOGLE_ACCOUNT_TYPE = "com.google";
    private static final String AUTH_PREFERENCES = "ciao_gui_google_authorization";
    private static final String KEY_GOOGLE_ACCOUNT_NAME = "google_account_name";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        // La build UI-testing attiva il server MCP soltanto quando il launcher
        // di test passa esplicitamente l'extra; il server resta su loopback.
        if (getIntent() != null
                && getIntent().getBooleanExtra("ciao_gui_ui_testing", false)) {
            try {
                int mcpPort = getIntent().getIntExtra("ciao_gui_ui_testing_port", 8091);
                if (mcpPort < 1 || mcpPort > 65535) {
                    throw new IllegalArgumentException("Invalid UI-testing MCP port: " + mcpPort);
                }
                Os.setenv("SLINT_MCP_PORT", Integer.toString(mcpPort), true);
            } catch (ErrnoException error) {
                android.util.Log.e("Ciao-GUI", "Impossibile attivare il server MCP UI-testing.", error);
            }
        }
        super.onCreate(savedInstanceState);
    }

    private GoogleAuthorizationGateway authorizationGateway;

    /** Punto di sostituzione per test: nessun test deve contattare Play Services. */
    protected GoogleAuthorizationGateway createGoogleAuthorizationGateway() {
        AuthorizationClient client = Identity.getAuthorizationClient(this);
        return new PlayServicesGoogleAuthorizationGateway(client);
    }

    private GoogleAuthorizationGateway authorizationGateway() {
        if (authorizationGateway == null) {
            authorizationGateway = createGoogleAuthorizationGateway();
        }
        return authorizationGateway;
    }

    private final Object authorizationLock = new Object();
    private CountDownLatch authorizationLatch;
    private AtomicReference<String> authorizationResponse;

    public String requestGoogleDriveAccessToken() {
        final CountDownLatch latch = new CountDownLatch(1);
        final AtomicReference<String> response = new AtomicReference<>();

        synchronized (authorizationLock) {
            if (authorizationLatch != null) {
                return "ERROR: È già in corso una richiesta di autorizzazione Google.";
            }
            authorizationLatch = latch;
            authorizationResponse = response;
        }

        runOnUiThread(this::beginGoogleDriveAuthorization);

        try {
            if (!latch.await(180, TimeUnit.SECONDS)) {
                completeAuthorization("ERROR: Autorizzazione Google scaduta: nessuna risposta entro 3 minuti.");
            }
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            completeAuthorization("ERROR: Attesa dell'autorizzazione Google interrotta.");
        }

        String value = response.get();
        return value == null
                ? "ERROR: Google Play Services non ha restituito un risultato."
                : value;
    }

    /**
     * Rimuove dalla cache Play Services il token che Google Drive ha rifiutato.
     * Il chiamante è un worker Rust, quindi l'attesa del Task non blocca la UI.
     */
    public String clearGoogleDriveAccessToken(String accessToken) {
        if (accessToken == null || accessToken.trim().isEmpty()) {
            return "ERROR: Token Google vuoto: impossibile eliminare la credenziale dalla cache.";
        }

        try {
            ClearTokenRequest request = ClearTokenRequest.builder()
                    .setToken(accessToken)
                    .build();
            Tasks.await(
                    authorizationGateway().clearToken(request),
                    60,
                    TimeUnit.SECONDS);
            android.util.Log.i("Ciao-GUI",
                    "Token Google rifiutato rimosso dalla cache di Play Services.");
            return "OK";
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            return "ERROR: Attesa della rimozione del token Google interrotta.";
        } catch (Exception error) {
            return "ERROR: Rimozione del token Google dalla cache fallita: "
                    + error.getMessage();
        }
    }

    private void beginGoogleDriveAuthorization() {
        AuthorizationRequest.Builder requestBuilder = AuthorizationRequest.builder()
                .setRequestedScopes(Collections.singletonList(new Scope(DRIVE_FILE_SCOPE)));

        // Dopo la prima autorizzazione riutilizza l'account scelto dall'utente.
        // Il valore è salvato nelle preferenze private dell'app; non è un token.
        Account savedAccount = loadSavedGoogleAccount();
        if (savedAccount != null) {
            requestBuilder.setAccount(savedAccount);
        }

        AuthorizationRequest request = requestBuilder.build();

        authorizationGateway().authorize(request)
                .addOnSuccessListener(this::handleAuthorizationResult)
                .addOnFailureListener(error ->
                        completeAuthorization("ERROR: Richiesta di autorizzazione Google fallita: "
                                + error.getMessage()));
    }

    private void handleAuthorizationResult(AuthorizationResult result) {
        if (!result.hasResolution()) {
            rememberAuthorizedAccount(result);
            String accessToken = result.getAccessToken();
            if (accessToken == null || accessToken.isEmpty()) {
                completeAuthorization("ERROR: Google non ha restituito un access token per Drive.");
            } else {
                completeAuthorization(accessToken);
            }
            return;
        }

        try {
            if (result.getPendingIntent() == null) {
                completeAuthorization("ERROR: Google ha richiesto il consenso ma non ha fornito un PendingIntent.");
                return;
            }
            startIntentSenderForResult(
                    result.getPendingIntent().getIntentSender(),
                    REQUEST_GOOGLE_DRIVE_AUTH,
                    null,
                    0,
                    0,
                    0);
        } catch (IntentSender.SendIntentException error) {
            completeAuthorization("ERROR: Impossibile aprire il consenso Google: "
                    + error.getMessage());
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQUEST_GOOGLE_DRIVE_AUTH) {
            return;
        }

        if (resultCode != RESULT_OK || data == null) {
            completeAuthorization("ERROR: Autorizzazione Google annullata dall'utente.");
            return;
        }

        try {
            AuthorizationResult result =
                    authorizationGateway().getAuthorizationResultFromIntent(data);
            rememberAuthorizedAccount(result);
            String accessToken = result.getAccessToken();
            if (accessToken == null || accessToken.isEmpty()) {
                completeAuthorization("ERROR: Google non ha restituito un access token per Drive.");
            } else {
                completeAuthorization(accessToken);
            }
        } catch (Exception error) {
            completeAuthorization("ERROR: Lettura del risultato di autorizzazione Google fallita: "
                    + error.getMessage());
        }
    }


    private Account loadSavedGoogleAccount() {
        SharedPreferences preferences =
                getSharedPreferences(AUTH_PREFERENCES, MODE_PRIVATE);
        String accountName = preferences.getString(KEY_GOOGLE_ACCOUNT_NAME, null);
        if (accountName == null || accountName.trim().isEmpty()) {
            return null;
        }
        return new Account(accountName, GOOGLE_ACCOUNT_TYPE);
    }

    /**
     * AuthorizationResult non espone direttamente l'Account Android.
     * Google mantiene questa conversione di compatibilità per i client che
     * devono ancora usare GoogleSignInAccount/Account con AuthorizationClient.
     */
    @SuppressWarnings("deprecation")
    private void rememberAuthorizedAccount(AuthorizationResult result) {
        try {
            com.google.android.gms.auth.api.signin.GoogleSignInAccount legacyAccount =
                    result.toGoogleSignInAccount();
            Account account = legacyAccount == null ? null : legacyAccount.getAccount();
            if (account == null || account.name == null || account.name.trim().isEmpty()) {
                android.util.Log.w("Ciao-GUI",
                        "Google non ha esposto l'account selezionato; la selezione verrà riproposta.");
                return;
            }

            getSharedPreferences(AUTH_PREFERENCES, MODE_PRIVATE)
                    .edit()
                    .putString(KEY_GOOGLE_ACCOUNT_NAME, account.name)
                    .apply();
            android.util.Log.i("Ciao-GUI",
                    "Account Google selezionato salvato per le autorizzazioni successive.");
        } catch (RuntimeException error) {
            android.util.Log.w("Ciao-GUI",
                    "Impossibile memorizzare l'account Google selezionato.", error);
        }
    }

    private void completeAuthorization(String value) {
        synchronized (authorizationLock) {
            if (authorizationLatch == null || authorizationResponse == null) {
                return;
            }
            authorizationResponse.set(value);
            authorizationLatch.countDown();
            authorizationLatch = null;
            authorizationResponse = null;
        }
    }
}
