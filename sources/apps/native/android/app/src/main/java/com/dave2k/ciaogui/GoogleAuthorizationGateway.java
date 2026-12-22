package com.dave2k.ciaogui;

import android.content.Intent;

import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.common.api.ApiException;
import com.google.android.gms.tasks.Task;

/**
 * Confine sostituibile tra il flusso applicativo e Google Play Services.
 * I test forniscono un fake senza account, rete o credenziali reali.
 */
public interface GoogleAuthorizationGateway {
    Task<AuthorizationResult> authorize(AuthorizationRequest request);
    Task<Void> clearToken(ClearTokenRequest request);
    AuthorizationResult getAuthorizationResultFromIntent(Intent intent) throws ApiException;
}
