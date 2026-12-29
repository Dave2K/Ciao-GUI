//! Primo provider cloud Native: trasferimento di un file JSON con Google Drive.
//!
//! Il modulo è compilato su Linux, Windows, macOS e iOS. L'API esposta ai
//! moduli applicativi è limitata a upload/download: non contiene logica To Do,
//! navigazione, cartelle o sincronizzazione.

#[cfg(not(target_os = "android"))]
use base64::{Engine as _, engine::general_purpose::URL_SAFE_NO_PAD};
#[cfg(not(any(target_os = "ios", target_os = "android")))]
use keyring::{Entry, Error as KeyringError};
#[cfg(not(target_os = "android"))]
use rand::{RngCore, rngs::OsRng};
use reqwest::blocking::Client;
use serde::Deserialize;
use serde_json::{Map, Value, json};
#[cfg(not(target_os = "android"))]
use sha2::{Digest, Sha256};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

#[cfg(not(target_os = "android"))]
use std::collections::HashMap;

#[cfg(not(any(target_os = "ios", target_os = "android")))]
use std::{
    env, fs,
    io::{BufRead, BufReader, Write},
    net::{TcpListener, TcpStream},
    path::PathBuf,
    process::Command,
    thread,
    time::Instant,
};

#[cfg(target_os = "ios")]
use std::ffi::{CStr, CString};

#[cfg(target_os = "ios")]
use std::os::raw::c_char;

#[cfg(not(target_os = "android"))]
use url::Url;

#[cfg(not(any(target_os = "ios", target_os = "android")))]
const CLIENT_ID_FILE: &str = "google-drive-client-id";
#[cfg(not(any(target_os = "ios", target_os = "android")))]
const CLIENT_SECRET_FILE: &str = "google-drive-client-secret";
#[cfg(target_os = "ios")]
const ERR_SEC_ITEM_NOT_FOUND: i32 = -25300;

#[cfg(not(target_os = "android"))]
const TOKEN_STORE_SERVICE: &str = "com.dave2k.Ciao-GUI";
#[cfg(not(target_os = "android"))]
const TOKEN_STORE_ACCOUNT: &str = "google-drive-refresh-token";
#[cfg(not(target_os = "android"))]
const DRIVE_FILE_SCOPE: &str = "https://www.googleapis.com/auth/drive.file";
#[cfg(not(target_os = "android"))]
const AUTHORIZATION_ENDPOINT: &str = "https://accounts.google.com/o/oauth2/v2/auth";
#[cfg(not(target_os = "android"))]
const TOKEN_ENDPOINT: &str = "https://oauth2.googleapis.com/token";
const FILES_ENDPOINT: &str = "https://www.googleapis.com/drive/v3/files";
const UPLOAD_ENDPOINT: &str = "https://www.googleapis.com/upload/drive/v3/files";

const BACKUP_FILE_NAME: &str = "Ciao-GUI-ToDo.json";
const BACKUP_PROPERTY_KEY: &str = "ciaoGuiBackup";
const BACKUP_PROPERTY_VALUE: &str = "todo-v1";

#[cfg(not(target_os = "android"))]
#[derive(Deserialize)]
struct TokenResponse {
    access_token: String,
    refresh_token: Option<String>,
}

#[cfg(not(target_os = "android"))]
#[derive(Deserialize)]
struct OAuthErrorResponse {
    error: Option<String>,
    error_description: Option<String>,
}

#[cfg(not(target_os = "android"))]
fn oauth_error_message(operation: &str, status: reqwest::StatusCode, body: &str) -> String {
    if let Ok(details) = serde_json::from_str::<OAuthErrorResponse>(body) {
        let code = details.error.unwrap_or_else(|| "errore OAuth".to_owned());
        let description = details.error_description.unwrap_or_default();
        if description.is_empty() {
            return format!("{operation} (HTTP {status}, {code}).");
        }
        return format!("{operation} (HTTP {status}, {code}): {description}");
    }

    let body_detail = body.chars().take(240).collect::<String>();
    if body_detail.is_empty() {
        format!("{operation} (HTTP {status}).")
    } else {
        format!("{operation} (HTTP {status}): {body_detail}")
    }
}

#[derive(Deserialize)]
struct FileList {
    #[serde(default)]
    files: Vec<DriveFile>,
}

#[derive(Deserialize)]
struct DriveFile {
    id: String,
}

#[cfg(not(target_os = "android"))]
fn pkce_challenge(verifier: &str) -> String {
    URL_SAFE_NO_PAD.encode(Sha256::digest(verifier.as_bytes()))
}

fn http_client() -> Result<Client, String> {
    let builder = Client::builder().timeout(Duration::from_secs(60));

    // Reqwest 0.13 usa su Android rustls-platform-verifier per i certificati
    // di sistema. Tale verificatore richiede inizializzazione JNI e componente
    // Kotlin; l'app usa NativeActivity Java. Per Drive usiamo quindi il bundle
    // Mozilla incluso, senza dipendere da un contesto Android non inizializzato.
    #[cfg(target_os = "android")]
    let builder = {
        let certificates = webpki_root_certs::TLS_SERVER_ROOT_CERTS
            .iter()
            .map(|certificate| reqwest::Certificate::from_der(certificate.as_ref()))
            .collect::<Result<Vec<_>, _>>()
            .map_err(|error| {
                format!("Preparazione dei certificati TLS Android fallita: {error}")
            })?;
        builder.tls_certs_only(certificates)
    };

    builder
        .build()
        .map_err(|error| format!("Inizializzazione del client HTTP fallita: {error}"))
}

pub(crate) fn upload_todo_json(content: &str) -> Result<(), String> {
    let client = http_client()?;
    with_drive_access_token(&client, |client, access_token| {
        upload_text_file(
            client,
            access_token,
            BACKUP_FILE_NAME,
            BACKUP_PROPERTY_KEY,
            BACKUP_PROPERTY_VALUE,
            "application/json",
            content,
        )
    })
}

pub(crate) fn download_todo_json() -> Result<String, String> {
    let client = http_client()?;
    with_drive_access_token(&client, |client, access_token| {
        download_text_file(
            client,
            access_token,
            BACKUP_PROPERTY_KEY,
            BACKUP_PROPERTY_VALUE,
        )
    })
}

#[cfg(not(target_os = "android"))]
fn with_drive_access_token<T>(
    client: &Client,
    operation: impl Fn(&Client, &str) -> Result<T, String>,
) -> Result<T, String> {
    let access_token = access_token(client)?;
    operation(client, &access_token)
}

#[cfg(target_os = "android")]
fn with_drive_access_token<T>(
    client: &Client,
    operation: impl Fn(&Client, &str) -> Result<T, String>,
) -> Result<T, String> {
    let current_access_token = access_token(client)?;
    with_single_unauthorized_retry(
        current_access_token,
        |token| operation(client, token),
        |token| {
            crate::logging::warn(format_args!(
                "Google Drive ha rifiutato il token Android (HTTP 401); rinnovo una sola volta."
            ));
            crate::android::clear_google_drive_access_token(token)
                .map_err(|clear_error| format!(
                    "Google Drive ha rifiutato il token (HTTP 401) e la rimozione dalla cache è fallita: {clear_error}"
                ))
        },
        || access_token(client),
    )
}

// Logica pura condivisa con i test host: dopo un 401 invalida il token,
// ne richiede uno nuovo e ripete l'operazione una sola volta.
#[cfg(any(target_os = "android", test))]
fn with_single_unauthorized_retry<T>(
    current_token: String,
    operation: impl Fn(&str) -> Result<T, String>,
    invalidate: impl Fn(&str) -> Result<(), String>,
    refresh: impl Fn() -> Result<String, String>,
) -> Result<T, String> {
    match operation(&current_token) {
        Ok(value) => Ok(value),
        Err(error) if error.contains("401 Unauthorized") => {
            invalidate(&current_token)?;
            let refreshed_token = refresh()?;
            operation(&refreshed_token).map_err(|retry_error| {
                format!("Google Drive ha rifiutato anche il token rinnovato: {retry_error}")
            })
        }
        Err(error) => Err(error),
    }
}

/// Restituisce true quando non è ancora presente un refresh token nel portachiavi.
/// Verifica anche la configurazione OAuth prima di mostrare l'avviso del browser.
#[cfg(not(any(target_os = "ios", target_os = "android")))]
pub(crate) fn authorization_required() -> Result<bool, String> {
    let _ = read_client_id()?;
    let _ = read_client_secret()?;
    let entry = token_entry()?;

    match entry.get_password() {
        Ok(_) => Ok(false),
        Err(KeyringError::NoEntry) => Ok(true),
        Err(error) => Err(format!("Lettura del portachiavi desktop fallita: {error}")),
    }
}

#[cfg(target_os = "ios")]
pub(crate) fn authorization_required() -> Result<bool, String> {
    let _ = read_client_id()?;
    Ok(stored_refresh_token()?.is_none())
}

/// Google Play Services stabilisce se il consenso è già disponibile.
/// L'access token viene richiesto dal thread di lavoro quando serve.
#[cfg(target_os = "android")]
pub(crate) fn authorization_required() -> Result<bool, String> {
    Ok(false)
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn access_token(client: &Client) -> Result<String, String> {
    let client_id = read_client_id()?;
    let client_secret = read_client_secret()?;
    let entry = token_entry()?;

    match entry.get_password() {
        Ok(refresh_token) => {
            refresh_access_token(client, &client_id, Some(&client_secret), &refresh_token)
        }
        Err(KeyringError::NoEntry) => authorize(client, &client_id, &client_secret, &entry),
        Err(error) => Err(format!("Lettura del portachiavi desktop fallita: {error}")),
    }
}

#[cfg(target_os = "ios")]
fn access_token(client: &Client) -> Result<String, String> {
    let client_id = read_client_id()?;

    match stored_refresh_token()? {
        Some(refresh_token) => refresh_access_token(client, &client_id, None, &refresh_token),
        None => authorize_ios(client, &client_id),
    }
}

/// Google AuthorizationClient restituisce un token temporaneo e gestisce i consensi successivi.
#[cfg(target_os = "android")]
fn access_token(_client: &Client) -> Result<String, String> {
    crate::android::request_google_drive_access_token()
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn read_client_id() -> Result<String, String> {
    if let Ok(value) = env::var("CIAO_GUI_GOOGLE_CLIENT_ID") {
        let value = value.trim();
        if !value.is_empty() {
            return Ok(value.to_owned());
        }
    }

    let directories = robius_directories::ProjectDirs::from("com", "Dave2K", "Ciao-GUI")
        .ok_or_else(|| "Directory di configurazione Ciao-GUI non individuabile.".to_owned())?;
    let path: PathBuf = directories.config_dir().join(CLIENT_ID_FILE);
    let value = fs::read_to_string(&path).map_err(|error| {
        if error.kind() == std::io::ErrorKind::NotFound {
            format!(
                "Client ID Google non configurato. Crea il file {} seguendo docs/development/google-drive-proof-of-concept.md.",
                path.display()
            )
        } else {
            format!("Lettura del Client ID Google fallita: {error}")
        }
    })?;
    let value = value.trim();
    if value.is_empty() {
        return Err(format!("Il file {} è vuoto.", path.display()));
    }
    Ok(value.to_owned())
}

#[cfg(target_os = "ios")]
fn read_client_id() -> Result<String, String> {
    option_env!("CIAO_GUI_GOOGLE_IOS_CLIENT_ID")
        .map(str::trim)
        .filter(|value| !value.is_empty())
        .map(str::to_owned)
        .ok_or_else(|| {
            concat!(
                "Client ID OAuth iOS non configurato. Sul Mac usato per la build crea il file ",
                "~/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id ",
                "e ricompila Ciao-GUI per iOS."
            )
            .to_owned()
        })
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn read_client_secret() -> Result<String, String> {
    if let Ok(value) = env::var("CIAO_GUI_GOOGLE_CLIENT_SECRET") {
        let value = value.trim();
        if !value.is_empty() {
            return Ok(value.to_owned());
        }
    }

    let directories = robius_directories::ProjectDirs::from("com", "Dave2K", "Ciao-GUI")
        .ok_or_else(|| "Directory di configurazione Ciao-GUI non individuabile.".to_owned())?;
    let path: PathBuf = directories.config_dir().join(CLIENT_SECRET_FILE);
    let value = fs::read_to_string(&path).map_err(|error| {
        if error.kind() == std::io::ErrorKind::NotFound {
            format!(
                "Client Secret Google non configurato. Crea il file {} seguendo docs/development/google-drive-proof-of-concept.md.",
                path.display()
            )
        } else {
            format!("Lettura del Client Secret Google fallita: {error}")
        }
    })?;
    let value = value.trim();
    if value.is_empty() {
        return Err(format!("Il file {} è vuoto.", path.display()));
    }
    Ok(value.to_owned())
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn token_entry() -> Result<Entry, String> {
    Entry::new(TOKEN_STORE_SERVICE, TOKEN_STORE_ACCOUNT)
        .map_err(|error| format!("Portachiavi del sistema non disponibile: {error}"))
}

#[cfg(target_os = "ios")]
fn stored_refresh_token() -> Result<Option<String>, String> {
    match security_framework::passwords::get_generic_password(
        TOKEN_STORE_SERVICE,
        TOKEN_STORE_ACCOUNT,
    ) {
        Ok(value) => String::from_utf8(value).map(Some).map_err(|error| {
            format!("Il refresh token nel Portachiavi iOS non è UTF-8 valido: {error}")
        }),
        // errSecItemNotFound: non è ancora stato salvato alcun refresh token.
        Err(error) if error.code() == ERR_SEC_ITEM_NOT_FOUND => Ok(None),
        Err(error) => Err(format!("Lettura del Portachiavi iOS fallita: {error}")),
    }
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn save_refresh_token(entry: &Entry, refresh_token: &str) -> Result<(), String> {
    entry
        .set_password(refresh_token)
        .map_err(|error| format!("Salvataggio nel portachiavi desktop fallito: {error}"))
}

#[cfg(target_os = "ios")]
fn save_refresh_token(refresh_token: &str) -> Result<(), String> {
    security_framework::passwords::set_generic_password(
        TOKEN_STORE_SERVICE,
        TOKEN_STORE_ACCOUNT,
        refresh_token.as_bytes(),
    )
    .map_err(|error| format!("Salvataggio nel Portachiavi iOS fallito: {error}"))
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn clear_refresh_token() {
    if let Ok(entry) = token_entry() {
        let _ = entry.delete_credential();
    }
}

#[cfg(target_os = "ios")]
fn clear_refresh_token() {
    match security_framework::passwords::delete_generic_password(
        TOKEN_STORE_SERVICE,
        TOKEN_STORE_ACCOUNT,
    ) {
        Ok(()) => {}
        Err(error) if error.code() == ERR_SEC_ITEM_NOT_FOUND => {}
        Err(error) => crate::logging::error(format_args!(
            "Eliminazione del refresh token dal Portachiavi iOS fallita: {error}"
        )),
    }
}

#[cfg(not(target_os = "android"))]
fn refresh_access_token(
    client: &Client,
    client_id: &str,
    client_secret: Option<&str>,
    refresh_token: &str,
) -> Result<String, String> {
    let response = match client_secret {
        Some(client_secret) => client
            .post(TOKEN_ENDPOINT)
            .form(&[
                ("client_id", client_id),
                ("client_secret", client_secret),
                ("refresh_token", refresh_token),
                ("grant_type", "refresh_token"),
            ])
            .send(),
        None => client
            .post(TOKEN_ENDPOINT)
            .form(&[
                ("client_id", client_id),
                ("refresh_token", refresh_token),
                ("grant_type", "refresh_token"),
            ])
            .send(),
    }
    .map_err(|error| format!("Connessione al servizio OAuth Google fallita: {error}"))?;

    if !response.status().is_success() {
        let status = response.status();
        let body = response.text().unwrap_or_default();
        if status == reqwest::StatusCode::BAD_REQUEST && body.contains("invalid_grant") {
            clear_refresh_token();
            return Err(oauth_error_message(
                "Autorizzazione Google scaduta o revocata",
                status,
                &body,
            ));
        }
        return Err(oauth_error_message(
            "Aggiornamento dell'autorizzazione Google fallito",
            status,
            &body,
        ));
    }

    let tokens: TokenResponse = response
        .json()
        .map_err(|error| format!("Risposta OAuth Google non valida: {error}"))?;
    Ok(tokens.access_token)
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn authorize(
    client: &Client,
    client_id: &str,
    client_secret: &str,
    entry: &Entry,
) -> Result<String, String> {
    let listener = TcpListener::bind("127.0.0.1:0")
        .map_err(|error| format!("Avvio del callback OAuth locale fallito: {error}"))?;
    listener
        .set_nonblocking(true)
        .map_err(|error| format!("Configurazione del callback OAuth fallita: {error}"))?;
    let port = listener
        .local_addr()
        .map_err(|error| format!("Lettura della porta OAuth locale fallita: {error}"))?
        .port();
    let redirect_uri = format!("http://127.0.0.1:{port}");

    let mut verifier_bytes = [0_u8; 32];
    OsRng.fill_bytes(&mut verifier_bytes);
    let verifier = URL_SAFE_NO_PAD.encode(verifier_bytes);
    let challenge = pkce_challenge(&verifier);

    let mut state_bytes = [0_u8; 32];
    OsRng.fill_bytes(&mut state_bytes);
    let state = URL_SAFE_NO_PAD.encode(state_bytes);

    let mut authorization_url = Url::parse(AUTHORIZATION_ENDPOINT)
        .map_err(|error| format!("URL OAuth Google non valido: {error}"))?;
    authorization_url
        .query_pairs_mut()
        .append_pair("client_id", client_id)
        .append_pair("redirect_uri", &redirect_uri)
        .append_pair("response_type", "code")
        .append_pair("scope", DRIVE_FILE_SCOPE)
        .append_pair("state", &state)
        .append_pair("code_challenge", &challenge)
        .append_pair("code_challenge_method", "S256")
        .append_pair("access_type", "offline")
        .append_pair("prompt", "consent");

    open_system_browser(authorization_url.as_str())?;

    let code = wait_for_authorization_code(listener, &state)?;
    let response = client
        .post(TOKEN_ENDPOINT)
        .form(&[
            ("client_id", client_id),
            ("client_secret", client_secret),
            ("code", code.as_str()),
            ("code_verifier", verifier.as_str()),
            ("grant_type", "authorization_code"),
            ("redirect_uri", redirect_uri.as_str()),
        ])
        .send()
        .map_err(|error| format!("Scambio del codice OAuth fallito: {error}"))?;

    if !response.status().is_success() {
        let status = response.status();
        let body = response.text().unwrap_or_default();
        return Err(oauth_error_message(
            "Google non ha accettato il codice di autorizzazione",
            status,
            &body,
        ));
    }

    let tokens: TokenResponse = response
        .json()
        .map_err(|error| format!("Risposta OAuth Google non valida: {error}"))?;
    let refresh_token = tokens.refresh_token.ok_or_else(|| {
        "Google non ha restituito un refresh token. Ripeti l'autorizzazione e accetta l'accesso richiesto."
            .to_owned()
    })?;
    save_refresh_token(entry, &refresh_token)?;
    Ok(tokens.access_token)
}

#[cfg(target_os = "ios")]
unsafe extern "C" {
    fn ciao_ios_authenticate(
        url: *const c_char,
        callback_scheme: *const c_char,
        error_out: *mut *mut c_char,
    ) -> *mut c_char;
    fn ciao_ios_free_string(value: *mut c_char);
}

#[cfg(target_os = "ios")]
fn authorize_ios(client: &Client, client_id: &str) -> Result<String, String> {
    let callback_scheme = ios_callback_scheme(client_id)?;
    let redirect_uri = format!("{callback_scheme}:/oauth2redirect");

    let mut verifier_bytes = [0_u8; 32];
    OsRng.fill_bytes(&mut verifier_bytes);
    let verifier = URL_SAFE_NO_PAD.encode(verifier_bytes);
    let challenge = pkce_challenge(&verifier);

    let mut state_bytes = [0_u8; 32];
    OsRng.fill_bytes(&mut state_bytes);
    let state = URL_SAFE_NO_PAD.encode(state_bytes);

    let mut authorization_url = Url::parse(AUTHORIZATION_ENDPOINT)
        .map_err(|error| format!("URL OAuth Google non valido: {error}"))?;
    authorization_url
        .query_pairs_mut()
        .append_pair("client_id", client_id)
        .append_pair("redirect_uri", &redirect_uri)
        .append_pair("response_type", "code")
        .append_pair("scope", DRIVE_FILE_SCOPE)
        .append_pair("state", &state)
        .append_pair("code_challenge", &challenge)
        .append_pair("code_challenge_method", "S256")
        .append_pair("access_type", "offline")
        .append_pair("prompt", "consent");

    let callback = run_ios_authentication_session(authorization_url.as_str(), &callback_scheme)?;
    let callback_url =
        Url::parse(&callback).map_err(|error| format!("Callback OAuth iOS non valido: {error}"))?;
    if callback_url.scheme() != callback_scheme.as_str() {
        return Err("Schema del callback OAuth iOS non corrispondente.".to_owned());
    }
    if callback_url.path() != "/oauth2redirect" {
        return Err("Percorso del callback OAuth iOS non corrispondente.".to_owned());
    }

    let mut parameters = callback_url
        .query_pairs()
        .into_owned()
        .collect::<HashMap<_, _>>();
    if let Some(fragment) = callback_url.fragment() {
        for (name, value) in url::form_urlencoded::parse(fragment.as_bytes()) {
            parameters.insert(name.into_owned(), value.into_owned());
        }
    }
    let received_state = parameters
        .get("state")
        .ok_or_else(|| "Callback OAuth iOS privo del parametro state.".to_owned())?;
    if received_state != &state {
        return Err("Verifica dello stato OAuth fallita.".to_owned());
    }

    if let Some(error) = parameters.get("error") {
        return Err(if error == "access_denied" {
            "Autorizzazione Google annullata dall'utente.".to_owned()
        } else {
            format!("Google ha interrotto l'autorizzazione: {error}.")
        });
    }

    let code = parameters
        .get("code")
        .ok_or_else(|| "Google non ha restituito il codice di autorizzazione.".to_owned())?;

    let response = client
        .post(TOKEN_ENDPOINT)
        .form(&[
            ("client_id", client_id),
            ("code", code.as_str()),
            ("code_verifier", verifier.as_str()),
            ("grant_type", "authorization_code"),
            ("redirect_uri", redirect_uri.as_str()),
        ])
        .send()
        .map_err(|error| format!("Scambio del codice OAuth iOS fallito: {error}"))?;

    if !response.status().is_success() {
        let status = response.status();
        let body = response.text().unwrap_or_default();
        return Err(oauth_error_message(
            "Google non ha accettato il codice di autorizzazione iOS",
            status,
            &body,
        ));
    }

    let tokens: TokenResponse = response
        .json()
        .map_err(|error| format!("Risposta OAuth Google non valida: {error}"))?;
    let refresh_token = tokens.refresh_token.ok_or_else(|| {
        "Google non ha restituito un refresh token. Ripeti l'autorizzazione e accetta l'accesso richiesto."
            .to_owned()
    })?;
    save_refresh_token(&refresh_token)?;
    Ok(tokens.access_token)
}

#[cfg(target_os = "ios")]
fn ios_callback_scheme(client_id: &str) -> Result<String, String> {
    let client_id_value = client_id
        .strip_suffix(".apps.googleusercontent.com")
        .filter(|value| !value.is_empty())
        .ok_or_else(|| "Il Client ID OAuth iOS non ha il formato previsto da Google.".to_owned())?;
    Ok(format!("com.googleusercontent.apps.{client_id_value}"))
}

#[cfg(target_os = "ios")]
fn run_ios_authentication_session(url: &str, callback_scheme: &str) -> Result<String, String> {
    let url = CString::new(url).map_err(|error| format!("URL OAuth iOS non valido: {error}"))?;
    let callback_scheme = CString::new(callback_scheme)
        .map_err(|error| format!("Schema callback OAuth iOS non valido: {error}"))?;
    let mut native_error: *mut c_char = std::ptr::null_mut();

    let callback =
        unsafe { ciao_ios_authenticate(url.as_ptr(), callback_scheme.as_ptr(), &mut native_error) };

    if !native_error.is_null() {
        let message = unsafe { CStr::from_ptr(native_error) }
            .to_string_lossy()
            .into_owned();
        unsafe { ciao_ios_free_string(native_error) };
        if !callback.is_null() {
            unsafe { ciao_ios_free_string(callback) };
        }
        return Err(message);
    }

    if callback.is_null() {
        return Err("La sessione di autenticazione iOS non ha restituito un callback.".to_owned());
    }

    let value = unsafe { CStr::from_ptr(callback) }
        .to_string_lossy()
        .into_owned();
    unsafe { ciao_ios_free_string(callback) };
    Ok(value)
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn open_system_browser(url: &str) -> Result<(), String> {
    #[cfg(target_os = "linux")]
    {
        Command::new("xdg-open").arg(url).spawn().map_err(|error| {
            format!("Apertura del browser di sistema fallita (xdg-open): {error}")
        })?;
    }

    #[cfg(target_os = "windows")]
    {
        // start è un comando interno di cmd.exe. Escape degli '&' nella
        // query OAuth per evitare che cmd li interpreti come separatori.
        let escaped_url = url.replace('&', "^&");
        Command::new("cmd.exe")
            .args(["/C", "start", ""])
            .arg(escaped_url)
            .spawn()
            .map_err(|error| {
                format!("Apertura del browser di sistema fallita (Windows): {error}")
            })?;
    }

    #[cfg(target_os = "macos")]
    {
        Command::new("open").arg(url).spawn().map_err(|error| {
            format!("Apertura del browser di sistema fallita (macOS, open): {error}")
        })?;
    }

    Ok(())
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn wait_for_authorization_code(
    listener: TcpListener,
    expected_state: &str,
) -> Result<String, String> {
    let deadline = Instant::now() + Duration::from_secs(180);

    while Instant::now() < deadline {
        match listener.accept() {
            Ok((mut stream, _)) => {
                let (path, parameters) = read_callback_request(&mut stream)?;
                if path != "/" {
                    send_browser_response(&mut stream, false);
                    continue;
                }

                let Some(received_state) = parameters.get("state") else {
                    send_browser_response(&mut stream, false);
                    continue;
                };
                if received_state != expected_state {
                    send_browser_response(&mut stream, false);
                    return Err("Verifica dello stato OAuth fallita.".to_owned());
                }

                if let Some(error) = parameters.get("error") {
                    send_browser_response(&mut stream, false);
                    return Err(if error == "access_denied" {
                        "Autorizzazione Google annullata dall'utente.".to_owned()
                    } else {
                        format!("Google ha interrotto l'autorizzazione: {error}.")
                    });
                }

                if let Some(code) = parameters.get("code") {
                    send_browser_response(&mut stream, true);
                    return Ok(code.clone());
                }

                send_browser_response(&mut stream, false);
            }
            Err(error) if error.kind() == std::io::ErrorKind::WouldBlock => {
                thread::sleep(Duration::from_millis(100));
            }
            Err(error) => {
                return Err(format!("Ricezione del callback OAuth fallita: {error}"));
            }
        }
    }

    Err("Autorizzazione Google scaduta: nessun callback ricevuto entro 3 minuti.".to_owned())
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn read_callback_request(
    stream: &mut TcpStream,
) -> Result<(String, HashMap<String, String>), String> {
    let mut request_line = String::new();
    {
        let mut reader = BufReader::new(stream);
        reader
            .read_line(&mut request_line)
            .map_err(|error| format!("Lettura del callback OAuth fallita: {error}"))?;
    }

    let target = request_line
        .split_whitespace()
        .nth(1)
        .ok_or_else(|| "Richiesta callback OAuth non valida.".to_owned())?;
    let callback_url = Url::parse(&format!("http://127.0.0.1{target}"))
        .map_err(|error| format!("URL callback OAuth non valido: {error}"))?;
    let parameters = callback_url
        .query_pairs()
        .into_owned()
        .collect::<HashMap<_, _>>();
    Ok((callback_url.path().to_owned(), parameters))
}

#[cfg(not(any(target_os = "ios", target_os = "android")))]
fn send_browser_response(stream: &mut TcpStream, success: bool) {
    let body = if success {
        "<!doctype html><html lang=\"it\"><meta charset=\"utf-8\"><title>Ciao-GUI</title><body><h2>Codice di autorizzazione ricevuto</h2><p>Torna a Ciao-GUI: l'app sta completando il collegamento.</p></body></html>"
    } else {
        "<!doctype html><html lang=\"it\"><meta charset=\"utf-8\"><title>Ciao-GUI</title><body><h2>Autorizzazione non completata</h2><p>Torna a Ciao-GUI per verificare il messaggio.</p></body></html>"
    };
    let response = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\nConnection: close\r\nContent-Length: {}\r\n\r\n{}",
        body.len(),
        body
    );
    let _ = stream.write_all(response.as_bytes());
}

fn upload_text_file(
    client: &Client,
    access_token: &str,
    file_name: &str,
    app_property_key: &str,
    app_property_value: &str,
    mime_type: &str,
    content: &str,
) -> Result<(), String> {
    match find_file_id(client, access_token, app_property_key, app_property_value)? {
        Some(file_id) => update_existing_file(client, access_token, &file_id, mime_type, content),
        None => create_file(
            client,
            access_token,
            file_name,
            app_property_key,
            app_property_value,
            mime_type,
            content,
        ),
    }
}

fn download_text_file(
    client: &Client,
    access_token: &str,
    app_property_key: &str,
    app_property_value: &str,
) -> Result<String, String> {
    let file_id = find_file_id(client, access_token, app_property_key, app_property_value)?
        .ok_or_else(|| {
            "Nessun archivio Ciao-GUI è presente nella root di Google Drive.".to_owned()
        })?;

    let response = client
        .get(format!("{FILES_ENDPOINT}/{file_id}?alt=media"))
        .bearer_auth(access_token)
        .send()
        .map_err(|error| format!("Download da Google Drive fallito: {error}"))?
        .error_for_status()
        .map_err(|error| format!("Google Drive non ha consentito il download: {error}"))?;

    String::from_utf8(
        response
            .bytes()
            .map_err(|error| format!("Lettura del file remoto fallita: {error}"))?
            .to_vec(),
    )
    .map_err(|error| format!("Il file remoto non contiene testo UTF-8 valido: {error}"))
}

fn find_file_id(
    client: &Client,
    access_token: &str,
    app_property_key: &str,
    app_property_value: &str,
) -> Result<Option<String>, String> {
    let key = escape_query_value(app_property_key);
    let value = escape_query_value(app_property_value);
    let query = format!(
        "appProperties has {{ key='{key}' and value='{value}' }} and 'root' in parents and trashed=false"
    );

    let response = client
        .get(FILES_ENDPOINT)
        .bearer_auth(access_token)
        .query(&[
            ("q", query.as_str()),
            ("pageSize", "2"),
            ("fields", "files(id)"),
        ])
        .send()
        .map_err(|error| format!("Ricerca del backup su Google Drive fallita: {error}"))?
        .error_for_status()
        .map_err(|error| format!("Google Drive non ha consentito la ricerca: {error}"))?;

    let files: FileList = response
        .json()
        .map_err(|error| format!("Risposta di ricerca Google Drive non valida: {error}"))?;

    select_file_id(files.files)
}

fn select_file_id(files: Vec<DriveFile>) -> Result<Option<String>, String> {
    match files.len() {
        0 => Ok(None),
        1 => Ok(files.into_iter().next().map(|file| file.id)),
        _ => Err(
            "Sono presenti più backup Ciao-GUI contrassegnati nella root di Google Drive. Nessun file è stato modificato."
                .to_owned(),
        ),
    }
}

fn escape_query_value(value: &str) -> String {
    value.replace('\\', "\\\\").replace('\'', "\\'")
}

fn update_existing_file(
    client: &Client,
    access_token: &str,
    file_id: &str,
    mime_type: &str,
    content: &str,
) -> Result<(), String> {
    client
        .patch(format!("{UPLOAD_ENDPOINT}/{file_id}?uploadType=media"))
        .bearer_auth(access_token)
        .header(reqwest::header::CONTENT_TYPE, mime_type)
        .body(content.to_owned())
        .send()
        .map_err(|error| format!("Aggiornamento del backup Google Drive fallito: {error}"))?
        .error_for_status()
        .map_err(|error| format!("Google Drive non ha consentito l'aggiornamento: {error}"))?;
    Ok(())
}

fn create_file(
    client: &Client,
    access_token: &str,
    file_name: &str,
    app_property_key: &str,
    app_property_value: &str,
    mime_type: &str,
    content: &str,
) -> Result<(), String> {
    let mut app_properties = Map::new();
    app_properties.insert(app_property_key.to_owned(), json!(app_property_value));

    let mut metadata = Map::new();
    metadata.insert("name".to_owned(), json!(file_name));
    metadata.insert("mimeType".to_owned(), json!(mime_type));
    metadata.insert("parents".to_owned(), json!(["root"]));
    metadata.insert("appProperties".to_owned(), Value::Object(app_properties));
    let metadata = serde_json::to_string(&Value::Object(metadata))
        .map_err(|error| format!("Preparazione dei metadati Google Drive fallita: {error}"))?;

    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();
    let boundary = format!("ciao_gui_{timestamp}");
    let body = format!(
        "--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n--{boundary}\r\nContent-Type: {mime_type}\r\n\r\n{content}\r\n--{boundary}--\r\n"
    );

    client
        .post(format!("{UPLOAD_ENDPOINT}?uploadType=multipart"))
        .bearer_auth(access_token)
        .header(
            reqwest::header::CONTENT_TYPE,
            format!("multipart/related; boundary={boundary}"),
        )
        .body(body)
        .send()
        .map_err(|error| format!("Creazione del backup Google Drive fallita: {error}"))?
        .error_for_status()
        .map_err(|error| {
            format!("Google Drive non ha consentito la creazione del backup: {error}")
        })?;
    Ok(())
}

#[cfg(all(test, not(any(target_os = "ios", target_os = "android"))))]
mod tests {
    use super::*;
    use std::{
        io::{Read, Write},
        net::{TcpListener, TcpStream},
        thread,
    };

    #[cfg(target_os = "macos")]
    #[test]
    #[ignore = "diagnostica esplicita sul runner macOS; non usare il Keychain personale"]
    fn macos_google_drive_keychain_roundtrip() {
        const PROBE_VALUE: &str = "ciao-gui-macos-keychain-ci-probe-v1";

        let entry = token_entry().expect("Creazione dell'elemento Keychain Google Drive fallita");

        match entry.get_password() {
            Err(KeyringError::NoEntry) => {}
            Ok(_) => panic!(
                "Il runner contiene già l'elemento Keychain di produzione; il probe rifiuta di sovrascriverlo."
            ),
            Err(error) => panic!("KEYCHAIN_PROBE_READ_EMPTY_FAILED: {error:?}"),
        }
        println!("KEYCHAIN_PROBE_READ_EMPTY=NoEntry");

        entry
            .set_password(PROBE_VALUE)
            .unwrap_or_else(|error| panic!("KEYCHAIN_PROBE_WRITE_FAILED: {error:?}"));
        println!("KEYCHAIN_PROBE_WRITE=OK");

        let read_back = entry.get_password();
        let cleanup = entry.delete_credential();

        let value =
            read_back.unwrap_or_else(|error| panic!("KEYCHAIN_PROBE_READ_BACK_FAILED: {error:?}"));
        assert_eq!(
            value, PROBE_VALUE,
            "Il valore letto dal Keychain non coincide con il probe."
        );
        cleanup.unwrap_or_else(|error| panic!("KEYCHAIN_PROBE_DELETE_FAILED: {error:?}"));
        println!("KEYCHAIN_PROBE_READ_BACK=OK");
        println!("KEYCHAIN_PROBE_DELETE=OK");
    }

    #[test]
    fn android_401_invalidates_token_refreshes_and_retries_once() {
        use std::sync::atomic::{AtomicUsize, Ordering};

        let calls = AtomicUsize::new(0);
        let invalidated = std::sync::Mutex::new(Vec::new());
        let result = with_single_unauthorized_retry(
            "expired-token".to_owned(),
            |token| {
                let call = calls.fetch_add(1, Ordering::SeqCst);
                if call == 0 {
                    assert_eq!(token, "expired-token");
                    Err::<&str, String>("HTTP 401 Unauthorized".to_owned())
                } else {
                    assert_eq!(token, "fresh-token");
                    Ok("success")
                }
            },
            |token| {
                invalidated.lock().unwrap().push(token.to_owned());
                Ok(())
            },
            || Ok("fresh-token".to_owned()),
        );

        assert_eq!(result.unwrap(), "success");
        assert_eq!(calls.load(Ordering::SeqCst), 2);
        assert_eq!(*invalidated.lock().unwrap(), vec!["expired-token"]);
    }

    #[test]
    fn android_401_retry_does_not_loop_when_refreshed_token_is_rejected() {
        use std::sync::atomic::{AtomicUsize, Ordering};

        let calls = AtomicUsize::new(0);
        let error = with_single_unauthorized_retry(
            "expired-token".to_owned(),
            |_| {
                calls.fetch_add(1, Ordering::SeqCst);
                Err::<(), String>("HTTP 401 Unauthorized".to_owned())
            },
            |_| Ok(()),
            || Ok("still-invalid-token".to_owned()),
        )
        .unwrap_err();

        assert!(error.contains("rifiutato anche il token rinnovato"));
        assert_eq!(calls.load(Ordering::SeqCst), 2);
    }

    #[test]
    fn android_retry_does_not_invalidate_token_for_non_401_errors() {
        use std::sync::atomic::{AtomicUsize, Ordering};

        let invalidations = AtomicUsize::new(0);
        let refreshes = AtomicUsize::new(0);
        let error = with_single_unauthorized_retry(
            "valid-token".to_owned(),
            |_| Err::<(), String>("HTTP 500 Internal Server Error".to_owned()),
            |_| {
                invalidations.fetch_add(1, Ordering::SeqCst);
                Ok(())
            },
            || {
                refreshes.fetch_add(1, Ordering::SeqCst);
                Ok("new-token".to_owned())
            },
        )
        .unwrap_err();

        assert!(error.contains("HTTP 500"));
        assert_eq!(invalidations.load(Ordering::SeqCst), 0);
        assert_eq!(refreshes.load(Ordering::SeqCst), 0);
    }

    #[test]
    fn drive_file_selection_preserves_zero_one_and_duplicate_cases() {
        assert_eq!(select_file_id(Vec::new()).unwrap(), None);
        assert_eq!(
            select_file_id(vec![DriveFile {
                id: "backup-1".to_owned()
            }])
            .unwrap(),
            Some("backup-1".to_owned())
        );
        let error = select_file_id(vec![
            DriveFile {
                id: "backup-1".to_owned(),
            },
            DriveFile {
                id: "backup-2".to_owned(),
            },
        ])
        .unwrap_err();
        assert!(error.contains("più backup"));
        assert!(error.contains("Nessun file è stato modificato"));
    }

    #[test]
    fn drive_query_values_escape_backslashes_and_quotes() {
        assert_eq!(
            escape_query_value(r#"folder\name'backup"#),
            r#"folder\\name\'backup"#
        );
    }

    #[test]
    fn pkce_challenge_matches_the_rfc_7636_s256_vector() {
        let verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk";
        assert_eq!(
            pkce_challenge(verifier),
            "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
        );
    }

    #[test]
    fn oauth_error_message_preserves_google_error_and_description() {
        let message = oauth_error_message(
            "Rinnovo non riuscito",
            reqwest::StatusCode::BAD_REQUEST,
            r#"{"error":"invalid_grant","error_description":"Token revocato"}"#,
        );
        assert!(message.contains("HTTP 400"));
        assert!(message.contains("invalid_grant"));
        assert!(message.contains("Token revocato"));
    }

    #[test]
    fn desktop_callback_parser_decodes_query_parameters() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let writer = thread::spawn(move || {
            let mut client = TcpStream::connect(address).unwrap();
            client
                .write_all(
                    b"GET /?code=abc%2B123&state=state-1 HTTP/1.1\r\nHost: localhost\r\n\r\n",
                )
                .unwrap();
        });
        let (mut stream, _) = listener.accept().unwrap();
        let (path, parameters) = read_callback_request(&mut stream).unwrap();
        writer.join().unwrap();

        assert_eq!(path, "/");
        assert_eq!(parameters.get("code").map(String::as_str), Some("abc+123"));
        assert_eq!(parameters.get("state").map(String::as_str), Some("state-1"));
    }

    #[test]
    fn desktop_oauth_callback_accepts_matching_state() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        let address = listener.local_addr().unwrap();
        let writer = thread::spawn(move || {
            let mut client = TcpStream::connect(address).unwrap();
            client
                .write_all(b"GET /?code=auth-code&state=expected-state HTTP/1.1\r\nHost: localhost\r\n\r\n")
                .unwrap();
        });

        let code = wait_for_authorization_code(listener, "expected-state").unwrap();
        writer.join().unwrap();
        assert_eq!(code, "auth-code");
    }

    #[test]
    fn desktop_oauth_callback_rejects_mismatched_state() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        let address = listener.local_addr().unwrap();
        let writer = thread::spawn(move || {
            let mut client = TcpStream::connect(address).unwrap();
            client
                .write_all(b"GET /?code=auth-code&state=attacker-state HTTP/1.1\r\nHost: localhost\r\n\r\n")
                .unwrap();
        });

        let error = wait_for_authorization_code(listener, "expected-state").unwrap_err();
        writer.join().unwrap();
        assert!(error.contains("Verifica dello stato OAuth fallita"));
    }

    #[test]
    fn desktop_callback_response_disables_caching() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let mut client = TcpStream::connect(address).unwrap();
        let (mut server, _) = listener.accept().unwrap();

        send_browser_response(&mut server, true);
        drop(server);
        let mut response = String::new();
        client.read_to_string(&mut response).unwrap();

        assert!(response.starts_with("HTTP/1.1 200 OK"));
        assert!(response.contains("Cache-Control: no-store"));
        assert!(response.contains("Codice di autorizzazione ricevuto"));
    }
}
