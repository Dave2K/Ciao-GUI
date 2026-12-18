package com.dave2k.ciaogui;

import android.app.NativeActivity;
import android.content.Intent;
import android.content.IntentSender;

import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.Identity;
import com.google.android.gms.common.api.Scope;

import java.util.Collections;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

/**
 * NativeActivity Slint con bridge per Google AuthorizationClient.
 * Il metodo pubblico è invocato da un worker Rust e attende senza bloccare Slint.
 */
public final class CiaoActivity extends NativeActivity {
    private static final int REQUEST_GOOGLE_DRIVE_AUTH = 0xCA10;
    private static final String DRIVE_FILE_SCOPE =
            "https://www.googleapis.com/auth/drive.file";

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

    private void beginGoogleDriveAuthorization() {
        AuthorizationRequest request = AuthorizationRequest.builder()
                .setRequestedScopes(Collections.singletonList(new Scope(DRIVE_FILE_SCOPE)))
                .build();

        Identity.getAuthorizationClient(this)
                .authorize(request)
                .addOnSuccessListener(this::handleAuthorizationResult)
                .addOnFailureListener(error ->
                        completeAuthorization("ERROR: Richiesta di autorizzazione Google fallita: "
                                + error.getMessage()));
    }

    private void handleAuthorizationResult(AuthorizationResult result) {
        if (!result.hasResolution()) {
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
                    Identity.getAuthorizationClient(this).getAuthorizationResultFromIntent(data);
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
