//! Primo provider cloud Native: trasferimento di un file JSON con Google Drive.
//!
//! Il modulo è compilato su Linux, Windows e macOS desktop. L'API esposta ai
//! moduli applicativi è limitata a upload/download: non contiene logica To Do,
//! navigazione, cartelle o sincronizzazione.

use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine as _};
use keyring::{Entry, Error as KeyringError};
use rand::{rngs::OsRng, RngCore};
use reqwest::blocking::Client;
use serde::Deserialize;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::HashMap,
    env,
    fs,
    io::{BufRead, BufReader, Write},
    net::{TcpListener, TcpStream},
    path::PathBuf,
    process::Command,
    thread,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
use url::Url;

const CLIENT_ID_FILE: &str = "google-drive-client-id";
const CLIENT_SECRET_FILE: &str = "google-drive-client-secret";
const TOKEN_STORE_SERVICE: &str = "com.dave2k.Ciao-GUI";
const TOKEN_STORE_ACCOUNT: &str = "google-drive-refresh-token";
const DRIVE_FILE_SCOPE: &str = "https://www.googleapis.com/auth/drive.file";
const AUTHORIZATION_ENDPOINT: &str = "https://accounts.google.com/o/oauth2/v2/auth";
const TOKEN_ENDPOINT: &str = "https://oauth2.googleapis.com/token";
const FILES_ENDPOINT: &str = "https://www.googleapis.com/drive/v3/files";
const UPLOAD_ENDPOINT: &str = "https://www.googleapis.com/upload/drive/v3/files";

const BACKUP_FILE_NAME: &str = "Ciao-GUI-ToDo.json";
const BACKUP_PROPERTY_KEY: &str = "ciaoGuiBackup";
const BACKUP_PROPERTY_VALUE: &str = "todo-v1";

#[derive(Deserialize)]
struct TokenResponse {
    access_token: String,
    refresh_token: Option<String>,
}

#[derive(Deserialize)]
struct OAuthErrorResponse {
    error: Option<String>,
    error_description: Option<String>,
}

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

fn http_client() -> Result<Client, String> {
    Client::builder()
        .timeout(Duration::from_secs(60))
        .build()
        .map_err(|error| format!("Inizializzazione del client HTTP fallita: {error}"))
}

pub(crate) fn upload_todo_json(content: &str) -> Result<(), String> {
    let client = http_client()?;
    let access_token = access_token(&client)?;
    upload_text_file(
        &client,
        &access_token,
        BACKUP_FILE_NAME,
        BACKUP_PROPERTY_KEY,
        BACKUP_PROPERTY_VALUE,
        "application/json",
        content,
    )
}

pub(crate) fn download_todo_json() -> Result<String, String> {
    let client = http_client()?;
    let access_token = access_token(&client)?;
    download_text_file(
        &client,
        &access_token,
        BACKUP_PROPERTY_KEY,
        BACKUP_PROPERTY_VALUE,
    )
}

/// Restituisce true quando non è ancora presente un refresh token nel portachiavi.
/// Verifica anche la configurazione OAuth prima di mostrare l'avviso del browser.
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

fn access_token(client: &Client) -> Result<String, String> {
    let client_id = read_client_id()?;
    let client_secret = read_client_secret()?;
    let entry = token_entry()?;

    match entry.get_password() {
        Ok(refresh_token) => {
            refresh_access_token(client, &client_id, &client_secret, &refresh_token)
        }
        Err(KeyringError::NoEntry) => authorize(client, &client_id, &client_secret, &entry),
        Err(error) => Err(format!("Lettura del portachiavi desktop fallita: {error}")),
    }
}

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

fn token_entry() -> Result<Entry, String> {
    Entry::new(TOKEN_STORE_SERVICE, TOKEN_STORE_ACCOUNT)
        .map_err(|error| format!("Portachiavi del sistema non disponibile: {error}"))
}

fn save_refresh_token(entry: &Entry, refresh_token: &str) -> Result<(), String> {
    entry
        .set_password(refresh_token)
        .map_err(|error| format!("Salvataggio nel portachiavi desktop fallito: {error}"))
}

fn clear_refresh_token() {
    if let Ok(entry) = token_entry() {
        let _ = entry.delete_credential();
    }
}

fn refresh_access_token(
    client: &Client,
    client_id: &str,
    client_secret: &str,
    refresh_token: &str,
) -> Result<String, String> {
    let response = client
        .post(TOKEN_ENDPOINT)
        .form(&[
            ("client_id", client_id),
            ("client_secret", client_secret),
            ("refresh_token", refresh_token),
            ("grant_type", "refresh_token"),
        ])
        .send()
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
    let challenge = URL_SAFE_NO_PAD.encode(Sha256::digest(verifier.as_bytes()));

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

fn open_system_browser(url: &str) -> Result<(), String> {
    #[cfg(target_os = "linux")]
    {
        Command::new("xdg-open")
            .arg(url)
            .spawn()
            .map_err(|error| {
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
        Command::new("open")
            .arg(url)
            .spawn()
            .map_err(|error| {
                format!("Apertura del browser di sistema fallita (macOS, open): {error}")
            })?;
    }

    Ok(())
}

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
        .ok_or_else(|| "Nessun archivio Ciao-GUI è presente nella root di Google Drive.".to_owned())?;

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

    match files.files.len() {
        0 => Ok(None),
        1 => Ok(files.files.into_iter().next().map(|file| file.id)),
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
        .map_err(|error| format!("Google Drive non ha consentito la creazione del backup: {error}"))?;
    Ok(())
}
