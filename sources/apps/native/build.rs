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

    // Incorpora nel binario il momento in cui Cargo compila il crate nativo.
    println!("cargo:rustc-env=CIAO_GUI_BUILD_TIMESTAMP={}", build_timestamp_utc());

    // Le traduzioni Slint sono incorporate nel binario: non richiedono Gettext
    // installato sul sistema e funzionano anche sui target dove Gettext non è pratico.
    println!("cargo:rerun-if-changed=translations");
    let compiler_config = slint_build::CompilerConfiguration::new()
        .with_bundled_translations("translations");

    // Passare la cartella permette a slint-build di leggere slint-project.json
    // e usare l'edizione Slint configurata lì.
    slint_build::compile_with_config(".", compiler_config)
        .expect("Impossibile compilare l'interfaccia Slint");
}

/// Restituisce la data UTC senza dipendere da comandi o librerie specifiche del sistema.
fn build_timestamp_utc() -> String {
    let seconds = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs();
    let days = (seconds / 86_400) as i64;
    let seconds_in_day = seconds % 86_400;

    // Conversione del giorno Unix in data gregoriana (algoritmo civile).
    let shifted_days = days + 719_468;
    let era = if shifted_days >= 0 {
        shifted_days
    } else {
        shifted_days - 146_096
    } / 146_097;
    let day_of_era = shifted_days - era * 146_097;
    let year_of_era = (day_of_era - day_of_era / 1_460 + day_of_era / 36_524
        - day_of_era / 146_096)
        / 365;
    let mut year = year_of_era + era * 400;
    let day_of_year = day_of_era
        - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let month_part = (5 * day_of_year + 2) / 153;
    let day = day_of_year - (153 * month_part + 2) / 5 + 1;
    let month = month_part + if month_part < 10 { 3 } else { -9 };
    year += if month <= 2 { 1 } else { 0 };

    let hour = seconds_in_day / 3_600;
    let minute = (seconds_in_day % 3_600) / 60;
    let second = seconds_in_day % 60;

    format!("{year:04}-{month:02}-{day:02} {hour:02}:{minute:02}:{second:02} UTC")
}
