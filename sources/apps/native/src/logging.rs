//! Registrazione dei messaggi diagnostici su terminale e file.
#[cfg(target_os = "android")]
#[link(name = "log")]
unsafe extern "C" {
    fn __android_log_write(
        priority: i32,
        tag: *const std::ffi::c_char,
        text: *const std::ffi::c_char,
    ) -> i32;
}

use std::{
    fmt,
    fs::{self, File, OpenOptions},
    io::{self, Write},
    path::PathBuf,
    sync::{Mutex, OnceLock},
    time::{SystemTime, UNIX_EPOCH},
};

static LOG_FILE: OnceLock<Mutex<Option<File>>> = OnceLock::new();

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

    #[cfg(target_os = "android")]
    write_android_record(level, &line);

    if let Some(log_file) = LOG_FILE.get() {
        match log_file.lock() {
            Ok(mut log_file) => write_file_record(&mut *log_file, &mut stderr, line.as_bytes()),
            Err(error) => {
                let _ = writeln!(
                    stderr,
                    "ERROR logging: mutex del file di log avvelenato; scrittura persistente disabilitata: {error}"
                );
                let _ = stderr.flush();
            }
        }
    }
}

#[cfg(any(target_os = "android", test))]
fn android_log_priority(level: &str) -> i32 {
    match level {
        "ERROR" => 6, // ANDROID_LOG_ERROR
        "WARN" => 5,  // ANDROID_LOG_WARN
        "INFO" => 4,  // ANDROID_LOG_INFO
        "DEBUG" => 3, // ANDROID_LOG_DEBUG
        _ => 2,       // ANDROID_LOG_VERBOSE
    }
}

#[cfg(any(target_os = "android", test))]
fn dispatch_android_log(level: &str, message: &str, mut sink: impl FnMut(i32, &str)) {
    // CString non accetta NUL interni: sostituirli evita di perdere l'intero record.
    let sanitized = message.replace('\0', "�");
    sink(android_log_priority(level), &sanitized);
}

#[cfg(target_os = "android")]
fn write_android_record(level: &str, message: &str) {
    use std::ffi::CString;

    let tag = CString::new("Ciao-GUI").expect("static log tag");
    dispatch_android_log(level, message, |priority, message| {
        let message = CString::new(message).expect("NUL sanitized before Logcat dispatch");
        unsafe {
            __android_log_write(priority, tag.as_ptr(), message.as_ptr());
        }
    });
}

fn write_file_record<W: Write, E: Write>(file: &mut Option<W>, stderr: &mut E, line: &[u8]) {
    let Some(writer) = file.as_mut() else {
        return;
    };
    let failure = writer.write_all(line).and_then(|()| writer.flush()).err();
    if let Some(error) = failure {
        file.take();
        let _ = writeln!(
            stderr,
            "ERROR logging: scrittura/flush del file di log fallita; logging persistente disabilitato: {error}"
        );
        let _ = stderr.flush();
    }
}

fn open_log_file() -> io::Result<(PathBuf, File)> {
    if cfg!(any(target_os = "android", target_os = "ios")) {
        return Err(io::Error::other(
            "su Android/iOS usare i log nativi del dispositivo (Logcat o console Xcode)",
        ));
    }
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
        let native_target_directory = executable_directory.ancestors().find(|directory| {
            directory
                .file_name()
                .and_then(|name| name.to_str())
                .is_some_and(|name| name == "native")
        });
        if let Some(native_directory) = native_target_directory {
            let profile = if is_build_profile {
                executable_directory
                    .file_name()
                    .and_then(|name| name.to_str())
                    .unwrap_or("debug")
            } else {
                "runtime"
            };
            native_directory.join("logs").join(profile)
        } else if is_build_profile {
            executable_directory
                .parent()
                .and_then(|dir| dir.parent())
                .unwrap_or(executable_directory)
                .join("logs")
        } else {
            executable_directory.join("logs")
        }
    };
    fs::create_dir_all(&log_directory)?;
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

#[cfg(test)]
mod tests {
    use super::{dispatch_android_log, write_file_record};
    use std::io::{self, Write};

    #[derive(Default)]
    struct Capture {
        bytes: Vec<u8>,
        fail_write: bool,
        fail_flush: bool,
    }

    impl Write for Capture {
        fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
            if self.fail_write {
                return Err(io::Error::other("write simulato"));
            }
            self.bytes.extend_from_slice(bytes);
            Ok(bytes.len())
        }
        fn flush(&mut self) -> io::Result<()> {
            if self.fail_flush {
                Err(io::Error::other("flush simulato"))
            } else {
                Ok(())
            }
        }
    }

    #[test]
    fn android_log_dispatch_preserves_severity_and_sanitizes_nul() {
        let mut records = Vec::new();
        for (level, expected_priority) in [("ERROR", 6), ("WARN", 5), ("INFO", 4), ("DEBUG", 3)] {
            dispatch_android_log(level, "record\0detail", |priority, message| {
                records.push((priority, message.to_owned()));
            });
            assert_eq!(records.last().unwrap().0, expected_priority);
            assert_eq!(records.last().unwrap().1, "record�detail");
        }
        assert_eq!(records.len(), 4);
    }

    #[test]
    fn file_write_failure_is_reported_and_sink_disabled() {
        let mut file = Some(Capture {
            fail_write: true,
            ..Capture::default()
        });
        let mut stderr = Vec::new();
        write_file_record(&mut file, &mut stderr, b"record\n");
        assert!(file.is_none());
        let diagnostic = String::from_utf8(stderr).unwrap();
        assert!(diagnostic.contains("scrittura/flush del file di log fallita"));
        assert!(diagnostic.contains("write simulato"));
    }

    #[test]
    fn file_flush_failure_is_reported_and_sink_disabled() {
        let mut file = Some(Capture {
            fail_flush: true,
            ..Capture::default()
        });
        let mut stderr = Vec::new();
        write_file_record(&mut file, &mut stderr, b"record\n");
        assert!(file.is_none());
        let diagnostic = String::from_utf8(stderr).unwrap();
        assert!(diagnostic.contains("scrittura/flush del file di log fallita"));
        assert!(diagnostic.contains("flush simulato"));
    }

    #[test]
    fn healthy_file_sink_is_kept_and_receives_record() {
        let mut file = Some(Capture::default());
        let mut stderr = Vec::new();
        write_file_record(&mut file, &mut stderr, b"record\n");
        assert_eq!(file.as_ref().unwrap().bytes, b"record\n");
        assert!(stderr.is_empty());
        assert!(file.is_some());
    }
}
