import java.io.File as JavaFile
import java.util.Properties as JavaProperties

plugins {
    id("com.android.application")
}

val projectJson = rootProject.layout.projectDirectory.file("../../../../project.json").asFile.canonicalFile
val projectConfig = groovy.json.JsonSlurper().parse(projectJson) as? Map<*, *>
    ?: error("project.json non valido: $projectJson")
val execution = projectConfig["execution"] as? Map<*, *>
    ?: error("execution mancante in project.json.")
val environment = execution["environment"] as? Map<*, *>
    ?: error("execution.environment mancante in project.json.")
val shared = environment["shared"] as? Map<*, *>
    ?: error("execution.environment.shared mancante in project.json.")
val androidMinSdk = shared["android_min_sdk"]?.toString()?.toIntOrNull()
    ?: error("execution.environment.shared.android_min_sdk non valido.")

val androidSdkRoot = providers.environmentVariable("ANDROID_SDK_ROOT").orNull
    ?: providers.environmentVariable("ANDROID_HOME").orNull
    ?: error("ANDROID_SDK_ROOT/ANDROID_HOME non configurata.")
val androidCompileSdkVersion = providers.environmentVariable("CIAO_GUI_ANDROID_COMPILE_SDK")
    .orNull?.toIntOrNull()?.let { api ->
        Triple(
            api,
            providers.environmentVariable("CIAO_GUI_ANDROID_COMPILE_SDK_MINOR").orNull?.toIntOrNull() ?: 0,
            providers.environmentVariable("CIAO_GUI_ANDROID_COMPILE_SDK_EXTENSION").orNull?.toIntOrNull() ?: 0,
        )
    } ?: JavaFile(androidSdkRoot, "platforms").listFiles()
        ?.mapNotNull { directory ->
            val propertiesFile = JavaFile(directory, "source.properties")
            val match = Regex("""android-(\d+)(?:\.(\d+))?(?:-ext(\d+))?""")
                .matchEntire(directory.name)
            if (!propertiesFile.isFile || match == null) {
                null
            } else {
                val properties = JavaProperties()
                propertiesFile.inputStream().use { input -> properties.load(input) }
                if (properties.getProperty("AndroidVersion.CodeName", "REL") != "REL") {
                    null
                } else {
                    val apiValue = properties.getProperty("AndroidVersion.ApiLevel", match.groupValues[1])
                    val apiParts = Regex("""(\d+)(?:\.(\d+))?""").matchEntire(apiValue)
                    val api = apiParts?.groupValues?.get(1)?.toIntOrNull()
                    val minorDefault = apiParts?.groupValues?.get(2)?.takeIf { it.isNotBlank() }
                        ?: match.groupValues[2].ifBlank { "0" }
                    val minor = properties.getProperty("AndroidVersion.Minor", minorDefault).toIntOrNull()
                    val extension = properties.getProperty("AndroidVersion.ExtensionLevel", match.groupValues[3].ifBlank { "0" }).toIntOrNull()
                    if (api == null || minor == null || extension == null) null else Triple(api, minor, extension)
                }
            }
        }
        ?.maxWithOrNull(compareBy<Triple<Int, Int, Int>> { it.first }.thenBy { it.second }.thenBy { it.third })
    ?: error("Nessuna Android SDK Platform stabile installata.")
val androidCompileSdk = androidCompileSdkVersion.first
val androidCompileSdkMinor = androidCompileSdkVersion.second.takeIf { it > 0 }
val androidCompileSdkExtension = androidCompileSdkVersion.third.takeIf { it > 0 }

val generatedJniLibs = System.getenv("CIAO_GUI_ANDROID_JNI_LIBS_DIR")
    ?: "src/main/jniLibs"
val externalBuildDir = System.getenv("CIAO_GUI_ANDROID_GRADLE_BUILD_DIR")

if (!externalBuildDir.isNullOrBlank()) {
    layout.buildDirectory.set(file(externalBuildDir))
}

android {
    namespace = "com.dave2k.ciaogui"
    compileSdk = androidCompileSdk
    compileSdkMinor = androidCompileSdkMinor
    compileSdkExtension = androidCompileSdkExtension

    defaultConfig {
        applicationId = "com.dave2k.ciaogui"
        minSdk = androidMinSdk
        targetSdk = androidCompileSdk
        // Deve superare il versionCode 16777472 delle installazioni cargo-apk precedenti.
        versionCode = 16777473
        versionName = "0.1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    sourceSets {
        getByName("main") {
            res.srcDirs("../../android-res")
            jniLibs.srcDir(generatedJniLibs)
        }
    }

    signingConfigs {
        create("localDevelopment") {
            val keystore = System.getenv("CARGO_APK_RELEASE_KEYSTORE")
                ?: "${System.getProperty("user.home")}/.android/debug.keystore"
            val password = System.getenv("CARGO_APK_RELEASE_KEYSTORE_PASSWORD") ?: "android"
            storeFile = file(keystore)
            storePassword = password
            keyAlias = "androiddebugkey"
            keyPassword = password
        }
    }

    buildTypes {
        getByName("release") {
            isMinifyEnabled = false
            signingConfig = signingConfigs.getByName("localDevelopment")
        }
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }

    packaging {
        jniLibs {
            useLegacyPackaging = true
        }
    }
}

dependencies {
    implementation("com.google.android.gms:play-services-auth:latest.release")

    testImplementation("junit:junit:latest.release")
}
