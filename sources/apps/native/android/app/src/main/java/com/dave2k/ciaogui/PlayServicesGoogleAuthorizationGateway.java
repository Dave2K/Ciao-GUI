package com.dave2k.ciaogui;

import android.content.Intent;

import com.google.android.gms.auth.api.identity.AuthorizationClient;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.tasks.Task;

import java.util.Objects;

/** Adapter di produzione: inoltra le operazioni al client Play Services. */
public final class PlayServicesGoogleAuthorizationGateway implements GoogleAuthorizationGateway {
    private final AuthorizationClient client;

    public PlayServicesGoogleAuthorizationGateway(AuthorizationClient client) {
        this.client = Objects.requireNonNull(client, "client");
    }

    @Override
    public Task<AuthorizationResult> authorize(AuthorizationRequest request) {
        return client.authorize(request);
    }

    @Override
    public Task<Void> clearToken(ClearTokenRequest request) {
        return client.clearToken(request);
    }

    @Override
    public AuthorizationResult getAuthorizationResultFromIntent(Intent intent) throws ApiException {
        return client.getAuthorizationResultFromIntent(intent);
    }
}
