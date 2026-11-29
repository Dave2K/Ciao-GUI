use std::{
    fmt,
    fs::{self, File, OpenOptions},
    io::{self, Write},
    path::PathBuf,
    sync::{Mutex, OnceLock},
    time::{SystemTime, UNIX_EPOCH},
};

static LOG_FILE: OnceLock<Mutex<Option<File>>> = OnceLock::new();

/// Initializes diagnostic logging to stderr and to one file per application run.
///
/// The default file directory is a "logs" directory next to Cargo's debug/release
/// output directory. Set CIAO_GUI_LOG_DIR to override it.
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

pub fn info(message: fmt::Arguments<'_>) {
    write("INFO", message);
}

pub fn debug(message: fmt::Arguments<'_>) {
    write("DEBUG", message);
}

pub fn warn(message: fmt::Arguments<'_>) {
    write("WARN", message);
}

pub fn error(message: fmt::Arguments<'_>) {
    write("ERROR", message);
}

/// Records a panic and its captured backtrace in the same diagnostic log.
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

fn write(level: &str, message: fmt::Arguments<'_>) {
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

    let mut stderr = io::stderr().lock();
    let _ = stderr.write_all(line.as_bytes());
    let _ = stderr.flush();

    if let Some(log_file) = LOG_FILE.get() {
        if let Ok(mut log_file) = log_file.lock() {
            if let Some(file) = log_file.as_mut() {
                let _ = file.write_all(line.as_bytes());
                let _ = file.flush();
            }
        }
    }
}

fn open_log_file() -> io::Result<(PathBuf, File)> {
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

        let output_directory = if is_build_profile {
            executable_directory
                .parent()
                .unwrap_or(executable_directory)
        } else {
            executable_directory
        };

        output_directory.join("logs")
    };

    fs::create_dir_all(&log_directory)?;

    let timestamp = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis();

    let path = log_directory.join(format!(
        "ciao-gui-{timestamp}-{}.log",
        std::process::id()
    ));

    let file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)?;

    Ok((path, file))
}
