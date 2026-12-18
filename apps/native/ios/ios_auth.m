#import <AuthenticationServices/AuthenticationServices.h>
#import <UIKit/UIKit.h>

#include <dispatch/dispatch.h>
#include <stdlib.h>
#include <string.h>

@interface CiaoAuthPresentationContext : NSObject <ASWebAuthenticationPresentationContextProviding>
@end

@implementation CiaoAuthPresentationContext

- (ASPresentationAnchor)presentationAnchorForWebAuthenticationSession:(ASWebAuthenticationSession *)session {
    UIApplication *application = [UIApplication sharedApplication];

    for (UIScene *scene in application.connectedScenes) {
        if (![scene isKindOfClass:[UIWindowScene class]]) {
            continue;
        }

        UIWindowScene *windowScene = (UIWindowScene *)scene;
        for (UIWindow *window in windowScene.windows) {
            if (window.isKeyWindow) {
                return window;
            }
        }

        UIWindow *firstWindow = windowScene.windows.firstObject;
        if (firstWindow != nil) {
            return firstWindow;
        }
    }

    UIWindow *applicationWindow = application.windows.firstObject;
    if (applicationWindow != nil) {
        return applicationWindow;
    }

    return [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
}

@end

static ASWebAuthenticationSession *ciao_authentication_session;
static CiaoAuthPresentationContext *ciao_presentation_context;

static char *ciao_copy_string(NSString *value) {
    const char *utf8 = value.UTF8String;
    return utf8 == NULL ? NULL : strdup(utf8);
}

char *ciao_ios_authenticate(
    const char *url_value,
    const char *callback_scheme_value,
    char **error_out
) {
    @autoreleasepool {
        if (error_out != NULL) {
            *error_out = NULL;
        }

        if (url_value == NULL || callback_scheme_value == NULL) {
            if (error_out != NULL) {
                *error_out = strdup("Parametri della sessione OAuth iOS non validi.");
            }
            return NULL;
        }

        NSString *url_string = [NSString stringWithUTF8String:url_value];
        NSString *callback_scheme = [NSString stringWithUTF8String:callback_scheme_value];
        NSURL *authorization_url = url_string == nil ? nil : [NSURL URLWithString:url_string];

        if (authorization_url == nil || callback_scheme.length == 0) {
            if (error_out != NULL) {
                *error_out = strdup("URL o schema callback OAuth iOS non valido.");
            }
            return NULL;
        }

        dispatch_semaphore_t completed = dispatch_semaphore_create(0);
        __block char *callback_value = NULL;
        __block char *failure_value = NULL;

        dispatch_async(dispatch_get_main_queue(), ^{
            @autoreleasepool {
                if (ciao_authentication_session != nil) {
                    failure_value = strdup("È già attiva una sessione di autenticazione Google.");
                    dispatch_semaphore_signal(completed);
                    return;
                }

                ciao_presentation_context = [[CiaoAuthPresentationContext alloc] init];
                ciao_authentication_session = [[ASWebAuthenticationSession alloc]
                    initWithURL:authorization_url
                    callbackURLScheme:callback_scheme
                    completionHandler:^(NSURL * _Nullable callback_url, NSError * _Nullable error) {
                        if (callback_url != nil) {
                            callback_value = ciao_copy_string(callback_url.absoluteString);
                        } else if (error != nil &&
                                   [error.domain isEqualToString:ASWebAuthenticationSessionErrorDomain] &&
                                   error.code == ASWebAuthenticationSessionErrorCodeCanceledLogin) {
                            failure_value = strdup("Autorizzazione Google annullata dall'utente.");
                        } else if (error != nil) {
                            failure_value = ciao_copy_string(error.localizedDescription);
                        } else {
                            failure_value = strdup("La sessione di autenticazione iOS è terminata senza callback.");
                        }

                        ciao_authentication_session = nil;
                        ciao_presentation_context = nil;
                        dispatch_semaphore_signal(completed);
                    }];

                ciao_authentication_session.presentationContextProvider = ciao_presentation_context;
                ciao_authentication_session.prefersEphemeralWebBrowserSession = NO;

                if (![ciao_authentication_session start]) {
                    ciao_authentication_session = nil;
                    ciao_presentation_context = nil;
                    failure_value = strdup("Impossibile avviare la sessione di autenticazione Google su iOS.");
                    dispatch_semaphore_signal(completed);
                }
            }
        });

        long wait_result = dispatch_semaphore_wait(
            completed,
            dispatch_time(DISPATCH_TIME_NOW, 180LL * NSEC_PER_SEC)
        );

        if (wait_result != 0) {
            dispatch_async(dispatch_get_main_queue(), ^{
                [ciao_authentication_session cancel];
            });
            dispatch_semaphore_wait(completed, DISPATCH_TIME_FOREVER);

            free(callback_value);
            free(failure_value);
            if (error_out != NULL) {
                *error_out = strdup("Autorizzazione Google scaduta: nessun callback ricevuto entro 3 minuti.");
            }
            return NULL;
        }

        if (failure_value != NULL) {
            if (error_out != NULL) {
                *error_out = failure_value;
            } else {
                free(failure_value);
            }
            free(callback_value);
            return NULL;
        }

        return callback_value;
    }
}

void ciao_ios_free_string(char *value) {
    free(value);
}
