plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "pl.komado.tv"
    compileSdk = 36
    defaultConfig {
        applicationId = "pl.komado.tv"
        minSdk = 23
        targetSdk = 34
        versionCode = (findProperty("wersja") as String?)?.toInt() ?: 2         // wieksza przy kazdym wydaniu, inaczej dekoder nie zainstaluje nowej wersji
        versionName = "1.1"
        // skad aplikacja bierze nowe wersje; inne zrodlo podaje tylko test na emulatorze
        buildConfigField("String", "WYDANIA", "\"${findProperty("wydania") ?: "https://raw.githubusercontent.com/blakee200/stremiopobieracz/main/android/"}\"")
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
            signingConfig = signingConfigs.getByName("debug")       // tylko do testow; wydanie podpisuje android/podpisz.sh
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
    lint { checkReleaseBuilds = false }
}

dependencies {
    implementation("androidx.media3:media3-exoplayer:1.8.0")
    implementation("androidx.media3:media3-ui:1.8.0")
    implementation("androidx.core:core:1.13.1")
    implementation("androidx.leanback:leanback:1.0.0")
}
