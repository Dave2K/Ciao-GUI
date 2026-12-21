//! Backend locale per OAuth e trasferimenti Google Drive del client Web.
//!
//! Il processo ascolta soltanto su loopback. Il Client Secret e il refresh token
//! non vengono mai inviati al browser né incorporati nel bundle WebAssembly.

use ciao_core::TodoArchive;
use keyring::{Entry, Error as KeyringError};
use reqwest::blocking::{Client, Response};
use robius_directories::ProjectDirs;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    collections::{HashMap, HashSet},
    fs,
    io::{BufRead, BufReader, Read, Write},
    net::{TcpListener, TcpStream},
    path::PathBuf,
    thread,
    time::Duration,
};

const LISTEN_ADDRESS: &str = "127.0.0.1:8081";
const DEFAULT_WEB_ORIGIN: &str = "http://127.0.0.1:8080";
const CLIENT_ID_FILE: &str = "google-drive-web-client-id";
const CLIENT_SECRET_FILE: &str = "google-drive-web-client-secret";
const TOKEN_STORE_SERVICE: &str = "com.dave2k.Ciao-GUI.Web";
const TOKEN_STORE_ACCOUNT: &str = "google-drive-refresh-token";
const DRIVE_FILE_SCOPE: &str = "https://www.googleapis.com/auth/drive.file";
const AUTH_TOKEN_ENDPOINT: &str = "https://oauth2.googleapis.com/token";
const FILES_ENDPOINT: &str = "https://www.googleapis.com/drive/v3/files";
const UPLOAD_ENDPOINT: &str = "https://www.googleapis.com/upload/drive/v3/files";
const BACKUP_FILE_NAME: &str = "Ciao-GUI-ToDo.json";
const BACKUP_PROPERTY_KEY: &str = "ciaoGuiBackup";
const BACKUP_PROPERTY_VALUE: &str = "todo-v1";
const MAX_REQUEST_BODY: usize = 1_048_576;

struct ApiError {
    error: String,
}

#[derive(Deserialize)]
struct AuthCodeRequest {
    code: String,
}

#[derive(Deserialize)]
struct ExportRequest {
    content: String,
}

#[derive(Deserialize)]
struct TokenResponse {
    access_token: String,
    refresh_token: Option<String>,
    scope: Option<String>,
}

#[derive(Deserialize)]
struct FileList {
    #[serde(default)]
    files: Vec<DriveFile>,
    #[serde(rename = "nextPageToken")]
    next_page_token: Option<String>,
}

#[derive(Deserialize)]
struct DriveFile {
    id: String,
}

fn configuration_helper_command() -> &'static str {
    if cfg!(windows) {
        "powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\configure-google-drive-web-windows.ps1"
    } else {
        "bash scripts/configure-google-drive-web-linux.sh"
    }
}

fn main() -> Result<(), String> {
    let origin = web_origin();
    let listener = TcpListener::bind(LISTEN_ADDRESS)
        .map_err(|error| format!("Avvio del backend Web su {LISTEN_ADDRESS} fallito: {error}"))?;

    println!("Backend Google Drive Web in ascolto su http://{LISTEN_ADDRESS}");
    println!("Origine frontend autorizzata: {origin}");
    if read_client_id().is_err() || read_client_secret().is_err() {
        eprintln!(
            "Credenziali OAuth Web non complete. Esegui {}.",
            configuration_helper_command()
        );
    }

    for incoming in listener.incoming() {
        match incoming {
            Ok(stream) => {
                let allowed_origin = origin.clone();
                thread::spawn(move || {
                    if let Err(error) = handle_connection(stream, &allowed_origin) {
                        eprintln!("Richiesta al backend Web non completata: {error}");
                    }
                });
            }
            Err(error) => eprintln!("Accettazione connessione Web fallita: {error}"),
        }
    }

    Ok(())
}

fn web_origin() -> String {
    std::env::var("CIAO_GUI_WEB_ORIGIN")
        .ok()
        .filter(|value| !value.trim().is_empty())
        .unwrap_or_else(|| DEFAULT_WEB_ORIGIN.to_owned())
}

fn config_path(file_name: &str) -> Result<PathBuf, String> {
    let directories = ProjectDirs::from("com", "Dave2K", "Ciao-GUI")
        .ok_or_else(|| "Directory di configurazione Ciao-GUI non individuabile.".to_owned())?;
    Ok(directories.config_dir().join(file_name))
}

fn read_config_value(file_name: &str, environment_name: &str) -> Result<String, String> {
    if let Ok(value) = std::env::var(environment_name) {
        let value = value.trim();
        if !value.is_empty() {
            return Ok(value.to_owned());
        }
    }

    let path = config_path(file_name)?;
    let value = fs::read_to_string(&path).map_err(|error| {
        if error.kind() == std::io::ErrorKind::NotFound {
            format!(
                "Configurazione OAuth Web mancante: {}. Esegui {}.",
                path.display(),
                configuration_helper_command()
            )
        } else {
            format!("Lettura di {} fallita: {error}", path.display())
        }
    })?;
    let value = value.trim();
    if value.is_empty() {
        return Err(format!("Il file {} è vuoto.", path.display()));
    }
    Ok(value.to_owned())
}

fn read_client_id() -> Result<String, String> {
    read_config_value(CLIENT_ID_FILE, "CIAO_GUI_GOOGLE_WEB_CLIENT_ID")
}

fn read_client_secret() -> Result<String, String> {
    read_config_value(CLIENT_SECRET_FILE, "CIAO_GUI_GOOGLE_WEB_CLIENT_SECRET")
}

fn token_entry() -> Result<Entry, String> {
    Entry::new(TOKEN_STORE_SERVICE, TOKEN_STORE_ACCOUNT)
        .map_err(|error| format!("Portachiavi del sistema non disponibile: {error}"))
}

fn read_refresh_token() -> Result<Option<String>, String> {
    let entry = token_entry()?;
    match entry.get_password() {
        Ok(token) => Ok(Some(token)),
        Err(KeyringError::NoEntry) => Ok(None),
        Err(error) => Err(format!(
            "Lettura del refresh token dal portachiavi fallita: {error}"
        )),
    }
}

fn save_refresh_token(token: &str) -> Result<(), String> {
    token_entry()?
        .set_password(token)
        .map_err(|error| format!("Salvataggio del refresh token nel portachiavi fallito: {error}"))
}

fn clear_refresh_token() -> Result<(), String> {
    match token_entry()?.delete_credential() {
        Ok(()) | Err(KeyringError::NoEntry) => Ok(()),
        Err(error) => Err(format!(
            "Eliminazione del refresh token dal portachiavi fallita: {error}"
        )),
    }
}

fn http_client() -> Result<Client, String> {
    Client::builder()
        .timeout(Duration::from_secs(60))
        .build()
        .map_err(|error| format!("Inizializzazione del client HTTP fallita: {error}"))
}

fn response_error(operation: &str, response: Response) -> String {
    let status = response.status();
    let body = response.text().unwrap_or_default();
    let detail = body.chars().take(400).collect::<String>();
    if detail.is_empty() {
        format!("{operation} (HTTP {status}).")
    } else {
        format!("{operation} (HTTP {status}): {detail}")
    }
}

fn exchange_authorization_code(code: &str) -> Result<(), String> {
    let client_id = read_client_id()?;
    let client_secret = read_client_secret()?;
    let client = http_client()?;
    let redirect_uri = web_origin();

    exchange_authorization_code_with(
        &client,
        AUTH_TOKEN_ENDPOINT,
        &client_id,
        &client_secret,
        code,
        &redirect_uri,
        read_refresh_token,
        save_refresh_token,
    )
}

fn exchange_authorization_code_with(
    client: &Client,
    token_endpoint: &str,
    client_id: &str,
    client_secret: &str,
    code: &str,
    redirect_uri: &str,
    read_existing_refresh_token: impl FnOnce() -> Result<Option<String>, String>,
    save_token: impl FnOnce(&str) -> Result<(), String>,
) -> Result<(), String> {
    let response = client
        .post(token_endpoint)
        .form(&[
            ("client_id", client_id),
            ("client_secret", client_secret),
            ("code", code),
            ("grant_type", "authorization_code"),
            ("redirect_uri", redirect_uri),
        ])
        .send()
        .map_err(|error| format!("Connessione al servizio OAuth Google fallita: {error}"))?;

    if !response.status().is_success() {
        return Err(response_error(
            "Google non ha accettato il codice di autorizzazione",
            response,
        ));
    }

    let tokens: TokenResponse = response
        .json()
        .map_err(|error| format!("Risposta OAuth Google non valida: {error}"))?;

    if let Some(scope) = tokens.scope.as_deref() {
        if !scope
            .split_whitespace()
            .any(|value| value == DRIVE_FILE_SCOPE)
        {
            return Err(
                "Google non ha concesso il permesso richiesto per i file Drive di Ciao-GUI."
                    .to_owned(),
            );
        }
    }

    if let Some(refresh_token) = tokens.refresh_token {
        save_token(&refresh_token)?;
    } else if read_existing_refresh_token()?.is_none() {
        return Err(
            "Google non ha restituito un refresh token. Rimuovi l'accesso Ciao-GUI da https://myaccount.google.com/permissions e ripeti il collegamento."
                .to_owned(),
        );
    }

    Ok(())
}

fn access_token() -> Result<String, String> {
    let client_id = read_client_id()?;
    let client_secret = read_client_secret()?;
    let refresh_token = read_refresh_token()?.ok_or_else(|| {
        "Google Drive non è collegato. Collega prima il tuo account Google.".to_owned()
    })?;
    let client = http_client()?;

    access_token_with(
        &client,
        AUTH_TOKEN_ENDPOINT,
        &client_id,
        &client_secret,
        &refresh_token,
        clear_refresh_token,
    )
}

fn access_token_with(
    client: &Client,
    token_endpoint: &str,
    client_id: &str,
    client_secret: &str,
    refresh_token: &str,
    clear_token: impl FnOnce() -> Result<(), String>,
) -> Result<String, String> {
    let response = client
        .post(token_endpoint)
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
            let _ = clear_token();
            return Err(
                "Autorizzazione Google scaduta o revocata. Collega nuovamente il tuo account."
                    .to_owned(),
            );
        }
        let detail = body.chars().take(400).collect::<String>();
        return Err(format!(
            "Rinnovo dell'autorizzazione Google fallito (HTTP {status}): {detail}"
        ));
    }

    let tokens: TokenResponse = response
        .json()
        .map_err(|error| format!("Risposta di rinnovo OAuth non valida: {error}"))?;
    Ok(tokens.access_token)
}

fn api_config() -> Value {
    match read_client_id() {
        Ok(client_id) => json!({ "client_id": client_id }),
        Err(_) => json!({ "client_id": null }),
    }
}

fn api_status() -> Result<Value, String> {
    let configured = read_client_id().is_ok() && read_client_secret().is_ok();
    let connected = configured && read_refresh_token()?.is_some();
    Ok(json!({ "configured": configured, "connected": connected }))
}

fn api_export(content: &str) -> Result<Value, String> {
    TodoArchive::from_json(content)
        .map_err(|error| format!("Archivio To Do non valido: {error:?}"))?;

    with_drive_auth_retry(access_token, |token| upload_todo_json(token, content))?;
    Ok(json!({ "ok": true }))
}

fn api_import() -> Result<Value, String> {
    let content = with_drive_auth_retry(access_token, download_todo_json)?;
    import_todo_json(&content)
}

fn with_drive_auth_retry<T>(
    mut get_access_token: impl FnMut() -> Result<String, String>,
    mut operation: impl FnMut(&str) -> Result<T, String>,
) -> Result<T, String> {
    let token = get_access_token()?;
    match operation(&token) {
        Err(error) if error.contains("(HTTP 401") => {
            let refreshed_token = get_access_token()?;
            operation(&refreshed_token)
        }
        result => result,
    }
}

fn import_todo_json(content: &str) -> Result<Value, String> {
    let archive = TodoArchive::from_json(content)
        .map_err(|error| format!("Il backup Google Drive non è valido: {error:?}"))?;
    let groups = archive.groups.len();
    let tasks = archive
        .groups
        .iter()
        .map(|group| group.tasks.len())
        .sum::<usize>();
    Ok(json!({ "content": content, "groups": groups, "tasks": tasks }))
}

fn upload_todo_json(access_token: &str, content: &str) -> Result<(), String> {
    let client = http_client()?;
    upload_todo_json_with(
        &client,
        FILES_ENDPOINT,
        UPLOAD_ENDPOINT,
        access_token,
        content,
    )
}

fn upload_todo_json_with(
    client: &Client,
    files_endpoint: &str,
    upload_endpoint: &str,
    access_token: &str,
    content: &str,
) -> Result<(), String> {
    match find_file_id_with(client, files_endpoint, access_token)? {
        Some(file_id) => {
            let response = client
                .patch(format!("{upload_endpoint}/{file_id}?uploadType=media"))
                .bearer_auth(access_token)
                .header(reqwest::header::CONTENT_TYPE, "application/json")
                .body(content.to_owned())
                .send()
                .map_err(|error| {
                    format!("Aggiornamento del backup Google Drive fallito: {error}")
                })?;
            if !response.status().is_success() {
                return Err(response_error(
                    "Google Drive non ha consentito l'aggiornamento",
                    response,
                ));
            }
        }
        None => create_todo_file_with(client, upload_endpoint, access_token, content)?,
    }
    Ok(())
}

fn download_todo_json(access_token: &str) -> Result<String, String> {
    let client = http_client()?;
    download_todo_json_with(&client, FILES_ENDPOINT, access_token)
}

fn download_todo_json_with(
    client: &Client,
    files_endpoint: &str,
    access_token: &str,
) -> Result<String, String> {
    let file_id = find_file_id_with(client, files_endpoint, access_token)?.ok_or_else(|| {
        "Nessun archivio Ciao-GUI è presente nella root di Google Drive.".to_owned()
    })?;
    let response = client
        .get(format!("{files_endpoint}/{file_id}?alt=media"))
        .bearer_auth(access_token)
        .send()
        .map_err(|error| format!("Download da Google Drive fallito: {error}"))?;
    if !response.status().is_success() {
        return Err(response_error(
            "Google Drive non ha consentito il download",
            response,
        ));
    }
    response
        .text()
        .map_err(|error| format!("Lettura del backup Google Drive fallita: {error}"))
}

fn find_file_id_with(
    client: &Client,
    files_endpoint: &str,
    access_token: &str,
) -> Result<Option<String>, String> {
    let query = format!(
        "appProperties has {{ key='{BACKUP_PROPERTY_KEY}' and value='{BACKUP_PROPERTY_VALUE}' }} and 'root' in parents and trashed=false"
    );
    let mut files = Vec::new();
    let mut page_token: Option<String> = None;
    let mut seen_page_tokens = HashSet::new();

    loop {
        let mut request = client
            .get(files_endpoint)
            .bearer_auth(access_token)
            .query(&[
                ("q", query.as_str()),
                ("pageSize", "2"),
                ("fields", "files(id),nextPageToken"),
            ]);
        if let Some(token) = page_token.as_deref() {
            request = request.query(&[("pageToken", token)]);
        }

        let response = request
            .send()
            .map_err(|error| format!("Ricerca del backup su Google Drive fallita: {error}"))?;
        if !response.status().is_success() {
            return Err(response_error(
                "Google Drive non ha consentito la ricerca",
                response,
            ));
        }
        let page: FileList = response
            .json()
            .map_err(|error| format!("Risposta di ricerca Google Drive non valida: {error}"))?;
        files.extend(page.files);

        match page.next_page_token {
            Some(token) if seen_page_tokens.insert(token.clone()) => page_token = Some(token),
            Some(_) => {
                return Err(
                    "Google Drive ha restituito un token di paginazione ripetuto.".to_owned(),
                );
            }
            None => break,
        }
        if files.len() > 1 {
            return select_file_id(files);
        }
    }

    select_file_id(files)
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

fn create_todo_file_with(
    client: &Client,
    upload_endpoint: &str,
    access_token: &str,
    content: &str,
) -> Result<(), String> {
    let metadata = json!({
        "name": BACKUP_FILE_NAME,
        "mimeType": "application/json",
        "parents": ["root"],
        "appProperties": {
            (BACKUP_PROPERTY_KEY): BACKUP_PROPERTY_VALUE
        }
    })
    .to_string();

    let timestamp = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();
    let boundary = format!("ciao_gui_web_{timestamp}");
    let body = multipart_body(&boundary, &metadata, content);

    let response = client
        .post(format!("{upload_endpoint}?uploadType=multipart"))
        .bearer_auth(access_token)
        .header(
            reqwest::header::CONTENT_TYPE,
            format!("multipart/related; boundary={boundary}"),
        )
        .body(body)
        .send()
        .map_err(|error| format!("Creazione del backup Google Drive fallita: {error}"))?;
    if !response.status().is_success() {
        return Err(response_error(
            "Google Drive non ha consentito la creazione del backup",
            response,
        ));
    }
    Ok(())
}

fn multipart_body(boundary: &str, metadata: &str, content: &str) -> String {
    format!(
        "--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n--{boundary}\r\nContent-Type: application/json\r\n\r\n{content}\r\n--{boundary}--\r\n"
    )
}

fn handle_connection(mut stream: TcpStream, allowed_origin: &str) -> Result<(), String> {
    stream
        .set_read_timeout(Some(Duration::from_secs(30)))
        .map_err(|error| format!("Impostazione timeout richiesta fallita: {error}"))?;
    let mut reader = BufReader::new(
        stream
            .try_clone()
            .map_err(|error| format!("Duplicazione connessione HTTP fallita: {error}"))?,
    );
    let mut request_line = String::new();
    reader
        .read_line(&mut request_line)
        .map_err(|error| format!("Lettura richiesta HTTP fallita: {error}"))?;
    if request_line.trim().is_empty() {
        return Ok(());
    }

    let mut request_parts = request_line.split_whitespace();
    let method = request_parts
        .next()
        .unwrap_or_default()
        .to_ascii_uppercase();
    let path = request_parts
        .next()
        .unwrap_or("/")
        .split('?')
        .next()
        .unwrap_or("/")
        .to_owned();

    let mut headers = HashMap::new();
    loop {
        let mut line = String::new();
        reader
            .read_line(&mut line)
            .map_err(|error| format!("Lettura intestazioni HTTP fallita: {error}"))?;
        if line == "\r\n" || line == "\n" || line.is_empty() {
            break;
        }
        if let Some((name, value)) = line.split_once(':') {
            let name = name.trim().to_ascii_lowercase();
            if name.is_empty()
                || !name
                    .bytes()
                    .all(|byte| byte.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&byte))
            {
                send_json(
                    &mut stream,
                    400,
                    &json!({ "error": "Nome intestazione HTTP non valido." }),
                    None,
                )?;
                return Ok(());
            }
            if headers.contains_key(&name) {
                send_json(
                    &mut stream,
                    400,
                    &json!({ "error": format!("Intestazione {name} duplicata.") }),
                    None,
                )?;
                return Ok(());
            }
            headers.insert(name, value.trim().to_owned());
        } else {
            send_json(
                &mut stream,
                400,
                &json!({ "error": "Riga di intestazione HTTP non valida." }),
                None,
            )?;
            return Ok(());
        }
    }

    if headers.contains_key("transfer-encoding") {
        send_json(
            &mut stream,
            400,
            &json!({ "error": "Intestazione Transfer-Encoding non supportata." }),
            None,
        )?;
        return Ok(());
    }

    let content_length = match headers.get("content-length") {
        Some(value) => match value.parse::<usize>() {
            Ok(length) => length,
            Err(_) => {
                send_json(
                    &mut stream,
                    400,
                    &json!({ "error": "Intestazione Content-Length non valida." }),
                    None,
                )?;
                return Ok(());
            }
        },
        None => 0,
    };
    if content_length > MAX_REQUEST_BODY {
        send_json(
            &mut stream,
            413,
            &json!({ "error": "Richiesta troppo grande." }),
            None,
        )?;
        return Ok(());
    }
    let mut body = vec![0_u8; content_length];
    reader
        .read_exact(&mut body)
        .map_err(|error| format!("Lettura corpo richiesta HTTP fallita: {error}"))?;
    drop(reader);

    let origin = headers.get("origin").map(String::as_str);
    if method == "GET" && path == "/api/health" {
        send_json(&mut stream, 200, &json!({ "ok": true }), None)?;
        return Ok(());
    }

    if method == "OPTIONS" {
        if origin != Some(allowed_origin) {
            send_json(
                &mut stream,
                403,
                &json!({ "error": "Origine Web non autorizzata." }),
                None,
            )?;
        } else {
            send_preflight(&mut stream, allowed_origin)?;
        }
        return Ok(());
    }

    if origin != Some(allowed_origin) {
        send_json(
            &mut stream,
            403,
            &json!({ "error": "Origine Web non autorizzata." }),
            None,
        )?;
        return Ok(());
    }

    let result = match (method.as_str(), path.as_str()) {
        ("GET", "/api/config") => Ok(api_config()),
        ("GET", "/api/drive/status") => api_status(),
        ("POST", "/api/oauth/code") => {
            if headers.get("x-requested-with").map(String::as_str) != Some("XmlHttpRequest") {
                Err("Richiesta OAuth non valida: intestazione anti-CSRF mancante.".to_owned())
            } else {
                serde_json::from_slice::<AuthCodeRequest>(&body)
                    .map_err(|error| format!("Richiesta OAuth non valida: {error}"))
                    .and_then(|request| exchange_authorization_code(&request.code))
                    .map(|()| json!({ "ok": true }))
            }
        }
        ("POST", "/api/drive/export") => serde_json::from_slice::<ExportRequest>(&body)
            .map_err(|error| format!("Richiesta di esportazione non valida: {error}"))
            .and_then(|request| api_export(&request.content)),
        ("POST", "/api/drive/import") => api_import(),
        _ => {
            send_json(
                &mut stream,
                404,
                &json!({ "error": "Endpoint non trovato." }),
                Some(allowed_origin),
            )?;
            return Ok(());
        }
    };

    match result {
        Ok(value) => send_json(&mut stream, 200, &value, Some(allowed_origin)),
        Err(error) => {
            eprintln!("Backend Google Drive: {method} {path} non riuscito: {error}");
            let status = if error.contains("non è collegato") {
                401
            } else {
                400
            };
            send_json(
                &mut stream,
                status,
                &ApiError { error }.into_value(),
                Some(allowed_origin),
            )
        }
    }
}

trait IntoValue {
    fn into_value(self) -> Value;
}

impl IntoValue for ApiError {
    fn into_value(self) -> Value {
        json!({ "error": self.error })
    }
}

fn send_preflight(stream: &mut TcpStream, origin: &str) -> Result<(), String> {
    let response = format!(
        "HTTP/1.1 204 No Content\r\nAccess-Control-Allow-Origin: {origin}\r\nAccess-Control-Allow-Methods: GET, POST, OPTIONS\r\nAccess-Control-Allow-Headers: Content-Type, X-Requested-With\r\nAccess-Control-Max-Age: 600\r\nVary: Origin\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
    );
    stream
        .write_all(response.as_bytes())
        .map_err(|error| format!("Invio risposta CORS fallito: {error}"))
}

fn send_json(
    stream: &mut TcpStream,
    status: u16,
    value: &Value,
    origin: Option<&str>,
) -> Result<(), String> {
    let body = serde_json::to_vec(value)
        .map_err(|error| format!("Serializzazione risposta HTTP fallita: {error}"))?;
    let reason = match status {
        200 => "OK",
        204 => "No Content",
        400 => "Bad Request",
        401 => "Unauthorized",
        403 => "Forbidden",
        404 => "Not Found",
        413 => "Payload Too Large",
        500 => "Internal Server Error",
        502 => "Bad Gateway",
        _ => "Error",
    };
    let mut response = format!(
        "HTTP/1.1 {status} {reason}\r\nContent-Type: application/json; charset=utf-8\r\nCache-Control: no-store\r\nContent-Length: {}\r\nConnection: close\r\n",
        body.len()
    );
    if let Some(origin) = origin {
        response.push_str(&format!(
            "Access-Control-Allow-Origin: {origin}\r\nVary: Origin\r\n"
        ));
    }
    response.push_str("\r\n");
    stream
        .write_all(response.as_bytes())
        .and_then(|()| stream.write_all(&body))
        .map_err(|error| format!("Invio risposta HTTP fallito: {error}"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        io::{BufRead, Read, Write},
        net::{TcpListener, TcpStream},
        thread,
    };

    fn send_test_request(request: &str) -> String {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let allowed_origin = DEFAULT_WEB_ORIGIN.to_owned();
        let server = thread::spawn(move || {
            let (stream, _) = listener.accept().unwrap();
            handle_connection(stream, &allowed_origin).unwrap();
        });

        let mut client = TcpStream::connect(address).unwrap();
        client.write_all(request.as_bytes()).unwrap();
        client.shutdown(std::net::Shutdown::Write).unwrap();

        let mut response = String::new();
        client.read_to_string(&mut response).unwrap();
        server.join().unwrap();
        response
    }

    fn mock_oauth_server(status: &str, body: &str) -> (String, thread::JoinHandle<String>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let status = status.to_owned();
        let body = body.to_owned();
        let server = thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            let mut reader = BufReader::new(stream.try_clone().unwrap());
            let mut request = String::new();
            let mut line = String::new();
            reader.read_line(&mut line).unwrap();
            request.push_str(&line);
            let mut content_length = 0_usize;
            loop {
                line.clear();
                reader.read_line(&mut line).unwrap();
                if line == "\r\n" || line == "\n" || line.is_empty() {
                    break;
                }
                if let Some((name, value)) = line.split_once(':') {
                    if name.eq_ignore_ascii_case("content-length") {
                        content_length = value.trim().parse().unwrap();
                    }
                }
                request.push_str(&line);
            }
            let mut request_body = vec![0_u8; content_length];
            reader.read_exact(&mut request_body).unwrap();
            request.push_str(&String::from_utf8(request_body).unwrap());

            let response = format!(
                "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                body.len()
            );
            stream.write_all(response.as_bytes()).unwrap();
            request
        });
        (format!("http://{address}/token"), server)
    }

    #[test]
    fn oauth_code_exchange_sends_expected_form_and_saves_refresh_token() {
        let (endpoint, server) = mock_oauth_server(
            "200 OK",
            &format!(
                r#"{{"access_token":"access-test","refresh_token":"refresh-test","scope":"{DRIVE_FILE_SCOPE}"}}"#
            ),
        );
        let client = Client::new();
        let mut saved = None;
        let result = exchange_authorization_code_with(
            &client,
            &endpoint,
            "client-id",
            "client-secret",
            "auth-code",
            DEFAULT_WEB_ORIGIN,
            || Ok(None),
            |token| {
                saved = Some(token.to_owned());
                Ok(())
            },
        );
        assert!(result.is_ok());
        assert_eq!(saved.as_deref(), Some("refresh-test"));
        let request = server.join().unwrap();
        assert!(request.starts_with("POST /token "));
        assert!(request.contains("client_id=client-id"));
        assert!(request.contains("client_secret=client-secret"));
        assert!(request.contains("code=auth-code"));
        assert!(request.contains("grant_type=authorization_code"));
        assert!(request.contains("redirect_uri=http%3A%2F%2F127.0.0.1%3A8080"));
    }

    #[test]
    fn oauth_code_exchange_rejects_missing_drive_scope_without_saving_token() {
        let (endpoint, server) = mock_oauth_server(
            "200 OK",
            r#"{"access_token":"access-test","refresh_token":"refresh-test","scope":"openid email"}"#,
        );
        let mut saved = false;
        let error = exchange_authorization_code_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "auth-code",
            DEFAULT_WEB_ORIGIN,
            || Ok(None),
            |_| {
                saved = true;
                Ok(())
            },
        )
        .unwrap_err();
        assert!(error.contains("non ha concesso il permesso"));
        assert!(!saved);
        server.join().unwrap();
    }

    #[test]
    fn oauth_code_exchange_requires_refresh_token_on_first_connection() {
        let (endpoint, server) = mock_oauth_server(
            "200 OK",
            r#"{"access_token":"access-test","scope":"https://www.googleapis.com/auth/drive.file"}"#,
        );
        let error = exchange_authorization_code_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "auth-code",
            DEFAULT_WEB_ORIGIN,
            || Ok(None),
            |_| panic!("non deve salvare un token assente"),
        )
        .unwrap_err();
        assert!(error.contains("non ha restituito un refresh token"));
        server.join().unwrap();
    }

    #[test]
    fn oauth_code_exchange_accepts_existing_refresh_token_when_google_omits_a_new_one() {
        let (endpoint, server) = mock_oauth_server(
            "200 OK",
            r#"{"access_token":"access-test","scope":"https://www.googleapis.com/auth/drive.file"}"#,
        );
        let result = exchange_authorization_code_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "auth-code",
            DEFAULT_WEB_ORIGIN,
            || Ok(Some("already-stored".to_owned())),
            |_| panic!("non deve sovrascrivere il token esistente"),
        );
        assert!(result.is_ok());
        server.join().unwrap();
    }

    #[test]
    fn oauth_refresh_returns_access_token_without_clearing_refresh_token() {
        let (endpoint, server) = mock_oauth_server("200 OK", r#"{"access_token":"fresh-access"}"#);
        let mut cleared = false;
        let token = access_token_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "stored-refresh",
            || {
                cleared = true;
                Ok(())
            },
        )
        .unwrap();
        assert_eq!(token, "fresh-access");
        assert!(!cleared);
        let request = server.join().unwrap();
        assert!(request.contains("grant_type=refresh_token"));
        assert!(request.contains("refresh_token=stored-refresh"));
    }

    #[test]
    fn oauth_invalid_grant_clears_refresh_token_and_requests_reauthorization() {
        let (endpoint, server) =
            mock_oauth_server("400 Bad Request", r#"{"error":"invalid_grant"}"#);
        let mut clear_count = 0;
        let error = access_token_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "revoked-refresh",
            || {
                clear_count += 1;
                Ok(())
            },
        )
        .unwrap_err();
        assert!(error.contains("scaduta o revocata"));
        assert_eq!(clear_count, 1);
        server.join().unwrap();
    }

    #[test]
    fn oauth_transient_server_error_does_not_clear_refresh_token() {
        let (endpoint, server) = mock_oauth_server(
            "503 Service Unavailable",
            r#"{"error":"temporarily_unavailable"}"#,
        );
        let mut cleared = false;
        let error = access_token_with(
            &Client::new(),
            &endpoint,
            "client-id",
            "client-secret",
            "stored-refresh",
            || {
                cleared = true;
                Ok(())
            },
        )
        .unwrap_err();
        assert!(error.contains("HTTP 503"));
        assert!(!cleared);
        server.join().unwrap();
    }

    fn mock_drive_server(
        responses: Vec<(String, String)>,
    ) -> (String, String, thread::JoinHandle<Vec<String>>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = listener.local_addr().unwrap();
        let server = thread::spawn(move || {
            let mut requests = Vec::new();
            for (status, body) in responses {
                let (mut stream, _) = listener.accept().unwrap();
                let mut reader = BufReader::new(stream.try_clone().unwrap());
                let mut request = String::new();
                let mut line = String::new();
                reader.read_line(&mut line).unwrap();
                request.push_str(&line);
                let mut content_length = 0_usize;
                let mut chunked_transfer = false;
                loop {
                    line.clear();
                    reader.read_line(&mut line).unwrap();
                    if line == "\r\n" || line == "\n" || line.is_empty() {
                        break;
                    }
                    if let Some((name, value)) = line.split_once(':') {
                        if name.eq_ignore_ascii_case("content-length") {
                            content_length = value.trim().parse().unwrap();
                        } else if name.eq_ignore_ascii_case("transfer-encoding") {
                            chunked_transfer = value
                                .split(',')
                                .any(|encoding| encoding.trim().eq_ignore_ascii_case("chunked"));
                        }
                    }
                    request.push_str(&line);
                }

                let mut request_body = Vec::new();
                if chunked_transfer {
                    loop {
                        line.clear();
                        reader.read_line(&mut line).unwrap();
                        let chunk_size = line.trim().split(';').next().unwrap_or_default();
                        let chunk_size = usize::from_str_radix(chunk_size, 16).unwrap();
                        if chunk_size == 0 {
                            loop {
                                line.clear();
                                reader.read_line(&mut line).unwrap();
                                if line == "\r\n" || line == "\n" || line.is_empty() {
                                    break;
                                }
                            }
                            break;
                        }

                        let mut chunk = vec![0_u8; chunk_size];
                        reader.read_exact(&mut chunk).unwrap();
                        request_body.extend_from_slice(&chunk);
                        let mut chunk_ending = [0_u8; 2];
                        reader.read_exact(&mut chunk_ending).unwrap();
                        assert_eq!(&chunk_ending, b"\r\n");
                    }
                } else {
                    request_body.resize(content_length, 0);
                    reader.read_exact(&mut request_body).unwrap();
                }
                request.push_str(&String::from_utf8(request_body).unwrap());

                let response = format!(
                    "HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                stream.write_all(response.as_bytes()).unwrap();
                requests.push(request);
            }
            requests
        });
        let base = format!("http://{address}");
        (
            format!("{base}/files"),
            format!("{base}/upload/files"),
            server,
        )
    }

    #[test]
    fn drive_auth_retry_repeats_export_once_after_http_401_with_a_fresh_token() {
        let (files_endpoint, upload_endpoint, server) = mock_drive_server(vec![
            (
                "401 Unauthorized".to_owned(),
                r#"{"error":{"message":"expired access token"}}"#.to_owned(),
            ),
            ("200 OK".to_owned(), r#"{"files":[]}"#.to_owned()),
            ("200 OK".to_owned(), r#"{"id":"backup-new"}"#.to_owned()),
        ]);
        let client = Client::new();
        let mut token_index = 0;
        with_drive_auth_retry(
            || {
                token_index += 1;
                Ok(if token_index == 1 {
                    "expired-token"
                } else {
                    "fresh-token"
                }
                .to_owned())
            },
            |token| {
                upload_todo_json_with(
                    &client,
                    &files_endpoint,
                    &upload_endpoint,
                    token,
                    r#"{"schema_version":1,"groups":[]}"#,
                )
            },
        )
        .unwrap();

        let requests = server.join().unwrap();
        assert_eq!(token_index, 2);
        assert_eq!(requests.len(), 3);
        assert!(requests[0].contains("Bearer expired-token"));
        assert!(requests[1].contains("Bearer fresh-token"));
        assert!(requests[2].contains("Bearer fresh-token"));
    }

    #[test]
    fn drive_auth_retry_repeats_existing_backup_update_after_http_401() {
        let (files_endpoint, upload_endpoint, server) = mock_drive_server(vec![
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-existing"}]}"#.to_owned(),
            ),
            (
                "401 Unauthorized".to_owned(),
                r#"{"error":{"message":"expired access token"}}"#.to_owned(),
            ),
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-existing"}]}"#.to_owned(),
            ),
            (
                "200 OK".to_owned(),
                r#"{"id":"backup-existing"}"#.to_owned(),
            ),
        ]);
        let client = Client::new();
        let mut token_index = 0;
        with_drive_auth_retry(
            || {
                token_index += 1;
                Ok(if token_index == 1 {
                    "expired-token"
                } else {
                    "fresh-token"
                }
                .to_owned())
            },
            |token| {
                upload_todo_json_with(
                    &client,
                    &files_endpoint,
                    &upload_endpoint,
                    token,
                    r#"{"schema_version":1,"groups":[]}"#,
                )
            },
        )
        .unwrap();

        let requests = server.join().unwrap();
        assert_eq!(token_index, 2);
        assert_eq!(requests.len(), 4);
        assert!(requests[0].contains("Bearer expired-token"));
        assert!(requests[1].contains("Bearer expired-token"));
        assert!(requests[2].contains("Bearer fresh-token"));
        assert!(requests[3].contains("Bearer fresh-token"));
    }

    #[test]
    fn drive_auth_retry_repeats_download_after_http_401() {
        let backup = r#"{"schema_version":1,"groups":[]}"#;
        let (files_endpoint, _, server) = mock_drive_server(vec![
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-1"}]}"#.to_owned(),
            ),
            (
                "401 Unauthorized".to_owned(),
                r#"{"error":{"message":"expired access token"}}"#.to_owned(),
            ),
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-1"}]}"#.to_owned(),
            ),
            ("200 OK".to_owned(), backup.to_owned()),
        ]);
        let client = Client::new();
        let mut token_index = 0;
        let content = with_drive_auth_retry(
            || {
                token_index += 1;
                Ok(if token_index == 1 {
                    "expired-token"
                } else {
                    "fresh-token"
                }
                .to_owned())
            },
            |token| download_todo_json_with(&client, &files_endpoint, token),
        )
        .unwrap();

        assert_eq!(content, backup);
        let requests = server.join().unwrap();
        assert_eq!(token_index, 2);
        assert_eq!(requests.len(), 4);
        assert!(requests[0].contains("Bearer expired-token"));
        assert!(requests[1].contains("Bearer expired-token"));
        assert!(requests[2].contains("Bearer fresh-token"));
        assert!(requests[3].contains("Bearer fresh-token"));
    }

    #[test]
    fn drive_auth_retry_does_not_run_operation_when_initial_token_refresh_fails() {
        let mut operation_count = 0;
        let error = with_drive_auth_retry(
            || Err::<String, _>("Rinnovo OAuth fallito (HTTP 503).".to_owned()),
            |_| {
                operation_count += 1;
                Ok::<(), String>(())
            },
        )
        .unwrap_err();

        assert!(error.contains("HTTP 503"));
        assert_eq!(operation_count, 0);
    }

    #[test]
    fn drive_auth_retry_does_not_repeat_operation_when_token_refresh_fails_after_401() {
        let mut token_count = 0;
        let mut operation_count = 0;
        let error = with_drive_auth_retry(
            || {
                token_count += 1;
                if token_count == 1 {
                    Ok("expired-token".to_owned())
                } else {
                    Err("Rinnovo OAuth fallito (HTTP 503).".to_owned())
                }
            },
            |_| {
                operation_count += 1;
                Err::<(), _>("Google Drive non ha consentito la ricerca (HTTP 401).".to_owned())
            },
        )
        .unwrap_err();

        assert!(error.contains("Rinnovo OAuth fallito"));
        assert_eq!(token_count, 2);
        assert_eq!(operation_count, 1);
    }

    #[test]
    fn drive_auth_retry_does_not_repeat_non_401_errors() {
        let mut token_count = 0;
        let error = with_drive_auth_retry(
            || {
                token_count += 1;
                Ok("token".to_owned())
            },
            |_| Err::<(), _>("Google Drive non ha consentito la ricerca (HTTP 403).".to_owned()),
        )
        .unwrap_err();
        assert!(error.contains("HTTP 403"));
        assert_eq!(token_count, 1);
    }

    #[test]
    fn drive_auth_retry_stops_after_the_second_401() {
        let mut token_count = 0;
        let mut operation_count = 0;
        let error = with_drive_auth_retry(
            || {
                token_count += 1;
                Ok(format!("token-{token_count}"))
            },
            |_| {
                operation_count += 1;
                Err::<(), _>("Google Drive non ha consentito la ricerca (HTTP 401).".to_owned())
            },
        )
        .unwrap_err();
        assert!(error.contains("HTTP 401"));
        assert_eq!(token_count, 2);
        assert_eq!(operation_count, 2);
    }

    #[test]
    fn drive_search_sends_app_properties_root_and_page_limit_query() {
        let (files_endpoint, _, server) = mock_drive_server(vec![(
            "200 OK".to_owned(),
            r#"{"files":[{"id":"backup-1"}]}"#.to_owned(),
        )]);
        let result = find_file_id_with(&Client::new(), &files_endpoint, "access-test").unwrap();
        assert_eq!(result.as_deref(), Some("backup-1"));
        let requests = server.join().unwrap();
        assert!(requests[0].starts_with("GET /files?"));
        assert!(requests[0].contains("pageSize=2"));
        assert!(requests[0].contains("fields=files%28id%29%2CnextPageToken"));
        assert!(requests[0].contains("Bearer access-test"));
        assert!(requests[0].contains("appProperties"));
        assert!(requests[0].contains("trashed"));
    }

    #[test]
    fn drive_search_follows_next_page_and_detects_duplicate_backup() {
        let (files_endpoint, _, server) = mock_drive_server(vec![
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-page-1"}],"nextPageToken":"page-two"}"#.to_owned(),
            ),
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-page-2"}]}"#.to_owned(),
            ),
        ]);
        let error = find_file_id_with(&Client::new(), &files_endpoint, "access-test").unwrap_err();
        assert!(error.contains("più backup"));
        let requests = server.join().unwrap();
        assert_eq!(requests.len(), 2);
        assert!(requests[1].contains("pageToken=page-two"));
    }

    #[test]
    fn drive_import_validates_json_and_returns_archive_counts() {
        let valid = r#"{"schema_version":1,"groups":[]}"#;
        let result = import_todo_json(valid).unwrap();
        assert_eq!(result["content"], valid);
        assert_eq!(result["groups"], 0);
        assert_eq!(result["tasks"], 0);

        let error = import_todo_json(r#"{"groups":["not-an-archive-group"]}"#).unwrap_err();
        assert!(error.contains("backup Google Drive non è valido"));
    }

    #[test]
    fn drive_multipart_body_has_two_json_parts_and_closing_boundary() {
        let boundary = "ciao_gui_web_test";
        let metadata = r#"{"name":"Ciao-GUI-ToDo.json","mimeType":"application/json"}"#;
        let content = r#"{"schema_version":1,"groups":[]}"#;
        let body = multipart_body(boundary, metadata, content);

        assert!(body.starts_with(&format!(
            "--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}"
        )));
        assert!(body.contains(&format!(
            "\r\n--{boundary}\r\nContent-Type: application/json\r\n\r\n{content}"
        )));
        assert!(body.ends_with(&format!("\r\n--{boundary}--\r\n")));
    }

    #[test]
    fn drive_export_creates_marked_multipart_backup_when_search_is_empty() {
        let (files_endpoint, upload_endpoint, server) = mock_drive_server(vec![
            ("200 OK".to_owned(), r#"{"files":[]}"#.to_owned()),
            ("200 OK".to_owned(), r#"{"id":"backup-new"}"#.to_owned()),
        ]);
        let content = r#"{"groups":[]}"#;
        upload_todo_json_with(
            &Client::new(),
            &files_endpoint,
            &upload_endpoint,
            "access-test",
            content,
        )
        .unwrap();
        let requests = server.join().unwrap();
        assert!(requests[0].starts_with("GET /files?"));
        assert!(requests[1].starts_with("POST /upload/files?uploadType=multipart"));
        assert!(requests[1].contains("Bearer access-test"));
        assert!(requests[1].contains("multipart/related; boundary=ciao_gui_web_"));
        assert!(requests[1].contains(BACKUP_FILE_NAME));
        assert!(requests[1].contains(BACKUP_PROPERTY_KEY));
        assert!(requests[1].contains(BACKUP_PROPERTY_VALUE));
        assert!(requests[1].contains(r#""parents":["root"]"#));
        assert!(requests[1].contains(content));
        assert!(requests[1].contains("boundary=ciao_gui_web_"));
        assert!(requests[1].contains("Content-Type: application/json; charset=UTF-8"));
        assert!(requests[1].contains("Content-Type: application/json"));
    }

    #[test]
    fn drive_export_updates_existing_backup_instead_of_creating_another() {
        let (files_endpoint, upload_endpoint, server) = mock_drive_server(vec![
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-existing"}]}"#.to_owned(),
            ),
            (
                "200 OK".to_owned(),
                r#"{"id":"backup-existing"}"#.to_owned(),
            ),
        ]);
        let content = r#"{"groups":[{"name":"updated"}]}"#;
        upload_todo_json_with(
            &Client::new(),
            &files_endpoint,
            &upload_endpoint,
            "access-test",
            content,
        )
        .unwrap();
        let requests = server.join().unwrap();
        assert!(requests[1].starts_with("PATCH /upload/files/backup-existing?uploadType=media"));
        assert!(
            requests[1]
                .to_ascii_lowercase()
                .contains("content-type: application/json")
        );
        assert!(requests[1].contains(content));
        assert!(!requests[1].contains("multipart/related"));
    }

    #[test]
    fn drive_download_fetches_the_single_marked_backup_as_media() {
        let backup = r#"{"groups":[{"name":"cloud"}]}"#;
        let (files_endpoint, _, server) = mock_drive_server(vec![
            (
                "200 OK".to_owned(),
                r#"{"files":[{"id":"backup-42"}]}"#.to_owned(),
            ),
            ("200 OK".to_owned(), backup.to_owned()),
        ]);
        let content =
            download_todo_json_with(&Client::new(), &files_endpoint, "access-test").unwrap();
        assert_eq!(content, backup);
        let requests = server.join().unwrap();
        assert!(requests[1].starts_with("GET /files/backup-42?alt=media"));
        assert!(requests[1].contains("Bearer access-test"));
    }

    #[test]
    fn drive_download_reports_missing_backup_without_a_second_request() {
        let (files_endpoint, _, server) =
            mock_drive_server(vec![("200 OK".to_owned(), r#"{"files":[]}"#.to_owned())]);
        let error =
            download_todo_json_with(&Client::new(), &files_endpoint, "access-test").unwrap_err();
        assert!(error.contains("Nessun archivio Ciao-GUI"));
        assert_eq!(server.join().unwrap().len(), 1);
    }

    #[test]
    fn drive_export_rejects_duplicate_marked_backups_without_modifying_them() {
        let (files_endpoint, upload_endpoint, server) = mock_drive_server(vec![(
            "200 OK".to_owned(),
            r#"{"files":[{"id":"backup-1"},{"id":"backup-2"}]}"#.to_owned(),
        )]);
        let error = upload_todo_json_with(
            &Client::new(),
            &files_endpoint,
            &upload_endpoint,
            "access-test",
            r#"{"groups":[]}"#,
        )
        .unwrap_err();
        assert!(error.contains("più backup"));
        assert!(error.contains("Nessun file è stato modificato"));
        assert_eq!(server.join().unwrap().len(), 1);
    }

    #[test]
    fn drive_search_http_error_is_reported_without_follow_up_requests() {
        let (files_endpoint, _, server) = mock_drive_server(vec![(
            "403 Forbidden".to_owned(),
            r#"{"error":{"message":"permission denied"}}"#.to_owned(),
        )]);
        let error = find_file_id_with(&Client::new(), &files_endpoint, "access-test").unwrap_err();
        assert!(error.contains("HTTP 403"));
        assert!(error.contains("permission denied"));
        assert_eq!(server.join().unwrap().len(), 1);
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
    fn health_endpoint_is_available_before_origin_validation() {
        let response = send_test_request(
            "GET /api/health HTTP/1.1\r\nHost: localhost\r\nOrigin: https://untrusted.example\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 200 OK"));
        assert!(response.contains(r#"{"ok":true}"#));
        assert!(response.contains("Cache-Control: no-store"));
    }

    #[test]
    fn protected_endpoint_rejects_an_untrusted_origin() {
        let response = send_test_request(
            "GET /api/config HTTP/1.1\r\nHost: localhost\r\nOrigin: https://untrusted.example\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 403 Forbidden"));
        assert!(response.contains("Origine Web non autorizzata"));
        assert!(!response.contains("Access-Control-Allow-Origin: https://untrusted.example"));
    }

    #[test]
    fn preflight_accepts_only_the_configured_origin() {
        let allowed = send_test_request(
            "OPTIONS /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\n\r\n",
        );
        assert!(allowed.starts_with("HTTP/1.1 204 No Content"));
        assert!(allowed.contains("Access-Control-Allow-Origin: http://127.0.0.1:8080"));
        assert!(allowed.contains("X-Requested-With"));

        let rejected = send_test_request(
            "OPTIONS /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: https://untrusted.example\r\n\r\n",
        );
        assert!(rejected.starts_with("HTTP/1.1 403 Forbidden"));
    }

    #[test]
    fn oauth_code_endpoint_requires_the_anti_csrf_header() {
        let response = send_test_request(
            "POST /api/oauth/code HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\nContent-Length: 0\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("intestazione anti-CSRF mancante"));
    }

    #[test]
    fn malformed_content_length_is_rejected() {
        let response = send_test_request(
            "POST /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\nContent-Length: invalid\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("Content-Length non valida"));
    }

    #[test]
    fn duplicate_content_length_is_rejected() {
        let response = send_test_request(
            "POST /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\nContent-Length: 0\r\nContent-Length: 0\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("Intestazione content-length duplicata"));
    }

    #[test]
    fn duplicate_origin_header_is_rejected() {
        let response = send_test_request(
            "GET /api/config HTTP/1.1\r\nHost: localhost\r\nOrigin: https://untrusted.example\r\nOrigin: http://127.0.0.1:8080\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("Intestazione origin duplicata"));
    }

    #[test]
    fn malformed_header_line_is_rejected() {
        let response = send_test_request(
            "GET /api/config HTTP/1.1\r\nHost: localhost\r\nMalformedHeaderWithoutColon\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("Riga di intestazione HTTP non valida"));
    }

    #[test]
    fn transfer_encoding_is_rejected_explicitly() {
        let response = send_test_request(
            "POST /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\nTransfer-Encoding: chunked\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 400 Bad Request"));
        assert!(response.contains("Transfer-Encoding non supportata"));
    }

    #[test]
    fn request_body_over_one_mib_is_rejected_before_reading_it() {
        let response = send_test_request(
            "POST /api/drive/export HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\nContent-Length: 1048577\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 413 Payload Too Large"));
        assert!(response.contains("Richiesta troppo grande"));
    }

    #[test]
    fn unknown_endpoint_returns_not_found_with_no_store_and_cors() {
        let response = send_test_request(
            "GET /api/unknown HTTP/1.1\r\nHost: localhost\r\nOrigin: http://127.0.0.1:8080\r\n\r\n",
        );

        assert!(response.starts_with("HTTP/1.1 404 Not Found"));
        assert!(response.contains("Cache-Control: no-store"));
        assert!(response.contains("Access-Control-Allow-Origin: http://127.0.0.1:8080"));
    }
}
