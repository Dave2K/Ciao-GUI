//! Registrazione dei messaggi diagnostici su terminale e file.
//!
//! Il logger è volutamente piccolo: non richiede una configurazione esterna e
//! mantiene lo stesso formato per log normali e panic.
use std::{
    fmt,
    fs::{self, File, OpenOptions},
    io::{self, Write},
    path::PathBuf,
    sync::{Mutex, OnceLock},
    time::{SystemTime, UNIX_EPOCH},
};

static LOG_FILE: OnceLock<Mutex<Option<File>>> = OnceLock::new();

/// Inizializza i log sul terminale e, se possibile, in un file nuovo per ogni avvio.
///
/// Le build desktop usano la cartella logs del target corrente. Gli script
/// ufficiali impostano `CIAO_GUI_LOG_DIR`; il fallback ricava la directory
/// `<platform>/native/logs/<profile>` dalla posizione dell'eseguibile Cargo.
pub fn init() {
    let (file, path, warning) = match open_log_file() {
        Ok((path, file)) => (Some(file), Some(path), None),
        Err(error) => (None, None, Some(error)),
    };

    let _ = LOG_FILE.set(Mutex::new(file));

    if let Some(path) = path {
        info(format_args!("File di log: {}", path.display()));
    }

    if let Some(error) = warning {
        warn(format_args!(
            "Impossibile aprire il file di log; continuo sul terminale: {error}"
        ));
    }
}

/// Registra un evento normale, utile per seguire l'avvio e le azioni principali.
pub fn info(message: fmt::Arguments<'_>) {
    write("INFO", message);
}

/// Registra un dettaglio usato durante lo sviluppo e la diagnosi.
pub fn debug(message: fmt::Arguments<'_>) {
    write("DEBUG", message);
}

/// Registra un problema recuperabile che non interrompe l'applicazione.
pub fn warn(message: fmt::Arguments<'_>) {
    write("WARN", message);
}

/// Registra un errore che può impedire il completamento dell'operazione.
pub fn error(message: fmt::Arguments<'_>) {
    write("ERROR", message);
}

/// Registra un panic e la traccia delle chiamate nel log diagnostico.
///
/// Un panic è un errore non recuperabile: il panic hook personalizzato conserva
/// posizione e messaggio prima che il processo termini.
pub fn install_panic_hook() {
    std::panic::set_hook(Box::new(|panic_info| {
        let location = panic_info
            .location()
            .map(|location| {
                format!(
                    "{}:{}:{}",
                    location.file(),
                    location.line(),
                    location.column()
                )
            })
            .unwrap_or_else(|| "posizione sconosciuta".to_owned());

        let payload = panic_info
            .payload()
            .downcast_ref::<&str>()
            .copied()
            .or_else(|| {
                panic_info
                    .payload()
                    .downcast_ref::<String>()
                    .map(String::as_str)
            })
            .unwrap_or("panic con payload non testuale");

        error(format_args!("PANIC in {location}: {payload}"));

        let backtrace = std::backtrace::Backtrace::force_capture();
        for line in backtrace.to_string().lines() {
            error(format_args!("BACKTRACE {line}"));
        }
    }));
}

/// Costruisce la riga con orario e livello, poi la invia a stderr e al file.
fn write(level: &str, message: fmt::Arguments<'_>) {
    // Usiamo l'ora Unix: è semplice da ordinare e non dipende dal fuso orario.
    let elapsed = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default();

    let line = format!(
        "[{}.{:03}] {:<5} {}\n",
        elapsed.as_secs(),
        elapsed.subsec_millis(),
        level,
        message
    );

    // Ogni messaggio va sempre su stderr, anche se la creazione del file è fallita.
    let mut stderr = io::stderr().lock();
    let _ = stderr.write_all(line.as_bytes());
    let _ = stderr.flush();

    // Il mutex impedisce scritture concorrenti sulla stessa istanza di File.
    if let Some(log_file) = LOG_FILE.get() {
        if let Ok(mut log_file) = log_file.lock() {
            if let Some(file) = log_file.as_mut() {
                let _ = file.write_all(line.as_bytes());
                let _ = file.flush();
            }
        }
    }
}

/// Determina la cartella dei log e crea un file esclusivo per questo avvio.
fn open_log_file() -> io::Result<(PathBuf, File)> {
    // Le app mobili non possono scrivere nella directory build dell'host
    // dell'host: i log runtime sono raccolti da Logcat (Android) o Xcode (iOS).
    if cfg!(any(target_os = "android", target_os = "ios")) {
        return Err(io::Error::other(
            "su Android/iOS usare i log nativi del dispositivo (Logcat o console Xcode)",
        ));
    }

    // Prima scelta: cartella passata dall'ambiente. In assenza della variabile,
    // ricaviamo la cartella dell'eseguibile e risaliamo oltre `debug`/`release`.
    let log_directory = if let Some(directory) = std::env::var_os("CIAO_GUI_LOG_DIR") {
        PathBuf::from(directory)
    } else {
        let executable = std::env::current_exe()?;
        let executable_directory = executable.parent().ok_or_else(|| {
            io::Error::other("impossibile determinare la directory dell'eseguibile")
        })?;

        let is_build_profile = executable_directory
            .file_name()
            .and_then(|name| name.to_str())
            .is_some_and(|name| name == "debug" || name == "release");

        let native_target_directory = executable_directory
            .ancestors()
            .find(|directory| {
                directory
                    .file_name()
                    .and_then(|name| name.to_str())
                    .is_some_and(|name| name == "native")
            });

        if let Some(native_directory) = native_target_directory {
            let profile = if is_build_profile { executable_directory.file_name().and_then(|name| name.to_str()).unwrap_or("debug") } else { "runtime" };
            native_directory.join("logs").join(profile)
        } else if is_build_profile {
            executable_directory
                .parent()
                .and_then(|cargo_target_dir| cargo_target_dir.parent())
                .unwrap_or(executable_directory)
                .join("logs")
        } else {
            executable_directory.join("logs")
        }
    };

    fs::create_dir_all(&log_directory)?;

    // Millisecondi più PID rendono il nome distinto tra avvii ravvicinati.
    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis();

    let path = log_directory.join(format!("ciao-gui-{timestamp}-{}.log", std::process::id()));

    let file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)?;

    Ok((path, file))
}
