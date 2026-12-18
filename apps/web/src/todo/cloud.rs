//! Interoperabilita browser per OAuth Google e API del backend locale.

use js_sys::{Promise, Reflect};
use wasm_bindgen::{prelude::*, JsValue};
use wasm_bindgen_futures::JsFuture;

const API_BASE: &str = "http://127.0.0.1:8081/api";

#[wasm_bindgen(inline_js = r#"
const CIAO_GOOGLE_DRIVE_API = "http://127.0.0.1:8081/api";
const CIAO_GOOGLE_DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file";

async function ciaoDriveRequest(path, method = "GET", body = undefined) {
    const headers = {};
    const options = {
        method,
        mode: "cors",
        cache: "no-store",
        headers
    };
    if (body !== undefined) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    const response = await fetch(CIAO_GOOGLE_DRIVE_API + path, options);
    let payload;
    try {
        payload = await response.json();
    } catch (_) {
        payload = {};
    }
    if (!response.ok) {
        throw new Error(payload.error || ("Richiesta Google Drive fallita (HTTP " + response.status + ")."));
    }
    return payload;
}

export function ciaoDriveConfig() {
    return ciaoDriveRequest("/config");
}

export function ciaoDriveStatus() {
    return ciaoDriveRequest("/drive/status");
}

// Questa funzione viene chiamata direttamente dal click dell'utente:
// requestCode() apre il popup prima di cedere il controllo al ciclo asincrono.
export function ciaoDriveAuthorize(clientId) {
    const oauth = globalThis.google?.accounts?.oauth2;
    if (!oauth) {
        return Promise.reject(new Error("Google Identity Services non è ancora pronto. Attendi qualche secondo e riprova."));
    }

    return new Promise((resolve, reject) => {
        let settled = false;
        const fail = (error) => {
            if (!settled) {
                settled = true;
                reject(error instanceof Error ? error : new Error(String(error)));
            }
        };

        try {
            const client = oauth.initCodeClient({
                client_id: clientId,
                scope: CIAO_GOOGLE_DRIVE_SCOPE,
                include_granted_scopes: true,
                ux_mode: "popup",
                select_account: true,
                callback: async (response) => {
                    if (response.error) {
                        fail(new Error(response.error_description || ("Autorizzazione Google non completata: " + response.error)));
                        return;
                    }
                    if (!response.code) {
                        fail(new Error("Google non ha restituito il codice di autorizzazione."));
                        return;
                    }

                    try {
                        const result = await fetch(CIAO_GOOGLE_DRIVE_API + "/oauth/code", {
                            method: "POST",
                            mode: "cors",
                            cache: "no-store",
                            headers: {
                                "Content-Type": "application/json",
                                "X-Requested-With": "XmlHttpRequest"
                            },
                            body: JSON.stringify({ code: response.code })
                        });
                        let payload;
                        try {
                            payload = await result.json();
                        } catch (_) {
                            payload = {};
                        }
                        if (!result.ok) {
                            throw new Error(payload.error || ("Scambio del codice OAuth fallito (HTTP " + result.status + ")."));
                        }
                        if (!settled) {
                            settled = true;
                            resolve(payload);
                        }
                    } catch (error) {
                        fail(error);
                    }
                },
                error_callback: (error) => {
                    const reason = error?.type || "errore sconosciuto";
                    fail(new Error("Popup OAuth Google non disponibile: " + reason + "."));
                }
            });
            client.requestCode();
        } catch (error) {
            fail(error);
        }
    });
}

export function ciaoDriveExport(content) {
    return ciaoDriveRequest("/drive/export", "POST", { content });
}

export function ciaoDriveImport() {
    return ciaoDriveRequest("/drive/import", "POST", {});
}
"#)]
extern "C" {
    #[wasm_bindgen(js_name = ciaoDriveConfig)]
    fn js_drive_config() -> Promise;

    #[wasm_bindgen(js_name = ciaoDriveStatus)]
    fn js_drive_status() -> Promise;

    #[wasm_bindgen(js_name = ciaoDriveAuthorize)]
    fn js_drive_authorize(client_id: &str) -> Promise;

    #[wasm_bindgen(js_name = ciaoDriveExport)]
    fn js_drive_export(content: &str) -> Promise;

    #[wasm_bindgen(js_name = ciaoDriveImport)]
    fn js_drive_import() -> Promise;
}

/// Avvia sincronicamente il popup OAuth dal gestore del click utente.
pub(super) fn begin_authorization(client_id: &str) -> Promise {
    js_drive_authorize(client_id)
}

pub(super) async fn load_client_id() -> Result<Option<String>, String> {
    let value = JsFuture::from(js_drive_config())
        .await
        .map_err(js_error)?;
    let client_id = Reflect::get(&value, &JsValue::from_str("client_id"))
        .map_err(js_error)?
        .as_string()
        .filter(|value| !value.trim().is_empty());
    Ok(client_id)
}

pub(super) async fn status() -> Result<(bool, bool), String> {
    let value = JsFuture::from(js_drive_status())
        .await
        .map_err(js_error)?;
    let configured = Reflect::get(&value, &JsValue::from_str("configured"))
        .map_err(js_error)?
        .as_bool()
        .unwrap_or(false);
    let connected = Reflect::get(&value, &JsValue::from_str("connected"))
        .map_err(js_error)?
        .as_bool()
        .unwrap_or(false);
    Ok((configured, connected))
}

pub(super) async fn authorize(promise: Promise) -> Result<(), String> {
    JsFuture::from(promise)
        .await
        .map(|_| ())
        .map_err(js_error)
}

pub(super) async fn export(content: &str) -> Result<(), String> {
    JsFuture::from(js_drive_export(content))
        .await
        .map(|_| ())
        .map_err(js_error)
}

pub(super) async fn import() -> Result<String, String> {
    let value = JsFuture::from(js_drive_import())
        .await
        .map_err(js_error)?;
    Reflect::get(&value, &JsValue::from_str("content"))
        .map_err(js_error)?
        .as_string()
        .ok_or_else(|| "Il backend non ha restituito il contenuto del backup.".to_owned())
}

fn js_error(error: JsValue) -> String {
    if let Some(message) = error.as_string() {
        return message;
    }
    if let Ok(message) = Reflect::get(&error, &JsValue::from_str("message")) {
        if let Some(message) = message.as_string() {
            return message;
        }
    }
    format!("Errore browser: {error:?}")
}
