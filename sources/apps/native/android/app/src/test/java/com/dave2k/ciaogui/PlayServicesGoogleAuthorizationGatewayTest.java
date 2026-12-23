package com.dave2k.ciaogui;

import static org.junit.Assert.assertSame;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import android.content.Intent;

import com.google.android.gms.auth.api.identity.AuthorizationClient;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;

import org.junit.Before;
import org.junit.Test;

/** Test unitari JVM: il client Play Services è sempre un mock. */
public final class PlayServicesGoogleAuthorizationGatewayTest {
    private AuthorizationClient client;
    private GoogleAuthorizationGateway gateway;

    @Before
    public void setUp() {
        client = mock(AuthorizationClient.class);
        gateway = new PlayServicesGoogleAuthorizationGateway(client);
    }

    @Test
    public void authorizeForwardsRequestAndReturnsPendingTaskUnchanged() {
        AuthorizationRequest request = mock(AuthorizationRequest.class);
        Task<AuthorizationResult> expected = Tasks.forResult(mock(AuthorizationResult.class));
        when(client.authorize(request)).thenReturn(expected);

        assertSame(expected, gateway.authorize(request));
        verify(client).authorize(request);
    }

    @Test
    public void clearTokenForwardsRequestAndPreservesFailureTask() {
        ClearTokenRequest request = mock(ClearTokenRequest.class);
        Exception failure = new IllegalStateException("synthetic clear-token failure");
        Task<Void> expected = Tasks.forException(failure);
        when(client.clearToken(request)).thenReturn(expected);

        assertSame(expected, gateway.clearToken(request));
        verify(client).clearToken(request);
    }

    @Test
    public void authorizationResultIsReadThroughTheGateway() throws Exception {
        Intent intent = mock(Intent.class);
        AuthorizationResult expected = mock(AuthorizationResult.class);
        when(client.getAuthorizationResultFromIntent(intent)).thenReturn(expected);

        assertSame(expected, gateway.getAuthorizationResultFromIntent(intent));
        verify(client).getAuthorizationResultFromIntent(intent);
    }
}
