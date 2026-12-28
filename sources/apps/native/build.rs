use std::time::{SystemTime, UNIX_EPOCH};

fn main() {
    // Il Client ID iOS è pubblico e viene letto dal build helper locale, senza
    // inserirlo nel repository o riutilizzare il Client ID Desktop.
    println!("cargo:rerun-if-env-changed=CIAO_GUI_GOOGLE_IOS_CLIENT_ID");
    if let Ok(client_id) = std::env::var("CIAO_GUI_GOOGLE_IOS_CLIENT_ID") {
        let client_id = client_id.trim();
        if !client_id.is_empty() {
            println!("cargo:rustc-env=CIAO_GUI_GOOGLE_IOS_CLIENT_ID={client_id}");
        }
    }

    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("android") {
        // Skia e gli altri componenti C++ statici possono lasciare simboli
        // libc++ da risolvere a runtime. Dichiarare la dipendenza dinamica
        // nell'ELF affinché Android carichi la libc++_shared distribuita nell'APK.
        println!("cargo:rustc-link-arg=-Wl,--no-as-needed,-lc++_shared");
    }

    if std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("ios") {
        println!("cargo:rerun-if-changed=ios/ios_auth.m");
        cc::Build::new()
            .file("ios/ios_auth.m")
            .flag("-fobjc-arc")
            .flag("-fblocks")
            .compile("ciao_ios_auth");
        println!("cargo:rustc-link-lib=framework=AuthenticationServices");
        println!("cargo:rustc-link-lib=framework=Foundation");
        println!("cargo:rustc-link-lib=framework=UIKit");
    }

    // Incorpora nel binario il momento della compilazione, visualizzato in ora italiana.
    println!(
        "cargo:rustc-env=CIAO_GUI_BUILD_TIMESTAMP={}",
        build_timestamp_italy()
    );

    // Le traduzioni Slint sono incorporate nel binario: non richiedono Gettext
    // installato sul sistema e funzionano anche sui target dove Gettext non è pratico.
    println!("cargo:rerun-if-changed=translations");
    let mut compiler_config =
        slint_build::CompilerConfiguration::new().with_bundled_translations("translations");

    // L'introspezione MCP richiede gli ID e i nomi degli elementi generati
    // durante la compilazione. Abilitarli esplicitamente per ogni build E2E
    // evita di dipendere da SLINT_EMIT_DEBUG_INFO nell'ambiente del chiamante.
    if std::env::var_os("CARGO_FEATURE_UI_TESTING").is_some() {
        compiler_config = compiler_config.with_debug_info(true);
    }

    // Passare la cartella permette a slint-build di leggere slint-project.json
    // e usare l'edizione Slint configurata lì.
    slint_build::compile_with_config(".", compiler_config)
        .expect("Impossibile compilare l'interfaccia Slint");
}

/// Converte il timestamp Unix nel fuso civile italiano (CET/CEST).
/// Le transizioni UE avvengono alle 01:00 UTC dell'ultima domenica di marzo e ottobre.
fn build_timestamp_italy() -> String {
    let unix_seconds = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs() as i64;

    let utc_days = unix_seconds.div_euclid(86_400);
    let utc_year = civil_from_days(utc_days).0;

    let march_last_sunday = last_sunday_of_month(utc_year, 3);
    let october_last_sunday = last_sunday_of_month(utc_year, 10);
    let dst_start = days_from_civil(utc_year, 3, march_last_sunday) * 86_400 + 3_600;
    let dst_end = days_from_civil(utc_year, 10, october_last_sunday) * 86_400 + 3_600;

    let utc_offset = if unix_seconds >= dst_start && unix_seconds < dst_end {
        7_200 // CEST, UTC+2
    } else {
        3_600 // CET, UTC+1
    };

    let local_seconds = unix_seconds + utc_offset;
    let local_days = local_seconds.div_euclid(86_400);
    let seconds_in_day = local_seconds.rem_euclid(86_400) as u64;
    let (year, month, day) = civil_from_days(local_days);

    let hour = seconds_in_day / 3_600;
    let minute = (seconds_in_day % 3_600) / 60;
    let second = seconds_in_day % 60;

    format!("{day:02}/{month:02}/{year:04} {hour:02}:{minute:02}:{second:02}")
}

/// Restituisce (anno, mese, giorno) a partire dai giorni trascorsi dal 1970-01-01.
fn civil_from_days(days: i64) -> (i64, i64, i64) {
    let shifted_days = days + 719_468;
    let era = if shifted_days >= 0 {
        shifted_days
    } else {
        shifted_days - 146_096
    } / 146_097;
    let day_of_era = shifted_days - era * 146_097;
    let year_of_era =
        (day_of_era - day_of_era / 1_460 + day_of_era / 36_524 - day_of_era / 146_096) / 365;
    let mut year = year_of_era + era * 400;
    let day_of_year = day_of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let month_part = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * month_part + 2) / 5 + 1;
    let month = month_part + if month_part < 10 { 3 } else { -9 };
    year += if month <= 2 { 1 } else { 0 };
    (year, month, day)
}

/// Giorni trascorsi dal 1970-01-01 per una data gregoriana.
fn days_from_civil(year: i64, month: i64, day: i64) -> i64 {
    let year = year - if month <= 2 { 1 } else { 0 };
    let era = if year >= 0 { year } else { year - 399 } / 400;
    let year_of_era = year - era * 400;
    let adjusted_month = month + if month > 2 { -3 } else { 9 };
    let day_of_year = (153 * adjusted_month + 2) / 5 + day - 1;
    let day_of_era = year_of_era * 365 + year_of_era / 4 - year_of_era / 100 + day_of_year;
    era * 146_097 + day_of_era - 719_468
}

/// Giorno del mese dell'ultima domenica per marzo (3) o ottobre (10).
fn last_sunday_of_month(year: i64, month: i64) -> i64 {
    let last_day = 31;
    let weekday_sunday_zero = (days_from_civil(year, month, last_day) + 4).rem_euclid(7);
    last_day - weekday_sunday_zero
}
