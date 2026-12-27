plugins {
    id("com.android.application")
}

val androidCompileSdk = providers.environmentVariable("CIAO_GUI_ANDROID_COMPILE_SDK")
    .orNull?.toIntOrNull()
    ?: error("CIAO_GUI_ANDROID_COMPILE_SDK deve indicare l'ultima SDK Platform stabile installata.")

val generatedJniLibs = System.getenv("CIAO_GUI_ANDROID_JNI_LIBS_DIR")
    ?: "src/main/jniLibs"
val externalBuildDir = System.getenv("CIAO_GUI_ANDROID_GRADLE_BUILD_DIR")

if (!externalBuildDir.isNullOrBlank()) {
    layout.buildDirectory.set(file(externalBuildDir))
}

android {
    namespace = "com.dave2k.ciaogui"
    compileSdk = androidCompileSdk

    defaultConfig {
        applicationId = "com.dave2k.ciaogui"
        minSdk = 26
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
