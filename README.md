# SalesOS for Android
Wraps SalesOS (app/src/main/assets/index.html) in a native Android WebView. Data stays on the phone.

## Get the APK (no Android Studio needed)
1. Create a free GitHub account and a new empty repository.
2. Upload every file and folder from this project (keep the folder structure; `.github/workflows` must be included).
3. Open the repository's **Actions** tab, run **Build SalesOS APK**, wait about 4 minutes.
4. Download the **SalesOS-apk** artifact, unzip it, and install `app-debug.apk` on the phone (allow "install unknown apps" when asked).

## Or build locally
Install Android Studio, open this folder, press Run. Or: `gradle assembleDebug` with the Android SDK installed.

## Notes
- Backups save to Downloads/SalesOS. Import picks any .json from the phone.
- To change the app, edit app/src/main/assets/index.html and rebuild.
- Fonts load from Google Fonts when online; offline the phone's default fonts are used.
