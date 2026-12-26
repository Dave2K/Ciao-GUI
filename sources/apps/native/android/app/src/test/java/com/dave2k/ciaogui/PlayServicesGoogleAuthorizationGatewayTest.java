package com.dave2k.ciaogui;

import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import com.google.android.gms.auth.api.identity.AuthorizationClient;
import com.google.android.gms.auth.api.identity.AuthorizationRequest;
import com.google.android.gms.auth.api.identity.AuthorizationResult;
import com.google.android.gms.auth.api.identity.ClearTokenRequest;
import com.google.android.gms.common.api.Scope;
import com.google.android.gms.tasks.Task;
import com.google.android.gms.tasks.Tasks;

import org.junit.Test;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.Collections;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

/** Test JVM del gateway senza mock strumentali di classi Android o Google. */
public final class PlayServicesGoogleAuthorizationGatewayTest {

    @Test
    public void authorizeForwardsRequestAndReturnsPendingTaskUnchanged() {
        AuthorizationRequest request = AuthorizationRequest.builder()
                .setRequestedScopes(Collections.singletonList(
                        new Scope("https://www.googleapis.com/auth/drive.file")))
                .build();
        AuthorizationResult result = new AuthorizationResult(
                null, null, null, Collections.emptyList(), null, null, null);
        Task<AuthorizationResult> expected = Tasks.forResult(result);
        AtomicReference<AuthorizationRequest> forwarded = new AtomicReference<>();

        AuthorizationClient client = client((proxy, method, args) -> {
            if ("authorize".equals(method.getName())) {
                forwarded.set((AuthorizationRequest) args[0]);
                return expected;
            }
            throw new UnsupportedOperationException(method.getName());
        });

        GoogleAuthorizationGateway gateway = new PlayServicesGoogleAuthorizationGateway(client);

        assertSame(expected, gateway.authorize(request));
        assertSame(request, forwarded.get());
    }

    @Test
    public void clearTokenForwardsRequestAndPreservesFailureTask() {
        ClearTokenRequest request = ClearTokenRequest.builder()
                .setToken("synthetic-access-token")
                .build();
        Exception failure = new IllegalStateException("synthetic clear-token failure");
        Task<Void> expected = Tasks.forException(failure);
        AtomicReference<ClearTokenRequest> forwarded = new AtomicReference<>();

        AuthorizationClient client = client((proxy, method, args) -> {
            if ("clearToken".equals(method.getName())) {
                forwarded.set((ClearTokenRequest) args[0]);
                return expected;
            }
            throw new UnsupportedOperationException(method.getName());
        });

        GoogleAuthorizationGateway gateway = new PlayServicesGoogleAuthorizationGateway(client);

        assertSame(expected, gateway.clearToken(request));
        assertSame(request, forwarded.get());
    }

    @Test
    public void authorizationResultIsReadThroughTheGateway() throws Exception {
        AuthorizationResult expected = new AuthorizationResult(
                null, "synthetic-access-token", null,
                Collections.emptyList(), null, null, null);
        AtomicBoolean invoked = new AtomicBoolean();

        AuthorizationClient client = client((proxy, method, args) -> {
            if ("getAuthorizationResultFromIntent".equals(method.getName())) {
                assertTrue(args != null && args.length == 1);
                assertNull(args[0]);
                invoked.set(true);
                return expected;
            }
            throw new UnsupportedOperationException(method.getName());
        });

        GoogleAuthorizationGateway gateway = new PlayServicesGoogleAuthorizationGateway(client);

        assertSame(expected, gateway.getAuthorizationResultFromIntent(null));
        assertTrue(invoked.get());
    }

    private static AuthorizationClient client(InvocationHandler handler) {
        return (AuthorizationClient) Proxy.newProxyInstance(
                AuthorizationClient.class.getClassLoader(),
                new Class<?>[] {AuthorizationClient.class},
                handler);
    }
}
