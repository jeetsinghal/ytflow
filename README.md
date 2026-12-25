# YtFlow

Personal-use YouTube-style Android application built with Kotlin and Jetpack Compose.

## Repository layout

- `.github/workflows/build-apk.yml` builds the Android debug APK on every push to `main`, and can also be run manually from the Actions tab.
- `source/YtFlow-Kotlin-GitHub-Ready.zip.b64` contains the Android Studio project archive encoded as Base64 so it can be stored safely as text. The workflow decodes and extracts it before building.

## Download the APK

1. Open the **Actions** tab.
2. Select **Build YtFlow APK**.
3. Wait for the workflow to finish successfully.
4. Open the workflow run and download the `YtFlow-debug-apk` artifact.

The APK is generated from `YtFlow-Kotlin/app/build/outputs/apk/debug/app-debug.apk`.

## Optional InnerTube API key

Create a repository Actions secret named `YT_INNERTUBE_KEY` to enable InnerTube-backed requests. The workflow writes it to a temporary `local.properties` file during the build. The project still builds if the secret is absent, but InnerTube features requiring the key will not authenticate.

Never commit API keys, local.properties, keystores, or signing credentials.

## Scope and limitations

YtFlow is an independent implementation informed by a user-provided APK's feature set. It does not contain copied proprietary source code, assets, signing keys, or account credentials. YouTube InnerTube is undocumented and can change; player capabilities are limited by the embedded IFrame player and YouTube's service restrictions. See the project README and feature audit inside the source archive for details.
